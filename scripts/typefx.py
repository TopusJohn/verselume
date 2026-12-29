"""Kinetic typography for a 30 fps music edit. Type geometry lives in screen-width units."""

from functools import lru_cache
from math import sin, cos, pi, exp
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np
from render import FONT, LATIN, RES

FACES = {
    "han": FONT,
    "wide": LATIN,
    "italic": LATIN.with_name("Times New Roman Italic.ttf"),
    "slab": LATIN.with_name("Impact.ttf"),
    "script": LATIN.with_name("Brush Script.ttf"),
    "mono": LATIN.with_name("Courier New Bold.ttf"),
}
PAL = {
    "w": "#fffefa",
    "r": "#ff1b28",
    "b": "#1f46ff",
    "p": "#ff0a70",
    "y": "#ffea32",
    "i": "#ffe777",
    "c": "#95ebff",
    "g": "#92ffdd",
    "v": "#d9a5ff",
}


def col(c):
    return PAL.get(c, c)


def u(x):
    return max(0, min(1, x))


def ease(x):
    return 1 - (1 - u(x)) ** 3


def between(i, a, b):
    return u((i - a) / max(1, b - a))


def resize(im, w, h=None, mode=RES.BICUBIC):
    return im.resize(
        (max(1, round(w)), max(1, round(im.height * w / im.width if h is None else h))), mode
    )


def tint(mask, c):
    i = Image.new("RGBA", mask.size, col(c))
    i.putalpha(mask)
    return i


def blur_x(im, r):
    if r < 0.7:
        return im
    # Horizontal finite exposure, including coverage, in premultiplied alpha.
    pad = int(2 * r)
    a = Image.new("RGBA", (im.width + pad * 2, im.height))
    a.paste(im, (pad, 0))
    sm = a.convert("RGBa")
    w, h = sm.size
    sm = sm.resize((max(4, round(w / r * 1.2)), h), RES.BOX).filter(ImageFilter.GaussianBlur(0.95))
    return sm.resize((w, h), RES.BILINEAR).convert("RGBA")


def place(bg, im, x, y, z=1, rot=0, alpha=1, blur=0, zy=None):
    if z <= 0 or alpha <= 0.001:
        return
    if abs(z - 1) > 0.001 or zy is not None:
        im = resize(im, im.width * z, im.height * (zy if zy is not None else z))
    if abs(rot) > 0.04:
        im = im.rotate(rot, RES.BICUBIC, expand=True)
    if blur > 0.6:
        im = blur_x(im, blur)
    m = im.getchannel("A")
    if alpha < 1:
        m = m.point(lambda a: int(a * alpha))
    loc = (round(x - im.width / 2), round(y - im.height / 2))
    if bg.mode == "RGBA":
        if alpha < 1:
            im = im.copy()
            im.putalpha(m)
        bg.alpha_composite(im, loc)
    else:
        bg.paste(im, loc, m)


@lru_cache(15)
def getfont(face):
    p = FACES.get(face, Path(face))
    return ImageFont.truetype(str(p if p.is_file() else FONT), 224)


@lru_cache(256)
def glyph(t, face):
    f = getfont(face)
    sw = {
        "han": 4 if any(k in t for k in "重简需哪意窗猜") else 5,
        "wide": 3,
        "italic": 2,
        "slab": 2,
        "script": 2,
    }.get(face, 0)
    x0, y0, x1, y1 = f.getbbox(t, stroke_width=sw)
    a = Image.new("L", (x1 - x0 + 6, y1 - y0 + 6))
    ImageDraw.Draw(a).text((3 - x0, 3 - y0), t, font=f, fill=255, stroke_width=sw)
    return a.crop(a.getbbox())


