"""Render a frame-addressed lyric cut or add timed effects to its reference."""

import sys, json, subprocess as sp, argparse
from pathlib import Path
from math import exp
from PIL import Image
from render import stream, zoom_blur, probe
from typefx import type_layer, RES, between
from objectfx import overlay, rainfield


def run(path, dst, w, mode):
    root = path.resolve().parent
    spec = json.loads(path.read_text())
    fps = spec["fps"]
    total = spec["frames"]
    src = root / spec["audio"]
    h = w * 16 // 9
    cuts = (
        spec["shots"]
        if mode == "rebuild"
        else [{"f": 0, "file": spec.get("original", spec["audio"])}]
    )
    limits = [e["f"] for e in cuts] + [total]
    assert limits[0] == 0 and all(a < b for a, b in zip(limits, limits[1:]))
    words = [e for e in spec["cues"] if e.get("mode", "rebuild") == mode]
    art = [e for e in spec["objects"] if e.get("mode", "both") in (mode, "both")]
    particles = spec["particles"]
    for e in words + art + particles:
        if not 0 <= e["f"] < e["to"] <= total:
            raise ValueError(e)
    if dst.exists():
        raise FileExistsError(dst)
    ai = next(v for v in probe(src)["streams"] if v["codec_type"] == "audio")
    codec = ["-c:a", "copy"] if ai["codec_name"] == "aac" else ["-c:a", "aac", "-b:a", "256k"]
    dur = total / fps
    length = float(ai.get("duration") or probe(src)["format"]["duration"])
    if length < dur - 0.10:
        raise ValueError("Audio is shorter than the requested edit")
    trim = ["-t", str(dur)] if length > dur + 0.08 else []
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-i",
        str(src),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast" if w < 720 else "fast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        *codec,
        *trim,
        str(dst),
    ]
    prev = None
    with sp.Popen(args, stdin=sp.PIPE) as enc:
        for n, s in enumerate(cuts):
            length = limits[n + 1] - limits[n]
            print(mode, n, s["f"], length, flush=True)
            for j, bg in enumerate(stream(root, s, length, w, h, fps)):
                i = s["f"] + j
                magnify = s.get("push", 0) * j / length + s.get("punch", 0) * exp(-j * 0.48)
                if magnify > 0.001:
                    z = magnify / (2 + 2 * magnify)
                    bg = bg.resize((w, h), RES.BILINEAR, box=(w * z, h * z, w * (1 - z), h * (1 - z)))
                if j < 4 and s.get("sweep"):
                    bg = zoom_blur(bg, s["sweep"] * (1 - j / 4) ** 2)
                if n + 1 < len(cuts) and cuts[n + 1].get("sweep") and length - j < 5:
                    bg = zoom_blur(bg, cuts[n + 1]["sweep"] * (1 - (length - j) / 5) ** 2)
                if "panels" in s:
                    # Thin matte on the physical seam.
                    bg.paste("#100b17", (0, h // 2 - w // 185, w, h // 2 + w // 185))
                if j < s.get("dissolve", 0) and prev is not None:
                    k = (j + 0.5) / s["dissolve"]
                    bg = Image.blend(prev, bg, k * k * (3 - 2 * k))
                if j == length - 1:
                    prev = bg.copy()
                for e in particles:
                    if e["f"] <= i < e["to"]:
                        rainfield(bg, i, e)
                for e in art:
                    if e["f"] <= i < e["to"] and not e.get("front"):
                        overlay(bg, i, e)
                for e in words:
                    if e["f"] <= i < e["to"]:
                        type_layer(bg, i, e)
                for e in art:
                    if e["f"] <= i < e["to"] and e.get("front"):
                        overlay(bg, i, e)
                enc.stdin.write(bg.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("encoder error")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", choices=("native", "rebuild"), default="rebuild")
    p.add_argument("--width", type=int, default=1080)
    a = p.parse_args()
    if a.width % 18:
        p.error("width must be divisible by 18")
    run(a.config, a.output, a.width, a.mode)
