"""Recut live-action music footage. Faces stay in the source footage. Animate only the type and object layers."""

from pathlib import Path
import sys, subprocess as sp, json, math, argparse, time
from functools import lru_cache

sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageFont, ImageDraw, ImageFilter, ImageColor
import numpy as np
from letterpress import Design, F, FONT, u, ease, label, place
from mastering import prepare
from follow import crop_expression
from realprops import composite, BUILTIN
from lustre import phrase
from wordmarks import dust, wordmarks, paths as MARKS

F.update(
    {
        "roman": ("Baskerville.ttc", 0, 0),
        "italic": ("Baskerville.ttc", 2, 1),
        "italicb": ("Baskerville.ttc", 3, 0),
        "cond": ("Futura.ttc", 4, 1),
        "display": ("Didot.ttc", 2, 1),
        "cap": ("Futura.ttc", 2, 1),
        "hand": ("SignPainter.ttc", 0, 0),
    }
)
# type accent, shadow color, key lyric font, Latin, text baseline, saturation
STYLES = {
    "letter": ("#afdbef", "#071119", "han", "italicb", 0.642, 0.92),
    "skyline": ("#bfe6ff", "#031323", "han", "italic", 0.635, 1.06),
    "cab": ("#ffcf39", "#150c05", "han", "heavy", 0.63, 1.1),
    "text": ("#d7ffac", "#141719", "han", "cap", 0.646, 0.76),
    "smoke": ("#b7c9d3", "#101417", "narrow", "roman", 0.649, 0.64),
    "scarlet": ("#ffcf97", "#1b080a", "han", "script", 0.644, 0.99),
    "day": ("#c1f182", "#0b1113", "han", "heavy", 0.642, 0.18),
    "alley": ("#ffdf7b", "#220e04", "han", "script", 0.658, 1.08),
    "ivory": ("#e8dbac", "#191815", "han", "italic", 0.629, 0.71),
    "train": ("#e2cddd", "#0c0e1c", "han", "roman", 0.644, 0.91),
    "horse": ("#cfecff", "#0d1017", "han", "display", 0.646, 0.9),
}


def source(root, s):
    p = (root / s["file"]).resolve()
    if not p.is_file():
        raise FileNotFoundError(p)
    return p


@lru_cache(90)
def getsize(path):
    v = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            str(path),
        ],
        text=True,
    )
    return tuple(map(int, v.strip().split(",")[:2]))


def footage(root, s, count, w, h, style):
    file = source(root, s)
    iw, ih = getsize(file)

    def even(x):
        return 2 * round(x / 2)

    gh = even(s.get("fill", 1) * h)
    ch = min(even((s.get("bottom", 1) - s.get("top", 0)) * ih), even(gh * iw / w), ih)
    cw = min(iw, even(ch * w / gh))
    top = min(ih - ch, even(ih * s.get("top", 0)))
    x = min(iw - cw, max(0, even(iw * s["center"] - cw * 0.5)))
    if "endcenter" in s and count > 1:
        last = min(iw - cw, max(0, even(iw * s["endcenter"] - cw * 0.5)))
        x = f"{x}+({last-x})*n/{count-1}"
    if s.get("centers") and count > 1:
        x = crop_expression(s["centers"], iw, cw)
    vf = (
        f"fps=30:start_time=0,crop={cw}:{ch}:{x}:{top},setsar=1,eq=saturation={STYLES[style][-1]},"
        f"scale={w}:{gh}:flags=lanczos,unsharp=3:3:0.21:3:3:0,format=rgb24"
    )
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "3",
        "-ss",
        str(s["start"]),
        "-i",
        str(file),
        "-an",
        "-filter_threads",
        "2",
        "-vf",
        vf,
        "-frames:v",
        str(count),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    with sp.Popen(args, stdout=sp.PIPE) as proc:
        for i in range(count):
            data = proc.stdout.read(w * gh * 3)
            if len(data) != w * gh * 3:
                raise RuntimeError(f"Footage ends early {s} at {i}")
            yield Image.frombytes("RGB", (w, gh), data)
        if proc.wait():
            raise RuntimeError("Decoder " + str(file))