@lru_cache(210)
def typecard(text, w, h, face, colors, outline="", halo="", depth=1):
    if not face:
        face = "han" if any(ord(k) > 12000 for k in text) else "wide"
    runs = []
    for j, s in enumerate(text.split("|")):
        runs.append((glyph(s.strip(), face), colors[min(len(colors) - 1, j)]))
    width = sum(m.width for m, c in runs) + max(0, len(runs) - 1) * 6
    height = max(m.height for m, c in runs)
    flat = Image.new("RGBA", (width, height))
    x = 0
    for m, c in runs:
        flat.alpha_composite(tint(m, c), (x, (height - m.height) // 2))
        x += m.width + 6
    if not h:
        h = round(w * height / width * 0.88)
    if face == "han":
        h = round(h * 0.958)
    pad = round(h * 0.56) + 6
    ink = Image.new("RGBA", (w + 2 * pad, h + 2 * pad))
    ink.alpha_composite(resize(flat, w, h, RES.LANCZOS), (pad, pad))
    mask = ink.getchannel("A")
    a = Image.new("RGBA", ink.size)
    if outline:
        stroke = max(1, round(w * 0.0037))
        line = ImageChops.subtract(
            mask.filter(ImageFilter.MaxFilter(2 * stroke + 1)),
            mask.filter(ImageFilter.MinFilter(3)) if w >= 320 else mask,
        )
        a.alpha_composite(tint(line.filter(ImageFilter.GaussianBlur(stroke * 1.4)), outline))
        a.alpha_composite(tint(line, outline))
        return a
    d = max(1, round(h * 0.086 * depth))
    shadow = mask.filter(ImageFilter.GaussianBlur(d * 1.16)).point(lambda v: min(247, int(v * 1.85)))
    a.alpha_composite(tint(shadow, "#05040b"), (d // 2, d * 2))
    if halo:
        a.alpha_composite(
            tint(
                mask.filter(ImageFilter.GaussianBlur(h * 0.18)).point(lambda j: round(j * 0.65)), halo
            )
        )
    rim = mask.filter(ImageFilter.MaxFilter(3))
    for dy in (d, round(0.48 * d), 0):
        a.alpha_composite(tint(rim, "#0a0610"), (dy // 3, dy))
    a.alpha_composite(ink)
    return a


def reveal(label, t, flip=False):
    if t >= 1:
        return label
    out = label.copy()
    a = np.asarray(label.getchannel("A"))
    xx = np.linspace(0, 1, a.shape[1])
    m = np.clip((t - xx) * 35, 0, 1)
    if flip:
        m = m[::-1]
    out.putalpha(Image.fromarray((a * m[None, :]).astype("uint8")))
    return out


def type_layer(bg, i, e):
    W, H = bg.size
    start, stop = e["f"], e["to"]
    t = i - start
    left = stop - i
    span = stop - start
    f = t / span
    fx = e.get("fx", "push")
    face = e.get("font", "")
    x = e.get("x", 0.5)
    y = e.get("y", 0.501)
    a = 1
    z = 1
    r = e.get("angle", 0)
    dx = 0
    dy = 0
    motion = 0
    w = round(e["w"] * W)
    h = round(e["h"] * W)
    c = tuple(e.get("colors", "w"))
    p = ease((t + 0.35) / e.get("intro", 4))
    q = ease((left - 0.25) / e.get("out", 3))
    if fx in ("push", "punch", "echo", "stack", "red", "typeout", "ripple", "roll", "recoil"):
        z = (0.94 + 0.06 * p) + 0.019 * sin(f * pi)
        a = (0.55 + 0.45 * p) * (0.6 + 0.4 * q)
        motion = 0.05 * (1 - p)
        if fx == "punch":
            z = 1 + 0.21 * (1 - p) + 0.065 * exp(-t / 5) * sin(t * 0.53)
            r += 3.4 * (1 - p) + sin(f * pi) * 1.1
        if fx == "push":
            dx = (1 - p) * 0.063
        if fx == "recoil":
            z += 0.10 * (1 - p)
            r += sin(f * pi) * 1.4
        if fx == "typeout":
            a *= 1 - (1 - e.get("residual", 0.23)) * between(
                i, e["swap"], e["swap"] + e.get("fade", 13)
            )
        if fx == "stack":
            r += 11 - 5.7 * f + sin(f * pi) * 1.5
            z *= 0.95 + 0.12 * f
            a *= u(left / 10)
            motion += 0.019 * (1 - q) + 0.016 * between(i, stop - 12, stop - 3)
        if fx == "echo":
            r += 5.4 * cos(pi * (f - 0.05))
            a *= u((t + 1) / 7) * u(left / 10)
            z *= 0.91 + 0.135 * ease(f * 2)
            motion += 0.048 * (1 - q)
        if fx == "roll":
            r += 5 * sin(f * pi - 0.58)
        if fx == "red":
            z += 0.11 * (1 - p)
    if fx == "hold":
        motion = 0.042 * (1 - p)
        a = u((t + 0.5) / 6)
        if e.get("twoStep"):
            a = between(t, -1, 3) * 0.24 + 0.76 * between(t, 6, 12)
    if fx == "overlay":
        p = between(i, start - 1, start + e.get("intro", 5))
        a = sin(p * pi / 2) * u(left / 5)
        z = (0.72 + 0.28 * ease(p)) + 0.08 * sin(pi * p) + 0.057 * f
        motion = 0.018 * (1 - p) + 0.02 * (1 - q)
        r += 1.8 * sin(pi * f)
    if fx == "smash":
        z = 0.81 + 0.19 * p + 0.066 * f + 0.068 * between(i, stop - 9, stop)
        a = u((t + 1) / 2.3) * u(left / 7)
        motion = 0.032 * (1 - p) + 0.073 * (1 - q)
        r += 3.9 * f - 1.2
    if fx == "wipe":
        z = 1 + 0.018 * f
        r += 1.3 * sin(f * pi)
        a = u(left / 4)
    if fx == "ghost":
        a = e.get("opacity", 0.78) * u((t + 0.8) / 7) * u(left / 9)
        dx = sin(f * 4) * 0.014
        dy = cos(f * 4) * 0.009
        z = 0.89 + 0.14 * ease(f * 2)
    if fx != "ghost":
        a *= e.get("opacity", 1)
    if e.get("softIn"):
        a *= 0.16 + 0.84 * between(t, 0, e["softIn"])
    if "dim" in e:
        a *= 1 - e["dim"][2] * between(i, e["dim"][0], e["dim"][1])
    if "back" in e:
        a = max(a, 0.93 * between(i, e["back"], e["back"] + 4) * u(left / 3))
    if e.get("delay"):
        a *= 0.25 + 0.75 * between(t, 1, e["delay"])
    if e.get("tail"):
        a *= u(left / e["tail"])
    lay = typecard(
        e["text"], w, h, face, c, e.get("outline", ""), e.get("halo", ""), e.get("depth", 1)
    )
    if e.get("sheen"):
        # Travel within the colored lettering only. Preserve the stroke and shadow.
        rgba = np.array(lay)
        bright = rgba[:, :, :3].max(axis=2) > 136
        xpos = (np.arange(lay.width)[None, :] + np.arange(lay.height)[:, None] * 0.38) / lay.width
        dist = xpos - (f * 1.55 - 0.18)
        highlight = (
            np.exp(-((dist / 0.07) ** 2)) * 0.23 + np.exp(-((dist / 0.014) ** 2)) * 0.18
        ) * bright
        rgb = rgba[:, :, :3]
        rgb[:] = (rgb + (255 - rgb) * highlight[:, :, None]).astype("uint8")
        lay = Image.fromarray(rgba)
    if fx == "wipe":
        progress = between(i, start - 1, start + e.get("intro", 12))
        lay = reveal(lay, 0.055 + 0.96 * progress)
        if e.get("erase"):
            cut = between(i, stop - e["erase"], stop)
            if cut > 0:
                lay = reveal(lay, 1 - cut, True)
    if fx == "ripple":
        # One crest passes from left to right through the actual letterforms.
        X = np.arange(lay.width)
        dist = (X / lay.width - f * 0.94 - 0.03) / 0.108
        wave = np.exp(-dist * dist) * 0.21 * h
        sy = np.rint(wave * np.sin(pi * f)).astype(int)
        v = np.asarray(lay)
        lay = Image.fromarray(
            v[(np.arange(lay.height)[:, None] + sy[None, :]) % lay.height, X[None, :]]
        )
    if e.get("velocity"):
        motion = max(
            motion, e["velocity"][0] * u((i - e["velocity"][1]) / max(1, stop - e["velocity"][1]))
        )
    if e.get("stretch"):
        z *= 1 + e["stretch"] * f
    if fx in ("stack", "echo") and left < 8:
        z *= 1 + (8 - left) * 0.023
    if fx == "red" and left <= 3:
        motion += 0.029 * (4 - left) / 3
    safe = 0.953
    z = min(z, safe * W / w) if a > 0.64 and fx != "ghost" else z
    place(bg, lay, (x + dx) * W, (y + dy) * H, z, r, a, motion * W)
