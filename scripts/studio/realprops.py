"""Composite photographed or photoreal transparent props in a lyric overlay."""

from functools import lru_cache
from pathlib import Path
import json
from PIL import Image, ImageFilter, ImageChops
from math import sin, cos, exp
from letterpress import tint, ease, u

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "photo"
NAMES = ["mic", "vinyl", "jersey", "bottle", "plane", "letter", "umbrella", "jacket", "chrome"]


MORE = "bear blue bolt moon malatang mahjong kite taxi torch sword knight helmet flower camera droplet clock".split()


CROPS = json.loads((ASSETS / "crops.json").read_text(encoding="utf-8"))
BUILTIN = frozenset([*NAMES, *MORE, "sour", *CROPS])


@lru_cache(6)
def sheet_image(file):
    with Image.open(ASSETS / file) as sheet:
        return sheet.convert("RGBA")


@lru_cache(48)
def photo(name, color):
    if name in CROPS:
        file, *bounds = CROPS[name]
        tile = sheet_image(file).crop(bounds)
    elif name in MORE:
        with Image.open(ASSETS / "story.png") as sheet:
            row, col = divmod(MORE.index(name), 4)
            x = [0, 314, 627, 941, 1254]
            y = [0, 313, 622, 941, 1254]
            tile = sheet.crop((x[col], y[row], x[col + 1], y[row + 1])).convert("RGBA")
    elif name in NAMES:
        sheet = Image.open(ASSETS / "objects.png").convert("RGBA")
        row, col = divmod(NAMES.index(name), 3)
        x = [0, 0.33, 0.68, 1]
        y = [0, 0.337, 0.672, 1]
        tile = sheet.crop(
            (
                round(x[col] * sheet.width),
                round(y[row] * sheet.height),
                round(x[col + 1] * sheet.width),
                round(y[row + 1] * sheet.height),
            )
        )
    elif name == "sour":
        tile = Image.open(ASSETS / "sour.png").convert("RGBA")
    else:
        tile = Image.open(name).convert("RGBA")
    if not tile.getbbox():
        raise ValueError("Empty transparent object")
    tile = tile.crop(tile.getbbox())
    tile.thumbnail((480, 480), Image.Resampling.LANCZOS)
    pad = round(max(tile.size) * 0.22)
    size = tuple(n + 2 * pad for n in tile.size)
    mask = Image.new("L", size)
    mask.paste(tile.getchannel("A"), (pad, pad))
    result = Image.new("RGBA", size)
    for width, gain, ink in [(0.43, 2.7, color), (0.13, 1.8, color), (0.032, 1.36, "#fff9e6")]:
        result.alpha_composite(
            tint(
                mask.filter(ImageFilter.GaussianBlur(pad * width)).point(
                    lambda a: min(250, round(a * gain))
                ),
                ink,
            )
        )
    result.alpha_composite(tile, (pad, pad))
    return result, max(tile.size)


def composite(d, name, t, to, x, y, size, col, beat=0):
    if not t <= d.i < to:
        return
    im, w = photo(name, col)
    f = d.i - t
    ent = ease((f + 1) / 7)
    out = u((7 - (to - d.i)) / 7) ** 2
    a = ent * (1 - out)
    direction = 1 if x > 0.5 else -1
    theta = f * 4 if name == "vinyl" else 3 * sin(f * 0.104) + direction * (1 - ent) * 18
    z = d.w * size / w * (0.68 + 0.32 * ent + beat * 0.06 + 0.07 * sin(f * 0.49) * exp(-f * 0.09))
    if name in ("droplet", "teardrop"):
        progress = f / max(1, to - t - 1)
        y += 0.098 * progress**2 - 0.026
        theta = 3 * sin(4 * progress)
        out = 0
    if name == "plane":
        x -= 0.058 * (f / (to - t) - 0.5)
    y += 0.035 * (1 - ent) - 0.026 * out + 0.003 * sin(f * 0.17)
    d.put(im, x, y, z, theta, a)
    d.spark(
        x + size * 0.295,
        y - size * 0.102,
        size * 0.59,
        f * 4,
        a * (0.56 + 0.44 * cos(f * 0.223)),
        col,
    )
