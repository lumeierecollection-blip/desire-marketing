"""DESIRE rebrand concepts: 3 logos + 3 label sets mocked up on both bottles. Concept renders only."""
from jinja2 import Environment, FileSystemLoader

import brand_art
from common import ROOT, shoot

OPTS = [
    dict(id="A", name="Blush Sprig", bg="#ebdfd6", ink="#2b1b1e", acc="#7a1627", stage="#e3d3c8", stage2="#cdb8aa"),
    dict(id="B", name="Forest Leaf", bg="#1d2b1f", ink="#f0e9d6", acc="#b9c79a", stage="#dfe4d1", stage2="#bcc7a8"),
    dict(id="C", name="Seal", bg="#0f3b36", ink="#efe6d0", acc="#c9a24d", stage="#14504a", stage2="#0b2d29"),
]

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(str(ROOT / "templates/brand")), autoescape=False)
    env.globals.update(sprig=brand_art.sprig, leaf_i=brand_art.leaf_i, seal=brand_art.seal)
    h, p = ROOT / "out/brand-html", ROOT / "out/brand"
    h.mkdir(parents=True, exist_ok=True)
    p.mkdir(parents=True, exist_ok=True)
    jobs = []
    (h / "logos.html").write_text(env.get_template("logos.html.j2").render(opts=OPTS), encoding="utf-8")
    jobs.append({"html": str(h / "logos.html"), "png": str(p / "logos.png"), "width": 1080, "height": 1620})
    try:
        board = env.get_template("board.html.j2")
        for o in OPTS:
            f = h / f"bottles-{o['id']}.html"
            f.write_text(board.render(o=o), encoding="utf-8")
            jobs.append({"html": str(f), "png": str(p / f"bottles-{o['id']}.png"), "width": 1080, "height": 1350})
    except Exception as e:
        print("board skipped:", e)
    shoot(jobs, "brand")
