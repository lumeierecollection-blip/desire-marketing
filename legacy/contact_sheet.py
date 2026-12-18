"""Combine rendered poster previews into one comparison sheet (rows = products, columns = the five directions)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
posts = ROOT / "out/posts"
products = ["soft-touch", "multipurpose"]
styles = ["1-premium-minimalist", "2-fresh-natural", "3-commercial-strength", "4-everyday-retail", "5-editorial-showcase"]
W, H, G, TOP = 432, 540, 24, 56

sheet = Image.new("RGB", (G + len(styles) * (W + G), TOP + len(products) * (H + G + 36)), (236, 236, 236))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
except OSError:
    f = ImageFont.load_default()
for ri, p in enumerate(products):
    for ci, s in enumerate(styles):
        im = Image.open(posts / f"{p}_{s}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        x = G + ci * (W + G)
        y = TOP + ri * (H + G + 36)
        if ri == 0:
            d.text((x, 16), f"Option {s.replace('-', ' ', 1).replace('-', ' ').title()}", fill=(40, 40, 40), font=f)
        sheet.paste(im, (x, y))
sheet.save(ROOT / "out/posters-comparison.png")
print(sheet.size)
