"""
Render principal: genera los 2400 frames (20 fps x 120 s) y los
canaliza directamente a ffmpeg para producir el video (solo imagen,
sin audio todavía).
"""
import sys
import os
import time
import subprocess

sys.path.insert(0, os.path.dirname(__file__))

from src import timeline as tl
from src import text_render as tr

W, H = 1080, 1920
OUT_DIR = os.path.join(os.path.dirname(__file__), "output")
os.makedirs(OUT_DIR, exist_ok=True)
VIDEO_ONLY = os.path.join(OUT_DIR, "video_sin_audio.mp4")


def main():
    n_frames = int(tl.TOTAL_DURATION * tl.FPS)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(tl.FPS),
        "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "medium", "-crf", "19",
        VIDEO_ONLY,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    t_start = time.time()
    for i in range(n_frames):
        t = i / tl.FPS
        frame, scene, t_norm = tl.render_frame_at(t)
        frame = frame.convert("RGBA")

        if t < tl.TITLE_END:
            alpha = 1.0
            if t > tl.TITLE_END - 1.0:
                alpha = max(0.0, tl.TITLE_END - t)
            tr.draw_title_banner(frame, tl.TITLE_TEXT, alpha=alpha)

        sub = tl.current_sub(scene, t_norm)
        if sub:
            tr.draw_subtitle(frame, sub, speaker_tag=scene.get("speaker"))

        proc.stdin.write(frame.convert("RGB").tobytes())

        if i % 100 == 0 or i == n_frames - 1:
            elapsed = time.time() - t_start
            print(f"frame {i}/{n_frames}  t={t:.1f}s  escena={scene['id']}  "
                  f"({elapsed:.1f}s transcurridos)", flush=True)

    proc.stdin.close()
    proc.wait()
    print("Video (sin audio) listo en:", VIDEO_ONLY)


if __name__ == "__main__":
    main()
