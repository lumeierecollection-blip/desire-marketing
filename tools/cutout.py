"""Remove the studio background from the supplied product photos (rembg). Product pixels are untouched; only the alpha mask is new."""
from PIL import Image, ImageDraw, ImageFilter
from rembg import new_session, remove

from common import ROOT, catalog

if __name__ == "__main__":
    session = new_session("isnet-general-use")
    out_dir = ROOT / "assets/cutout"
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for p in catalog["products"] + [catalog["five_litre_product"]]:
        src = Image.open(ROOT / "assets" / p["photo"]).convert("RGB")
        cut = remove(src, session=session, post_process_mask=True)
        alpha = cut.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
        cut.putalpha(alpha)
        cut = cut.crop(alpha.point(lambda a: 255 if a > 8 else 0).getbbox())
        cut.save(out_dir / f"{p['id']}.png")
        made.append(cut)
        print("cutout", p["id"], cut.size)
    sheet = Image.new("RGB", (len(made) * 620, 1200), "#ff00ff")
    for i, c in enumerate(made):
        c = c.copy()
        c.thumbnail((600, 1180))
        sheet.paste(c, (i * 620 + 10, 10), c)
    (ROOT / "out").mkdir(exist_ok=True)
    sheet.save(ROOT / "out/debug-cutouts.png")
