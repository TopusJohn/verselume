from pathlib import Path
from typefx import FONT, LATIN, place, RES, resize, tint, ease, between, blur_x, u, reveal
from objectfx import flare, band, build
from functools import lru_cache
from PIL import Image, ImageFont, ImageDraw, ImageFilter, ImageColor, ImageChops
import numpy as np
from math import pi, exp, sin, cos
from scipy.ndimage import distance_transform_edt, gaussian_filter

F = {
    "brush": (str(FONT.parent / "fonts" / "mashanzheng_MaShanZheng-Regular.ttf"), 0, 1),
    "narrow": (
        str(FONT.parent / "fonts" / "zcoolqingkehuangyou_ZCOOLQingKeHuangYou-Regular.ttf"),
        0,
        1,
    ),
    "din": ("DIN Condensed Bold.ttf", 0, 1),
    "script": ("SignPainter.ttc", 1, 1),
    "cursive": ("SnellRoundhand.ttc", 1, 1),
    "serif": ("Baskerville.ttc", 3, 1),
    "didot": ("Didot.ttc", 1, 2),
    "thin": ("Arial Bold.ttf", 0, 0),
    "heavy": ("Impact.ttf", 0, 2),
    "block": ("Arial Black.ttf", 0, 1),
    "han": (str(FONT), 0, 2),
    "mono": ("Courier New Bold.ttf", 0, 0),
}


@lru_cache(24)
def face(n, size=210):
    fname, index, b = F[n]
    f = LATIN.with_name(fname) if not Path(fname).is_absolute() else Path(fname)
    if not f.is_file():
        f = FONT
        index = 0
    return ImageFont.truetype(str(f), size, index=index)


GRAD = {
    "crystal": "ffffff a9edff 77b8ed 376696 f5ffff 85deff 68a7e1 ffffff",
    "pearl": "ffffff e0effc fedfff 7a709a fffbff f1cdff b3d9fe fffeff",
    "rose": "fffdf8 ffa4c2 ff4e70 9a0c39 ffd3cb ff677e f82445 ffd5dd",
    "gold": "ffffea ffe595 ffc458 99461a fffcdf ffc64f ff902b fff3a1",
    "scarlet": "fff8bf ff774e fe3030 ad0922 fff2c2 ff5251 ff263c ff9d69",
}


def metalfill(key, mask, w, h):
    cols = np.array([ImageColor.getrgb("#" + c) for c in GRAD[key].split()], np.float32)
    # A rounded bevel along the actual glyph outline, with a moving reflection added when drawn.
    a = np.asarray(mask)
    dist = gaussian_filter(distance_transform_edt(a > 100).astype("f"), max(0.6, h * 0.006))
    dx, dy = np.gradient(dist)
    edge = np.exp(-dist / max(1, h * 0.021))
    y, x = np.ogrid[:h, :w]
    x = x / w
    y = y / h
    depth = np.clip(y + 0.052 * np.sin(11 * x - 1.8 * y) + 0.17 * edge * dx, 0, 1).astype("f")
    ramps = [0, 0.20, 0.37, 0.475, 0.515, 0.64, 0.86, 1]
    rgb = np.stack([np.interp(depth, ramps, col) for col in cols.T], axis=-1).astype("f")
    rgb += edge[:, :, None] * ((dx + 0.75 * dy) * 113 + 18)[:, :, None]
    rgb[dist <= 1.01] = [254, 248, 255]
    x = Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).convert("RGBA")
    x.putalpha(mask)
    return x


