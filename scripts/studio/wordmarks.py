"""Optional word-timed symbols, steel type and drift transitions. See references/verses.md."""

from pathlib import Path
from io import BytesIO
import resvg_py
from math import sin, cos, pi, exp
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageColor
import numpy as np
from letterpress import label, tint, ease, u, sheen, GRAD

GRAD["chalk"] = "f2f6f8 e5ecef d0dce3 b6c3ca c9d6dd e3eef1 b8c6d0 ebf2f6"
GRAD["mint"] = "eaffde c9ffae 92ff93 38a579 e5ffca 99ff84 6cffb5 ecfff9"
GRAD["honey"] = "fff6f1 fff4db ffcaa2 ee9a7a fff6ea ffe5ba ffc2a6 fff9f4"
# Stroked pictograms in a 100-unit square. Actual marks use the published SVG geometry.
paths = {
    "letter": "M9 25H91V76H9ZM11 26L50 57L89 26M10 75L37 48M90 75L63 48",
    "water": "M6 37Q17 25 28 37T50 37T72 37T94 37M6 52Q17 40 28 52T50 52T72 52T94 52M6 67Q17 55 28 67T50 67T72 67T94 67",
    "mill": "M5 83V40L28 26V41L51 26V41L68 32L71 10H82L87 83ZM17 56H24V66H17ZM38 56H45V66H38ZM59 56H66V66H59Z",
    "nail": "M35 13H65Q69 13 69 18T65 23H35Q31 23 31 18T35 13ZM44 23V75L50 89L56 75V23",
    "cash": "M10 63Q28 53 46 63T82 63V31Q64 41 46 31T10 31ZM19 72Q33 65 49 72T91 72V39M39 45L46 52L53 45M46 52V59M40 54H52",
    "angel": "M7 48Q12 15 50 14Q87 15 93 48Q82 39 67 48Q50 36 33 48Q19 39 7 48ZM7 48L44 79L33 48Q35 25 50 14Q65 25 67 48L56 79L93 48M44 77H56V89H44Z",
    "left": "M6 50L41 16V35H88V65H41V84Z",
    "right": "M94 50L59 16V35H12V65H59V84Z",
    "glass": "M17 18H83L74 86H26ZM24 47Q45 36 58 46T78 45M36 56L53 50L59 67L42 73Z",
    "ball": "M50 9A41 41 0 1 0 50 91A41 41 0 1 0 50 9M9 50H91M50 9V91M22 21Q57 50 22 79M78 21Q43 50 78 79",
    "handset": "M24 9L38 32L30 43Q40 63 60 70L70 61L92 75Q84 95 69 89Q29 77 11 36Q4 16 24 9Z",
    "vinyl": "M50 8A42 42 0 1 1 50 92A42 42 0 1 1 50 8ZM50 37A13 13 0 1 0 50 63A13 13 0 1 0 50 37M18 50Q18 27 43 19M82 50Q82 73 57 81",
    "anchor": "M50 8A10 10 0 1 1 50 28A10 10 0 1 1 50 8ZM50 28V89M29 37H71M9 58Q15 80 50 89Q83 80 91 58M9 74V56L25 63M91 74V56L75 63",
    "pointer": "M16 10L84 50L54 54L73 82L59 91L41 62L19 84Z",
    "mask": "M8 24Q50 36 92 24Q92 73 50 87Q8 73 8 24ZM22 43Q31 40 42 49Q30 54 22 43ZM78 43Q69 40 58 49Q70 54 78 43ZM36 63Q50 71 64 63",
    "mic": "M36 22A14 14 0 0 1 64 22V44A14 14 0 0 1 36 44ZM23 37Q21 72 50 72Q79 72 77 37M50 72V87M34 88H66M37 30H46M54 30H63M37 40H46M54 40H63",
    "window": "M14 13H86V87H14ZM14 49H86M50 13V87M23 36L35 24M29 42L41 30M58 71L69 60",
    "click": "M16 74L39 44L55 58L83 21M65 20H85V39",
    "pin": "M50 91Q20 54 20 39A30 30 0 0 1 80 39Q80 54 50 91ZM50 27A12 12 0 1 0 50 51A12 12 0 1 0 50 27",
    "door": "M43 92H13V13H72V36M13 13L40 22V92M32 56V61M52 57H92M77 43L92 57L77 71",
    "lock": "M19 41H81V90H19ZM32 40V25A18 18 0 0 1 68 25V40M50 59V72",
    "star": "M50 6L62 36L94 38L69 60L77 91L50 73L23 91L31 60L6 38L38 36Z",
    "bowtie": "M7 25Q25 26 44 42H55Q75 26 93 25V75Q75 74 55 58H44Q25 74 7 75ZM44 42V58M55 42V58",
    "wing": "M48 77Q18 79 11 56L30 59Q13 53 7 33L28 41Q13 31 10 13Q50 28 48 77ZM52 77Q82 79 89 56L70 59Q87 53 93 33L72 41Q87 31 90 13Q50 28 52 77Z",
    "stair": "M6 84H30V62H52V40H74V18H94M14 47L50 11M32 11H50V29",
}


