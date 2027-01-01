"""Audit song-specific motion reports. Advisory findings are distinct from timeline errors."""
import argparse
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations, groupby
import json
from pathlib import Path
import unicodedata


def clean(text):
    return "".join(unicodedata.normalize("NFC", text).split())


def inspect(clip, minimum=10):
    errors, review, styles = [], [], []
    total, rows = clip["frames"], clip["lyrics"]
    previous_end, visible = 0, set()
    for row in rows:
        f, duration = row["f"], row["dur"]
        if not 0 <= f < f + duration <= total or f < previous_end:
            errors.append(f"time@{f}")
        previous_end = f + duration
        if not row.get("text", "").strip():
            continue
        if "a" in row or "b" in row:
            if clean(row.get("a", "") + row.get("b", "")) != clean(row["text"]):
                errors.append(f"wording@{f}")
        if not 0 <= row.get("offset", 0) < duration:
            errors.append(f"word-delay@{f}")
        styles.append(row.get("style") or row.get("fx") or "unspecified")
    if not styles:
        errors.append("no-lyrics")
    if "unspecified" in styles:
        review.append("missing-motion-data")
    if len(styles) >= 8 and len(set(styles)) == 1:
        review.append("same-motion-throughout")
    samples = clip.get("motion_samples", [])
    if samples:
        # Each item is [frame, cue id, normalized centre x, y, anchor, face risk].
        cell = Counter()
        previous = -1
        for frame, cue, x, y, anchor, risk in samples:
            if not previous < frame < total or not 0 <= cue < len(rows):
                errors.append(f"sample-index@{frame}")
            elif not rows[cue]["f"] <= frame < rows[cue]["f"] + rows[cue]["dur"]:
                errors.append(f"sample-cue@{frame}")
            previous = frame
            if not (0 <= x <= 1 and 0 <= y <= 1):
                errors.append(f"off-screen@{frame}")
            cell[int(3*x), int(4*y)] += 1
        if len(samples) >= 8 and cell.most_common(1)[0][1] >= len(samples)*.80:
            review.append("same-location")
        hits = [item[0] for item in samples if item[5]]
        if hits:
            review.append(f"face-proximity@{hits[0]} ({len(hits)} samples)")
    else:
        review.append("no-position-samples")
    events = clip.get("visible_props")
    if events is None:
        review.append("visibility-not-measured")
    else:
        for f, key, count in events:
            if count >= 5:
                visible.add(key.strip().casefold())
            else:
                review.append(f"hidden-{key}@{f}")
        if len(visible) < minimum:
            review.append(f"visible-props-below-{minimum}")
    summary = {"id": clip["id"], "errors": errors, "review": review,
               "visible": len(visible) if events is not None else None,
               "sample_count": len(samples), "styles": len(set(styles)),
               "runs": [k for k, _ in groupby(styles)]}
    return summary


def batch(clips, minimum=10):
    reports = [inspect(clip, minimum) for clip in clips]
    repeated = []
    for a, b in combinations(reports, 2):
        first, second = a["runs"], b["runs"]
        if len(first) < 3 or len(second) < 3:
            continue
        ratio = SequenceMatcher(None, first, second, autojunk=False).ratio()
        if ratio >= .78:
            repeated.append([a["id"], b["id"], round(ratio, 3)])
    return {"clips": reports, "similar_sequences": repeated}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+")
    parser.add_argument("--minimum", type=int, default=10)
    args = parser.parse_args()
    result = batch([json.loads(p.read_text(encoding="utf8")) for p in args.inputs], args.minimum)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(int(any(r["errors"] for r in result["clips"])))
