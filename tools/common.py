"""Shared helpers: paths, data files, price formatting, headless-Chrome screenshots."""
import json
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
pricing = json.loads((ROOT / "data/pricing.json").read_text(encoding="utf-8"))
catalog = json.loads((ROOT / "data/products.json").read_text(encoding="utf-8"))
FIVE_NOTE = "MULTIPURPOSE CLEANER, FRESH SCENT"


def zar(n):
    return f"R{n:,.0f}"


def prices():
    single = pricing["single_bottle"]["price"]
    units = pricing["box_of_12"]["units"]
    unit = single - pricing["box_of_12"]["discount_per_bottle"]
    box = unit * units
    return {
        "single": zar(single),
        "box": zar(box),
        "box_unit": zar(unit),
        "box_normal": zar(single * units),
        "save": zar(single * units - box),
        "litre": zar(pricing["five_litre"]["price"]),
    }


def products():
    out = []
    for i, p in enumerate(catalog["products"], start=1):
        out.append(dict(p, no=f"{i:02d}", long=len(p["name"]) > 12, cutout=f"../../assets/cutout/{p['id']}.png"))
    return out


def shoot(jobs, name):
    jf = ROOT / "out" / f"jobs-{name}.json"
    jf.parent.mkdir(parents=True, exist_ok=True)
    jf.write_text(json.dumps(jobs), encoding="utf-8")
    subprocess.run(["node", str(ROOT / "tools/shot.js"), str(jf)], check=True, cwd=ROOT)


def svg_uri(svg):
    return "data:image/svg+xml;utf8," + quote(svg, safe="/:=;,' ")


MARBLE = svg_uri(
    "<svg xmlns='http://www.w3.org/2000/svg' width='900' height='500'>"
    "<filter id='f' x='0' y='0' width='100%' height='100%'>"
    "<feTurbulence type='fractalNoise' baseFrequency='.0045 .014' numOctaves='5' seed='7'/>"
    "<feColorMatrix values='0 0 0 0 .52  0 0 0 0 .58  0 0 0 0 .64  0 0 0 -2.6 1.5'/></filter>"
    "<rect width='100%' height='100%' fill='#f2f4f6'/><rect width='100%' height='100%' filter='url(#f)'/></svg>"
)
