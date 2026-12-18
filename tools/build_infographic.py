"""Soft Touch stain-remover infographic (reference: benefit callouts around a spray bottle). Copy comes from the owner's brief."""
from jinja2 import Environment, FileSystemLoader

from common import ROOT, catalog, prices, shoot

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/infographic"), autoescape=False)
    html_dir, png_dir = ROOT / "out/infographic-html", ROOT / "out/infographic"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    html = env.get_template("stains.html.j2").render(px=prices(), b=catalog["business"], cy=738, bh=830)
    (html_dir / "soft-touch-stains.html").write_text(html, encoding="utf-8")
    shoot([{"html": str(html_dir / "soft-touch-stains.html"), "png": str(png_dir / "soft-touch-stains.png"), "width": 1080, "height": 1350}], "infographic")
