"""Render templates/video/video.html.j2 into the HyperFrames project in video/ (prices from data/pricing.json) and copy its assets."""
import shutil

from jinja2 import Environment, FileSystemLoader

from common import FIVE_NOTE, ROOT, catalog, prices

if __name__ == "__main__":
    vid = ROOT / "video"
    assets = vid / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for src, dst in [
        ("assets/cutout/multipurpose.png", "multipurpose.png"),
        ("assets/cutout/multipurpose-5l.png", "multipurpose-5l.png"),
        ("assets/logo-from-label.png", "logo.png"),
        ("assets/leaf/fern.png", "fern.png"),
        ("assets/leaf/eucalyptus.png", "eucalyptus.png"),
    ]:
        shutil.copy(ROOT / src, assets / dst)
    env = Environment(loader=FileSystemLoader(str(ROOT / "templates/video")))
    html = env.get_template("video.html.j2").render(px=prices(), five_note=FIVE_NOTE, b=catalog["business"], uses=catalog["five_litre_product"]["uses"])
    (vid / "index.html").write_text(html, encoding="utf-8")
    print("video/index.html written")
