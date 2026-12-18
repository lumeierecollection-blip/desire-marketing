"""Full pipeline, run by GitHub Actions: cut-outs -> email assets -> emails -> posts -> comparison sheets."""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "tools"


def run(script):
    subprocess.run([sys.executable, str(T / script)], check=True, cwd=T)


def sheet(files, cols, cell, out, labels=True):
    rows = (len(files) + cols - 1) // cols
    img = Image.new("RGB", (cols * cell[0], rows * (cell[1] + 24)), "#f2f2f2")
    d = ImageDraw.Draw(img)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        im.thumbnail(cell)
        x, y = (i % cols) * cell[0], (i // cols) * (cell[1] + 24)
        img.paste(im, (x + (cell[0] - im.width) // 2, y + 24))
        if labels:
            d.text((x + 8, y + 6), Path(f).stem, fill="#333")
    img.save(out)


if __name__ == "__main__":
    run("cutout.py")
    run("fetch_leaves.py")
    run("render_assets.py")
    run("build_emails.py")
    run("build_posts.py")
    run("build_campaign.py")
    run("build_infographic.py")
    run("blank_spray.py")
    run("tint_bottle.py")
    run("build_brand.py")
    run("build_ads.py")
    run("build_video.py")
    posts = sorted((ROOT / "out/posts").glob("*.png"))
    sheet(posts, 5, (480, 480), ROOT / "out/posts-comparison.png")
    emails = sorted((ROOT / "out/emails").glob("*-desktop.png"))
    sheet(emails, 3, (520, 1400), ROOT / "out/emails-comparison.png")
