"""Texture atlas and animated particle passes for vertical lyric videos."""

from typefx import *
import random
from neon import sprite

NAMES = (
    "stop drop water cloud phone text ask pin gauge chain star gem mic butterfly dice heart".split()
)


@lru_cache(1)
def atlas():
    return Image.open(FONT.with_name("objects.png")).convert("RGBA")


@lru_cache(20)
def tile(name):
    idx = NAMES.index(name)
    r, c = divmod(idx, 4)
    x0 = round(c * 313.5)
    y0 = round(r * 313.5)
    a = atlas().crop((x0, y0, x0 + 313, y0 + 313))
    m = a.getchannel("A").point(lambda j: 0 if j < 19 else min(255, round(j * 1.036)))
    if name in ("star", "chain", "gem"):
        d = ImageDraw.Draw(m)
        if name == "star":
            d.rectangle((0, 0, 10, 312), 0)
            d.rectangle((297, 0, 312, 312), 0)
        if name == "chain":
            d.rectangle((0, 0, 312, 18), 0)
    a.putalpha(m)
    return a


@lru_cache(96)
def build(name, glow, half=""):
    size = 423
    obj = tile(name)
    if half:
        x, y = np.meshgrid(np.arange(313), np.arange(313))
        edge = 158 + np.interp(y, [0, 88, 129, 172, 208, 249, 312], [1, -2, -19, 14, -5, 10, -2])
        if name == "chain":
            edge = 158 + 0.50 * (y - 159)
        raw = np.array(obj)
        raw[:, :, 3][x > edge if half == "L" else x <= edge] = 0
        obj = Image.fromarray(raw)
    base = Image.new("RGBA", (size, size))
    m = Image.new("L", (size, size))
    m.paste(obj.getchannel("A"), (55, 55))
    base.alpha_composite(
        tint(m.filter(ImageFilter.GaussianBlur(10)).point(lambda i: round(0.76 * i)), "#02051a"),
        (1, 11),
    )
    if glow:
        for b, k in [(24, 0.91), (8, 0.78)]:
            mask = m.filter(ImageFilter.GaussianBlur(b)).point(lambda i: round(k * i))
            base.alpha_composite(tint(mask, glow))
    base.alpha_composite(obj, (55, 55))
    return base


@lru_cache(16)
def flare(color):
    # Plus-shaped diffraction with a narrow hot core and a broad color fringe.
    x, y = np.mgrid[-70:71, -70:71] / 70
    rr = x * x + y * y
    m = np.exp(-6 * rr) * 0.36 + np.exp(-18 * rr) * 0.75
    base = tint(Image.fromarray((np.clip(m, 0, 1) * 244).astype("uint8")), color)
    star = np.exp(-np.abs(x) * (25 + 160 * abs(y)) - y * y * 3.5) + np.exp(
        -np.abs(y) * (25 + 160 * abs(x)) - x * x * 3.5
    )
    hot = Image.fromarray((np.minimum(1, star * 2.3 + np.exp(-rr * 100)) * 255).astype("uint8"))
    base.alpha_composite(tint(hot, "w"))
    return base


@lru_cache(6)
def band(color):
    y, x = np.mgrid[-30:30, -238:238]
    m = np.exp(-np.abs(y) / 4 - x * x / 9000) * 0.84 + np.exp(-y * y / 1.8 - x * x / 22000) * 0.92
    return tint(Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")), color)


def phone(bg, raw, t, message):
    a = raw.copy()
    x, y = 55, 55
    # A second live view inside the handset with an overscan crop.
    src = bg.resize((114, 202), RES.LANCZOS).crop((2, 0, 112, 201))
    src = src.resize((107, 216), RES.BILINEAR)
    mask = Image.new("L", src.size)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, 106, 215), radius=13, fill=255)
    d.rounded_rectangle((29, -9, 77, 6), radius=6, fill=0)
    a.paste(src, (x + 113, y + 25), mask)
    if t >= 15 and message:
        p = ease((t - 14) / 4)
        notice = Image.new("RGBA", (106, 32))
        d = ImageDraw.Draw(notice)
        d.rounded_rectangle((1, 1, 104, 30), radius=8, fill="#fcfcfff6")
        d.rounded_rectangle((6, 7, 24, 25), radius=5, fill="#28c850")
        d.ellipse((8, 10, 21, 20), fill="#ffffff")
        d.polygon([(9, 17), (9, 22), (14, 18)], fill="#ffffff")
        d.text((29, 6), message[:5], font=ImageFont.truetype(str(FONT), 14), fill="#131321")
        a.alpha_composite(notice, (x + 114, y + round(39 - 15 * (1 - p))))
    return a


