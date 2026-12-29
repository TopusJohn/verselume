"""Edits must preserve the selected hook independently of the poster."""

from pathlib import Path
import sys, unittest, json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts" / "studio"))
from review import inspect_edit, compare_signal


class TestReview(unittest.TestCase):
    def setUp(self):
        self.edit = dict(
            start=8,
            id="01",
            frames=120,
            shots=[dict(f=0)],
            lyrics=[
                dict(f=0, text="夜航", poster=True),
                dict(f=20, text="夜|航"),
                dict(f=52, text="夜 航"),
                dict(f=90, text="灯亮了。"),
            ],
            selection=dict(
                section="双副歌",
                in_window=[7.88, 8.04],
                out_window=[11.91, 12.09],
                first="夜航",
                last="灯亮了",
                required={"夜航": 2},
            ),
        )

    def test_full(self):
        self.assertEqual(inspect_edit(self.edit)["errors"], [])
        sample = json.loads((root / "references/portrait.json").read_text())
        self.assertEqual(inspect_edit(sample)["errors"], [])

    def test_poster_cannot_replace_a_sung_hook(self):
        self.edit["lyrics"][1]["text"] = "航"
        errors = inspect_edit(self.edit)["errors"]
        self.assertIn("first", errors)
        self.assertIn("missing:夜航", errors)

    def test_an_early_fade_even_with_all_the_captions(self):
        self.edit["frames"] = 103
        self.assertIn("out_window", inspect_edit(self.edit)["errors"])

    def test_offset(self):
        import numpy as np

        ref = np.random.default_rng(2).integers(-2000, 2000, 24000, dtype="<i2").tobytes()
        self.assertEqual(compare_signal(ref, bytes(2400) + ref[:-2400])["lag_ms"], 50)
        with self.assertRaises(RuntimeError):
            compare_signal(ref, bytes(len(ref)))

    def test_next_singer(self):
        self.edit["lyrics"].append(dict(f=111, text="清晨"))
        result = inspect_edit(self.edit)
        self.assertIn("last", result["errors"])
        self.assertIn("dense@111", result["review"])

    def test_no_plan(self):
        del self.edit["selection"]
        self.assertIn("missing-section", inspect_edit(self.edit)["errors"])
