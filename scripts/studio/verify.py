"""Decode every frame, check audio and cover dimensions, print machine-readable results."""

import sys, json, subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image
from mastering import meter


def check(root, p):
    c = json.loads(p.read_text())
    stem = c["id"] + " " + c["title"]
    video = root / "01 视频" / (stem + ".mp4")
    cover = root / "02 竖屏封面" / (stem + ".jpg")
    info = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)])
    )["streams"]
    v = next(s for s in info if s["codec_type"] == "video")
    a = next(s for s in info if s["codec_type"] == "audio")
    size = v["width"], v["height"]
    with Image.open(cover) as img:
        img.load()
        if img.size != size or size[0] * 16 != size[1] * 9:
            raise RuntimeError("Cover or aspect " + stem)
    frames = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(video),
            "-an",
            "-vf",
            "scale=45:80:flags=area",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    data = np.frombuffer(frames, np.uint8).reshape(-1, 45 * 80)
    black = np.where(data.max(1) < 10)[0].tolist()
    if len(data) != c["frames"] or v["avg_frame_rate"] != "30/1" or black:
        raise RuntimeError("Frame count, rate or black frames " + stem + str(black))
    if abs(float(v["duration"]) - float(a["duration"])) > 0.045:
        raise RuntimeError("Audio duration " + stem)
    source = meter(
        ["-ss", str(c.get("start", 0)), "-t", str(c["frames"] / 30), "-i", str(p.parent / c["audio"])]
    )
    output = meter(["-i", str(video)])
    if output[1] >= 0:
        raise RuntimeError("Decoded signal clips " + stem)
    return dict(
        name=stem,
        size=size,
        frames=len(data),
        sec=round(float(v["duration"]), 3),
        black=black,
        codec=v["codec_name"],
        audio=a["codec_name"],
        rate=a["sample_rate"],
        audio_s=float(a["duration"]),
        source=source,
        output=output,
        gain=round(output[0] - source[0], 1),
    )


if __name__ == "__main__":
    for name in sys.argv[2:]:
        print(json.dumps(check(Path(sys.argv[1]), Path(name)), ensure_ascii=False), flush=True)
