"""Review the sung passage against an independent listening plan and export local evidence."""

import argparse
import json
import math
import re
import subprocess as sp
import unicodedata
import wave
from pathlib import Path

from PIL import Image, ImageDraw
from verify import check


def words(s):
    return "".join(ch for ch in unicodedata.normalize("NFKC", s).casefold() if ch.isalnum())


def inspect_edit(c):
    issues, notes = [], []
    total = c["frames"]
    start = c.get("start", 0)
    end = start + total / 30
    lyrics = c["lyrics"]
    sung = []
    for layer in ("shots", "lyrics"):
        frames = [row["f"] for row in c[layer]]
        if not frames or frames[0] != 0 or frames[-1] >= total or frames != sorted(set(frames)):
            issues.append(f"timeline:{layer}")
    for j, row in enumerate(lyrics):
        at = row["f"]
        length = (lyrics[j + 1]["f"] if j + 1 < len(lyrics) else total) - at
        if row.get("poster") or row.get("title") or row.get("sung", True) is False:
            continue
        token = words(row["text"])
        if token:
            sung.append(token)
            if length < 10 or len(token) > max(10, length * 0.64):
                notes.append(f"dense@{at}")
            if not 0.13 <= row.get("y", 0.66) <= 0.81:
                notes.append(f"caption-position@{at}")
    for entry in c.get("photos", []):
        at, stop, name, x, y, width = entry
        if not (0 <= at < stop <= total and width > 0):
            issues.append(f"prop-time@{at}")
        if (
            x - width / 2 < 0.04
            or x + width / 2 > 0.93
            or y - width * 9 / 32 < 0.07
            or y + width * 9 / 32 > 0.81
        ):
            notes.append(f"prop-position@{at}")
    plan = c.get("selection", {})
    text = "".join(sung)
    if not plan.get("section"):
        issues.append("missing-section")
    for key, pos in (("in_window", start), ("out_window", end)):
        interval = plan.get(key, [])
        if (
            len(interval) != 2
            or not all(math.isfinite(x) for x in interval)
            or not interval[0] <= pos <= interval[1]
        ):
            issues.append(key)
    for key, match in (("first", text.startswith), ("last", text.endswith)):
        token = words(plan.get(key, ""))
        if not token or not match(token):
            issues.append(key)
    counts = {}
    if not plan.get("required"):
        issues.append("missing-required")
    for token, minimum in plan.get("required", {}).items():
        key = words(token)
        counts[token] = text.count(key) if key else 0
        if not key or type(minimum) != int or minimum < 1 or counts[token] < minimum:
            issues.append("missing:" + token)
    return dict(
        id=c["id"],
        section=plan.get("section"),
        start=start,
        end=round(end, 4),
        counts=counts,
        errors=issues,
        review=notes,
        manual_required=True,
    )


def listen(path, start, seconds):
    return sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(max(0, start)),
            "-i",
            str(path),
            "-t",
            str(seconds),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "24000",
            "-f",
            "s16le",
            "-",
        ]
    )


def compare_signal(original, export):
    import numpy as np
    from scipy.signal import correlate

    ref = np.frombuffer(original, "<i2").astype(np.float32)
    clip = np.frombuffer(export, "<i2").astype(np.float32)
    norm = float(np.linalg.norm(ref) * np.linalg.norm(clip))
    if not norm:
        raise RuntimeError("Silent source or export")
    values = correlate(clip, ref, method="fft")
    index = int(np.argmax(values))
    return dict(
        correlation=round(float(values[index]) / norm, 4),
        lag_ms=round((index - len(ref) + 1) / 24, 2),
        length_error_ms=round((len(clip) - len(ref)) / 24, 2),
    )


def match_track(c, project, video):
    seconds = c["frames"] / 30
    source = listen(project.parent / c["audio"], c.get("start", 0), seconds)
    export = listen(video, 0, seconds)
    return compare_signal(source, export)


def evidence(c, project, video, out):
    duration = c["frames"] / 30
    source = project.parent / c["audio"]
    size = min(duration, 4)
    for side, at in (("in", 0), ("out", duration - size)):
        origin = at + c.get("start", 0)
        before = min(2, origin) if side == "in" else 0
        context = listen(source, origin - before, size + before + (2 if side == "out" else 0))
        export = listen(video, at, size)
        if not context or not export:
            raise RuntimeError("No audio at " + side)
        with wave.open(str(out / (side + ".wav")), "wb") as f:
            f.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            f.writeframes(context + bytes(24000) + export)
    last = c["frames"] - 1
    marks = {0, last}
    for layer in ("shots", "lyrics"):
        rows = c[layer]
        for idx, row in enumerate(rows):
            until = rows[idx + 1]["f"] if idx + 1 < len(rows) else last + 1
            marks.add(min(row["f"] + 6, until - 1))
    marks.update((row[0] + row[1]) // 2 for row in c.get("photos", []))
    marks = sorted(i for i in marks if 0 <= i <= last)
    select = "select='" + "+".join(f"eq(n,{f})" for f in marks) + "',scale=108:192"
    data = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "3",
            "-i",
            str(video),
            "-an",
            "-vf",
            select,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    n = 108 * 192 * 3
    if len(data) != len(marks) * n:
        raise RuntimeError("Incomplete contact sheet")
    grid = Image.new("RGB", (108 * 8, 208 * math.ceil(len(marks) / 8)), "#101319")
    draw = ImageDraw.Draw(grid)
    for j, mark in enumerate(marks):
        x, y = (j % 8) * 108, (j // 8) * 208
        grid.paste(Image.frombytes("RGB", (108, 192), data[j * n : (j + 1) * n]), (x, y))
        draw.text((x + 4, y + 193), f"{mark} / {mark/30:.2f}s", fill="white")
    grid.save(out / "sheet.jpg", quality=92)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export", type=Path)
    ap.add_argument("edits", type=Path, nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--skip-tech", action="store_true", help="Use only after running verify separately."
    )
    args = ap.parse_args()
    failed = False
    for path in args.edits:
        c = json.loads(path.read_text(encoding="utf-8"))
        if not re.fullmatch(r"[\w-]+", c["id"]) or any(x in c["title"] for x in ("/", chr(92))):
            raise ValueError("Unsafe output name")
        video = args.export / "01 视频" / (c["id"] + " " + c["title"] + ".mp4")
        out = args.out / c["id"]
        out.mkdir(parents=True, exist_ok=True)
        report = inspect_edit(c)
        try:
            report["technical"] = None if args.skip_tech else check(args.export, path)
            evidence(c, path, video, out)
            signal = report["audio_match"] = match_track(c, path, video)
            if (
                abs(signal["length_error_ms"]) > 45
                or abs(signal["lag_ms"]) > 30
                or signal["correlation"] < 0.9
            ):
                report["errors"].append("audio-match")
        except (ValueError, RuntimeError, OSError, sp.CalledProcessError) as exc:
            report["errors"].append(str(exc))
        payload = json.dumps(report, ensure_ascii=False)
        (out / "review.json").write_text(payload + "\n", encoding="utf-8")
        print(payload, flush=True)
        failed |= bool(report["errors"])
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
