"""Preflight 30 fps VerseLume edit files. A cue key identifies one prop regardless of its repetitions."""
import argparse
import json
from pathlib import Path

def inspect(clip, minimum):
    cues = sorted(clip.get("photos", []))
    total = clip["frames"]
    seen, notes, errors = set(), [], []
    last_stop = 0
    for start, stop, key, x, y, width in cues:
        seen.add(str(key).casefold().strip())
        if not 0 <= start < stop <= total or not 0 < width <= 1:
            errors.append(f"{start} invalid-time-or-width")
        if start < last_stop:
            notes.append(f"{start} overlapping-props")
        last_stop = max(stop, last_stop)
        if not 12 <= stop-start <= 24 or width > .28:
            notes.append(f"{start} check-size-or-duration")
        if x - width/2 < .04 or x + width/2 > .93 or not .12 < y < .78:
            notes.append(f"{start} check-position")
    if len(seen) < minimum:
        errors.append("too-few-distinct-props")
    return {"id": clip["id"], "unique": len(seen), "events": len(cues), "errors": errors, "review": notes}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edits", type=Path, nargs="+")
    parser.add_argument("--minimum", type=int, default=10)
    args = parser.parse_args()
    failed = False
    for path in args.edits:
        report = inspect(json.loads(path.read_text(encoding="utf-8")), args.minimum)
        print(json.dumps(report, ensure_ascii=False))
        failed |= bool(report["errors"])
    raise SystemExit(int(failed))