@lru_cache(175)
def label(text, w, h, font, color, outline=False, shadow=True, spacing=0, glow=None):
    f = face(font)
    thickness = F[font][2]
    if spacing == 0:
        a, b, c, d = f.getbbox(text, stroke_width=thickness)
        mask = Image.new("L", (c - a + 14, d - b + 14))
        ImageDraw.Draw(mask).text((7 - a, 7 - b), text, font=f, stroke_width=thickness, fill=255)
    else:
        mask = Image.new("L", (int(f.getlength(text) + max(0, spacing) * len(text)) + 300, 380))
        dr = ImageDraw.Draw(mask)
        tx = 32
        for a in text:
            dr.text((tx, 21), a, font=f, stroke_width=thickness, fill=255)
            tx += f.getlength(a) + spacing
    mask = mask.crop(mask.getbbox()).resize((w, h), RES.LANCZOS)
    pad = max(8, round(h * 0.25))
    card = Image.new("RGBA", (w + pad * 2, h + pad * 2))
    m = Image.new("L", card.size)
    m.paste(mask, (pad, pad))
    if outline:
        rad = max(1, min(4, int(h * 0.01)))
        m = ImageChops.subtract(
            m.filter(ImageFilter.MaxFilter(2 * rad + 1)), m.filter(ImageFilter.MinFilter(3))
        )
        card.alpha_composite(tint(m, color))
        return card
    if glow:
        # Build both lobes from the same mask, centered on the strokes.
        for radius, gain in ((0.102, 1.25), (0.025, 1.04)):
            light = m.filter(ImageFilter.GaussianBlur(max(0.7, h * radius)))
            card.alpha_composite(tint(light.point(lambda a: min(245, round(a * gain))), glow))
    elif shadow:
        sh = m.filter(ImageFilter.GaussianBlur(max(1.0, h * 0.053))).point(
            lambda n: min(233, int(n * 1.56))
        )
        card.alpha_composite(tint(sh, "#020615"), (0, round(h * 0.071)))
        if color in GRAD:
            b = tint(m, "#111123")
            for x in range(1, max(2, int(h * 0.023)), 2):
                card.alpha_composite(b, (x // 2, x))
    fill = metalfill(color, mask, w, h) if color in GRAD else tint(mask, color)
    card.alpha_composite(fill, (pad, pad))
    return card


def sheen(im, progress):
    if not 0 < progress < 1:
        return im
    w, h = im.size
    p = int((w + h * 0.65) * progress - 0.32 * h)
    l = max(0, p - int(h * 0.5))
    r = min(w, p + int(h * 0.55))
    if r <= l:
        return im
    x = np.arange(l, r)[None, :] + (np.arange(h)[:, None] - 0.5 * h) * 0.46
    v = (x - p) / max(1, h)
    glow = np.exp(-((v / 0.08) ** 2)) * 0.45 + np.exp(-((v / 0.018) ** 2)) * 0.38
    a = np.asarray(im.crop((l, 0, r, h))).copy()
    a[:, :, :3] = np.uint8(
        a[:, :, :3]
        + (255.0 - a[:, :, :3]) * glow[:, :, None] * (a[:, :, :3].max(2) > 133)[:, :, None]
    )
    out = im.copy()
    out.paste(Image.fromarray(a), (l, 0))
    return out


class Design:
    def __init__(self, canvas, i, *, clean=False):
        self.clean = clean
        self.c = canvas
        self.w, self.h = canvas.size
        self.i = i

    def put(self, obj, x, y, z=1, rot=0, a=1, blur=0, zy=None):
        place(self.c, obj, self.w * x, self.h * y, z, rot, u(a), blur * self.w, zy=zy)

    def text(
        self,
        word,
        x,
        y,
        w,
        h,
        f="han",
        c="#fffdf7",
        r=0,
        a=1,
        z=1,
        b=0,
        edge=False,
        shadow=True,
        tracking=0,
        swipe=None,
        shine=0,
        zy=None,
        glow=None,
    ):
        if a <= 0 or z < 0.002:
            return
        tex = label(
            word, max(2, round(self.w * w)), max(2, round(self.w * h)), f, c, edge,
            shadow and not self.clean, tracking, glow
        )
        if swipe is not None:
            tex = reveal(tex, u(swipe))
        if 0 < shine < 1:
            tex = sheen(tex, shine)
        self.put(tex, x, y, z, r, a, b, zy)

    def spark(self, x, y, size, angle=0, alpha=1, color="#aaddff"):
        self.put(flare(color), x, y, self.w * size / 141, angle, alpha)

    def ray(self, x, y, w, angle, alpha=1, color="#c7f9ff"):
        self.put(band(color), x, y, self.w * w / 476, angle, alpha)

    def path(self, pts, c="#b8edff", thickness=0.004, alpha=1, length=1, glow=True):
        if len(pts) < 2 or alpha <= 0:
            return
        points = [(round(x * self.w), round(y * self.h)) for x, y in pts[: int(u(length) * len(pts))]]
        if len(points) < 2:
            return
        xs, ys = zip(*points)
        pad = int(0.049 * self.w)
        x, y = min(xs) - pad, min(ys) - pad
        tw, th = max(xs) - x + pad, max(ys) - y + pad
        layer = Image.new("RGBA", (tw, th))
        m = Image.new("L", (tw, th))
        line = [(i - x, j - y) for i, j in points]
        d = ImageDraw.Draw(m)
        d.line(line, fill=int(255 * u(alpha)), width=max(1, round(self.w * thickness)), joint="curve")
        if glow:
            layer.alpha_composite(
                tint(
                    m.filter(ImageFilter.GaussianBlur(self.w * 0.007)).point(
                        lambda p: min(175, 4 * p)
                    ),
                    c,
                )
            )
        layer.alpha_composite(tint(m, c))
        if self.c.mode == "RGBA":
            self.c.alpha_composite(layer, (x, y))
        else:
            self.c.paste(layer, (x, y), layer)

    def obj(self, n, x, y, w, r=0, a=1, g="#93d9ff"):
        self.put(build(n, g), x, y, self.w * w / 313, r, a)

    def drawline(self, x, y, w, bend, progress, c="#fff7ab", a=1, d=0.011):
        pts = []
        for j in range(105):
            u0 = j / 104
            pts.append((x + w * (u0 - 0.5), y + bend * (u0 - 0.5) - d * sin(u0 * pi)))
        self.path(pts, c, 0.005, a, progress)
        if 0 < progress < 1:
            self.spark(*pts[int(104 * progress)], 0.107, progress * 80, a, c)
