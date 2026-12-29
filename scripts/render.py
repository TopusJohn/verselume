#!/usr/bin/env python3
"""Frame-accurate vertical lyric video renderer. Paths resolve from the edit JSON."""
import argparse, json, re, subprocess as sp, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageFilter, ImageChops, ImageOps
from neon import sprite
from math import sin, pi, exp

FONT = Path(__file__).resolve().parent.parent / "assets" / "DouyinSansBold.ttf"
LATIN = Path("/System/Library/Fonts/Supplemental/Arial Black.ttf")
ITALIC = Path("/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf")
RES = Image.Resampling
WHITE = "#fffdf6"
C = {
    "w": WHITE,
    "r": "#ff313c",
    "b": "#348cff",
    "a": "#68f9ff",
    "p": "#ff247e",
    "y": "#ffe344",
    "g": "#4affc2",
}


def color(c):
    return C.get(c, c)


def limit(v):
    return min(1, max(0, v))


def tween(t):
    return 1 - (1 - limit(t)) ** 3


def probe(p):
    return json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=duration,codec_name,codec_type,width,height",
                "-of",
                "json",
                str(p),
            ]
        )
    )


def fit(im, w, h=None):
    return im.resize((max(1, round(w)), max(1, round(h or im.height * w / im.width))), RES.LANCZOS)


def stamp(canvas, im, x, y, k=1, angle=0, opacity=1, smear=0):
    if opacity <= 0 or k <= 0:
        return
    if abs(k - 1) > 0.0008:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), RES.BICUBIC)
    if abs(angle) > 0.07:
        im = im.rotate(angle, RES.BICUBIC, expand=True)
    if smear > 1:
        sm = im.resize((max(2, int(im.width / smear)), im.height), RES.BOX)
        im = sm.resize(im.size, RES.BILINEAR)
    if opacity < 1:
        a = im.getchannel("A").point(lambda v: int(v * opacity))
        im = im.copy()
        im.putalpha(a)
    canvas.paste(im, (round(x - im.width * 0.5), round(y - im.height * 0.5)), im)


@lru_cache(24)
def font(name):
    p = {"zh": FONT, "en": LATIN, "serif": ITALIC}.get(name, Path(name))
    return ImageFont.truetype(str(p if p.exists() else FONT), 184)


def glyph(s, f, edge):
    b = f.getbbox(s, stroke_width=edge)
    im = Image.new("L", (b[2] - b[0] + 4, b[3] - b[1] + 4))
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), s, font=f, fill=255, stroke_width=edge)
    return im.crop(im.getbbox()) if im.getbbox() else im


