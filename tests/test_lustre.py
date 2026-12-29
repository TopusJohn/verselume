"""Offline regression checks for the public lustre preset."""

import sys
import unittest
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/studio"))
import portrait
from realprops import BUILTIN, CROPS, photo
from cue_audit import inspect


class LustreTests(unittest.TestCase):
    def test_atlas(self):
        self.assertEqual(len(BUILTIN), 131)
        for key in CROPS:
            with self.subTest(name=key):
                image, size = photo(key, "#70c2ff")
                self.assertGreater(size, 70)
                self.assertTrue(image.getbbox())

    def test_clean_plate(self):
        src = Image.new("RGB", (180, 320), "#c9bca5")
        full = portrait.plate(src, {}, 320, "letter", False, True)
        self.assertEqual(len(full.getcolors()), 1)
        classic = portrait.plate(src, {}, 320, "letter", False)
        self.assertNotEqual(classic.getpixel((60, 5)), classic.getpixel((60, 220)))

    def test_delayed_accent(self):
        def frame(i, glow):
            canvas = Image.new("RGB", (360, 640))
            d = portrait.Design(canvas, i, clean=True)
            cue = dict(text="雨", f=0, fx="lustre", hit=5, glow=glow, spark=False)
            portrait.lyric(d, {"look": "letter"}, i, cue, 23, 0)
            return canvas

        self.assertIsNone(frame(4, "#2c80ff").getbbox())
        plain = frame(9, None)
        self.assertTrue(plain.getbbox())
        self.assertTrue(ImageChops.difference(plain, frame(9, "#2c80ff")).getbbox())

    def test_dedup_and_overlap(self):
        clip = dict(id="01", frames=80, photos=[
            [2, 19, "watch", .2, .31, .2], [8, 24, "WATCH", .7, .4, .21],
            [12, 25, "home", .52, .44, .21]])
        result = inspect(clip, 3)
        self.assertEqual(result["unique"], 2)
        self.assertEqual(len(result["review"]), 2)
        self.assertIn("too-few-distinct-props", result["errors"])
        self.assertFalse(inspect(clip, 2)["errors"])
