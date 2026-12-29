"""Two voice-timed text groups. Coordinates are normalized to the portrait frame."""

from math import exp, sin
from typefx import ease, u
from letterpress import GRAD

# Cool silver for quiet verses, saturated glass for isolated accents.
GRAD["frost"] = "ffffff e0f1fc b8c7d0 8b99a2 f1f8ff d9e1ec acc0ca f5fbff"
GRAD["glass"] = "ffffff c6f4ff 80d4fa 265389 fbffff b8eeff 62b8ee f4ffff"


def phrase(d, cue, age, duration, accent, beat):
    prefix, sep, word = cue["text"].rpartition("|")
    x, y = cue.get("x", 0.48), cue.get("y", 0.56)
    tilt = cue.get("angle", 3)
    offset = cue.get("hit", 0)
    fade = min(1, (duration - age + 1) / 4)
    if sep:
        slide = ease((age + 2) / 6)
        width = min(0.74, max(0.21, span(prefix) * 0.092))
        d.text(prefix, x - 0.025 * (1 - slide), y - 0.082, width,
               min(0.097, width / span(prefix)), cue.get("lead_font", "han"),
               cue.get("lead", "#fffcf5"), tilt * 0.45, slide * fade)
    t = age - offset
    if t < 0:
        return
    enter = ease((t + 2) / 6)
    sweep = u((t + 1) / max(1, min(15, duration - offset)))
    width = cue.get("w", min(0.76, max(0.19, span(word) * 0.168)))
    height = cue.get("h", min(0.19, width / span(word)))
    alpha = fade * (0.55 + 0.45 * enter)
    pulse = 1 + 0.09 * sin(t * 0.47) * exp(-t / 6) + 0.025 * beat
    d.text(word, x, y + (1 - enter) * 0.032, width, height,
           cue.get("font", "brush" if not word.isascii() else "hand"),
           cue.get("ink", "glass"), tilt, alpha, pulse, shine=sweep,
           glow=cue.get("glow", accent))
    if cue.get("spark", True) and 0 < sweep < 1:
        d.spark(x + (sweep - 0.5) * width, y - height * 0.22,
                0.108, t * 3, sin(sweep * 3.14159) * alpha, accent)


def span(text):
    return max(1, sum(0.55 if c.isascii() else 1 for c in text))
