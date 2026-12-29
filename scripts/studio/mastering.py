"""Audio preflight, onset detection and loudness check after AAC encoding."""

from pathlib import Path
import subprocess as sp, sys, json, re
import numpy as np
from soundfx import mix
from scipy.signal import find_peaks


def meter(args):
    log = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            *args,
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stderr
    return [
        float(re.findall(key + r":\s+([-0-9.]+) " + units, log)[-1])
        for key, units in [("I", "LUFS"), ("Peak", "dBFS")]
    ]


def onsets(args):
    buf = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            *args,
            "-vn",
            "-ac",
            "1",
            "-ar",
            "24000",
            "-f",
            "f32le",
            "-",
        ]
    )
    wav = np.frombuffer(buf, dtype="<f4")
    wind = np.lib.stride_tricks.sliding_window_view(np.pad(wav, 1200), 2400)[::800]
    bins = np.abs(np.fft.rfft(wind * np.hanning(2400), axis=1))
    diff = np.maximum(0, np.diff(np.log1p(bins), axis=0))
    score = diff[:, 2:19].mean(1) + 1.6 * diff[:, 120:790].mean(1)
    return (find_peaks(score, distance=8, prominence=0.24 * np.percentile(score, 96))[0] + 1).tolist()


def prepare(path, work):
    data = json.loads(path.read_text())
    dur = data["frames"] / 30
    dst = work / (path.stem + ".m4a")
    # Use an input-side trim during analysis, so ebur128 only sees this passage.
    args = [
        "-ss",
        str(data.get("start", 0)),
        "-t",
        str(dur),
        "-i",
        str((path.parent / data["audio"]).resolve()),
    ]
    if dur < 0.15 or data.get("start", 0) < 0:
        raise ValueError("Check duration and audio start")
    source = (path.parent / data["audio"]).resolve()
    info = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=duration:format=duration",
                "-of",
                "json",
                str(source),
            ]
        )
    )
    if not info["streams"]:
        raise ValueError("Audio stream missing")
    total = info["streams"][0].get("duration") or info.get("format", {}).get("duration")
    if total and data.get("start", 0) + dur > float(total) + 0.04:
        raise ValueError("Audio ends before the selected passage. Check the source recording.")
    before = meter(args)
    target = data.get("target", -9.4)
    gain = min(5.0, max(1.9, target - before[0] + 0.3))
    limit = 0.912
    # Very dense masters have little room for long release periods. Use the shortest
    # preset only for material with less than 8 dB between true peak and loudness.
    dense = before[0] > -8
    if dense:
        gain = 2.85
    attack, release = (0.58, 7) if dense else (1.25, 14)
    af = (
        f"aresample=192000,volume={gain}dB,alimiter=limit={limit}:attack={attack}:release={release}:level=false:latency=true,"
        f"aresample=48000,afade=t=in:d=0.011,afade=t=out:st={dur-.129}:d=0.126,apad=whole_dur={dur},atrim=duration={dur}"
    )
    samples = sp.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            *args,
            "-vn",
            "-af",
            af,
            "-ac",
            "2",
            "-ar",
            "48000",
            "-f",
            "f32le",
            "-",
        ]
    )
    pcm = np.frombuffer(samples, "<f4").reshape(-1, 2).copy()
    pcm = mix(pcm, data.get("sfx", []))
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d

    for trial in range(6):
        sp.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-f",
                "f32le",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-i",
                "-",
                "-c:a",
                "aac",
                "-b:a",
                "288k",
                "-movflags",
                "faststart",
                str(dst),
            ],
            input=pcm.tobytes(),
            check=True,
        )
        after = meter(["-i", str(dst)])
        if after[1] <= -0.4:
            break
        # Correct codec overshoot locally with a smooth, stereo-linked gain envelope.
        decoded = sp.check_output(
            ["ffmpeg", "-v", "error", "-i", str(dst), "-ar", "192000", "-ac", "2", "-f", "f32le", "-"]
        )
        peaks = (
            np.max(np.abs(np.frombuffer(decoded, "<f4").reshape(-1, 192 * 2)), axis=1)
            if len(decoded) % 1536 == 0
            else np.max(
                np.abs(np.frombuffer(decoded, "<f4")[: len(decoded) // 1536 * 384].reshape(-1, 384)),
                axis=1,
            )
        )
        margin = 1.3 + trial * 0.54
        adjust = np.maximum(0, 20 * np.log10(np.maximum(peaks, 0.00001)) + margin)
        adjust[peaks < 0.936] = 0
        smoothed = gaussian_filter1d(maximum_filter1d(adjust, size=19), 3)
        pcm *= np.power(
            10.0, -np.interp(np.arange(len(pcm)) / 48, np.arange(len(peaks)), smoothed) / 20
        )[:, None]
    if after[1] >= 0:
        raise ValueError("True peak exceeds ceiling")
    stats = dict(before=before, after=after, beats=onsets(args))
    print(path.stem, before, after, len(stats["beats"]), flush=True)
    dst.with_suffix(".json").write_text(json.dumps(stats))
    return dst, stats


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    for p in sys.argv[2:]:
        prepare(Path(p), dest)
