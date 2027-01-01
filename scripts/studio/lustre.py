"""Two voice-timed text groups. Coordinates are normalized to the portrait frame."""

from math import exp, sin, isfinite
from typefx import ease, u
from letterpress import GRAD

# Cool silver for quiet verses, saturated glass for isolated accents.
GRAD["frost"] = "ffffff e0f1fc b8c7d0 8b99a2 f1f8ff d9e1ec acc0ca f5fbff"
GRAD["glass"] = "ffffff c6f4ff 80d4fa 265389 fbffff b8eeff 62b8ee f4ffff"


def pose(track, age):
    """Use cue-relative frames. A cut on the destination key disables interpolation."""
    if not track:
        raise ValueError("Empty motion track")
    previous = -1
    for entry in track:
        if len(entry) not in (5, 6):
            raise ValueError("Expected [frame,x,y,angle,scale,cut?]")
        frame, x, y, angle, zoom = entry[:5]
        if (not isinstance(frame, int) or frame <= previous
                or not (0 <= x <= 1 and 0 <= y <= 1 and zoom > 0)
                or not all(isfinite(a) for a in (angle, zoom))
                or len(entry) == 6 and type(entry[5]) is not bool):
            raise ValueError("Invalid or unsorted motion key")
        previous = frame
    a = track[0]
    for b in track[1:]:
        if age < b[0]:
            if age <= a[0] or len(b) == 6 and b[5]:
                return tuple(a[1:5])
            f = (age - a[0]) / (b[0] - a[0])
            return tuple(x + (y - x) * f for x, y in zip(a[1:5], b[1:5]))
        a = b
    return tuple(a[1:5])


def phrase(d, cue, age, duration, accent, beat):
    prefix, sep, word = cue["text"].rpartition("|")
    x, y = cue.get("x", 0.48), cue.get("y", 0.56)
    tilt = cue.get("angle", 3)
    zoom = 1.0
    if cue.get("motion"):
        x, y, tilt, zoom = pose(cue["motion"], age)
    offset = cue.get("hit", 0)
    fade = min(1, (duration - age + 1) / 4)
    if sep:
        slide = ease((age + 2) / 6)
        width = min(0.74, max(0.21, span(prefix) * 0.092))
        d.text(prefix, x - 0.025 * (1 - slide), y - 0.082 * zoom, width * zoom,
               min(0.097, width / span(prefix)) * zoom, cue.get("lead_font", "han"),
               cue.get("lead", "#fffcf5"), tilt * 0.45, slide * fade)
    t = age - offset
    if t < 0:
        return
    enter = ease((t + 2) / 6)
    sweep = u((t + 1) / max(1, min(15, duration - offset)))
    width = cue.get("w", min(0.76, max(0.19, span(word) * 0.168)))
    height = cue.get("h", min(0.19, width / span(word)))
    width, height = width * zoom, height * zoom
    alpha = fade * (0.55 + 0.45 * enter)
    pulse = 1 + 0.09 * sin(t * 0.47) * exp(-t / 6) + 0.025 * beat
    d.text(word, x, y + (1 - enter) * 0.032, width, height,
           cue.get("font", "brush" if not word.isascii() else "hand"),
           cue.get("ink", "glass"), tilt, alpha, pulse, shine=sweep,
           glow=cue.get("glow", accent))
    if cue.get("spark", True) and 0 < sweep < 1:
        d.spark(x + (sweep - 0.5) * width, y - height * 0.22,
                0.108 * zoom, t * 3, sin(sweep * 3.14159) * alpha, accent)


def span(text):
    return max(1, sum(0.55 if c.isascii() else 1 for c in text))
