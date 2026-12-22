"""CLI: python -m leads --db data.db <command>. There is deliberately no send command."""
import argparse
import csv
import json
import os
from pathlib import Path

from . import ledger

CONFIG = json.loads(Path(__file__).with_name("segments.json").read_text(encoding="utf-8"))


def import_contacted(db, path):
    """Record people already emailed outside this system so they are never approached again."""
    count = 0
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            addr = r["email"].strip().lower()
            row = db.execute("SELECT id FROM prospects WHERE lower(email)=?", (addr,)).fetchone()
            pid = row["id"] if row else ledger.upsert(db, {
                "name": r["name"], "segment": r.get("segment") or None, "email": addr,
                "source": "emailed before the ledger existed"})[0]
            if not db.execute("SELECT 1 FROM history WHERE prospect_id=? AND kind='sent:catalogue'", (pid,)).fetchone():
                ledger.log(db, pid, "sent:catalogue", f"{addr} on {r['date']}")
                ledger.update(db, pid, status="sent", email=addr)
                count += 1
    db.commit()
    return {"recorded": count}


def parser():
    ap = argparse.ArgumentParser(prog="leads")
    ap.add_argument("--db", default="leads.db")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("queries", help="print the gosom query file")
    q.add_argument("--segments", default="")
    q.add_argument("--areas", default="")
    q.add_argument("--extra", default="", help="free-text business type and location")
    sub.add_parser("import", help="import a gosom CSV").add_argument("csv")
    sub.add_parser("import-contacted", help="CSV: email,name,segment,date").add_argument("csv")
    sub.add_parser("enrich").add_argument("--limit", type=int, default=150)
    sub.add_parser("score")
    d = sub.add_parser("drafts", help="Gmail drafts (or .eml files); never sends")
    d.add_argument("--kind", choices=["permission", "catalogue"], default="permission")
    d.add_argument("--limit", type=int, default=10)
    d.add_argument("--out", default="out/drafts")
    sub.add_parser("sync", help="record sent mail, replies, STOP and bounces")
    c = sub.add_parser("consent")
    c.add_argument("email")
    c.add_argument("answer", choices=["yes", "no"])
    c.add_argument("--source", required=True, help="how and when they answered")
    m = sub.add_parser("mark")
    m.add_argument("email")
    m.add_argument("status", choices=["replied", "interested", "quotation_requested", "not_interested"])
    m.add_argument("--follow-up", default=None, help="YYYY-MM-DD")
    s = sub.add_parser("sale")
    s.add_argument("email")
    s.add_argument("amount", type=float)
    s.add_argument("--note", default="")
    x = sub.add_parser("suppress")
    x.add_argument("value", help="address or @domain")
    x.add_argument("--reason", default="manual")
    sub.add_parser("report").add_argument("--out", default="")
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "queries":
        from .discover import queries
        split = lambda text: [t.strip() for t in text.split(",") if t.strip()]
        print("\n".join(queries(CONFIG, split(a.segments), split(a.areas), [a.extra] if a.extra else [])))
        return
    db = ledger.connect(a.db)

    def find(addr):
        row = db.execute("SELECT * FROM prospects WHERE lower(email)=?", (addr.lower(),)).fetchone()
        if not row:
            raise SystemExit(f"no prospect with email {addr}")
        return row

    if a.cmd == "import":
        from .discover import import_csv
        print(import_csv(db, CONFIG, a.csv))
    elif a.cmd == "import-contacted":
        print(import_contacted(db, a.csv))
    elif a.cmd == "enrich":
        from .enrich import enrich
        print(enrich(db, a.limit))
    elif a.cmd == "score":
        from .score import score_all
        print(score_all(db, CONFIG))
    elif a.cmd == "drafts":
        from .outreach import make_drafts
        made = make_drafts(db, CONFIG, a.kind, a.limit, os.environ.get("GMAIL_APP_PASSWORD"), a.out)
        print(f"{len(made)} {a.kind} draft(s)")
    elif a.cmd == "sync":
        from .outreach import sync
        password = os.environ.get("GMAIL_APP_PASSWORD")
        print(sync(db, password) if password else "GMAIL_APP_PASSWORD not set; sync skipped")
    elif a.cmd == "consent":
        ledger.set_consent(db, a.email, a.answer == "yes", a.source)
    elif a.cmd == "mark":
        ledger.update(db, find(a.email)["id"], status=a.status, follow_up_on=a.follow_up)
    elif a.cmd == "sale":
        row = find(a.email)
        db.execute("INSERT INTO sales(prospect_id, at, amount, note) VALUES(?,?,?,?)",
                   (row["id"], ledger.now(), a.amount, a.note))
        ledger.update(db, row["id"], status="converted")
    elif a.cmd == "suppress":
        ledger.suppress(db, a.value, a.reason)
    elif a.cmd == "report":
        from .report import report
        text = report(db)
        if a.out:
            Path(a.out).write_text(text, encoding="utf-8")
        else:
            print(text)
    db.commit()


if __name__ == "__main__":
    main()
