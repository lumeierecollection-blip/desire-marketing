"""Pad each product photo onto a larger white canvas and set the white point to 249.
Only the near-white studio background is lifted to pure white; the product, label and colours are not recoloured or retouched."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LUT = [min(255, round(v * 255 / 249)) for v in range(256)]
for src in sorted((ROOT / "assets").glob("*.jpg")):
    if src.stem.endswith("-padded"):
        continue
    im = Image.open(src).convert("RGB")
    canvas = Image.new("RGB", (1800, 1800), (254, 254, 254))
    canvas.paste(im, ((1800 - im.width) // 2, (1800 - im.height) // 2))
    canvas.point(LUT * 3).save(ROOT / "assets" / f"{src.stem}-padded.jpg", quality=95)
    print("padded", src.name)

(ROOT / "assets" / "email").mkdir(exist_ok=True)
for src in sorted((ROOT / "assets").glob("*.jpg")):
    if src.stem.endswith("-padded"):
        continue
    im = Image.open(src).convert("RGB").point(LUT * 3)
    im = im.resize((640, round(640 * im.height / im.width)), Image.LANCZOS)
    im.save(ROOT / "assets" / "email" / f"{src.stem}.jpg", quality=88, optimize=True)
    print("email image", src.stem)
