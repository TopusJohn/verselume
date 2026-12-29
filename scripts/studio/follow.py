"""Derive crop keyframes from local, non-identifying face rectangles."""

from pathlib import Path
from functools import lru_cache


@lru_cache(12)
def read_boxes(path):
    result = []
    for line in Path(path).read_text().splitlines():
        vals = list(map(float, line.split()[1:]))
        result.append([vals[i : i + 4] for i in range(0, len(vals), 4)])
    return result


def follow(shot, length, path, minwidth=0.062, rate=6):
    if length < 6 or shot.get("still"):
        return
    boxes = read_boxes(path)
    sample = []
    base = shot["center"]
    for i in list(range(0, length, 5)) + [length - 1]:
        j = round((shot["start"] + i / 30) * rate)
        if j >= len(boxes):
            continue
        target = base + (shot.get("endcenter", base) - base) * i / length
        people = [
            b
            for b in boxes[j]
            if b[2] >= minwidth and b[1] > 0.08 and b[1] < 0.86 and abs(b[0] - target) < 0.345
        ]
        if not people:
            continue
        x, y, w, h = min(people, key=lambda b: abs(b[0] - target) - b[2] * 0.38)
        half = (shot.get("bottom", 1) - shot.get("top", 0)) * 0.158
        room = max(0, min(0.032, half - 0.65 * w))
        sample.append((i, x + max(-room, min(room, (target - x) * 0.36))))
    if not sample:
        return
    if len(sample) < 2 and length > 21:
        return
    knots = []
    for j, (f, x) in enumerate(sample):
        ns = [v for i, v in sample if 0 < abs(i - f) <= 7 and abs(x - v) < 0.085]
        if ns:
            x = 0.52 * x + 0.48 * sum(ns) / len(ns)
        if knots and knots[-1][0] == f:
            continue
        if knots and abs(knots[-1][1] - x) < 0.009:
            x = knots[-1][1]
        knots.append([f, round(x, 4)])
    if len(knots) > 1:
        shot["centers"] = knots


def crop_expression(knots, width, crop):
    coords = [
        (int(t), max(0, min(width - crop, round((x * width - crop / 2) / 2) * 2))) for t, x in knots
    ]
    expr = str(coords[0][1])
    for (a, x), (b, y) in zip(coords, coords[1:]):
        if b <= a:
            raise ValueError("Crop keyframes must increase")
        if x == y:
            continue
        if abs(y - x) > 0.126 * width:
            expr += f"+({y-x})*gte(n,{(a+b)//2})"
        else:
            expr += f"+({y-x})*clip((n-{a})/{b-a},0,1)"
    return "'" + expr + "'"
