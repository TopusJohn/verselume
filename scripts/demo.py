"""Render the included micro-video from local test signals, no downloads."""

from pathlib import Path
import subprocess as sp
import sys, shutil, argparse

root = Path(__file__).resolve().parent.parent


def run(*args):
    sp.run(list(map(str, args)), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--width", type=int, default=360)
    args = parser.parse_args()
    target = args.destination.resolve()
    target.mkdir(parents=True, exist_ok=False)
    timeline = target / "night.json"
    shutil.copy(root / "references" / "portrait.json", timeline)
    video = target / "mv.mp4"
    bg = "gradients=size=720x720:rate=30:c0=0x153951:c1=0x0a132a:c2=0x070b1c:c3=0x63263d:nb_colors=4:speed=0.13:type=spiral:seed=142:duration=4"
    run(
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        bg,
        "-f",
        "lavfi",
        "-i",
        "aevalsrc=0.16*sin(2*PI*110*t)*exp(-9*mod(t\\,0.4))+0.06*sin(2*PI*330*t)*exp(-15*mod(t+0.2\\,0.8)):d=4:s=48000",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        video,
    )
    run("ffmpeg", "-v", "error", "-i", video, "-vn", "-c:a", "copy", target / "song.m4a")
    studio = root / "scripts" / "studio"
    run(
        sys.executable,
        studio / "portrait.py",
        timeline,
        "--out",
        target / "result",
        "--width",
        args.width,
    )
    run(sys.executable, studio / "verify.py", target / "result", timeline)


if __name__ == "__main__":
    main()
