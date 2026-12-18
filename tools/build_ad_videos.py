"""Two ad videos modelled on the client's Fabuloso references: a 3x3 looping-cell collage (video-grid) and a macro/dolly/focus-pull pattern reveal (video-dolly).
Renders templates/ads/video-*.html.j2 frame by frame (Web Animations stepped by tools/anim.js) and encodes MP4s into out/ad-videos/. Needs CHROME_PATH and ffmpeg.
Usage: build_ad_videos.py [grid|dolly ...] ; add --still <seconds> to dump one PNG instead."""
import json
import shutil
import subprocess
import sys

from jinja2 import Environment, FileSystemLoader

from common import ROOT, catalog, prices

LOOP = 4.8


def cell(sel, frames, dur=LOOP, alt=True, ease="io", **kw):
    return {"sel": sel, "dur": dur, "frames": frames, "loop": True, "alt": alt, "ease": ease, **kw}


GRID = [
    cell(".flow", [{"strokeDashoffset": "0px"}, {"strokeDashoffset": "-220px"}], dur=1.1, alt=False, ease="lin"),
    cell(".flow2", [{"strokeDashoffset": "0px"}, {"strokeDashoffset": "-232px"}], dur=0.8, alt=False, ease="lin"),
    cell("#stream", [{"strokeWidth": "64px"}, {"strokeWidth": "76px"}], dur=0.9),
    cell(".k2 .in", [{"scale": 1.0, "translate": "0 0"}, {"scale": 1.18, "translate": "-14px 10px"}]),
    cell("#shoulder", [{"translate": "0 0", "scale": 1}, {"translate": "0 -40px", "scale": 1.06}]),
    cell("#foam1", [{"translate": "0 0", "scale": 1}, {"translate": "-14px 36px", "scale": 1.08}], dur=3.6),
    cell("#full", [{"scale": 1.0}, {"scale": 1.1}]),
    cell(".k6 .in", [{"scale": 1.0, "translate": "0 0"}, {"scale": 1.12, "translate": "10px -16px"}]),
    cell("#logo", [{"translate": "0 0", "scale": 1}, {"translate": "-18px 14px", "scale": 1.1}]),
    cell(".sponge", [{"rotate": "-20deg", "translate": "-14px 8px"}, {"rotate": "-6deg", "translate": "26px -22px"}], dur=1.2),
    cell(".glove", [{"translate": "0 0"}, {"translate": "18px -16px"}], dur=1.2),
    cell("#foam2", [{"translate": "0 0", "scale": 1}, {"translate": "20px -44px", "scale": 1.12}], dur=2.4),
    cell("#badge", [{"translate": "0 0", "scale": 1}, {"translate": "16px -12px", "scale": 1.08}]),
    {"sel": ".pill", "dur": 0.8, "delay": 7.4, "frames": [{"opacity": 0, "translate": "0 40px"}, {"opacity": 1, "translate": "0 0"}], "ease": "out"},
]

DOLLY = [
    {"sel": ".cam", "dur": 5.4, "ease": "lin", "frames": [
        {"offset": 0, "scale": 3.6}, {"offset": 0.185, "scale": 4.0}, {"offset": 0.1851, "scale": 1.0}, {"offset": 1, "scale": 1.12}]},
    {"sel": ".g1", "dur": 5.4, "ease": "lin", "frames": [
        {"offset": 0, "opacity": 1, "filter": "blur(2px)"}, {"offset": 0.185, "opacity": 1, "filter": "blur(2.5px)"},
        {"offset": 0.1851, "opacity": 1, "filter": "blur(0px)"}, {"offset": 0.44, "opacity": 1, "filter": "blur(0px)"},
        {"offset": 0.62, "opacity": 0, "filter": "blur(14px)"}, {"offset": 1, "opacity": 0, "filter": "blur(14px)"}]},
    {"sel": ".g2", "dur": 5.4, "ease": "lin", "frames": [
        {"offset": 0, "opacity": 0, "filter": "blur(18px)"}, {"offset": 0.44, "opacity": 0, "filter": "blur(18px)"},
        {"offset": 0.56, "opacity": 1, "filter": "blur(10px)"}, {"offset": 0.7, "opacity": 1, "filter": "blur(0px)"},
        {"offset": 1, "opacity": 1, "filter": "blur(0px)"}]},
    {"sel": ".pill", "dur": 0.7, "delay": 4.4, "frames": [{"opacity": 0, "translate": "0 40px"}, {"opacity": 1, "translate": "0 0"}], "ease": "out"},
]

VIDEOS = {
    "grid": dict(tpl="video-grid.html.j2", spec=GRID, secs=9.6, fps=30, w=1080, h=1620, out="video-strawberry-grid"),
    "dolly": dict(tpl="video-dolly.html.j2", spec=DOLLY, secs=5.4, fps=24, w=1080, h=1920, out="video-pattern-reveal"),
}

if __name__ == "__main__":
    args = sys.argv[1:]
    still = None
    if "--still" in args:
        i = args.index("--still")
        still = float(args[i + 1])
        del args[i:i + 2]
    names = args or list(VIDEOS)
    env = Environment(loader=FileSystemLoader(ROOT / "templates/ads"), autoescape=False)
    html_dir = ROOT / "out/ads-html"
    html_dir.mkdir(parents=True, exist_ok=True)
    out = ROOT / "out/ad-videos"
    out.mkdir(parents=True, exist_ok=True)
    for n in names:
        v = VIDEOS[n]
        html = html_dir / f"{n}-video.html"
        html.write_text(env.get_template(v["tpl"]).render(px=prices(), b=catalog["business"]), encoding="utf-8")
        fr = ROOT / f"out/_frames/{n}"
        shutil.rmtree(fr, ignore_errors=True)
        sp = ROOT / f"out/_frames/{n}.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(v["spec"]))
        secs = (still + 1.0 / v["fps"]) if still is not None else v["secs"]
        subprocess.run(["node", str(ROOT / "tools/anim.js"), str(html), str(sp), str(fr), str(secs), str(v["fps"]), str(v["w"]), str(v["h"])], check=True)
        if still is not None:
            last = sorted(fr.glob("f*.jpg"))[-1]
            shutil.copy(last, out / f"still-{n}.jpg")
            print("still", n)
            continue
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(v["fps"]), "-i", str(fr / "f%04d.jpg"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart", str(out / f"{v['out']}.mp4")], check=True)
        shutil.rmtree(fr, ignore_errors=True)
        print("video", n)
