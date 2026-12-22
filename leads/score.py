"""Transparent rule-based scoring. Every point is named in the reason."""
from . import ledger
from .discover import classify

QUALIFY_AT = 50
MAX_LOCATIONS = 5  # more than this looks like a national chain with central procurement


def score(config, p, locations=1):
    seg = config["segments"].get(p["segment"])
    if not seg:
        return {"score": 0, "priority": "low", "reason": "no target segment", "product": "", "confidence": "low"}
    points = [(seg["base"], f"{p['segment']}: {seg['why']}")]
    reviews = p["review_count"] or 0
    if reviews >= 200:
        points.append((10, f"{reviews} Google reviews"))
    elif reviews >= 50:
        points.append((5, f"{reviews} Google reviews"))
    if 1 < locations <= MAX_LOCATIONS:
        points.append((10, f"{locations} locations found"))
    if p["email"] and p["email_status"] != "invalid":
        points.append((10, "public business email"))
    if p["phone"]:
        points.append((5, "phone"))
    if p["website"]:
        points.append((5, "website"))
    total = min(100, sum(n for n, _ in points))
    matched = classify(config, p["category"], p["segment"])[1]
    confidence = "high" if matched and p["website"] and reviews else "medium" if matched else "low"
    return {"score": total, "priority": "high" if total >= 70 else "medium" if total >= QUALIFY_AT else "low",
            "reason": "; ".join(f"+{n} {why}" for n, why in points), "product": seg["product"],
            "confidence": confidence}


def score_all(db, config):
    counts = {"qualified": 0, "disqualified": 0, "waiting": 0}
    rows = db.execute("SELECT * FROM prospects").fetchall()
    names = [ledger.norm_name(r["name"]) for r in rows]
    for p in rows:
        locations = names.count(ledger.norm_name(p["name"]))
        result = score(config, p, locations)
        if p["status"] in ("discovered", "enrichment_pending", "qualified", "disqualified"):
            if not p["segment"] or locations > MAX_LOCATIONS:
                status = "disqualified"
            elif p["email"] and p["email_status"] != "invalid" and result["score"] >= QUALIFY_AT:
                status = "qualified"
            elif p["website"] and not p["enriched_at"]:
                status = "enrichment_pending"
            else:
                status = "discovered"
            if status != p["status"]:
                result["status"] = status
            counts[status if status in counts else "waiting"] += 1
        ledger.update(db, p["id"], **result)
    db.commit()
    return counts
