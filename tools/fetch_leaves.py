"""Download CC0 real-leaf photos (sources in data/leaf-sources.json) and cut them out with rembg for use as real foliage in the campaign."""
import io
import json
import urllib.request

import numpy as np
from PIL import Image, ImageFilter
from rembg import new_session, remove

from common import ROOT

if __name__ == "__main__":
    session = new_session("isnet-general-use")
    out_dir = ROOT / "assets/leaf"
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for s in json.loads((ROOT / "data/leaf-sources.json").read_text(encoding="utf-8")):
        req = urllib.request.Request(s["url"], headers={"User-Agent": "desire-marketing/1.0"})
        img = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB")
        w, h = img.size
        x0, y0, x1, y1 = s["crop"]
        img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
        cut = remove(img, session=session, post_process_mask=True)
        alpha = cut.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0))
        if s.get("fade_bottom"):
            a = np.asarray(alpha, dtype="float32")
            ys = int(a.shape[0] * (1 - s["fade_bottom"]))
            a[ys:] *= np.linspace(1, 0, a.shape[0] - ys)[:, None]
            alpha = Image.fromarray(a.astype("uint8"))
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
