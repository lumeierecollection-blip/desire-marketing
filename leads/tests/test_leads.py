import csv
import json
import threading
from email.message import EmailMessage
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from leads import discover, enrich, ledger, outreach, report, score
from leads.__main__ import CONFIG, import_contacted, parser

COLS = ["input_id", "title", "category", "address", "website", "phone", "review_count", "complete_address",
        "link", "place_id", "status"]


def row(**kw):
    base = {"input_id": "guesthouse", "title": "Rose Guest House", "category": "Guest house",
            "website": "https://rosegh.co.za", "phone": "012 345 6789", "review_count": "80",
            "complete_address": json.dumps({"borough": "Lyttelton", "city": "Centurion", "country": "ZA"}),
            "link": "https://maps.google.com/x", "place_id": "p1"}
    return {**base, **kw}


@pytest.fixture
def db(tmp_path):
    return ledger.connect(tmp_path / "t.db")


def load(db, tmp_path, rows):
    path = tmp_path / "r.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    return discover.import_csv(db, CONFIG, path)


def get(db, pid):
    return db.execute("SELECT * FROM prospects WHERE id=?", (pid,)).fetchone()


def qualified(db, tmp_path, email="info@rosegh.co.za", **kw):
    load(db, tmp_path, [row(**kw)])
    pid = db.execute("SELECT max(id) FROM prospects").fetchone()[0]
    ledger.update(db, pid, email=email, email_status="unknown", email_source_url="https://rosegh.co.za/contact")
    score.score_all(db, CONFIG)
    return get(db, pid)


def test_queries_cover_industry_and_location():
    assert discover.queries(CONFIG, ["carwash"], ["Midrand"]) == ["car wash in Midrand, South Africa #!#carwash"]
    assert len(discover.queries(CONFIG)) == 14 * 2
    assert discover.queries(CONFIG, extra=["florists in Sandton"]) == ["florists in Sandton #!#other"]


def test_classification_prefers_category_over_query():
    assert discover.classify(CONFIG, "Veterinary clinic", "salon") == ("vet", True)
    assert discover.classify(CONFIG, "Bank", "salon") == ("salon", False)
    assert discover.classify(CONFIG, "Coworking space", None) == (None, False)


def test_dedup_across_searches(db, tmp_path):
    result = load(db, tmp_path, [row(), row(place_id="p2"), row(title="Other", place_id="", phone="+27 12 345 6789"),
                                 row(title="Gone", place_id="p3", phone="0119999999", status="Permanently closed")])
    assert result == {"new": 1, "duplicates": 2, "skipped": 1}


def test_scoring_is_explained(db, tmp_path):
    p = qualified(db, tmp_path)
    assert (p["status"], p["score"], p["priority"], p["confidence"]) == ("qualified", 80, "high", "high")
    assert "+55 guesthouse" in p["reason"] and p["product"]


def test_best_email_prefers_business_role_and_rejects_third_party():
    found = {"dev@webagency.com": "u", "jane@rosegh.co.za": "u", "info@rosegh.co.za": "u"}
    assert enrich.best_email(found, "https://www.rosegh.co.za") == "info@rosegh.co.za"
    assert enrich.best_email({"dev@webagency.com": "u"}, "https://rosegh.co.za") is None
    assert enrich.extract_emails("a@b.co.za logo@2x.png x@sentry.io") == ["a@b.co.za"]


