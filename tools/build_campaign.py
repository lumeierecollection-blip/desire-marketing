"""Multipurpose Cleaner campaign: 9-tile grid (maroon/lime, modelled on the reference campaign board) + one moody hero (green, window-shadow style)."""
from jinja2 import Environment, FileSystemLoader
from PIL import Image

from common import FIVE_NOTE, ROOT, prices, products, shoot

TILES = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "H"]

if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(ROOT / "templates/campaign"), autoescape=False)
    html_dir, png_dir = ROOT / "out/campaign-html", ROOT / "out/campaign"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    p = next(x for x in products() if x["id"] == "multipurpose")
    px, jobs = prices(), []
    for t in TILES:
        name = f"multipurpose_{t}"
        (html_dir / f"{name}.html").write_text(env.get_template("campaign.html.j2").render(tile=t, p=p, px=px, five_note=FIVE_NOTE), encoding="utf-8")
        jobs.append({"html": str(html_dir / f"{name}.html"), "png": str(png_dir / f"{name}.png"), "width": 1080, "height": 1350})
    shoot(jobs, "campaign")
    cell, gap = 540, 12
    board = Image.new("RGB", (3 * cell + 4 * gap, 3 * int(cell * 1.25) + 4 * gap), "#2b0a12")
    for i, t in enumerate(TILES[:9]):
        im = Image.open(png_dir / f"multipurpose_{t}.png").convert("RGB").resize((cell, int(cell * 1.25)))
        board.paste(im, (gap + (i % 3) * (cell + gap), gap + (i // 3) * (int(cell * 1.25) + gap)))
    board.save(ROOT / "out/campaign-board.png")
