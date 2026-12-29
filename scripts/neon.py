"""Vector paths for the animated light strokes. Coordinates are in a 320-unit square."""

from functools import lru_cache
from math import pi, sin, cos
from PIL import Image, ImageDraw, ImageFilter


def bez(a, b, c, d, n=45):
    return [
        tuple(
            (1 - t) ** 3 * A + 3 * t * (1 - t) ** 2 * B + 3 * t * t * (1 - t) * C + t**3 * D
            for A, B, C, D in zip(a, b, c, d)
        )
        for t in (i / n for i in range(n + 1))
    ]


def oval(x, y, w, h, start=0, end=360):
    return [
        (x + w * cos(t * pi / 180), y + h * sin(t * pi / 180))
        for t in (start + (end - start) * k / 120 for k in range(121))
    ]


def path(*p):
    return sum([bez(*p[i : i + 4]) for i in range(0, len(p) - 1, 3)], [])


def design(name):
    if name in ["heart", "break"]:
        l = path((156, 249), (115, 209), (26, 157), (64, 95), (84, 60), (132, 67), (159, 114))
        r = path((159, 114), (178, 55), (267, 48), (260, 120), (253, 176), (169, 236), (124, 268))
        if name == "heart":
            return [(l + r, 7), ([(252, 66), (277, 43)], 5), ([(267, 85), (294, 75)], 4)]
        return [
            (l, 8),
            ([(x + 10, y - 6) for x, y in r[:-12]], 8),
            ([(167, 116), (137, 153), (178, 154), (148, 200)], 7),
        ]
    if name == "question":
        edge = path(
            (89, 226),
            (29, 190),
            (41, 95),
            (115, 64),
            (206, 24),
            (282, 87),
            (268, 166),
            (256, 224),
            (191, 256),
            (129, 237),
        )
        return [
            (edge + [(58, 267), (89, 226)], 6),
            (
                path(
                    (131, 133), (127, 96), (191, 82), (191, 127), (191, 158), (155, 148), (158, 177)
                ),
                10,
            ),
            (oval(157, 201, 5, 5), 6),
            ([(251, 67), (266, 44)], 5),
            ([(266, 79), (288, 68)], 5),
        ]
    if name == "pin":
        return [
            (
                path(
                    (160, 247),
                    (116, 188),
                    (73, 147),
                    (92, 95),
                    (111, 37),
                    (210, 33),
                    (230, 102),
                    (244, 152),
                    (194, 204),
                    (160, 247),
                ),
                8,
            ),
            (oval(160, 124, 28, 28), 7),
            (oval(160, 249, 85, 17, -67, 244), 5),
        ]
    if name == "rain":
        a = path(
            (81, 181),
            (24, 167),
            (38, 99),
            (92, 99),
            (99, 41),
            (211, 20),
            (220, 97),
            (292, 87),
            (302, 180),
            (236, 178),
        )
        return (
            [(a, 8), ([(86, 181), (101, 181)], 7), ([(234, 178), (210, 178)], 7)]
            + [
                ([(x, 160 + i % 2 * 13), (x - 17, 198 + i % 2 * 13)], 7)
                for i, x in enumerate([126, 166, 206])
            ]
            + [([(x, 225), (x - 8, 242)], 6) for x in [104, 184]]
        )
    if name == "tear":
        return [
            (
                path(
                    (157, 49),
                    (149, 103),
                    (80, 150),
                    (88, 207),
                    (97, 288),
                    (232, 285),
                    (232, 194),
                    (232, 153),
                    (187, 110),
                    (157, 49),
                ),
                8,
            ),
            (path((113, 182), (105, 205), (119, 229), (136, 232)), 7),
            ([(227, 88), (227, 126)], 4),
            ([(210, 107), (244, 107)], 4),
        ]
    if name == "phone":
        border = []
        for x, y, a in [(107, 68, 180), (213, 68, 270), (213, 252, 0), (107, 252, 90)]:
            border += oval(x, y, 21, 21, a, a + 90)
        return [
            (border + [border[0]], 7),
            ([(140, 63), (180, 63)], 6),
            ([(138, 251), (182, 251)], 5),
            (path((69, 113), (54, 124), (53, 151), (67, 165)), 6),
            (path((48, 98), (22, 123), (25, 160), (47, 180)), 5),
            (path((252, 109), (267, 130), (266, 149), (253, 160)), 6),
            (path((271, 95), (299, 119), (299, 156), (274, 177)), 5),
        ]
    if name == "msg":
        a = path((90, 210), (12, 174), (46, 68), (155, 72), (295, 69), (297, 224), (156, 222))
        return [(a + [(131, 219), (66, 247), (90, 210)], 7)] + [
            (oval(x, 150, 5, 5), 8) for x in (115, 159, 203)
        ]
    if name == "ring":
        return [
            (oval(160, 160, 107, 107, -35, 297), 4),
            (oval(160, 160, 113, 102, 135, 270), 2),
            (oval(160, 160, 99, 108, 1, 80), 3),
        ] + [
            (oval(160 + 126 * cos(i * 2.4), 160 + 126 * sin(i * 2.4), i % 4 + 1, i % 4 + 1), 3)
            for i in range(17)
        ]
    if name == "cross":
        return [
            (path((55, 81), (120, 115), (185, 182), (266, 243)), 10),
            (path((255, 58), (234, 108), (101, 180), (69, 254)), 9),
        ]
    if name == "swash":
        return [
            (
                path(
                    (34, 172), (80, 154), (185, 144), (284, 149), (251, 153), (163, 167), (124, 177)
                ),
                5,
            )
        ]
    if name == "star":
        return [
            (
                path(
                    (36, 160),
                    (152, 155),
                    (155, 155),
                    (161, 28),
                    (166, 150),
                    (171, 151),
                    (282, 160),
                    (166, 166),
                    (166, 171),
                    (160, 291),
                    (158, 170),
                    (147, 164),
                    (36, 160),
                ),
                5,
            )
        ]
    if name == "wave":
        return [
            (
                [
                    (43, 166),
                    (103, 166),
                    (123, 115),
                    (149, 223),
                    (170, 69),
                    (192, 208),
                    (209, 145),
                    (225, 166),
                    (282, 166),
                ],
                7,
            )
        ]
    raise ValueError(f"Unknown neon motif {name!r}. Supply a transparent PNG as file instead.")


