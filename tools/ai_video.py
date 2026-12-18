"""Image-to-video through a free Hugging Face Space (Wan 2.2 14B Lightning). Usage: ai_video.py <in.jpg> <out.mp4> "<prompt>" [seconds]"""
import shutil
import sys

from gradio_client import Client, handle_file

SPACE = "AST-1320/Wan-2.2-14B-Image-to-Video-Lightning"
NEG = "static, still picture, blurry, low quality, jpeg artifacts, deformed bottle, warped label, extra text, watermark, subtitles"

if __name__ == "__main__":
    src, dst, prompt = sys.argv[1:4]
    secs = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    c = Client(SPACE, verbose=False)
    r = c.predict(
        input_image=handle_file(src), last_image=None, prompt=prompt, steps=6, negative_prompt=NEG,
        duration_seconds=secs, guidance_scale=1, guidance_scale_2=1, seed=0, randomize_seed=True,
        quality=6, scheduler="UniPCMultistep", flow_shift=3.0, frame_multiplier=16,
        safe_mode=True, auto_lora_enabled=True, video_component=True, api_name="/generate_video",
    )
    path = r[1] if isinstance(r[1], str) else r[1]["video"]
    shutil.copy(path, dst)
    print("saved", dst, "seed", r[2])
