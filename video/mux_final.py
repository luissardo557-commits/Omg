"""
Monta la pista de audio final (voces + música + SFX, todo generado o
descargado previamente) y la combina con el video ya renderizado.
"""
import os
import sys
import subprocess

sys.path.insert(0, os.path.dirname(__file__))

from src import timeline as tl
from src import audio_mix as am

OUT_DIR = os.path.join(os.path.dirname(__file__), "output")
VIDEO_ONLY = os.path.join(OUT_DIR, "video_sin_audio.mp4")
AUDIO_MIX = os.path.join(OUT_DIR, "audio_mix.wav")
FINAL = os.path.join(OUT_DIR, "video_final.mp4")


def main():
    print("Generando mezcla de audio (música + voces + SFX)...")
    am.build_final_mix(tl.TOTAL_DURATION, tl.SCENES, AUDIO_MIX)
    print("Mezcla de audio lista:", AUDIO_MIX)

    print("Combinando video + audio...")
    cmd = [
        "ffmpeg", "-y",
        "-i", VIDEO_ONLY,
        "-i", AUDIO_MIX,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        FINAL,
    ]
    subprocess.run(cmd, check=True)
    print("Video final listo en:", FINAL)


if __name__ == "__main__":
    main()