@lru_cache(64)
def veil(w, h, gh, key, cover):
    # Printed lyric field. Roll off the exposure before it meets the bottom of the crop.
    c = STYLES[key][1]
    y = np.arange(h, dtype="f") / h
    fill = gh / h
    low = np.clip((y - (fill - 0.24)) / 0.232, 0, 1)
    roll = low**2 * (3 - 2 * low)
    shade = np.clip((y - 0.355) / 0.33, 0, 1)
    shade = shade**2 * (3 - 2 * shade) * (0.62 if cover else 0.52)
    dark = (
        np.maximum(roll, shade) if fill < 0.99 else shade * (1 - 0.44 * np.clip((y - 0.74) * 3, 0, 1))
    )
    if key == "smoke":
        dark = np.maximum(dark, (0.11 if cover else 0.035))
    if key == "skyline":
        dark = np.maximum(dark, 0.045)
    rgb = ImageColor.getrgb(c)
    line = np.zeros((h, 1, 4), np.uint8)
    line[:, :, 0:3] = rgb
    line[:, 0, 3] = np.uint8(np.clip(dark * 255, 0, 255))
    if gh < h:
        line[gh:, 0, 3] = 255
    return Image.fromarray(line).resize((w, h), Image.Resampling.NEAREST)


@lru_cache(36)
def curve(k, ex):
    x = np.arange(256) / 255
    v = (x ** (1.0 / ex)) * 0.985 + 0.009
    if k in ["day", "text", "train"]:
        v = v * 0.96 + 0.018
    bal = {
        "day": (0.98, 1, 1.005),
        "train": (0.97, 0.98, 1.07),
        "alley": (1.025, 1, 0.954),
        "letter": (0.98, 1, 1.03),
        "ivory": (1.02, 1, 0.978),
    }.get(k, (1, 1, 1))
    return np.uint8(np.clip(np.concatenate([v * b for b in bal]) * 255, 0, 255)).tolist()


def plate(bg, s, h, key, iscover, clean=False):
    if clean:
        return bg.point(curve(key, s.get("exposure", 1)))
    w, g = bg.size
    if key == "ivory":
        pic = Image.new("RGB", (w, h), "#f1efe5")
        pic.paste(bg.point(curve(key, s.get("exposure", 1))), (0, round(h * 0.067)))
        return pic
    pic = Image.new("RGB", (w, h), STYLES[key][1])
    pic.paste(bg.point(curve(key, s.get("exposure", 1))))
    tint = veil(w, h, g, key, iscover)
    pic.paste(tint, (0, 0), tint)
    if g < h and key not in ["day", "letter"]:
        # Extend the palette below the moving image, at very low contrast.
        softness = bg.resize((5, 6), Image.Resampling.BOX).resize(
            (w, h - g + int(0.16 * h)), Image.Resampling.BILINEAR
        )
        edge = Image.new("L", (1, softness.height))
        edge.putdata(
            [int(33 * math.sin(math.pi * j / softness.height)) for j in range(softness.height)]
        )
        pic.paste(softness, (0, h - softness.height), edge.resize(softness.size))
    return pic


def text(d, msg, x, y, w, h, font, col, a=1, z=1, rot=0, spc=0, swipe=None, shadow=True):
    if not msg or a <= 0:
        return
    d.text(msg, x, y, w, h, font, col, rot, a, z, 0, shadow=shadow, tracking=spc, swipe=swipe)


def rule(d, x, y, w, col, pr=1, t=0.004, a=1):
    if pr <= 0:
        return
    d.path([(x - w / 2, y), (x - w / 2 + w * u(pr), y)], col, t, a, glow=False)


def nwidth(s):
    return sum(0.32 if v == " " else 0.56 if ord(v) < 127 or v == "’" else 1 for v in s)


@lru_cache(30)
def emo(c):
    im = Image.new("RGBA", (235, 235))
    ft = ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160)
    ImageDraw.Draw(im).text((14, 4), c, font=ft, embedded_color=True)
    return im.crop(im.getbbox())