def test_crawl_finds_contact_page_email(tmp_path):
    (tmp_path / "index.html").write_text('<a href="/contact.html">Contact</a>'
                                         '<a href="https://facebook.com/rose">fb</a>', encoding="utf-8")
    (tmp_path / "contact.html").write_text('<a href="mailto:info@rosegh.co.za">mail</a>', encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        result = enrich.crawl([(1, f"http://127.0.0.1:{server.server_port}/")])[1]
    finally:
        server.shutdown()
    assert result["emails"]["info@rosegh.co.za"].endswith("/contact.html")
    assert result["contact_page"].endswith("/contact.html")
    assert result["socials"] == ["https://facebook.com/rose"]


def test_verification_never_claims_more_than_it_knows(monkeypatch):
    monkeypatch.delenv("REACHER_URL", raising=False)
    assert enrich.verify("not-an-address", check_dns=False) == "invalid"
    assert enrich.verify("info@rosegh.co.za", check_dns=False) == "unknown"
    assert enrich.reacher_status({"is_reachable": "safe"}) == "verified"
    assert enrich.reacher_status({"is_reachable": "risky", "smtp": {"is_catch_all": True}}) == "catch-all"


def test_no_catalogue_without_consent(db, tmp_path):
    p = qualified(db, tmp_path)
    assert outreach.can_contact(db, p, "catalogue") == (False, "no consent")
    assert outreach.make_drafts(db, CONFIG, "catalogue", 5, outdir=tmp_path / "d") == []


def test_permission_asked_once_and_has_no_pitch(db, tmp_path):
    p = qualified(db, tmp_path)
    assert outreach.make_drafts(db, CONFIG, "permission", 5, outdir=tmp_path / "d") == ["info@rosegh.co.za"]
    assert outreach.make_drafts(db, CONFIG, "permission", 5, outdir=tmp_path / "d") == []
    body = outreach.compose(CONFIG, p, "permission").get_content()
    assert "STOP" in body and "rosegh.co.za/contact" in body and "R110" not in body


def test_gmail_drafts_are_appended_never_sent(db, tmp_path, monkeypatch):
    calls = []

    class FakeBox:
        def append(self, folder, flags, when, raw):
            calls.append((folder, flags, raw))
            return "OK", []

        def logout(self):
            pass

    monkeypatch.setattr(outreach, "gmail", lambda password: FakeBox())
    p = qualified(db, tmp_path)
    assert outreach.make_drafts(db, CONFIG, "permission", 5, password="x") == ["info@rosegh.co.za"]
    assert calls[0][0] == '"[Gmail]/Drafts"' and calls[0][1] == "\\Draft"
    assert get(db, p["id"])["status"] == "awaiting_approval"


def test_daily_draft_limit(db, tmp_path):
    for n in range(outreach.DAILY_LIMIT + 3):
        pid, _ = ledger.upsert(db, {"name": f"B{n}", "email": f"info@b{n}.co.za", "status": "qualified"})
    made = outreach.make_drafts(db, CONFIG, "permission", 100, outdir=tmp_path / "d")
    assert len(made) == outreach.DAILY_LIMIT
    assert outreach.make_drafts(db, CONFIG, "permission", 100, outdir=tmp_path / "d") == []


def test_suppression_blocks_everything(db, tmp_path):
    p = qualified(db, tmp_path)
    ledger.set_consent(db, p["email"], True, "reply")
    ledger.suppress(db, "@rosegh.co.za", "asked")
    for kind in ("permission", "catalogue"):
        assert outreach.can_contact(db, get(db, p["id"]), kind) == (False, "suppressed")
    with pytest.raises(SystemExit):
        ledger.set_consent(db, p["email"], True, "again")


def test_already_emailed_are_never_asked(db, tmp_path):
    path = tmp_path / "c.csv"
    path.write_text("email,name,segment,date\nadmin@x.co.za,X School,school,2026-12-21\n", encoding="utf-8")
    assert import_contacted(db, path) == {"recorded": 1}
    assert import_contacted(db, path) == {"recorded": 0}
    p = db.execute("SELECT * FROM prospects").fetchone()
    assert outreach.can_contact(db, p, "permission") == (False, "already approached")
    pid, _ = ledger.upsert(db, {"name": "X Prep", "email": "office@other.co.za", "website": "https://www.x.co.za",
                                "status": "qualified"})
    assert outreach.can_contact(db, get(db, pid), "permission") == (False, "organisation already approached")


@pytest.mark.parametrize("body,intent", [
    ("STOP", "stop"), ("Please remove us from your list", "stop"),
    ("Yes please\n\n> To decline, reply STOP", "other"), ("We stop by on Fridays, send prices", "other")])
def test_reply_intent(body, intent):
    assert outreach.reply_intent(body) == intent


def test_stop_reply_unsubscribes(db, tmp_path):
    p = qualified(db, tmp_path)
    msg = EmailMessage()
    msg["Message-ID"] = "<1@x>"
    msg.set_content("stop")
    assert outreach.record_reply(db, p, msg) is True
    assert outreach.record_reply(db, p, msg) is False
    assert get(db, p["id"])["status"] == "unsubscribed" and ledger.suppressed(db, p["email"])


@pytest.mark.skipif(not (outreach.ROOT / "node_modules/mjml").exists(), reason="run npm ci")
def test_catalogue_keeps_existing_design_and_prices(db, tmp_path):
    p = qualified(db, tmp_path, title="Rose <b>House</b>")
    ledger.set_consent(db, p["email"], True, "reply YES")
    msg = outreach.compose(CONFIG, get(db, p["id"]), "catalogue")
    body = msg.get_body(("html",)).get_content()
    for needle in ("hero-podium.png", "card-blue-soft-touch.png", "card-blue-multipurpose.png", "logo.png",
                   "R110", "R1,080", "R250", "wa.me/27823076759", "reply STOP", "40 Wilde", "#12303f",
                   "you agreed on"):
        assert needle in body, needle
    assert "<b>House</b>" not in body


def test_report_counts_only_recorded_events(db, tmp_path):
    p = qualified(db, tmp_path)
    db.execute("INSERT INTO sales(prospect_id, at, amount, note) VALUES(?,?,?,'')", (p["id"], "2026-01-01", 1080))
    text = report.report(db)
    assert "| Revenue | R1,080.00 |" in text and "| Messages sent (by a person) | 0 |" in text
    assert "Rose Guest House <info@rosegh.co.za>" in text.split("## May need replenishment")[1]


def test_there_is_no_send_path():
    source = "".join(f.read_text(encoding="utf-8") for f in Path(outreach.__file__).parent.glob("*.py"))
    assert "smtplib" not in source and "sendmail" not in source
    assert "send" not in parser().format_help().split("positional arguments")[1].split("options")[0].split("{")[1].split("}")[0].split(",")
