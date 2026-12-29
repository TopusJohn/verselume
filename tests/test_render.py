"""Small, offline checks for the public package."""

from pathlib import Path
import sys, json, tempfile, unittest, subprocess, shutil, re
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
STUDIO = SCRIPTS / "studio"
sys.path.insert(0, str(STUDIO))
import portrait
from follow import follow, crop_expression
from realprops import photo, NAMES, MORE
from wordmarks import stamp
from soundfx import mix


def run(*args):
    subprocess.run([sys.executable, *map(str, args)], check=True)


class TestRender(unittest.TestCase):
    def test_framing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "faces"
            path.write_text("0 0.40 0.50 0.11 0.14\n1 0.44 0.50 0.11 0.14\n2 0.49 0.51 0.11 0.14\n")
            shot = {"center": 0.44, "start": 0}
            follow(shot, 12, path)
            self.assertLess(shot["centers"][0][1], shot["centers"][-1][1])
        self.assertEqual(crop_expression([[0, 0]], 1920, 608), "'0'")
        with self.assertRaises(ValueError):
            crop_expression([[5, 0.4], [5, 0.6]], 1920, 608)

    def test_objects(self):
        for name in NAMES + MORE + ["sour"]:
            obj, width = photo(name, "#f8e6c1")
            self.assertTrue(obj.getbbox())
            self.assertGreater(width, 100)
        for name in ["mill", "wechat", "toyota"]:
            self.assertTrue(stamp(name, "#ffffff").getbbox())

    def test_hit_timing(self):
        pcm = np.zeros((48000, 2))
        sound = mix(pcm, [[12, "glass", 0.15]])
        self.assertTrue(np.all(sound[: 12 * 1600] == 0))
        self.assertGreater(np.abs(sound).max(), 0.0)
        self.assertEqual(sound.shape, pcm.shape)

    def test_looks(self):
        for key in portrait.STYLES:
            canvas = Image.new("RGB", (180, 320))
            d = portrait.Design(canvas, 5)
            cfg = dict(look=key, title="夜航", artist="VerseLume")
            portrait.poster(d, cfg)
            for fx in ["shine", "stamp", "dust", "reveal", "stair", "lift", "flash", "echo", None]:
                row = dict(text="夜航", f=0, fx=fx)
                portrait.lyric(d, cfg, 5, row, 15, 0.1)
            self.assertTrue(canvas.getbbox())

    def test_examples(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "demo"
            run(SCRIPTS / "demo.py", dest, "--width", 180)
            basic = re.search(r"```json\s+(.*?)\s+```", (ROOT / "SKILL.md").read_text(), re.S)[1]
            (dest / "basic.json").write_text(basic)
            run(SCRIPTS / "render.py", dest / "basic.json", dest / "basic.mp4", "--width", 180)
            shutil.copy(ROOT / "references/frames.json", dest)
            run(SCRIPTS / "motion.py", dest / "frames.json", dest / "motion.mp4", "--width", 180)
            config = json.loads((dest / "night.json").read_text())
            config.pop("clean", None)  # Pre-lustre timelines must still render.
            config["marks"] = [[5, 34, "toyota", 0.2, 0.24, 0.15]]
            config["shots"][0]["centers"] = [[0, 0.43], [35, 0.48]]
            (dest / "test.json").write_text(json.dumps(config))
            run(STUDIO / "portrait.py", dest / "test.json", "--width", 180, "--out", dest / "check")
            run(STUDIO / "verify.py", dest / "check", dest / "test.json")
            run(STUDIO / "review.py", dest / "check", dest / "test.json", "--out", dest / "reports")
            for item in ("in.wav", "out.wav", "sheet.jpg", "review.json"):
                self.assertTrue((dest / "reports" / config["id"] / item).stat().st_size)
            if sys.platform == "darwin" and shutil.which("clang"):
                run(STUDIO / "autoframe.py", dest / "night.json", dest / "tracked.json")


if __name__ == "__main__":
    unittest.main()