def emoji(d, code, x, y, w, appear, a):
    if not Path("/System/Library/Fonts/Apple Color Emoji.ttc").is_file():
        return
    im = emo(code)
    d.put(im, x, y, d.w * w * appear / im.width, -11 + 9 * appear, a)


def poster(d, c):
    key = c["look"]
    accent, _, _, _, _, _ = STYLES[key]
    title = c.get("cover_title", c["title"])
    subtitle = c.get("subtitle", "")
    who = c.get("credit", c["artist"])
    white = "#fffaf1"

    def by(x, y, align=False, color=white):
        w = min(0.694, nwidth(who) * (0.055 if who.isascii() else 0.044))
        text(d, who, x + 0.5 * w if align else x, y, w, 0.04, "han", color, spc=12)

    if key == "letter":
        text(d, subtitle, 0.509, 0.507, 0.505, 0.137, "hand", accent, rot=7)
        text(d, title, 0.5, 0.621, 0.429, 0.191, "han", white, spc=19)
        by(0.5, 0.724)
    elif key == "skyline":
        text(d, title, 0.49, 0.59, 0.815, 0.158, "han", white, spc=7)
        rule(d, 0.495, 0.665, 0.735, accent, t=0.002)
        by(0.5, 0.702)
    elif key == "cab":
        text(d, title, 0.483, 0.603, 0.727, 0.232, "han", accent, rot=6)
        by(0.5, 0.716)
    elif key == "text":
        text(d, title, 0.345, 0.596, 0.526, 0.169, "han", white, spc=7)
        by(0.089, 0.692, True, accent)
        d.path([(0.81, 0.636), (0.81, 0.598), (0.69, 0.598)], accent, 0.012, 1, glow=False)
        d.path([(0.732, 0.574), (0.69, 0.598), (0.732, 0.622)], accent, 0.012, 1, glow=False)
    elif key == "smoke":
        text(d, title, 0.5, 0.638, 0.52, 0.187, "narrow", white, spc=35)
        by(0.5, 0.731, False, accent)
    elif key == "scarlet":
        text(d, title, 0.46, 0.58, 0.701, 0.232, "han", white, rot=3)
        text(d, subtitle, 0.692, 0.662, 0.379, 0.151, "script", accent, rot=10)
        by(0.106, 0.741, True)
    elif key == "day":
        text(d, title, 0.431, 0.636, 0.689, 0.235, "cond" if title.isascii() else "han", white, spc=4)
        d.path([(0.842, 0.571), (0.842, 0.701)], accent, 0.025, glow=False)
        by(0.084, 0.749, True)
    elif key == "alley":
        text(d, title, 0.486, 0.597, 0.811, 0.168, "han", accent, rot=4, spc=1)
        by(0.49, 0.699)
    elif key == "ivory":
        text(
            d,
            title,
            0.491,
            0.693,
            0.784,
            0.159,
            "italic" if title.isascii() else "han",
            "#282821",
            spc=0,
            shadow=False,
        )
        text(
            d,
            who,
            0.49,
            0.789,
            0.39,
            0.038,
            "thin" if who.isascii() else "han",
            "#414135",
            spc=13,
            shadow=False,
        )
    elif key == "train":
        prefix, sep, tail = title.partition("|")
        text(d, prefix if sep else "", 0.213, 0.538, 0.236, 0.11, "han", accent, spc=22)
        text(d, tail if sep else title, 0.461, 0.632, 0.745, 0.142, "han", white, spc=8)
        by(0.096, 0.721, True)
    elif key == "horse":
        text(d, title, 0.5, 0.568, 0.757, 0.181, "han", white, spc=3)
        text(d, subtitle, 0.496, 0.647, 0.605, 0.096, "script", accent, rot=5)
        by(0.5, 0.722)


