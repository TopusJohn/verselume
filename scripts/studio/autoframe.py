"""Write a new timeline with optional face-aware crop keyframes on macOS."""

from pathlib import Path
import argparse, json, shutil, subprocess as sp, sys, tempfile
from follow import follow


def detect(binary, source, boxes):
    args = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "3",
        "-i",
        str(source),
        "-an",
        "-vf",
        "fps=6:start_time=0:round=up,scale=512:288",
        "-pix_fmt",
        "bgra",
        "-f",
        "rawvideo",
        "-",
    ]
    with boxes.open("wb") as stream, sp.Popen(args, stdout=sp.PIPE) as ff:
        with ff.stdout:
            result = sp.run([str(binary)], stdin=ff.stdout, stdout=stream)
        result.check_returncode()
        if ff.wait():
            raise RuntimeError(f"Failed to decode {source.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sys.platform != "darwin" or not shutil.which("clang"):
        parser.error("Vision requires macOS and clang. Set centers manually on other platforms.")
    src = args.timeline.resolve()
    dst = args.output.resolve()
    if dst.exists() or dst.parent != src.parent:
        parser.error("Choose a new filename next to the input JSON to preserve relative paths.")
    data = json.loads(src.read_text(encoding="utf-8"))
    updated = 0
    with tempfile.TemporaryDirectory() as folder:
        detector = Path(folder) / "locate"
        sp.run(
            [
                "clang",
                "-O2",
                "-fobjc-arc",
                "-framework",
                "Foundation",
                "-framework",
                "Vision",
                "-framework",
                "CoreVideo",
                "-framework",
                "CoreGraphics",
                str(Path(__file__).with_name("locate.m")),
                "-o",
                str(detector),
            ],
            check=True,
        )
        cache = {}
        shots = data["shots"]
        for index, shot in enumerate(shots):
            if shot.get("centers") or shot.get("follow") is False or shot.get("still"):
                continue
            length = (shots[index + 1]["f"] if index + 1 < len(shots) else data["frames"]) - shot["f"]
            file = (src.parent / shot["file"]).resolve()
            if file not in cache:
                cache[file] = Path(folder) / f"{len(cache)}.boxes"
                detect(detector, file, cache[file])
            follow(shot, length, cache[file])
            updated += bool(shot.get("centers"))
    with dst.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Added crop keys to {updated} of {len(shots)} shots. Check multi-person shots manually.")


if __name__ == "__main__":
    main()
