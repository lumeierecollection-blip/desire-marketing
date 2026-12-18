"""Paint the old label off the Soft Touch cut-out so concept labels can be mocked up. Concept use only."""
import cv2
import numpy as np
from PIL import Image

from common import ROOT

if __name__ == "__main__":
    im = np.array(Image.open(ROOT / "assets/cutout/soft-touch.png").convert("RGBA"))
    rgb, a = im[:, :, :3], im[:, :, 3]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    lab = (hsv[:, :, 1] > 28) & (a > 200)
    lab[:470] = False
    pts = cv2.findNonZero(lab.astype(np.uint8))
    hull = cv2.convexHull(pts)
    m = np.zeros(a.shape, np.uint8)
    cv2.fillConvexPoly(m, hull, 255)
    m = cv2.dilate(m, np.ones((15, 15), np.uint8))
    m[a < 200] = 0
    base = rgb.copy()
    base[m > 0] = (240, 242, 242)
    base = cv2.inpaint(base, m, 9, cv2.INPAINT_TELEA)
    blur = cv2.GaussianBlur(base, (0, 0), 14)
    soft = cv2.GaussianBlur(m, (0, 0), 5).astype(np.float32)[:, :, None] / 255
    out = (base * (1 - soft) + blur * soft).astype(np.uint8)
    Image.fromarray(np.dstack([out, a])).save(ROOT / "assets/concept/soft-touch-blank.png")
    bg = Image.new("RGB", (460, 1247), (120, 160, 120))
    o = Image.open(ROOT / "assets/concept/soft-touch-blank.png")
    bg.paste(o, (0, 0), o)
    bg.save(ROOT / "out/blank-check.png")