def bubble(d, s, y, f, p, alpha, code, right):
    # Only message-related lines use bubbles. Alternating margins indicate call and response.
    l = min(0.74, max(0.26, nwidth(s) * 0.089))
    w = l + 0.073
    x = 0.868 - w * 0.5 if right else 0.104 + w * 0.5
    y += 0.022 * (1 - p)
    color = "#d4ffae" if right else "#fffdf6"
    W = d.w
    bg = Image.new("RGBA", (int(w * W), round(W * 0.138)))
    draw = ImageDraw.Draw(bg)
    draw.rounded_rectangle((0, 0, bg.width - 1, bg.height - 1), radius=int(W * 0.046), fill=color)
    d.put(bg, x, y, 1, 0, alpha)
    text(d, s, x, y, l, 0.076, "han", "#0f1720", alpha, shadow=False)
    if code:
        emoji(
            d,
            code,
            x + (-1 if right else 1) * (w * 0.5 - 0.019),
            y - 0.049,
            0.092,
            ease((f + 1) / 6),
            alpha,
        )


def lyric(d, c, i, cue, dur, beat):
    key = c["look"]
    ac, ink, han, latin, y, _ = STYLES[key]
    msg = cue["text"]
    f = i - cue["f"]
    if not msg:
        return
    code = c.get("emoji", {}).get(str(cue["f"]))
    white = "#fffdf5"
    left = dur - f
    enter = ease((f + 1) / 5) if cue["f"] else 1
    a = (0.53 + 0.47 * enter) * (1 - 0.27 * u((2 - left) / 2))
    if cue.get("poster"):
        poster(d, c)
        return
    single = msg.replace("|", "")
    n = nwidth(single)
    eng = all(ord(ch) < 128 or ch == "’" for ch in single)
    han = cue.get("font", han)
    effect = cue.get("fx")
    if effect == "lustre":
        phrase(d, cue, f, dur, ac, beat)
        return
    if effect == "stair" and 1 <= len(single) <= 7 and not eng:
        step = min(0.15, 0.75 / len(single))
        for index, ch in enumerate(single):
            progress = ease((f + 4 - index * 1.4) / 6) if i else 1
            rise = 0.03 * (1 - progress) - 0.008 * math.sin((f - index * 2) * 0.33) * math.exp(
                -f * 0.058
            )
            d.text(
                ch,
                0.48 + (index - (len(single) - 1) / 2) * step,
                y + rise,
                step * 0.99,
                0.15,
                han,
                white if index < 2 else cue.get("ink", "pearl"),
                (index * 2 - 5) * (1 - progress),
                a * (0.63 + 0.37 * progress),
                0.88 + 0.12 * progress,
                shine=u((f - index * 2) / 10),
            )
        return
    if effect in ("flash", "lift", "echo", "stair"):
        face = cue.get("font", latin if eng else han)
        width = min(0.75, max(0.24, n * 0.14))
        accent = cue.get("ink", "chalk" if key == "smoke" else "pearl")
        if effect == "echo":
            for copy in (2, 1):
                d.text(
                    single,
                    0.48 + 0.005 * copy,
                    y - 0.047 * copy - 0.015 * enter,
                    width,
                    0.124,
                    face,
                    ac,
                    a=0.24 * a / copy,
                    edge=True,
                )
        if effect == "flash" and f < 6:
            for side in (-1, 1):
                d.text(
                    single,
                    0.48 + side * 0.028 * (1 - enter),
                    y,
                    width,
                    0.131,
                    face,
                    ac,
                    a=0.32 * (1 - enter),
                    edge=True,
                )
        rise = 0.042 * (1 - enter) ** 2 if effect == "lift" else 0
        d.text(
            single,
            0.48,
            y + rise,
            width,
            0.131,
            face,
            accent,
            a=a,
            z=1 + 0.025 * beat,
            shine=u(f / 13) if effect == "flash" else 0,
        )
        return
    if cue.get("fx") == "dust":
        dust(d, single, 0.49, y, min(0.76, 0.115 * n), 0.11, f, left, a, cue.get("accent", False))
        return
    if cue.get("fx") in ("shine", "stamp", "reveal"):
        style = cue["fx"]
        chosen = cue.get("font", latin if eng else han)
        z = (
            1 + 0.06 * beat + 0.21 * math.exp(-0.23 * f) * math.sin(0.51 * f)
            if style == "stamp"
            else 1 + 0.017 * beat
        )
        ink = cue.get("ink", "chalk" if key == "smoke" else "pearl")
        d.text(
            single,
            0.49,
            y + (0.026 if style == "stamp" else 0.01) * (1 - enter),
            min(0.78, max(0.37, n * 0.135)),
            0.164,
            chosen,
            ink,
            3 if style == "stamp" else 0,
            a,
            z,
            swipe=ease((f + 2) / 8) if style == "reveal" else None,
            shine=u((f + 1) / min(22, dur)) if style == "shine" else 0,
        )
        return
    if key == "ivory":
        ww = min(0.78, 0.093 * n)
        text(
            d,
            single,
            0.49,
            0.714 + 0.012 * (1 - enter),
            ww,
            0.093 if eng else min(0.089, 0.85 * ww / n),
            "italic" if eng else "han",
            "#24251d",
            a,
            1 + 0.008 * beat,
            spc=5,
            shadow=False,
        )
        if code:
            emoji(d, code, 0.514 + ww * 0.5, 0.666, 0.081, ease((f + 1) / 5), a)
        return
    if key == "text" and cue.get("bubble"):
        bubble(d, single, y, f, enter, a, code, cue.get("right", False))
        return
    # Subject-specific rhythm. Keep the original footage at native speed.
    quiet = key in ("smoke", "letter", "train", "ivory", "skyline")
    z = 1 + (0.008 if quiet else 0.026) * beat
    if key in ("cab", "alley", "day", "horse", "scarlet"):
        z += 0.067 * math.exp(-f * 0.31) * math.sin((f + 1) * 0.68)
    move = (1 - enter) * (0.012 if quiet else 0.027)
    x = 0.488
    if key == "train" and "echo" in cue:
        j = int(cue["echo"]) % 4
        if j == 3:
            text(d, single, 0.496, y, 0.46, 0.147, "han", white, a, z)
        else:
            for b in range(j + 1):
                text(
                    d,
                    single,
                    0.5,
                    y + (b - j * 0.5) * 0.058,
                    0.334,
                    0.094,
                    "han",
                    white if b == j else ac,
                    a if b == j else 0.25 / (j - b),
                    1,
                    spc=14,
                )
        return
    if key == "cab" and "|" in msg:
        s1, s2 = msg.split("|")
        text(
            d,
            s1,
            x - 0.027 * (1 - enter),
            y - 0.047,
            min(0.585, 0.096 * len(s1)),
            0.091,
            han,
            white,
            a,
        )
        text(d, s2, x + 0.031 * (1 - enter), y + 0.035, 0.486, 0.152, han, ac, a, z, rot=3)
        return
    if key in ["day", "horse"] and "|" in msg:
        l, r = msg.split("|")
        total = min(0.79, nwidth(l) * 0.094 + nwidth(r) * 0.12 + 0.017)
        rat = len(l) / (len(l) + len(r) * 1.23)
        lw = (total - 0.017) * rat
        rw = total - lw - 0.017
        text(d, l, x - total / 2 + lw / 2, y + move, lw, min(0.102, lw / len(l)), han, white, a)
        text(
            d, r, x + total / 2 - rw / 2, y - 0.004 + move, rw, min(0.145, rw / len(r)), han, ac, a, z
        )
        return
    if key == "letter" and "|" in msg:
        l, r = msg.split("|")
        text(
            d,
            l,
            0.483,
            y - 0.039,
            0.396 if eng else 0.394,
            0.082,
            "italic" if eng else han,
            white,
            a,
            z,
        )
        text(
            d,
            r,
            0.501,
            y + 0.04,
            min(0.57, 0.138 * nwidth(r)),
            0.162 if eng else 0.138,
            "script" if eng else han,
            ac,
            a,
            z,
            rot=4 if eng else 0,
        )
        return
    if key == "skyline" and cue.get("drop") and len(single) > 1:
        text(d, single[:-1], 0.43, y, 0.457, 0.107, "han", white, a, z)
        text(
            d,
            single[-1],
            0.747,
            y - 0.012 + 0.013 * ease((f + 1) / 10),
            0.143,
            0.151,
            "han",
            ac,
            a,
            1 + 0.026 * math.sin(0.137 * f),
        )
        return
    if key == "scarlet" and cue.get("script"):
        if " " in single and not single.isascii():
            text(d, single.rsplit(" ", 1)[0], 0.403, y, 0.446, 0.158, "script", ac, a, z, rot=6)
            text(d, single.rsplit(" ", 1)[1], 0.708, y, 0.102, 0.105, han, white, a, z)
        else:
            text(d, single, x, y, 0.573, 0.192, "script", ac, a, z, rot=6, swipe=ease((f + 2) / 6))
        if code:
            emoji(d, code, 0.756, y - 0.061, 0.097, ease((f + 2) / 6), a)
        return
    w = min(0.772, max(0.24, n * (0.115 if quiet else 0.128)))
    font = latin if eng else han
    h = min(0.128, w / max(1, n) * 0.94)
    angle = 0
    track = 0
    col = white
    if eng:
        w = min(0.78, max(0.298, n * 0.128))
        h = min(0.131, 1.46 / max(4, len(single)))
        if key == "letter":
            angle = 2
        if key == "skyline":
            col = ac
    if key == "smoke":
        w = min(0.727, 0.097 * n)
        h = min(0.092, 0.85 * w / n)
        track = 13
        if cue.get("accent"):
            col = ac
            h *= 1.15
            w *= 1.15
    if key == "alley":
        angle = 3 if cue["f"] % 2 else -2
        col = ac if "|" in msg or f + i < 15 else white
    if key == "cab" and len(single) <= 4:
        col = ac
        angle = 3
    if key == "train" and cue.get("accent"):
        col = ac
    if key == "horse" and f == i:
        col = ac
        h = 0.156
        w = 0.647
    if key in ("text", "day"):
        x = 0.091 + w / 2 + 0.027 * (1 - enter)
    if code and x + w * 0.5 > 0.778:
        w = min(0.68, w)
        x = 0.438
    text(d, single, x, y + move, w, h, font, col, a, z, angle, track)
    if code:
        emoji(d, code, x + 0.5 * w + 0.068, y - 0.019, 0.096, ease((f + 2) / 6), a)
    if key == "day" and cue.get("rule"):
        rule(d, x, y + 0.044, w, ac, ease((f + 1) / 7), 0.006, a)
    if key == "letter" and cue.get("rule"):
        rule(d, x, y + 0.056, w, ac, ease((f + 1) / 12), 0.003, a)


