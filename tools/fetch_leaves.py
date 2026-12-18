"""Download CC0 real-leaf photos (sources in data/leaf-sources.json) and cut them out with a colour mask for use as real foliage in the campaign."""
import io
import json
import urllib.request

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage as ndi

from common import ROOT


def leaf_mask(img, kind):
    a = np.asarray(img).astype("float32")
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / (mx + 1e-3)
    if kind == "fern":
        m = (g > r + 18) & (g > b + 40) & (sat > 0.28)
        hole_max = 60
    else:
        m = ((g > r) & (sat > 0.045)) | (mn < 200)
        m &= ~((mn > 215) & (sat < 0.05))
        hole_max = 120
    m = ndi.binary_closing(m, iterations=2)
    holes = ndi.binary_fill_holes(m) & ~m
    hl, hn = ndi.label(holes)
    if hn:
        hs = ndi.sum(holes, hl, range(1, hn + 1))
        m |= np.isin(hl, 1 + np.where(hs < hole_max)[0])
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    if kind == "fern":
        return lab == (1 + int(np.argmax(sizes)))
    return np.isin(lab, 1 + np.where(sizes > 120)[0])


if __name__ == "__main__":
    out_dir = ROOT / "assets/leaf"
    out_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "out").mkdir(exist_ok=True)
    made = []
    for s in json.loads((ROOT / "data/leaf-sources.json").read_text(encoding="utf-8")):
        req = urllib.request.Request(s["url"], headers={"User-Agent": "desire-marketing/1.0"})
        img = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB")
        w, h = img.size
        x0, y0, x1, y1 = s["crop"]
        img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
        m = leaf_mask(img, s.get("kind", "fern"))
        alpha = Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2))
        alpha = alpha.point(lambda v: 0 if v < 100 else (255 if v > 170 else int((v - 100) / 70 * 255)))
        if s.get("fade_bottom"):
            arr = np.asarray(alpha, dtype="float32")
            ys = int(arr.shape[0] * (1 - s["fade_bottom"]))
            arr[ys:] *= np.linspace(1, 0, arr.shape[0] - ys)[:, None]
            alpha = Image.fromarray(arr.astype("uint8"))
        if s.get("grade"):
            img = ImageEnhance.Color(img).enhance(s["grade"]["sat"])
            img = ImageEnhance.Contrast(img).enhance(s["grade"]["contrast"])
        cut = img.convert("RGBA")
        cut.putalpha(alpha)
        cut = cut.crop(alpha.point(lambda a: 255 if a > 8 else 0).getbbox())
        cut.save(out_dir / f"{s['name']}.png")
        made.append(cut)
        print("leaf", s["name"], cut.size)
    sheet = Image.new("RGB", (len(made) * 820, 900), "#ff00ff")
    for i, c in enumerate(made):
        c = c.copy()
        c.thumbnail((800, 880))
        sheet.paste(c, (i * 820 + 10, 10), c)
    sheet.save(ROOT / "out/debug-leaves.png")
