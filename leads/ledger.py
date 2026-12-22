"""SQLite prospect ledger: dedup, history, consent, suppression."""
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

STATUSES = ["discovered", "enrichment_pending", "qualified", "disqualified", "permission_pending",
            "permission_obtained", "draft_prepared", "awaiting_approval", "approved", "sent", "replied",
            "interested", "quotation_requested", "converted", "not_interested", "unsubscribed"]
CLOSED = {"disqualified", "not_interested", "unsubscribed"}
FREEMAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "live.com", "webmail.co.za",
            "mweb.co.za", "telkomsa.net", "vodamail.co.za", "yahoo.co.za", "live.co.za"}
SHARED_HOSTS = {"facebook.com", "instagram.com", "wixsite.com", "business.site", "booking.com", "lekkeslaap.co.za"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS prospects(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, segment TEXT, category TEXT, address TEXT, suburb TEXT, city TEXT,
 website TEXT, phone TEXT, email TEXT, email_status TEXT, email_source_url TEXT, email_found_at TEXT,
 contact_page TEXT, socials TEXT, maps_url TEXT, place_id TEXT, description TEXT, source TEXT,
 review_count INTEGER DEFAULT 0, score INTEGER, priority TEXT, reason TEXT, product TEXT, confidence TEXT,
 status TEXT NOT NULL DEFAULT 'discovered', consent TEXT NOT NULL DEFAULT 'none', consent_source TEXT,
 consent_at TEXT, follow_up_on TEXT, enriched_at TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, prospect_id INTEGER, at TEXT, kind TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS suppression(value TEXT PRIMARY KEY, reason TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, prospect_id INTEGER, at TEXT, amount REAL, note TEXT);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def norm_name(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def norm_phone(s):
    digits = re.sub(r"\D", "", s or "")
    return digits[-9:] if len(digits) >= 9 else ""


def domain(url):
    if not url:
        return ""
    host = urlparse(url if "://" in url else "http://" + url).netloc.lower().split(":")[0]
    return host.removeprefix("www.")


def find_duplicate(db, p):
    for row in db.execute("SELECT * FROM prospects"):
        same_name = norm_name(row["name"]) == norm_name(p.get("name"))
        if p.get("place_id") and row["place_id"] == p["place_id"]:
            return row
        if norm_phone(p.get("phone")) and norm_phone(row["phone"]) == norm_phone(p["phone"]):
            return row
        if same_name and (row["suburb"] or "").lower() == (p.get("suburb") or "").lower():
            return row
        site = domain(p.get("website"))
        if same_name and site and site not in SHARED_HOSTS and domain(row["website"]) == site:
            return row
    return None


def log(db, pid, kind, detail=""):
    db.execute("INSERT INTO history(prospect_id, at, kind, detail) VALUES(?,?,?,?)", (pid, now(), kind, detail))


def update(db, pid, **fields):
    if "status" in fields and fields["status"] not in STATUSES:
        raise ValueError(f"unknown status {fields['status']}")
    if "socials" in fields:
        fields["socials"] = json.dumps(fields["socials"])
    fields["updated_at"] = now()
    cols = ", ".join(f"{k}=?" for k in fields)
    db.execute(f"UPDATE prospects SET {cols} WHERE id=?", (*fields.values(), pid))
    if "status" in fields:
        log(db, pid, "status", fields["status"])


def upsert(db, p):
    """Insert a new prospect, or fill blanks on the existing one. Returns (id, is_new)."""
    row = find_duplicate(db, p)
    if row:
        blanks = {k: v for k, v in p.items() if v and not row[k]}
        if blanks:
            update(db, row["id"], **blanks)
        return row["id"], False
    p = {**p, "created_at": now(), "updated_at": now()}
    cur = db.execute(f"INSERT INTO prospects({', '.join(p)}) VALUES({', '.join('?' * len(p))})", tuple(p.values()))
    log(db, cur.lastrowid, "discovered", p.get("source", ""))
    return cur.lastrowid, True


def suppressed(db, email):
    email = (email or "").lower()
    keys = [email]
    host = email.rpartition("@")[2]
    if host not in FREEMAIL:
        keys.append("@" + host)
    q = f"SELECT 1 FROM suppression WHERE value IN ({','.join('?' * len(keys))})"
    return db.execute(q, keys).fetchone() is not None


def suppress(db, value, reason):
    value = value.lower().strip()
    db.execute("INSERT OR IGNORE INTO suppression VALUES(?,?,?)", (value, reason, now()))
    where = "lower(email) LIKE '%' || ?" if value.startswith("@") else "lower(email)=?"
    for row in db.execute(f"SELECT id FROM prospects WHERE {where}", (value,)).fetchall():
        update(db, row["id"], status="unsubscribed", consent="refused")


def set_consent(db, email, granted, source):
    rows = db.execute("SELECT id FROM prospects WHERE lower(email)=?", (email.lower(),)).fetchall()
    if not rows:
        raise SystemExit(f"no prospect with email {email}")
    if granted and suppressed(db, email):
        raise SystemExit(f"{email} is suppressed; consent not recorded")
    for row in rows:
        update(db, row["id"], consent="granted" if granted else "refused", consent_source=source,
               consent_at=now(), status="permission_obtained" if granted else "not_interested")
    if not granted:
        suppress(db, email, f"refused: {source}")