@lru_cache(110)
def lettering(text, w, palette, face="", outline="", glow=False):
    # A vertical bar is a color boundary, not a word separator.
    zh = bool(re.search("[\u3400-\u9fff]", text))
    f = font(face or ("zh" if zh else "en"))
    parts = text.split("|")
    masks = []
    for i, p in enumerate(parts):
        s = p.strip()
        if not s:
            continue
        m = glyph(s, f, (2 if zh else 2) if face != "serif" else 1)
        pad = 42 if i and (p.startswith(" ") or parts[i - 1].endswith(" ")) else (6 if i else 0)
        masks.append((m, pad, color(palette[min(i, len(palette) - 1)])))
    h = max(x.height for x, _, _ in masks)
    wide = sum(x.width + p for x, p, c in masks)
    ink = Image.new("RGBA", (wide, h))
    left = 0
    for m, p, c in masks:
        left += p
        ink.paste(c, (left, (h - m.height) // 2, left + m.width, (h - m.height) // 2 + m.height), m)
        left += m.width
    ratio = 1.163 if zh else 1.085
    ink = fit(ink, w, max(1, w * h / (wide * ratio)))
    pad = round(min(70, max(16, ink.height * 0.43)))
    art = Image.new("RGBA", (ink.width + 2 * pad, ink.height + 2 * pad))
    art.alpha_composite(ink, (pad, pad))
    a = art.getchannel("A")
    out = Image.new("RGBA", art.size)

    def coat(c, mask, offset=(0, 0)):
        layer = Image.new("RGBA", art.size, c)
        layer.putalpha(mask)
        out.alpha_composite(layer, offset)

    if outline:
        stroke = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5 if w > 320 else 3)), a)
        coat(color(outline), stroke.filter(ImageFilter.GaussianBlur(3)))
        coat(color(outline), stroke)
        return out
    ev = max(2, round(ink.height * 0.064))
    coat(
        "#06030f",
        a.filter(ImageFilter.GaussianBlur(ev * 1.3)).point(lambda i: min(232, int(i * 1.8))),
        (ev // 2, ev * 2),
    )
    if glow:
        tone = color(palette[-1]) if glow is True else color(glow)
        coat(tone, a.filter(ImageFilter.GaussianBlur(ev * 2.1)).point(lambda v: int(v * 0.68)))
    coat("#0c0816", a.filter(ImageFilter.MaxFilter(3)), (ev // 3, ev))
    coat("#150f20", a.filter(ImageFilter.MaxFilter(3)), (0, 1))
    out.alpha_composite(art)
    return out


def captions(frame, t, e, root):
    w, h = frame.size
    start, end = e["at"], e["end"]
    age = t - start + e.get("preroll", 0)
    tail = end - t
    style = e.get("fx", "pop")
    x = e.get("x", 0.5) * w
    y = e.get("y", 0.502) * h
    angle = e.get("angle", 0)
    width = round(e.get("w", 0.63) * w)
    text = e["text"]
    pal = tuple(e.get("colors", "w"))
    face = e.get("font", "")
    if face and face not in ("serif", "en", "zh"):
        face = str(root / face)
    ink = lettering(text, width, pal, face, "", e.get("glow", False))
    span = min(0.145, (end - start) * 0.34)
    p = tween(age / span)
    q = 1 - tween(tail / min(0.1, (end - start) * 0.2))
    a = 1 - 0.64 * q
    s = 1 + 0.022 * sin(min(1, age / (end - start)) * pi)
    motion = 0
    if style == "bounce":
        s *= 1 + 0.096 * (1 - p)
        y -= 0.016 * h * (1 - p)
    elif style in ("hit", "echo", "tilt"):
        s *= 1 + 0.235 * (1 - p) + 0.048 * sin(age * 18) * exp(-age * 5)
        motion = (1 - p) * w * 0.028
        angle += (1 - p) * (-4.5) + 1.7 * sin(age * 3)
        s = min(s, 0.965 * w / width)
    elif style in ("slide", "serif"):
        x -= w * min(0.125, (1 - width / w) * 0.44) * (1 - p)
        motion = (1 - p) * w * 0.045
    elif style == "rise":
        y += h * 0.045 * (1 - p)
        s *= 0.82 + 0.18 * p
    elif style == "still":
        a = 1
    elif style == "title":
        s *= 0.85 + 0.15 * p + 0.035 * age
        a *= limit((age + 0.05) / 0.15) * limit(tail / 0.19)
        angle += 2 * sin(age * 1.4)
    else:
        s *= 0.78 + 0.22 * p + 0.048 * sin(age * 23) * exp(-age * 7)
        y += h * 0.014 * (1 - p)
    if style not in ("still", "title"):
        a *= 0.64 + 0.36 * p
        if q > 0:
            s *= 1 + q * 0.055
    if style in ("echo", "tilt"):
        if style == "echo":
            replicas = [
                (0.274, 0.136, 0.60, "w", -3),
                (0.635, 0.377, 0.605, "a", 4),
                (0.63, 0.654, 0.675, "g", -4),
                (0.322, 0.775, 0.648, "r", 3),
            ]
        else:
            replicas = [(0.54, 0.335, 0.89, "w", angle), (0.455, 0.667, 0.89, "p", angle)]
        for j, (rx, ry, z, c, deg) in enumerate(replicas):
            u = tween((age - 0.068 * j) / 0.18)
            other = lettering(text, round(width * z), pal, face, c)
            stamp(
                frame,
                other,
                w * rx + (-1) ** j * 0.019 * w * sin(age * 3),
                h * ry + (-1) ** j * h * (0.026 * (1 - u) + 0.009 * sin(age * 3)),
                0.82 + 0.18 * u,
                deg,
                a * u * min(1, tail / 0.16) * 0.9,
            )
    stamp(frame, ink, x, y, s, angle, a, motion)


def icon(frame, t, e, root):
    w, h = frame.size
    dt = t - e["at"] + e.get("preroll", 0)
    span = e["end"] - e["at"] + e.get("preroll", 0)
    f = dt / span
    k = tween(dt / min(0.19, 0.33 * span))
    finish = limit((span - dt) / min(0.19, 0.23 * span))
    kind = e.get("icon", "")
    phase = round(16 * min(1, (dt + 0.02) / e.get("draw", 0.14)))
    png = str(root / e["file"]) if e.get("file") else None
    im = sprite(kind, color(e.get("color", "a")), phase, png)
    x = w * e.get("x", 0.5)
    y = h * e.get("y", 0.36)
    y += h * (e.get("fall", 0) * f**1.45 - 0.006 * sin(f * pi * 2))
    amp = 0.60 + 0.4 * k + 0.085 * sin(dt * 21) * exp(-dt * 3) + 0.016 * sin(dt * 10)
    if kind == "wave":
        amp += 0.06 * sin(17 * dt)
    if kind == "star":
        amp *= 0.84 + 0.18 * sin(dt * 12)
    angle = e.get("angle", 0) + (1 - k) * (-13) + sin(f * pi * 2) * 3.5 + e.get("spin", 0) * f
    stamp(frame, im, x, y, w * e.get("w", 0.34) * amp / im.width, angle, k**0.36 * finish)


def lyrics(path, duration, delay):
    s = path.read_text(encoding="utf-8-sig")
    tag = r"\[(\d+):(\d+(?:\.\d+)?)\]"
    offset = re.search(r"\[offset:([+-]?\d+)\]", s, re.I)
    shift = delay - (int(offset[1]) / 1000 if offset else 0)
    rows = sorted(
        (int(m) * 60 + float(sec) + shift, re.sub(tag, "", line).strip())
        for line in s.splitlines()
        for m, sec in re.findall(tag, line)
    )
    result = []
    for n, (t, txt) in enumerate(rows):
        end = min(duration, rows[n + 1][0] if n + 1 < len(rows) else duration)
        if txt and end > max(t, 0):
            if len(txt) > 16:
                print("Check line length and split by ear:", txt, file=sys.stderr)
            result.append(
                dict(
                    at=max(t, 0),
                    end=end,
                    text=txt,
                    w=(
                        min(0.84, 0.137 * len(txt))
                        if not txt.isascii()
                        else min(0.86, 0.116 * len(txt))
                    ),
                    fx="slide",
                )
            )
    return result


def stream(root, shot, count, width, height, fps):
    src = (root / shot["file"]).resolve()
    speed = shot.get("speed", 1)
    pos = shot.get("from", 0)
    # Seek each source independently. Trim by integer output frames to avoid drift.
    if speed <= 0 or pos < 0:
        raise ValueError(f"Invalid source timing {shot}")
    info = probe(src)
    vs = next(v for v in info["streams"] if v["codec_type"] == "video")
    seconds = float(vs.get("duration", info["format"].get("duration", 0)))
    if seconds and pos + count / fps * speed > seconds + 0.12:
        raise ValueError(f"Not enough footage in {src.name} at {pos}s for {count} frames")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(pos), "-i", str(src), "-an"]

    def scale(w, h, center):
        return f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h}:(iw-ow)*{center[0]}:(ih-oh)*{center[1]},setsar=1"

    pre = f"setpts=(PTS-STARTPTS)/{speed},fps={fps}:start_time=0,tpad=stop_mode=clone:stop_duration=0.15"
    normal = [0.5, 0.5]
    if "panels" in shot:
        panels = shot["panels"]
        n = len(panels)
        if height % n:
            raise ValueError("height must be divisible by panel count")
        graph = "[0:v]" + pre + ",split=" + str(n) + "".join(f"[p{i}]" for i in range(n)) + ";"
        for i, (lo, hi, pan) in enumerate(panels):
            graph += (
                f"[p{i}]crop=iw:ih*{hi-lo}:0:ih*{lo},"
                + scale(width, height // n, [pan, 0.5])
                + f"[r{i}];"
            )
        graph += "".join(f"[r{i}]" for i in range(n)) + f"vstack=inputs={n}"
    else:
        graph = "[0:v]" + pre + ","
        if "box" in shot:
            x, y, ww, hh = shot["box"]
            graph += f"crop=iw*{ww}:ih*{hh}:iw*{x}:ih*{y},"
        graph += scale(width, height, shot.get("pan", normal))
    if "grade" in shot:
        b, c, sat = shot["grade"]
        graph += f",eq=brightness={b}:contrast={c}:saturation={sat}"
    cmd += [
        "-filter_complex",
        graph,
        "-frames:v",
        str(count),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as dec:
        try:
            for i in range(count):
                chunk = dec.stdout.read(width * height * 3)
                if len(chunk) != width * height * 3:
                    raise RuntimeError(f"Short video {src} at {pos}: {i}/{count}")
                yield Image.frombytes("RGB", (width, height), chunk)
        finally:
            dec.stdout.close()
        if dec.wait():
            raise RuntimeError(f"Error decoding {src}")


def zoom_blur(bg, amount):
    # Add a short radial shutter trail around the center of a cut.
    if amount < 0.02:
        return bg
    w, h = bg.size
    base = bg.resize((w // 2, h // 2), RES.BILINEAR)
    mix = base
    for i in range(1, 7):
        d = amount * i / 12
        sample = base.resize(
            base.size, RES.BILINEAR, box=(w * d / 2, h * d / 2, w * (1 - d) / 2, h * (1 - d) / 2)
        )
        mix = Image.blend(mix, sample, 1 / (i + 1))
    return Image.blend(bg, mix.resize((w, h), RES.BILINEAR), min(1, amount * 4.5))


def edit(config, out, width, preview):
    root = config.resolve().parent
    spec = json.loads(config.read_text(encoding="utf8"))
    fps = int(spec.get("fps", 30))
    h = width * 16 // 9
    if width % 18:
        raise ValueError("Width must be divisible by 18")
    audio = (root / spec["audio"]).resolve()
    info = probe(audio)
    au = next(v for v in info["streams"] if v["codec_type"] == "audio")
    length = float(au.get("duration", info["format"]["duration"]))
    start = spec.get("start", 0)
    dur = float(spec.get("duration", length - start))
    if not 0 <= start < start + dur <= length + 0.01:
        raise ValueError("Check audio start and duration")
    n = round(dur * fps)
    cuts = spec.get("shots") or [{"at": 0, "from": start, "file": spec["audio"]}]
    limits = [round(e["at"] * fps) for e in cuts] + [n]
    if limits[0] != 0 or any(b <= a for a, b in zip(limits, limits[1:])):
        raise ValueError("Shots must start at 0 and increase")
    cues = spec.get("cues", [])
    if spec.get("lrc"):
        cues = lyrics(root / spec["lrc"], dur, spec.get("offset", 0) - start)
    if not cues:
        raise ValueError("Give a timed LRC or timed cues")
    marks = spec.get("stickers", [])
    for e in cues + marks:
        if not (0 <= e["at"] < e["end"] <= dur + 0.01):
            raise ValueError("Invalid time: " + str(e))
        if e.get("file") and not (root / e["file"]).is_file():
            raise FileNotFoundError(e["file"])
    if out.exists():
        raise FileExistsError(f"Choose a fresh output: {out}")
    lossless = au["codec_name"] == "aac" and not start and abs(dur - length) < 0.001
    cmd = [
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
        f"{width}x{h}",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-ss",
        str(start),
        "-t",
        str(dur),
        "-i",
        str(audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-threads",
        "5",
        "-preset",
        "veryfast" if preview else "fast",
        "-crf",
        "18" if preview else "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
    ]
    cmd += ["-c:a", "copy"] if lossless else ["-c:a", "aac", "-b:a", "256k"]
    cmd += [str(out)]
    with sp.Popen(cmd, stdin=sp.PIPE) as enc:
        for idx, shot in enumerate(cuts):
            begin = limits[idx]
            count = limits[idx + 1] - begin
            print(f'{idx+1:02d} {begin/fps:05.2f}s {count} frames {shot["file"]}', flush=True)
            for j, frame in enumerate(stream(root, shot, count, width, h, fps)):
                t = (begin + j + 0.5) / fps
                # Punch in over the cut, then settle into the new framing.
                z = shot.get("punch", 0) * exp(-j * 13 / fps) + shot.get("push", 0) * j / count
                if z > 0.001:
                    u = z / (2 + 2 * z)
                    frame = frame.resize(
                        (width, h), RES.BILINEAR, box=(width * u, h * u, width * (1 - u), h * (1 - u))
                    )
                if shot.get("film"):
                    lower = frame.crop((0, h // 2, width, h))
                    lower = ImageOps.colorize(
                        lower.convert("L"), "#090715", shot.get("tone", "#b3cae4")
                    )
                    frame.paste(lower, (0, h // 2))
                    ImageDraw.Draw(frame).rectangle(
                        (0, h // 2 - width // 110, width, h // 2 + width // 110), fill="#07060a"
                    )
                if shot.get("sweep") and j < 4:
                    frame = zoom_blur(frame, shot["sweep"] * (1 - j / 4) ** 2)
                if idx + 1 < len(cuts) and cuts[idx + 1].get("sweep") and count - j <= 3:
                    frame = zoom_blur(frame, cuts[idx + 1]["sweep"] * (1 - (count - j) / 4) ** 2)
                if shot.get("flash") and j < 4:
                    frame = Image.blend(
                        frame, Image.new("RGB", frame.size, shot["flash"]), 0.28 * exp(-j * 0.92)
                    )
                for e in marks:
                    if e["at"] <= t < e["end"]:
                        icon(frame, t, e, root)
                for e in cues:
                    if e["at"] <= t < e["end"]:
                        captions(frame, t, e, root)
                enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")
    print(f"{out}: {width}x{h}, {n} frames, {fps} fps, audio " + ("copied" if lossless else "AAC"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--preview", action="store_true")
    a = p.parse_args()
    edit(a.config, a.output, 432 if a.preview else a.width, a.preview)
