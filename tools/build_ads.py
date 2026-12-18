"""Static ads in the style of the client's reference ads. Strawberry photos are CC0/public domain (data/strawberry-sources.json)."""
from jinja2 import Environment, FileSystemLoader

from common import MARBLE, ROOT, catalog, prices, shoot

ADS = ["dawn", "pex", "pineglo", "reynera", "strawberry", "pattern"]

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/ads"), autoescape=False)
    html_dir, png_dir = ROOT / "out/ads-html", ROOT / "out/ads"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name in ADS:
        html = env.get_template(f"{name}.html.j2").render(px=prices(), b=catalog["business"], marble=MARBLE)
        (html_dir / f"{name}.html").write_text(html, encoding="utf-8")
        jobs.append({"html": str(html_dir / f"{name}.html"), "png": str(png_dir / f"{name}.png"), "width": 1080, "height": 1350})
    shoot(jobs, "ads")