@lru_cache(None)
def stamp(n, col):
    if n in paths:
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100"><path fill="none" stroke="white" stroke-linecap="round" stroke-linejoin="round" stroke-width="4" d="{paths[n]}"/></svg>'
    elif n in ("wechat", "toyota"):
        svg = (Path(__file__).resolve().parents[2] / "assets" / "marks" / (n + ".svg")).read_text()
    else:
        raise ValueError(f"Unknown mark {n}")
    png = resvg_py.svg_to_bytes(svg_string=svg, width=400, height=400, skip_system_fonts=True)
    m = Image.open(BytesIO(png)).convert("RGBA").getchannel("A")
    a = Image.new("L", (m.width + 96, m.height + 96))
    a.paste(m, (48, 48))
    im = Image.new("RGBA", a.size)
    for rad, color, mul in [
        (22, col, 1.48),
        (7, col, 1.35),
        (0, "#fffefd" if n == "toyota" else "#f3fbff", 1),
    ]:
        im.alpha_composite(
            tint(
                a.filter(ImageFilter.GaussianBlur(rad)).point(lambda p: min(255, int(mul * p))), color
            )
        )
    return im


paths["plane"] = (
    "M5 60L6 51L40 37L43 14Q50 1 57 14L60 37L94 51L95 60L59 54L56 76L68 85V92L50 88L32 92V85L44 76L41 54Z"
)
paths["belt"] = (
    "M41 34L58 51L42 67L25 50ZM47 72L63 56L78 71L62 87ZM34 41L12 19L21 10L44 33M70 80L84 94M62 10L69 29L88 34"
)
paths["snow"] = (
    "M50 5V95M12 27L88 73M12 73L88 27M38 14L50 25L62 14M38 86L50 75L62 86M12 41L28 37L25 21M88 41L72 37L75 21M12 59L28 63L25 79M88 59L72 63L75 79"
)
paths["sun"] = (
    "M9 64H91M27 64A23 23 0 0 1 73 64M22 75H78M36 86H64M50 10V25M14 24L25 35M86 24L75 35M5 46L15 49M95 46L85 49"
)


def wordmarks(d, events, col, beat=0, quiet=False):
    i = d.i
    default_color = col
    for t, to, n, x, y, w in events:
        col = default_color
        if not t <= i < to:
            continue
        f = i - t
        q = ease((f + 1) / 6)
        a = q * min(1, (to - i) / 6)
        if n in ["left", "right"]:
            x += (-1 if n == "left" else 1) * 0.051 * sin(f * 0.34)
            a *= 0.28 + 0.72 * (0.5 + 0.5 * cos(0.366 * f)) ** 0.5
        if n == "toyota":
            col = "#ff3447"
        if n == "wechat":
            col = "#27ff72"
        im = stamp(n, col)
        rot = (
            0
            if quiet or n in ("toyota", "left", "right")
            else (f * 6 if n == "vinyl" else 7 * sin(f * 0.103) + 19 * (1 - q))
        )
        z = (
            d.w
            * w
            * 1.27
            / im.width
            * (0.62 + 0.38 * q + 0.094 * sin(f * 0.49) * exp(-f * 0.083) + beat * 0.062)
        )
        d.put(im, x, y + 0.036 * (1 - q), z, rot, a)
        if n == "toyota" or not quiet and w > 0.185:
            t = f * 0.137
            d.spark(x + w * 0.472 * cos(t), y + w * 0.184 * sin(t), 0.137, t * 55, a, col)
        if n == "mill":
            for j in range(4):
                d.spark(
                    x + 0.044 + 0.015 * sin(f * 0.072 + j),
                    y - 0.042 - 0.012 * j,
                    0.057 + 0.015 * j,
                    1,
                    a * 0.28,
                    col,
                )


def dust(d, msg, x, y, w, h, age, left, alpha, strong):
    # Feather glyphs in the cover of drifting grey dust.
    W = d.w
    tex = label(
        msg,
        max(2, round(W * w)),
        max(2, round(W * h)),
        "narrow",
        "chalk" if strong else "#f2f6f8",
        False,
        not d.clean,
        18,
    )
    a = ease((age + 2) / 8)
    b = u((8 - left) / 8) ** 2
    if a < 1 or b > 0:
        tex = tex.copy()
        xx = np.linspace(0, 1, tex.width)[None, :]
        yy = np.linspace(0, 1, tex.height)[:, None]
        n = 0.063 * np.sin(32 * xx + 5 * yy + age * 0.22) + 0.041 * np.cos(51 * yy - 7 * xx)
        ramp = np.clip((1.3 * a - xx - n) * 5, 0, 1) * np.clip((xx + 0.27 - 1.23 * b + n) * 6, 0, 1)
        tex.putalpha(
            Image.fromarray(np.uint8(np.asarray(tex.getchannel("A")) * (0.16 + 0.84 * ramp)))
        )
    d.put(
        tex,
        x,
        y - 0.032 * b,
        1 + 0.016 * a,
        0,
        alpha * (0.67 + 0.33 * a),
        0.009 * (1 - a) + 0.012 * b,
    )
