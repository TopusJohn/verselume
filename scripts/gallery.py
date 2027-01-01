"""Render two original, silent README loops and their editable 30 fps projects."""

import argparse
import json
from math import pi, sin
from pathlib import Path
from random import Random
import subprocess as sp
import sys

import resvg_py

ROOT = Path(__file__).resolve().parents[1]


def backdrop(sea, n):
    """Illustrate the moving scenery in SVG. No video or network input is required."""
    rng = Random(110 if sea else 52)
    sky, horizon, bottom = (
        ("#041933", "#24769a", "#a4eeee") if sea else ("#40143f", "#ed5037", "#ffb355")
    )
    layers = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 640" width="360" height="640">
    <defs><linearGradient id="sky" x1="0" x2="0" y1="0" y2="1">
    <stop stop-color="{sky}"/><stop offset=".64" stop-color="{horizon}"/>
    <stop offset="1" stop-color="{bottom}"/></linearGradient></defs>
    <rect width="360" height="440" fill="url(#sky)"/>"""
    ]
    add = layers.append
    for _ in range(55):
        x, y = rng.randrange(360), rng.randrange(285)
        a = 0.49 + 0.41 * sin(x + 0.09 * n)
        add(
            f'<circle cx="{x}" cy="{y}" r="{rng.uniform(.35,1.4)}" fill="#fff" opacity="{a}"/>'
        )
    if sea:
        moon = 72 + 0.87 * n
        for r, a in ((64, 0.035), (53, 0.08), (45, 1)):
            add(f'<circle cx="{moon}" cy="145" r="{r}" fill="#fff8db" opacity="{a}"/>')
        for j, col in enumerate(("#318198", "#135770", "#092d47")):
            pts = " ".join(
                f"{i},{379 + 19*j - 24*sin(i*.018+j+n*.007)-11*sin(i*.039-j)}"
                for i in range(0, 371, 5)
            )
            add(f'<polygon points="0,440 {pts} 370,440" fill="{col}"/>')
        add('<rect y="431" width="360" height="209" fill="#092037"/>')
        for i in range(190):
            y = rng.randrange(433, 640)
            x = (
                moon + rng.gauss(0, (y - 430) * 0.23 + 8)
                if i < 70
                else rng.randrange(360)
            )
            x += 11 * sin(0.09 * n + y)
            add(
                f'<rect x="{x}" y="{y}" width="{rng.randrange(3,31)}" height="1.5" '
                f'fill="{"#fff2bc" if i < 70 else "#48babe"}" opacity="{.29+.22*sin(y+.08*n)}"/>'
            )
        for i in range(5):
            x, y = 410 - n * 2.4 - 22 * i, 115 + 12 * i + 5 * sin(0.11 * n + i)
            add(
                f'<path d="M{x-8} {y} q5 -4 8 2 q3 -5 8 -3" fill="none" stroke="#e3fbff" stroke-width="1.4"/>'
            )
    else:
        change = n >= 49
        cx = 285 - n * 0.3 if not change else 79 + (n - 49) * 0.53
        add(
            f'<circle cx="{cx}" cy="{327 if not change else 299}" r="{65 if not change else 84}" fill="#ffe691"/>'
        )
        add('<rect y="430" width="360" height="210" fill="#170e20"/>')
        for j, col in enumerate(("#a03144", "#501833", "#210f27")):
            pos = -120
            while pos < 560:
                w = rng.randint(23, 68)
                x = pos - (n if not change else n - 49) * (j + 1) * 0.49
                y = rng.randint(266, 371) + 60 * j + 38 * change
                add(f'<rect x="{x}" y="{y}" width="{w+1}" height="310" fill="{col}"/>')
                for left in range(4, w - 3, 9):
                    for top in range(7, 147, 14):
                        if rng.random() < 0.28:
                            add(
                                f'<rect x="{x+left}" y="{y+top}" width="4" height="6" fill="#ffb55d" opacity=".72"/>'
                            )
                pos += w
        for y in (75, 94, 111):
            add(
                f'<path d="M-10 {y} Q180 {y+55} 380 {y-18}" stroke="#160e21" fill="none" stroke-width="1.6"/>'
            )
        for x in range(-1, 4):
            a = x * 310 - (n * 4.2) % 310
            add(f'<path d="M{a} 669v-613m-30 8h61" stroke="#160e21" stroke-width="8"/>')
        for y in (522, 531, 598):
            add(f'<rect width="360" height="5" y="{y}" fill="#813346"/>')
        for i in range(6):
            x = i * 92 - n * 6 % 92
            add(f'<rect x="{x}" y="520" width="5" height="120" fill="#401a30"/>')
    return resvg_py.svg_to_bytes(
        svg_string="".join(layers) + "</svg>", skip_system_fonts=True
    )


def project(sea, target):
    folder = target / ("tide" if sea else "rail")
    folder.mkdir()
    scene = json.loads((ROOT / "references/portrait.json").read_text(encoding="utf8"))
    scene.pop("selection")
    scene["cover"] = dict(file="mv.mp4", center=0.5, start=0.36)
    scene["shots"] = [dict(f=0, file="mv.mp4", center=0.5, start=0)]
    scene["sfx"] = []
    if sea:
        scene.update(
            title="潮汐",
            subtitle="High Tide",
            look="skyline",
            photos=[
                [8, 31, "letter", 0.79, 0.35, 0.19],
                [58, 81, "droplet", 0.23, 0.54, 0.17],
                [85, 107, "kite", 0.71, 0.215, 0.21],
            ],
            lyrics=[
                dict(
                    f=0,
                    text="把月光|寄给你",
                    fx="lustre",
                    hit=5,
                    ink="frost",
                    motion=[
                        [0, 0.32, 0.49, -6, 0.91],
                        [24, 0.38, 0.47, -3, 1.05],
                        [50, 0.47, 0.45, 2, 1.12],
                    ],
                ),
                dict(
                    f=51,
                    text="等海风|回信",
                    fx="lustre",
                    hit=6,
                    motion=[
                        [0, 0.64, 0.55, 5, 1.12],
                        [22, 0.57, 0.47, -2, 1],
                        [56, 0.40, 0.39, -9, 1.06],
                    ],
                ),
            ],
        )
    else:
        scene["shots"].append(dict(f=49, file="mv.mp4", center=0.5, start=49 / 30))
        scene.update(
            title="末班车",
            subtitle="Last Train",
            look="scarlet",
            photos=[
                [9, 32, "ticket", 0.77, 0.51, 0.21],
                [51, 73, "tram", 0.23, 0.64, 0.26],
                [83, 106, "heart", 0.78, 0.57, 0.18],
            ],
            lyrics=[
                dict(
                    f=0,
                    text="下一站|是黄昏",
                    fx="lustre",
                    hit=7,
                    ink="gold",
                    font="han",
                    motion=[
                        [0, 0.50, 0.34, -4, 1],
                        [43, 0.34, 0.36, -7, 0.92],
                        [49, 0.68, 0.52, 5, 0.92, True],
                        [74, 0.60, 0.49, 1, 1],
                    ],
                ),
                dict(
                    f=75,
                    text="别错过|末班车",
                    fx="lustre",
                    hit=5,
                    font="narrow",
                    ink="#fff7cf",
                    motion=[[0, 0.56, 0.30, -4, 1.0], [32, 0.46, 0.315, -1, 0.97]],
                ),
            ],
        )
    timeline = folder / "edit.json"
    timeline.write_text(
        json.dumps(scene, ensure_ascii=False, indent=2), encoding="utf8"
    )
    with sp.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            "30",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(folder / "mv.mp4"),
        ],
        stdin=sp.PIPE,
    ) as proc:
        for n in range(114):
            proc.stdin.write(backdrop(sea, n))
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Background encoding failed")
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=196:duration=4",
            "-af",
            "volume=0.18",
            "-ar",
            "48000",
            str(folder / "song.m4a"),
        ],
        check=True,
    )
    sp.run(
        [
            sys.executable,
            str(ROOT / "scripts/studio/portrait.py"),
            str(timeline),
            "--out",
            str(folder / "result"),
            "--width",
            "360",
        ],
        check=True,
    )
    movie = next((folder / "result").glob("*/*.mp4"))
    if not sea:
        strip = "select='eq(n,14)+eq(n,48)+eq(n,49)+eq(n,68)',scale=225:400,tile=4x1:padding=6:color=0x191824"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(movie),
                "-vf",
                strip,
                "-frames:v",
                "1",
                str(target / "shot-cut.png"),
            ],
            check=True,
        )
    graph = (
        "fps=15,scale=234:416:flags=lanczos,split[a][b];"
        "[a]palettegen=max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=4"
    )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(movie),
            "-filter_complex",
            graph,
            "-loop",
            "0",
            str(target / (folder.name + ".gif")),
        ],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    for sea in (True, False):
        project(sea, dest)