def overlay(bg, i, e, original=False):
    W, H = bg.size
    name = e["name"]
    t = i - e["f"]
    left = e["to"] - i
    span = left + t
    frac = t / span
    p = ease((t + 0.55) / e.get("intro", 5))
    exitp = ease((left - 0.55) / e.get("out", 5))
    a = (0.56 + 0.44 * p) * u(left / 3) * e.get("alpha", 1)
    z = (0.54 + 0.46 * p + 0.096 * exp(-t / 7) * sin(0.57 * t)) * (0.68 + 0.32 * exitp)
    rot = e.get("a", 0) + e.get("spin", 0) * frac + 5 * sin(frac * pi * 2) - 11 * (1 - p)
    x = e["x"]
    y = e["y"]
    w = e["w"]
    fx = e.get("fx", "float")
    x += e.get("dx", 0) * frac
    y += e.get("dy", 0) * frac
    if fx == "float":
        y += sin(frac * 2 * pi) * 0.009 + 0.027 * (1 - p)
        z *= 1 + 0.042 * sin(3 * pi * frac)
    elif fx == "rain":
        x += 0.015 * sin(frac * 4)
        y += 0.105 * frac**1.92 - 0.027 * (1 - p)
    elif fx == "drop":
        y += 0.042 * frac**1.7
        z *= 0.84 + 0.2 * frac
    elif fx == "ring":
        x += 0.011 * sin(t * 0.28)
        rot = 360 * frac * 0.17 - 20
        z *= 1 + 0.034 * sin(t * 0.36)
        z *= 1 + 0.45 * (1 - exitp)
    elif fx == "swing":
        rot += 28 * exp(-t * 0.06) * sin(t * 0.38)
        x += 0.062 * (1 - p)
        y += 0.018 * sin(t * 0.26)
    elif fx == "throw":
        y += 0.16 * (frac - 0.53) ** 2
        x += 0.05 * sin(frac * pi)
    elif fx == "fall":
        y += 0.22 * frac**1.5
    elif fx == "buzz":
        amp = exp(-0.19 * abs(t - 17))
        x += amp * 0.014 * sin(t * 2)
        rot += amp * 9 * sin(t * 1.93)
    elif fx == "pop":
        z *= 1 + 0.1 * sin(frac * 4)
        a *= u((t + 1) / 4)
    if name == "phone":
        p = ease((t + 0.5) / 10)
        y += 0.365 * (1 - p) + 0.34 * (1 - ease((left - 0.4) / 9))
        rot = 2.6 * sin(t * 0.24) - 4 + 7 * exp(-0.20 * abs(t - 17)) * sin(t * 1.84)
        z = 1
    if name == "glint":
        a *= sin(pi * frac) ** 0.5
        place(bg, flare(e.get("glow", "c")), W * x, H * y, w * W / 141 * z, rot, a)
        return
    if name == "beam":
        a *= sin(pi * frac) ** 0.5
        place(bg, band(e.get("glow", "c")), W * x, H * y, w * W / 476 * z, rot, a)
        return
    if name.startswith("line/"):
        ink = sprite(name[5:], col(e["glow"]), max(1, round(16 * min(1, (t + 1) / 5))))
        place(bg, ink, W * x, H * y, w * W / ink.width * z, rot, a)
        return
    if fx == "snap":
        prog = ease((t - 18) / 12)
        for label, sign in [("L", -1), ("R", 1)]:
            tex = build(name, e.get("glow"), label)
            dist = w * (prog * 0.25 - 0.055)
            place(
                bg,
                tex,
                W * (x + sign * dist),
                H * y - W * sign * dist * 0.52,
                w * W / 313 * z,
                rot - sign * prog * 15,
                a,
            )
        return
    if name == "heart" and fx == "split":
        k = between(t, 10, span - 3) ** 1.56
        for label, sign in [("L", -1), ("R", 1)]:
            tex = build(name, e.get("glow"), label)
            place(
                bg,
                tex,
                W * (x + sign * k * w * 0.14),
                H * (y + k * 0.046),
                w * W / 313 * z,
                rot - sign * k * 20,
                a,
            )
        return
    tex = build(name, e.get("glow"))
    if name == "phone":
        tex = phone(bg, tex, t, e.get("message", ""))
    if name == "gauge":
        tex = tex.copy()
        needle = Image.new("RGBA", tex.size)
        d = ImageDraw.Draw(needle)
        center = (210, 211)
        a0 = -0.66
        a1 = -2.78 + (2.80 * ease(t / 16)) + 0.15 * sin(t * 0.43)

        # Black out the fixed needle inside the dial, then turn it through the beat.
        def pt(theta, L):
            return (center[0] + L * cos(theta), center[1] + L * sin(theta))

        d.line((pt(a0, 12), pt(a0, 104)), fill="#17131a", width=19)
        d.polygon([pt(a1 + pi / 2, 6), pt(a1, 113), pt(a1 - pi / 2, 6)], fill="#ff3045")
        d.line((pt(a1, 13), pt(a1, 105)), fill="#fff3ba", width=2)
        d.ellipse((199, 200, 221, 222), fill="#08060b", outline="#dadce2", width=3)
        tex.alpha_composite(needle)
    if fx == "flight":
        x += 0.04 * sin(t * 0.137)
        y += 0.046 * sin(t * 0.148)
        rot += 15 * cos(t * 0.164)
        p0, z0 = sin(t * 0.57), w * W / 313 * z
        place(bg, tex, W * x, H * y, z0 * (0.45 + 0.55 * abs(p0)), rot, a, zy=z0)
    else:
        place(bg, tex, W * x, H * y, w * W / 313 * z, rot, a)
    if e.get("spark"):
        h = ((t - 2) % 21) / 20
        if h < 0.54:
            k = sin(h / 0.54 * pi)
            place(
                bg,
                flare(e["glow"]),
                W * (x + w * (0.18 + 0.14 * h)),
                H * y - W * (w * 0.28 + 0.02 * h),
                W * w * (0.29 + 0.39 * k) / 141,
                26 * h,
                k * 0.97,
            )


