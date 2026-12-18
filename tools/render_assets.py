"""Render email image assets (heroes, product cards, social icons) to PNG so MJML emails use plain <img> tags."""
import re

from jinja2 import Environment, FileSystemLoader

from common import MARBLE, ROOT, products, shoot

ICONS = {"facebook": "facebook", "instagram": "instagram", "linkedin": "linkedin", "whatsapp": "whatsapp"}
# fallback glyph paths if simple-icons has no file for a brand
FALLBACK = {"linkedin": "M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.36V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.45v6.29zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.56V9h3.56v11.45z"}
CARDS = {"slate": ("#6d7b8c", "#46525f"), "tan": ("#f1dcc3", "#deb998"), "blue": ("#e4f0f7", "#a9cbe0")}


def icon_path(slug):
    f = ROOT / "node_modules/simple-icons/icons" / f"{slug}.svg"
    if f.exists():
        m = re.search(r'\bd="([^"]+)"', f.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return FALLBACK[slug]


if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/assets"), autoescape=False)
    html_dir, out = ROOT / "out/assets-html", ROOT / "out/email-assets"
    html_dir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    prods, marble, jobs = products(), f'url("{MARBLE}")', []

    def add(name, html, w, h, omit=False, scale=1):
        (html_dir / f"{name}.html").write_text(html, encoding="utf-8")
        jobs.append({"html": str(html_dir / f"{name}.html"), "png": str(out / f"{name}.png"), "width": w, "height": h, "omit": omit, "scale": scale})

    hero = env.get_template("hero.html.j2")
    add("hero-blob", hero.render(kind="blob", prods=prods), 600, 520, omit=True)
    add("hero-tan", hero.render(kind="tan", prods=prods), 1280, 640)
    add("hero-podium", hero.render(kind="podium", prods=prods, marble=marble, w1="#e3eef5", w2="#9fc3da", fl="#bcd9ea", fl2="#cfe4f0"), 1280, 640)
    card = env.get_template("card.html.j2")
    for p in prods:
        for key, (c1, c2) in CARDS.items():
            add(f"card-{key}-{p['id']}", card.render(p=p, c1=c1, c2=c2), 560, 560, omit=True)
    icon = env.get_template("icon.html.j2")
    for slug in ICONS:
        for tone, color in (("black", "#111111"), ("white", "#ffffff")):
            add(f"icon-{slug}-{tone}", icon.render(d=icon_path(slug), color=color), 48, 48, omit=True, scale=2)
    shoot(jobs, "assets")