def light(mask, color, factor=1):
    out = Image.new("RGBA", mask.size)
    for rad, strength, c in [(19, 1.85, color), (9, 1.75, color), (3, 1.52, color), (0, 1, color)]:
        m = mask.filter(ImageFilter.GaussianBlur(rad * factor)) if rad else mask
        if strength != 1:
            m = m.point(lambda u: min(255, int(u * strength)))
        layer = Image.new("RGBA", mask.size, c)
        layer.putalpha(m)
        out.alpha_composite(layer)
    return out


@lru_cache(96)
def sprite(name, color, step=16, file=None):
    if file:
        src = Image.open(file).convert("RGBA")
        src.thumbnail((800, 800), Image.Resampling.LANCZOS)
        padded = Image.new("RGBA", (src.width + 120, src.height + 120))
        padded.alpha_composite(src, (60, 60))
        halo = light(padded.getchannel("A"), color)
        halo.alpha_composite(padded)
        return halo
    size = 640
    mask = Image.new("L", (size, size))
    core = mask.copy()
    for pts, weight in design(name):
        n = max(2, round(len(pts) * step / 16))
        cut = pts[:n]
        if len(pts) == 2:
            a, b = pts
            cut = [a, tuple(s + (e - s) * step / 16 for s, e in zip(a, b))]
        coords = [(round(x * 2), round(y * 2)) for x, y in cut]
        for m, w in [(mask, weight * 2), (core, max(2, int(weight * 0.93)))]:
            d = ImageDraw.Draw(m)
            d.line(coords, 255, w, joint="curve")
            for x, y in [coords[0], coords[-1]]:
                d.ellipse((x - w // 2, y - w // 2, x + w // 2, y + w // 2), fill=255)
    out = light(mask, color, 2)
    white = Image.new("RGBA", mask.size, "#fffefa")
    white.putalpha(core)
    out.alpha_composite(white)
    return out
