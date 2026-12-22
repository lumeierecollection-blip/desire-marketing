"""Three catalogue-email designs modelled on the 'Best Lamps' reference: Jinja (data) -> MJML -> responsive HTML + text fallback -> previews."""
import subprocess
import sys

from PIL import Image, ImageDraw

from jinja2 import Environment, FileSystemLoader

from common import FIVE_NOTE, ROOT, catalog, prices, products, shoot

LINKS = {
    "whatsapp": "https://wa.me/27823076759",
    "quote": "https://wa.me/27823076759?text=Quotation%20request",
    "enquiry": "https://wa.me/27823076759?text=Individual%20purchase%20enquiry",
    "facebook": "https://www.facebook.com/share/1ADKwgRQQB/",
}
REASON = "Hi there, we are reaching out to guesthouses and B&Bs in Pretoria, where cleaning supplies are a steady monthly cost, to share a product range with simple bulk pricing."
HOSTED = "https://raw.githubusercontent.com/lumeierecollection-blip/desire-marketing/main/docs/email-assets/"
BRAND_DESC = "Desire makes affordable, bleach-free home-care products that are tough on stains and gentle on skin, with a fresh scent you will notice."
BASIS = "We are contacting you because we believe our cleaning products could be useful to your business. This is a one-off introduction, sent in good faith."
THEMES = [
    ("A", "lamps-replica", dict(hero="side", outer="#ffffff", page="#ffffff", ink="#111111", mute="#666666", line="#eeeeee", btn="#000000",
                                btn_text="#ffffff", soft="#f3f3f3", accent="#111111", accent_text="#ffffff", footer="#000000", icon="black", card="slate")),
    ("B", "tan-flat", dict(hero="full", hero_img="hero-tan.png", outer="#f6ede3", page="#fffaf4", ink="#3a2d22", mute="#8a7867", line="#ecdcc9", btn="#3a2d22",
                           btn_text="#ffffff", soft="#f6ede3", accent="#deb998", accent_text="#3a2d22", footer="#3a2d22", icon="black", card="tan")),
    ("C", "blue-podium", dict(hero="full", hero_img="hero-podium.png", outer="#e9f2f7", page="#ffffff", ink="#12303f", mute="#5d7482", line="#d7e6ee", btn="#12303f",
                              btn_text="#ffffff", soft="#eef5f9", accent="#a9cbe0", accent_text="#12303f", footer="#12303f", icon="black", card="blue")),
]


def text_fallback(px, b, prods, greeting="Hello [Recipient name],", reason=REASON, basis=BASIS):
    lines = [f"{b['name']} - cleaning products", "", greeting, "",
             reason, "", f"{BRAND_DESC}", "", "PRODUCTS"]
    lines += [f"- {p['line']} {p['name']} ({p['format']}, {p['size']}): {p['description']} - {px['single']}" for p in prods]
    lines += ["", "PRICING OPTIONS", f"Single bottle: {px['single']}", f"BOX OF 12 - {px['box']}",
              f"{px['box_unit']} per bottle when purchasing a box of 12. Save {px['save']} compared with individual purchases.",
              f"5 LITRE - {px['litre']} {FIVE_NOTE}", "", f"Request a bulk quote: {LINKS['quote']}", f"Individual purchases: {LINKS['enquiry']}", "",
              f"{b['name']} - {b['address']} - {b['email']} - WhatsApp {b['whatsapp']}",
              f"{basis} To stop receiving messages from us, reply STOP."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/emails"), autoescape=False)
    px, prods, b = prices(), products(), catalog["business"]
    assets_out = ROOT / "out/email-assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    logo = Image.open(ROOT / "assets/logo-from-label.png").convert("RGBA").resize((520, 480), Image.LANCZOS)
    mask = Image.new("L", logo.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *logo.size), radius=36, fill=255)
    logo.putalpha(mask)
    logo.save(assets_out / "logo.png")
    mj_dir, out = ROOT / "out/emails-mjml", ROOT / "out/emails"
    mj_dir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    hosted = "--hosted" in sys.argv
    only = [a for a in sys.argv[1:] if a != "--hosted"]
    IMG = HOSTED if hosted else "../email-assets/"
    for key, label, t in THEMES:
        if only and key not in only:
            continue
        src = env.get_template("catalogue.mjml.j2").render(reason=REASON, brand_desc=BRAND_DESC, basis=BASIS, t=t, px=px, b=b, products=prods, links=LINKS, five_note=FIVE_NOTE, img=IMG)
        mj = mj_dir / f"{key}-{label}.mjml"
        mj.write_text(src, encoding="utf-8")
        html = out / f"{key}-{label}{'-hosted' if hosted else ''}.html"
        subprocess.run(f'npx mjml "{mj}" -o "{html}"', shell=True, check=True, cwd=ROOT)
        (out / f"{key}-{label}.txt").write_text(text_fallback(px, b, prods), encoding="utf-8")
        if not hosted:
            jobs.append({"html": str(html), "png": str(out / f"{key}-desktop.png"), "width": 700})
            jobs.append({"html": str(html), "png": str(out / f"{key}-mobile.png"), "width": 390})
    if jobs:
        shoot(jobs, "emails")
