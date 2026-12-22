"""Compliance gate, message composition, Gmail drafts (IMAP) and reply sync. Nothing here sends mail."""
import email
import email.policy
import html
import imaplib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from . import ledger

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_emails  # noqa: E402
from common import FIVE_NOTE, catalog, prices, products  # noqa: E402

SENDER = catalog["business"]["email"].lower()
DAILY_LIMIT = 20


def approached_organisation(db, addr, website):
    """One approach per organisation, even when discovery finds a second address."""
    mine = {addr.rpartition("@")[2], ledger.domain(website)} - ledger.FREEMAIL - ledger.SHARED_HOSTS - {""}
    theirs = {r["email"].lower().rpartition("@")[2] for r in db.execute(
        "SELECT q.email FROM history h JOIN prospects q ON q.id = h.prospect_id "
        "WHERE q.email IS NOT NULL AND (h.kind LIKE 'draft:%' OR h.kind LIKE 'sent:%')")}
    return bool(mine & theirs)


def can_contact(db, p, kind):
    """POPIA s69 gate. Returns (allowed, reason)."""
    addr = (p["email"] or "").lower()
    if not addr:
        return False, "no email"
    if p["email_status"] == "invalid":
        return False, "invalid address"
    if ledger.suppressed(db, addr):
        return False, "suppressed"
    if p["status"] in ledger.CLOSED:
        return False, p["status"]
    kinds = {r["kind"] for r in db.execute(
        "SELECT h.kind FROM history h JOIN prospects q ON q.id = h.prospect_id WHERE lower(q.email)=?", (addr,))}
    if kind == "permission":
        if p["consent"] != "none":
            return False, f"consent is {p['consent']}"
        if kinds & {"draft:permission", "draft:catalogue", "sent:permission", "sent:catalogue"}:
            return False, "already approached"
        if approached_organisation(db, addr, p["website"]):
            return False, "organisation already approached"
        if p["status"] != "qualified":
            return False, "not qualified"
    else:
        if p["consent"] != "granted":
            return False, "no consent"
        if "draft:catalogue" in kinds:
            return False, "catalogue already prepared"
    return True, "ok"


def permission_message(config, p):
    """First approach: asks for consent only (POPIA s69(2), Form 4 substance). No pitch or prices."""
    b = catalog["business"]
    source = p["email_source_url"] or "your public business listing"
    subject = f"May we send {p['name']} our cleaning product price list?"
    text = f"""Hello,

I am writing from Desire, a maker of home-care cleaning products in Pretoria. I found this address for {p['name']} at {source}.

May we email you information about our cleaning products and prices?

- To agree, reply with the word YES.
- To decline, reply STOP, or simply do not reply. We will not ask again.

Saying yes is free, commits you to nothing, and you can withdraw it at any time by replying STOP.

Who is asking: {b['name']}, {b['address']}
Email: {b['email']}
WhatsApp: {b['whatsapp']}
What you would receive: emails about Desire cleaning products and prices.

Thank you.
"""
    return subject, text, None


def catalogue_message(config, p):
    """The existing blue-podium catalogue email with a segment intro."""
    seg = config["segments"].get(p["segment"]) or config["segments"]["office"]
    px, prods, b = prices(), products(), catalog["business"]
    intro = f"Hello {p['name']}, thank you for agreeing to hear about our range. {seg['pitch'].format(**px)}"
    basis = f"You are receiving this because you agreed on {(p['consent_at'] or '')[:10]} that we may email you."
    theme = next(t for key, _, t in build_emails.THEMES if key == "C")
    env = Environment(loader=FileSystemLoader(ROOT / "templates/emails"), autoescape=False)
    mjml = env.get_template("catalogue.mjml.j2").render(
        reason=html.escape(intro), brand_desc=build_emails.BRAND_DESC, basis=basis, t=theme, px=px, b=b,
        products=prods, links=build_emails.LINKS, five_note=FIVE_NOTE, img=build_emails.HOSTED)
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp, "m.mjml"), Path(tmp, "m.html")
        src.write_text(mjml, encoding="utf-8")
        subprocess.run([shutil.which("npx"), "mjml", str(src), "-o", str(out)], check=True, cwd=ROOT)
        body = out.read_text(encoding="utf-8")
    text = build_emails.text_fallback(px, b, prods, greeting="Hello,", reason=intro, basis=basis)
    return f"Desire cleaning products for {p['name']}", text, body


def compose(config, p, kind):
    subject, text, body = (permission_message if kind == "permission" else catalogue_message)(config, p)
    msg = EmailMessage()
    msg["From"] = f"Desire <{SENDER}>"
    msg["To"] = p["email"]
    msg["Subject"] = " ".join(subject.split())
    msg["Message-ID"] = make_msgid(domain="desire.local")
    msg["List-Unsubscribe"] = f"<mailto:{SENDER}?subject=STOP>"
    msg.set_content(text)
    if body:
        msg.add_alternative(body, subtype="html")
    return msg


def gmail(password):
    box = imaplib.IMAP4_SSL("imap.gmail.com")
    box.login(SENDER, password)
    return box


