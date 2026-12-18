"""Crop the CC0/public-domain photos in assets/photo (see data/photo-sources.json) into the crops the ads use. Skips if originals are absent."""
from PIL import Image

from common import ROOT

P = ROOT / "assets/photo"
# name: (source, centre x, centre y, width as fraction of source width, aspect w/h, output width)
CROPS = {
    "c-living-bg": ("living", 0.38, 0.5, 0.42, 1080 / 1350, 1080),
    "c-carpet": ("carpet", 0.5, 0.5, 0.6, 1, 520),
    "c-floor": ("living", 0.47, 0.82, 0.22, 1, 520),
    "c-sofa": ("living", 0.12, 0.76, 0.32, 1, 520),
    "c-sink": ("kitchen-dark", 0.76, 0.42, 0.34, 1, 600),
    "c-counter": ("kitchen-dark", 0.78, 0.62, 0.40, 1080 / 520, 1080),
    "c-micro": ("microwave", 0.36, 0.5, 0.46, 1, 600),
    "c-stove": ("kitchen-wood", 0.43, 0.66, 0.38, 1, 600),
    "c-pile": ("straw-pile", 0.5, 0.5, 0.52, 1080 / 1350, 1080),
}

if __name__ == "__main__":
    for name, (src, cx, cy, wf, aspect, ow) in CROPS.items():
        f = P / f"{src}.jpg"
        if not f.exists():
            continue
        im = Image.open(f).convert("RGB")
        w, h = im.size
        cw = wf * w
        ch = cw / aspect
        x0 = min(max(cx * w - cw / 2, 0), w - cw)
        y0 = min(max(cy * h - ch / 2, 0), h - ch)
        im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((ow, round(ow / aspect)), Image.LANCZOS).save(P / f"{name}.jpg", quality=90)
        print(name)
