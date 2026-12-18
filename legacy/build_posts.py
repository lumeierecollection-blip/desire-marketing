"""Render the five poster concepts for each product from data/pricing.json and data/products.json."""
import json
import subprocess
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
pricing = json.loads((ROOT / "data/pricing.json").read_text(encoding="utf-8"))
catalog = json.loads((ROOT / "data/products.json").read_text(encoding="utf-8"))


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


STYLES = [
    ("s1_minimal", "1-premium-minimalist"),
    ("s2_fresh", "2-fresh-natural"),
    ("s3_commercial", "3-commercial-strength"),
    ("s4_retail", "4-everyday-retail"),
    ("s5_editorial", "5-editorial-showcase"),
]

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/posts"), autoescape=True)
    html_dir = ROOT / "out/posts-html"
    png_dir = ROOT / "out/posts"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    px = prices()
    jobs = []
    for pi, p in enumerate(catalog["products"], start=1):
        stem = Path(p["photo"]).stem
        for tpl, label in STYLES:
            html = env.get_template(f"{tpl}.html.j2").render(
                p=p, px=px, b=catalog["business"], no=f"{pi:02d}", long=len(p["name"]) > 12,
                img=f"../../assets/{stem}-padded.jpg",
                five_note="[5 L product to be confirmed]",
            )
            name = f"{p['id']}_{label}"
            (html_dir / f"{name}.html").write_text(html, encoding="utf-8")
            jobs.append({"html": str(html_dir / f"{name}.html"), "png": str(png_dir / f"{name}.png"), "width": 1080, "height": 1350})
    jf = ROOT / "out/jobs-posts.json"
    jf.write_text(json.dumps(jobs), encoding="utf-8")
    subprocess.run(["node", str(ROOT / "tools/shot.js"), str(jf)], check=True, cwd=ROOT)
