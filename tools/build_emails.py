"""Three catalogue-email designs modelled on the 'Best Lamps' reference: Jinja (data) -> MJML -> responsive HTML + text fallback -> previews."""
import subprocess

from jinja2 import Environment, FileSystemLoader

from common import FIVE_NOTE, ROOT, catalog, prices, products, shoot

LINKS = {
    "web": "#view-in-browser-link-tbc",
    "whatsapp": "https://wa.me/WHATSAPP_NUMBER_TBC",
    "quote": "https://wa.me/WHATSAPP_NUMBER_TBC?text=Quotation%20request",
    "enquiry": "https://wa.me/WHATSAPP_NUMBER_TBC?text=Individual%20purchase%20enquiry",
    "facebook": "https://facebook.com/FACEBOOK_PAGE_TBC",
    "instagram": "https://instagram.com/INSTAGRAM_HANDLE_TBC",
    "linkedin": "https://linkedin.com/company/LINKEDIN_PAGE_TBC",
}
THEMES = [
    ("A", "lamps-replica", dict(hero="side", outer="#ffffff", page="#ffffff", ink="#111111", mute="#666666", line="#eeeeee", btn="#000000",
                                btn_text="#ffffff", soft="#f3f3f3", accent="#111111", accent_text="#ffffff", footer="#000000", icon="black", card="slate")),
    ("B", "tan-flat", dict(hero="full", hero_img="hero-tan.png", outer="#f6ede3", page="#fffaf4", ink="#3a2d22", mute="#8a7867", line="#ecdcc9", btn="#3a2d22",
                           btn_text="#ffffff", soft="#f6ede3", accent="#deb998", accent_text="#3a2d22", footer="#3a2d22", icon="black", card="tan")),
    ("C", "blue-podium", dict(hero="full", hero_img="hero-podium.png", outer="#e9f2f7", page="#ffffff", ink="#12303f", mute="#5d7482", line="#d7e6ee", btn="#12303f",
                              btn_text="#ffffff", soft="#eef5f9", accent="#a9cbe0", accent_text="#12303f", footer="#12303f", icon="black", card="blue")),
]


def text_fallback(px, b, prods):
    lines = [f"{b['name']} - cleaning products", "", "Hello [Recipient name],", "",
             "[Short brand description to be supplied]. [Reason for contacting this recipient - personalised per recipient].", "", "PRODUCTS"]
    lines += [f"- {p['line']} {p['name']} ({p['format']}, {p['size']}): {p['description']} - {px['single']}" for p in prods]
    lines += ["", "PRICING OPTIONS", f"Single bottle: {px['single']}", f"BOX OF 12 - {px['box']}",
              f"{px['box_unit']} per bottle when purchasing a box of 12. Save {px['save']} compared with individual purchases.",
              f"5 LITRE - {px['litre']} {FIVE_NOTE}", "", f"Request a bulk quote: {LINKS['quote']}", f"Individual purchases: {LINKS['enquiry']}", "",
              f"{b['name']} - [Physical address] - Pretoria, Gauteng - {b['email']} - WhatsApp {b['whatsapp']}",
              "You are receiving this message because [basis for contact - to be confirmed before any sending]. To stop receiving messages from us, reply STOP."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/emails"), autoescape=False)
    px, prods, b = prices(), products(), catalog["business"]
    mj_dir, out = ROOT / "out/emails-mjml", ROOT / "out/emails"
    mj_dir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for key, label, t in THEMES:
        src = env.get_template("catalogue.mjml.j2").render(t=t, px=px, b=b, products=prods, links=LINKS, five_note=FIVE_NOTE, img="../email-assets/")
        mj = mj_dir / f"{key}-{label}.mjml"
        mj.write_text(src, encoding="utf-8")
        html = out / f"{key}-{label}.html"
        subprocess.run(f'npx mjml "{mj}" -o "{html}"', shell=True, check=True, cwd=ROOT)
        (out / f"{key}-{label}.txt").write_text(text_fallback(px, b, prods), encoding="utf-8")
        jobs.append({"html": str(html), "png": str(out / f"{key}-desktop.png"), "width": 700})
        jobs.append({"html": str(html), "png": str(out / f"{key}-mobile.png"), "width": 390})
    shoot(jobs, "emails")
