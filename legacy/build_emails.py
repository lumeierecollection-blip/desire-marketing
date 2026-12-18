"""Render the three catalogue-email concepts: Jinja (data) -> MJML -> responsive HTML + plain-text fallback -> preview PNGs."""
import json
import re
import subprocess
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from build_posts import ROOT, catalog, prices

EMAILS = [("e1_classic", "A-classic-catalogue"), ("e2_premium", "B-premium-editorial"), ("e3_bulk", "C-bulk-supply")]
LINKS = {
    "whatsapp": "https://wa.me/WHATSAPP_NUMBER_TBC",
    "quote": "https://wa.me/WHATSAPP_NUMBER_TBC?text=Quotation%20request",
    "enquiry": "https://wa.me/WHATSAPP_NUMBER_TBC?text=Individual%20purchase%20enquiry",
    "facebook": "https://facebook.com/FACEBOOK_PAGE_TBC",
    "instagram": "https://instagram.com/INSTAGRAM_HANDLE_TBC",
    "linkedin": "https://linkedin.com/company/LINKEDIN_PAGE_TBC",
}


def text_fallback(px, b, products):
    lines = [f"{b['name']} - cleaning products catalogue", "", "Hello [Recipient name],", "",
             "[Business name] supplies cleaning products in Pretoria. [Reason for contacting this recipient - personalised per recipient].", "", "PRODUCTS"]
    for p in products:
        lines += [f"- {p['line']} {p['name']} ({p['format']}, {p['size']}): {p['description']}"]
    lines += ["", "PRICING", f"Single bottle: {px['single']}", f"BOX OF 12 - {px['box']}",
              f"{px['box_unit']} per bottle when purchasing a box of 12.", f"Save {px['save']} compared with individual purchases.",
              f"5 LITRE - {px['litre']} [5 L product to be confirmed]", "",
              f"Request a quotation: {LINKS['quote']}", f"Individual purchases: {LINKS['enquiry']}",
              f"WhatsApp: {b['whatsapp']}  Email: {b['email']}", "",
              f"{b['name']} - [Physical address] - Pretoria, Gauteng",
              "You are receiving this message because [basis for contact - to be confirmed before any sending]. To stop receiving messages from us, reply STOP."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/emails"), autoescape=False)
    px = prices()
    products = [dict(p, img=f"../../assets/email/{Path(p['photo']).stem}.jpg") for p in catalog["products"]]
    mj_dir, out_dir = ROOT / "out/emails-mjml", ROOT / "out/emails"
    mj_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for tpl, label in EMAILS:
        src = env.get_template(f"{tpl}.mjml.j2").render(
            px=px, b=catalog["business"], products=products, links=LINKS, five_note="[5 L product to be confirmed]")
        mj = mj_dir / f"{label}.mjml"
        mj.write_text(src, encoding="utf-8")
        html = out_dir / f"{label}.html"
        subprocess.run(f'npx mjml "{mj}" -o "{html}"', shell=True, check=True, cwd=ROOT)
        # preview copy points at local images relative to out/emails
        html.write_text(html.read_text(encoding="utf-8").replace("../../assets/", "../../assets/"), encoding="utf-8")
        (out_dir / f"{label}.txt").write_text(text_fallback(px, catalog["business"], catalog["products"]), encoding="utf-8")
        jobs.append({"html": str(html), "png": str(out_dir / f"{label}-desktop.png"), "width": 700})
        jobs.append({"html": str(html), "png": str(out_dir / f"{label}-mobile.png"), "width": 390})
    jf = ROOT / "out/jobs-emails.json"
    jf.write_text(json.dumps(jobs), encoding="utf-8")
    subprocess.run(["node", str(ROOT / "tools/shot.js"), str(jf)], check=True, cwd=ROOT)
