"""Counts from recorded events only. No open rates or estimates."""
from datetime import datetime, timedelta, timezone

from . import ledger, outreach

REPLENISH_DAYS = 30


def report(db):
    one = lambda q, *a: db.execute(q, a).fetchone()[0]
    rows = db.execute("SELECT * FROM prospects").fetchall()
    events = lambda like: one("SELECT count(DISTINCT prospect_id) FROM history WHERE kind LIKE ?", like)
    reached = lambda s: one("SELECT count(DISTINCT prospect_id) FROM history WHERE kind='status' AND detail=?", s)
    eligible = sum(outreach.can_contact(db, p, "permission")[0] or outreach.can_contact(db, p, "catalogue")[0]
                   for p in rows)
    lines = ["# Desire sales report", f"Generated {ledger.now()}", "", "| Measure | Value |", "|---|---|"]
    for label, value in [
            ("Prospects", len(rows)),
            ("Qualified now", sum(p["status"] == "qualified" for p in rows)),
            ("Eligible to contact now", eligible),
            ("Drafts prepared", events("draft:%")),
            ("Messages sent (by a person)", events("sent:%")),
            ("Replies", events("reply")),
            ("Consent granted", sum(p["consent"] == "granted" for p in rows)),
            ("Interested", reached("interested")),
            ("Quotations requested", reached("quotation_requested")),
            ("Unsubscribed or refused", sum(p["consent"] == "refused" for p in rows)),
            ("Sales", one("SELECT count(*) FROM sales")),
            ("Revenue", f"R{one('SELECT coalesce(sum(amount),0) FROM sales'):,.2f}"),
            ("Repeat customers", one("SELECT count(*) FROM (SELECT 1 FROM sales GROUP BY prospect_id HAVING count(*)>1)"))]:
        lines.append(f"| {label} | {value} |")

    def section(title, items):
        lines.extend(["", f"## {title}"] + ([f"- {p['name']} <{p['email']}>" for p in items] or ["- none"]))

    today = ledger.now()[:10]
    cutoff = (datetime.now(timezone.utc) - timedelta(days=REPLENISH_DAYS)).isoformat()
    section("Follow-ups due", [p for p in rows if p["follow_up_on"] and p["follow_up_on"] <= today
                               and p["consent"] != "refused" and not ledger.suppressed(db, p["email"])])
    section("May need replenishment", db.execute(
        "SELECT p.name, p.email FROM sales s JOIN prospects p ON p.id=s.prospect_id "
        "WHERE p.consent != 'refused' GROUP BY p.id HAVING max(s.at) < ?", (cutoff,)).fetchall())
    section("Replies to read", [p for p in rows if p["status"] == "replied"])
    lines += ["", "## Top qualified", "| Score | Priority | Confidence | Business | Product | Why |", "|---|---|---|---|---|---|"]
    for p in sorted((p for p in rows if p["status"] == "qualified"), key=lambda p: -p["score"])[:30]:
        name = p["name"].replace("|", "/")
        lines.append(f"| {p['score']} | {p['priority']} | {p['confidence']} | {name} | {p['product']} | {p['reason']} |")
    return "\n".join(lines) + "\n"
