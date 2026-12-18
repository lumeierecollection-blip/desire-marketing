"""DESIRE rebrand concepts: 3 logos + 3 label sets mocked up on both bottles. Concept renders only."""
from jinja2 import Environment, FileSystemLoader

import brand_art
from common import ROOT, shoot

MP = "assets/cutout/multipurpose.png"
NOTE = "Concept mock-up on the real bottle photos. Not final print artwork."
def opt(id, name, bg, ink, acc, stage, stage2, style, llogo, lbg, link, lacc, hlogo=None, hsize=34, hink=None, hacc=None, wm=False, note=NOTE, mp=MP):
    return dict(id=id, name=name, bg=bg, ink=ink, acc=acc, stage=stage, stage2=stage2, style=style, llogo=llogo, lbg=lbg, link=link, lacc=lacc,
                hlogo=hlogo or id, hsize=hsize, hink=hink or ink, hacc=hacc or acc, wm=wm, note=note, mp=mp)


OPTS = [
    opt("A", "Blush Sprig", "#ebdfd6", "#2b1b1e", "#7a1627", "#e3d3c8", "#cdb8aa", "A", "A", "#ece0d6", "#2b1b1e", "#7a1627", hsize=34),
    opt("B", "Forest Leaf", "#1d2b1f", "#f0e9d6", "#b9c79a", "#dfe4d1", "#bcc7a8", "B", "B", "#1d2b1f", "#f0e9d6", "#b9c79a", hsize=36, hink="#1d2b1f", hacc="#4f6b3a", wm=True),
    opt("C", "Seal", "#0f3b36", "#efe6d0", "#c9a24d", "#14504a", "#0b2d29", "C", "C", "#c9dccb", "#0f3b36", "#a8812f", hsize=30),
    opt("E", "Forest green label + sprig logo", "#1d2b1f", "#f0e9d6", "#b9c79a", "#ece0d6", "#d8c6b8", "B", "A", "#1d2b1f", "#f0e9d6", "#b9c79a", hlogo="A", hsize=34, hink="#2b1b1e", hacc="#7a1627"),
]
VARIANTS = [
    dict(name="Red + forest green", img=MP, lbg="#1f3a2a", link="#f3ecd9", lacc="#b9d4a0"),
    dict(name="Blue + burnt orange", img="assets/concept/multipurpose-blue.png", lbg="#c9651f", link="#fff4e6", lacc="#ffe2bd"),
    dict(name="Green + plum", img="assets/concept/multipurpose-green.png", lbg="#6b2455", link="#f7ecdf", lacc="#f1c9dc"),
    dict(name="Gold + indigo", img="assets/concept/multipurpose-gold.png", lbg="#2a2f6b", link="#f4efe0", lacc="#c9ccff"),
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
        f = h / "range.html"
        f.write_text(env.get_template("range.html.j2").render(variants=VARIANTS), encoding="utf-8")
        jobs.append({"html": str(f), "png": str(p / "colour-range.png"), "width": 1080, "height": 1350})
    except Exception as e:
        print("board skipped:", e)
    shoot(jobs, "brand")