def render(path, dest, w, cache=None, mode="movie", overwrite=False):
    from mastering import prepare

    t = time.time()
    c = json.loads(path.read_text())
    h = w * 16 // 9
    if w <= 0 or w % 18:
        raise ValueError("Width must be divisible by 18")
    cuts = c["shots"]
    lyrics = c["lyrics"]
    N = c["frames"]
    key = c["look"]
    for series in [cuts, lyrics]:
        times = [item["f"] for item in series] + [N]
        if times[0] != 0 or not all(a < b for a, b in zip(times, times[1:])):
            raise ValueError("Invalid edit points")
    clean = c.get("clean", False)
    for shot in [*cuts, c["cover"]]:
        if clean and shot.get("fill", 1) != 1:
            raise ValueError("clean needs a full-height source. Set fill to 1.")
        if not (
            0 <= shot.get("top", 0) < shot.get("bottom", 1) <= 1
            and 0 < shot.get("fill", 1) <= 1
            and 0 <= shot["center"] <= 1
            and 0 <= shot.get("endcenter", 0) <= 1
            and shot.get("exposure", 1) > 0
            and shot["start"] >= 0
        ):
            raise ValueError(f"Invalid shot framing {shot}")
    for layer in ("photos", "marks"):
        for event in c.get(layer, []):
            start, end, name, x, y, size = event
            if not (0 <= start < end <= N and 0 <= x <= 1 and 0 <= y <= 1 and 0 < size <= 1):
                raise ValueError(event)
            if layer == "photos" and name not in BUILTIN:
                asset = (path.parent / name).resolve()
                if not asset.is_file() or asset.suffix.lower() != ".png":
                    raise ValueError(f"Check transparent PNG {name}")
                event[2] = str(asset)
            if layer == "marks" and name not in MARKS and name not in ("toyota", "wechat"):
                raise ValueError(name)
    for index, cue in enumerate(lyrics):
        if cue.get("fx") == "lustre":
            end = lyrics[index + 1]["f"] if index + 1 < len(lyrics) else N
            hit = cue.get("hit", 0)
            if not isinstance(hit, int) or not 0 <= hit < end - cue["f"]:
                raise ValueError(f"Accent outside the lyric interval {cue}")
            if cue.get("lead_font", "han") not in F:
                raise ValueError(cue)
        if cue.get("font", "han") not in F:
            raise ValueError(cue)
        if "|" in cue["text"] and (
            cue["text"].count("|") != 1 or not all(x.strip() for x in cue["text"].split("|"))
        ):
            raise ValueError("Use two non-empty text spans")
    stem = c["id"] + " " + c["title"]
    if Path(stem).name != stem:
        raise ValueError(stem)
    movie = dest / "01 视频" / (stem + ".mp4")
    jpg = dest / "02 竖屏封面" / (stem + ".jpg")
    for dst in [movie, jpg] if mode == "movie" else [jpg]:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and not overwrite:
            raise FileExistsError(dst)
    s = c["cover"]
    bg = list(footage(path.parent, s, 1, w, h, key))[0]
    frame = plate(bg, s, h, key, True, clean)
    d = Design(frame, 0, clean=clean)
    poster(d, c)
    frame.save(jpg, quality=96, subsampling=0)
    if mode == "cover":
        return
    if cache:
        audio = cache / (path.stem + ".m4a")
        stats = json.loads(audio.with_suffix(".json").read_text())
    else:
        tmp = dest.parent / (dest.name + "-audio")
        tmp.mkdir(exist_ok=True, parents=True)
        audio, stats = prepare(path, tmp)
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-y",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-framerate",
        "30",
        "-i",
        "-",
        "-i",
        str(audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-maxrate",
        "11500k",
        "-bufsize",
        "23000k",
        "-movflags",
        "+faststart",
        "-c:a",
        "copy",
        "-metadata",
        "title=" + c["title"],
        "-metadata",
        "artist=" + c["artist"],
        str(movie),
    ]
    with sp.Popen(args, stdin=sp.PIPE) as enc:
        k = 0
        for n, s in enumerate(cuts):
            span = (cuts[n + 1]["f"] if n + 1 < len(cuts) else N) - s["f"]
            for j, bg in enumerate(footage(path.parent, s, span, w, h, key)):
                i = s["f"] + j
                if k + 1 < len(lyrics) and i >= lyrics[k + 1]["f"]:
                    k += 1
                dur = (lyrics[k + 1]["f"] if k + 1 < len(lyrics) else N) - lyrics[k]["f"]
                beat = max(
                    (math.exp((b - i) * 0.26) for b in stats["beats"] if 0 <= i - b < 13), default=0
                )
                frame = plate(bg, s, h, key, False, clean)
                # Use alpha only across the glyphs, never distort the artist plate.
                d = Design(frame, i, clean=clean)
                accent = STYLES[key][0]
                wordmarks(d, c.get("marks", []), accent, beat, quiet=key == "smoke")
                for start, end, name, x, y, size in c.get("photos", []):
                    composite(
                        d, name, start, end, x, y, size, "#ff8b2e" if name == "sour" else accent, beat
                    )
                lyric(d, c, i, lyrics[k], dur, beat)
                enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Encoder failed")
    print("Done", stem, round(time.time() - t, 1), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("edit", type=Path, nargs="+")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--covers-only", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    for p in a.edit:
        render(p, a.out, a.width, a.cache, "cover" if a.covers_only else "movie", a.overwrite)