@lru_cache(1)
def sprinkle():
    rng = random.Random(98)
    return [[rng.random() for _ in range(8)] for n in range(112)]


def rainfield(frame, i, spec):
    W, H = frame.size
    a, b = spec["f"], spec["to"]
    name = spec["kind"]
    f = (i - a) / (b - a)
    k = min(1, (i - a + 0.5) / 5, (b - i) / 6)
    layers = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layers)
    for index, (x, y, v, theta, shine, size, amp, ofs) in enumerate(sprinkle()[: spec.get("n", 50)]):
        r = W * (0.001 + size * 0.0035)
        alpha = int(k * (0.38 + 0.62 * shine) * 194)
        if name == "rain":
            y = (y + f * (0.66 + v * 1.4)) % 1
            x = (x - f * 0.21) % 1
            d.line(
                (x * W, y * H, x * W - 5 * W / 720, y * H + (0.007 + v * 0.024) * H),
                fill=(192, 222, 255, alpha // 2),
                width=max(1, round(r * 0.58)),
            )
        elif name == "bubble":
            y = (y - f * (0.25 + v * 0.85)) % 1
            x += 0.043 * sin(theta * 12 + f * 5)
            if 0.42 < y < 0.58:
                continue
            r *= 1.4 + size**4 * 4.5
            d.ellipse(
                (x * W - r, y * H - r, x * W + r, y * H + r),
                fill=(115, 172, 222, alpha // 7),
                outline=(171, 230, 255, alpha // 2),
                width=max(1, round(r * 0.085)),
            )
            d.arc(
                (x * W - r * 0.76, y * H - r * 0.77, x * W + r * 0.72, y * H + r * 0.8),
                198,
                266,
                fill=(245, 253, 255, alpha),
                width=max(1, round(r * 0.17)),
            )
        elif name == "warp":
            stretch = 1 + f * f * (2 + v * 2)
            x = (x - 0.5) * stretch + 0.5
            y = (y - 0.5) * stretch + 0.5
            if 0.44 < y < 0.57:
                continue
            d.line(
                (W * x, H * y, W * (x + (x - 0.5) * f * 0.18), H * (y + (y - 0.5) * f * 0.18)),
                fill=(238, 214, 255, alpha),
                width=max(1, round(r * 0.55)),
            )
        elif name == "flare":
            p = (i - a - ofs * 6) / (b - a)
            if p < 0:
                continue
            rad = (0.13 + 0.34 * ease(p)) * (0.32 + 0.89 * v)
            x = spec.get("x", 0.5) + rad * cos(theta * 2 * pi)
            y = spec.get("y", 0.5) + rad * sin(theta * 2 * pi) * W / H + 0.095 * p * p
            if 0.454 < y < 0.55:
                continue
            d.ellipse(
                (x * W - r, y * H - r, x * W + r, y * H + r),
                fill=(255, 205 + int(45 * amp), 130 + int(120 * shine), round(alpha * (1 - p))),
            )
        elif name == "spark":
            y = (y - f * (0.04 + 0.02 * v)) % 1
            x += (0.017 + theta * 0.026) * sin(5 * f)
            q = 0.56 + 0.44 * sin(2 * pi * (ofs + f * (1 + amp)))
            alpha = int(alpha * q)
            d.ellipse((x * W - r, y * H - r, x * W + r, y * H + r), fill=(231, 241, 255, alpha))
            if size > 0.84 and index % 3 == 1:
                gl = resize(flare("c"), r * 18)
                layers.alpha_composite(
                    gl, (round(x * W - gl.width / 2), round(y * H - gl.height / 2))
                )
    frame.paste(layers, (0, 0), layers)
