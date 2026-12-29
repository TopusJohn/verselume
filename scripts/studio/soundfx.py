"""Low-level stereo accents synthesized with a fixed seed. Events are on the 30 fps timeline."""

import numpy as np
from scipy import signal

R = 48000


def mix(pcm, events):
    if not events:
        return pcm
    rng = np.random.default_rng(321)
    stem = np.zeros_like(pcm)

    def layer(event, kind, level=1, pan=0):
        dur = {
            "air": 0.37,
            "zip": 0.224,
            "lift": 0.51,
            "drop": 0.45,
            "thunk": 0.353,
            "hit": 0.27,
            "engine": 0.57,
            "glass": 0.52,
            "sparkle": 0.54,
            "msg": 0.3,
            "blade": 0.51,
            "iron": 0.55,
            "tap": 0.11,
            "tick": 0.072,
            "pop": 0.13,
        }[kind]
        t = np.arange(round(dur * R)) / R
        q = t / dur
        noise = rng.normal(size=len(t))

        def band(x, y):
            return signal.sosfilt(signal.butter(2, [x, y], fs=R, btype="band", output="sos"), noise)

        def osc(freq):
            return np.sin(np.cumsum(np.broadcast_to(freq, t.shape)) * 2 * np.pi / R)

        lead = 0
        if kind in ("zip", "air", "lift", "blade"):
            lead = dur * (0.79 if kind == "lift" else 0.56)
            if event == 0:
                lead = 0
            pitch = {"air": 675, "zip": 1795, "lift": 2860, "blade": 3680}[kind]
            v = band(pitch * 0.42, pitch * 2.7)
            y = (v + 0.32 * band(120, 750) + 0.066 * osc(200 + pitch * q * q)) * np.sin(
                q * np.pi
            ) ** (2 if kind == "lift" else 4)
            if kind == "blade":
                y += 0.093 * osc(2556 + 81 * q) * np.exp(-np.abs(q - 0.58) * 7)
        elif kind == "engine":
            y = (
                band(139, 839)
                + 0.24 * osc(85 + 125 * q)
                + 0.16 * osc(176 + 235 * q)
                + 0.11 * band(700, 3300)
            ) * np.sin(q * np.pi) ** 1.3
        elif kind in ("hit", "thunk", "pop", "tap", "tick"):
            hz = {"hit": 77, "thunk": 98, "pop": 310, "tap": 685, "tick": 1410}[kind]
            y = (osc(hz * (1 + 2.6 * np.exp(-q * 14))) + 0.25 * osc(hz * 2.15)) * np.exp(
                -6 * q
            ) + 0.79 * band(1200, 6900) * np.exp(-29 * q)
        elif kind == "drop":
            y = (
                osc(530 + 1250 * (1 - np.exp(-31 * t))) * np.exp(-22 * t)
                + 0.46 * band(500, 3100) * np.exp(-14 * t)
                + 0.13 * osc(3500 - 740 * q) * np.exp(-8 * t)
            )
        elif kind == "msg":
            y = osc(645 + q * 70) * np.exp(-10 * q) + 0.87 * osc(969) * np.exp(
                -10 * np.abs(q - 0.292)
            )
        else:
            hz = {"glass": 1640, "iron": 460, "sparkle": 2050}[kind] * [0.92, 1, 1.122][event % 3]
            y = np.zeros_like(t)
            for j, f in enumerate([1, 1.518, 2.016, 2.798, 3.11]):
                dt = t - j * (0.036 if kind == "sparkle" else 0.002)
                y += (
                    (dt >= 0)
                    * np.sin(2 * np.pi * f * hz * dt)
                    * np.exp(-(8 + j * 3) * np.abs(dt))
                    / (1 + j * 0.42)
                )
            if kind == "iron":
                y += band(460, 4800) * np.exp(-25 * t)
        y *= np.minimum(1, t / 0.0025) * np.minimum(1, (dur - t) / 0.021)
        y *= (
            level
            * (0.136 if kind in ("glass", "msg", "sparkle", "tick", "drop") else 0.211)
            / (np.max(np.abs(y)) + 0.00001)
        )
        pan = (
            pan + np.linspace(-0.49, 0.49, len(y))
            if kind in ("zip", "engine", "blade")
            else np.full_like(y, pan)
        )
        buf = y[:, None] * np.stack([np.sqrt(1 - pan), np.sqrt(1 + pan)], axis=1)
        for delay, fac in [(0, 1), (0.076, 0.21), (0.154, 0.105)]:
            j = round((event / 30 - lead + delay) * R)
            start = max(0, -j)
            j = max(0, j)
            m = min(len(buf) - start, len(stem) - j)
            if m > 0:
                stem[j : j + m] += buf[start : start + m, :: (-1 if delay else 1)] * fac

    for f, kind, level in events:
        if not isinstance(f, int) or not 0 <= f < len(pcm) * 30 / R or not 0 <= level <= 1:
            raise ValueError(f"Check SFX frame and gain: {f} {kind} {level}")
        layer(f, kind, level)
    n = min(len(stem), 4800)
    stem[-n:] *= np.linspace(1, 0, n)[:, None]
    return pcm + stem
