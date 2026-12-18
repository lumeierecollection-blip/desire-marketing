"""Render the social posts: three reference styles (flat colour + floor, podium scene, device mockup) x two bottles = 10 posts."""
from jinja2 import Environment, FileSystemLoader

from common import FIVE_NOTE, MARBLE, ROOT, catalog, prices, products, shoot

BLUE = dict(top="#ffffff", wall1="#e3eef5", wall2="#9fc3da", floor="#bcd9ea", floor2="#cfe4f0", disc1="#e6f2f9",
            disc2="#c4dff0", disc3="#a9cbe0", leaf="#4f86ad", foot="#2b4a5c")
BLUSH = dict(top="#ffffff", wall1="#f6e9e5", wall2="#e2bfb6", floor="#ecd0c8", floor2="#f2ddd6", disc1="#f8ece8",
             disc2="#eccfc6", disc3="#d9b2a8", leaf="#b0786b", foot="#6b4238")
BUNDLE = dict(wall="#ddcfb2", floor="#f0c5b1", floor2="#f3d2c3", arch="#e8b49d", pod1="#d98d72", pod2="#e5a58b", podtop="#eab59f", ink="#1f5470")
POSTS = [
    ("r1_flat", "1-flat-tan", dict(bg="#deb998")),
    ("r1_flat", "2-flat-sage", dict(bg="#b9c7ae")),
    ("r2_podium", "3-podium-blue", BLUE),
    ("r2_podium", "4-podium-blush", BLUSH),
    ("r3_device", "5-device-mockup", dict(bg="#e4d6c6", cap="#8a7560")),
]

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/posts"), autoescape=False)
    html_dir, png_dir = ROOT / "out/posts-html", ROOT / "out/posts"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    px, marble = prices(), f'url("{MARBLE}")'
    jobs = []
    for p in products():
        for tpl, label, pal in POSTS:
            html = env.get_template(f"{tpl}.html.j2").render(
                p=p, px=px, b=catalog["business"], pal=pal, marble=marble, five_note=FIVE_NOTE, ph=430)
            name = f"{p['id']}_{label}"
            (html_dir / f"{name}.html").write_text(html, encoding="utf-8")
            jobs.append({"html": str(html_dir / f"{name}.html"), "png": str(png_dir / f"{name}.png"), "width": 1080, "height": 1080})
    prods = products()
    tpl = env.get_template("r4_bundle.html.j2")
    for label, top, front in (("6-bundle-story-soft-touch-on-podium", prods[0], prods[1]), ("7-bundle-story-multipurpose-on-podium", prods[1], prods[0])):
        html = tpl.render(top=top, front=front, px=px, b=catalog["business"], pal=BUNDLE, five_note=FIVE_NOTE)
        (html_dir / f"bundle_{label}.html").write_text(html, encoding="utf-8")
        jobs.append({"html": str(html_dir / f"bundle_{label}.html"), "png": str(png_dir / f"bundle_{label}.png"), "width": 1080, "height": 1920})
    shoot(jobs, "posts")
