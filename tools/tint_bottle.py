"""Concept only: recolour the red liquid of the Multipurpose cut-out to other hues."""
import cv2
import numpy as np
from PIL import Image

from common import ROOT

HUES = {"blue": 106, "green": 58, "gold": 24}

if __name__ == "__main__":
    im = np.array(Image.open(ROOT / "assets/cutout/multipurpose.png").convert("RGBA"))
    rgb, a = im[:, :, :3], im[:, :, 3]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s = hsv[:, :, 0], hsv[:, :, 1]
    red = ((h < 14) | (h > 160)) & (s > 60) & (a > 200)
    w = cv2.GaussianBlur(red.astype(np.float32), (0, 0), 1.2)
    hr = np.where(h > 90, h - 180, h)
    for name, target in HUES.items():
        out = hsv.copy()
        nh = (hr + target) % 180
        out[:, :, 0] = h * (1 - w) + nh * w
        if name == "gold":
            out[:, :, 1] = np.clip(s * (1 - .12 * w), 0, 255)
        rgb2 = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_HSV2RGB)
        Image.fromarray(np.dstack([rgb2, a])).save(ROOT / f"assets/concept/multipurpose-{name}.png")
        print("tinted", name)