def make_drafts(db, config, kind, limit, password=None, outdir="out/drafts"):
    """Gmail drafts when a password is given, else .eml files. A person reviews and presses Send."""
    today = ledger.now()[:10]
    used = db.execute("SELECT count(*) FROM history WHERE kind LIKE 'draft:%' AND at >= ?", (today,)).fetchone()[0]
    room = min(limit, DAILY_LIMIT - used)
    box = gmail(password) if password else None
    made = []
    for p in db.execute("SELECT * FROM prospects ORDER BY score DESC, id").fetchall():
        if len(made) >= room:
            break
        if not can_contact(db, p, kind)[0]:
            continue
        msg = compose(config, p, kind)
        if box:
            status, data = box.append('"[Gmail]/Drafts"', "\\Draft", imaplib.Time2Internaldate(time.time()),
                                      msg.as_bytes(policy=email.policy.SMTP))
            if status != "OK":
                raise RuntimeError(f"Gmail refused the draft: {data}")
            ledger.update(db, p["id"], status="awaiting_approval")
        else:
            Path(outdir).mkdir(parents=True, exist_ok=True)
            Path(outdir, f"{kind}-{p['id']}.eml").write_bytes(msg.as_bytes())
            ledger.update(db, p["id"], status="draft_prepared")
        ledger.log(db, p["id"], f"draft:{kind}", str(msg["Subject"]))
        db.commit()
        made.append(p["email"])
    if box:
        box.logout()
    return made


def reply_intent(body):
    """Only STOP is acted on automatically; everything else is left for a person to read."""
    fresh = []
    for line in body.splitlines():
        if line.startswith(">") or re.match(r"\s*(On .+wrote:|From:|-{3,}|_{5,})", line):
            break
        fresh.append(line)
    text = " ".join(fresh).strip().lower()
    if re.match(r"(please\s+)?(stop|unsubscribe|remove)\b", text) or re.search(
            r"unsubscribe|remove (me|us)|do not (contact|email)|stop (emailing|sending)", text):
        return "stop"
    return "other"


def is_auto_reply(msg):
    return (str(msg.get("Auto-Submitted", "no")).lower() != "no"
            or bool(re.search(r"automatic reply|auto.?reply|out of office|ticket received", str(msg.get("Subject", "")), re.I)))


def body_text(msg):
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    text = part.get_content()
    return re.sub(r"<[^>]+>", " ", text) if part.get_content_type() == "text/html" else text


def _fetch(box, *criteria):
    _, data = box.search(None, *criteria)
    for num in data[0].split():
        _, parts = box.fetch(num, "(BODY.PEEK[])")
        yield email.message_from_bytes(parts[0][1], policy=email.policy.default)


def record_reply(db, p, msg):
    mid = str(msg.get("Message-ID", "")).strip()
    if db.execute("SELECT 1 FROM history WHERE prospect_id=? AND kind='reply' AND detail=?", (p["id"], mid)).fetchone():
        return False
    ledger.log(db, p["id"], "reply", mid)
    if reply_intent(body_text(msg)) == "stop":
        ledger.suppress(db, p["email"], "replied STOP")
    elif p["status"] in ("sent", "permission_pending", "awaiting_approval"):
        ledger.update(db, p["id"], status="replied")
    return True


def sync(db, password):
    """Read Gmail (read-only) to record what a person sent, and any replies or bounces."""
    box = gmail(password)
    counts = {"sent": 0, "replies": 0, "bounced": 0}
    rows = db.execute("SELECT * FROM prospects WHERE email != '' AND email IS NOT NULL AND id IN "
                      "(SELECT prospect_id FROM history WHERE kind LIKE 'draft:%' OR kind LIKE 'sent:%')").fetchall()
    for p in rows:
        addr = p["email"].replace('"', "")
        history = db.execute("SELECT kind, detail FROM history WHERE prospect_id=?", (p["id"],)).fetchall()
        kinds = {r["kind"] for r in history}
        unsent = {r["detail"]: r["kind"].split(":")[1] for r in history
                  if r["kind"].startswith("draft:") and r["kind"].replace("draft", "sent") not in kinds}
        if unsent:
            box.select('"[Gmail]/Sent Mail"', readonly=True)
            for msg in _fetch(box, "TO", f'"{addr}"'):
                kind = unsent.pop(" ".join(str(msg.get("Subject", "")).split()), None)
                if kind:
                    ledger.log(db, p["id"], f"sent:{kind}", addr)
                    ledger.update(db, p["id"], status="permission_pending" if kind == "permission" else "sent")
                    counts["sent"] += 1
        box.select('"[Gmail]/All Mail"', readonly=True)
        if p["email_status"] != "invalid" and next(_fetch(box, "FROM", '"mailer-daemon"', "TEXT", f'"{addr}"'), None):
            ledger.update(db, p["id"], email_status="invalid")
            counts["bounced"] += 1
        for msg in _fetch(box, "FROM", f'"{addr}"'):
            if addr.lower() != SENDER and not is_auto_reply(msg):
                fresh = db.execute("SELECT * FROM prospects WHERE id=?", (p["id"],)).fetchone()
                counts["replies"] += record_reply(db, fresh, msg)
        db.commit()
    box.logout()
    return counts
