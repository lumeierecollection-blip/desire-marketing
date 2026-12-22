"""gosom/google-maps-scraper adapter: build its query file, import its CSV."""
import csv
import json

from . import ledger

csv.field_size_limit(2**31 - 1)


def queries(config, segments=None, areas=None, extra=None):
    """`#!#key` makes gosom echo the segment back in the input_id column."""
    lines = []
    if segments or not extra:
        for key in segments or config["segments"]:
            for area in areas or config["areas"]:
                lines.append(f"{config['segments'][key]['query']} in {area}, South Africa #!#{key}")
    lines += [f"{text} #!#other" for text in extra or []]
    return lines


def classify(config, category, hint):
    """Return (segment, matched_by_category)."""
    cat = (category or "").lower()
    ordered = ([hint] if hint in config["segments"] else []) + list(config["segments"])
    for key in ordered:
        if any(word in cat for word in config["segments"][key]["match"]):
            return key, True
    return (hint if hint in config["segments"] else None), False


def _int(value):
    try:
        return int(float(value or 0))
    except ValueError:
        return 0


def import_csv(db, config, path):
    new = seen = skipped = 0
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            name = (r.get("title") or "").strip()
            try:
                parts = json.loads(r.get("complete_address") or "{}") or {}
            except json.JSONDecodeError:
                parts = {}
            foreign = parts.get("country") not in (None, "", "ZA", "South Africa")
            if not name or foreign or "permanently closed" in (r.get("status") or "").lower():
                skipped += 1
                continue
            segment, _ = classify(config, r.get("category"), r.get("input_id"))
            _, is_new = ledger.upsert(db, {
                "name": name, "segment": segment, "category": r.get("category"), "address": r.get("address"),
                "suburb": parts.get("borough"), "city": parts.get("city"), "website": r.get("website"),
                "phone": r.get("phone"), "maps_url": r.get("link"), "place_id": r.get("place_id"),
                "description": r.get("descriptions"), "review_count": _int(r.get("review_count")),
                "source": f"google-maps (gosom) {r.get('link') or ''}".strip(),
                "status": "enrichment_pending" if r.get("website") else "discovered"})
            new += is_new
            seen += not is_new
    db.commit()
    return {"new": new, "duplicates": seen, "skipped": skipped}
