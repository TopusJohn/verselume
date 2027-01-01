from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "studio"))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "scripts"))
import scene_audit as audit


def record(name):
    rows = [{"f": i*30, "text": "细 雨", "dur": 30, "a": "细", "b": "雨", "style": fx}
            for i, fx in enumerate(("turn", "turn", "wave", "hush"))]
    return {"id": name, "frames": 120, "lyrics": rows,
            "motion_samples": [[10, 0, .5, .7, "body", False]],
            "visible_props": [[0, "drop", 6], [32, "DROP", 9], [61, "key", 1]]}


class SceneAudit(unittest.TestCase):
    def test_duplicate_detection_ignores_prop_colors(self):
        a, b = record("A"), record("B")
        b["id"] = "blue"
        result = audit.batch([a, b], minimum=1)
        self.assertEqual(result["similar_sequences"], [["A", "blue", 1.]])
        self.assertFalse(result["clips"][0]["errors"])
        self.assertEqual(result["clips"][0]["visible"], 1)
        self.assertIn("hidden-key@61", result["clips"][0]["review"])

    def test_wording_and_time(self):
        a = record("C")
        a["lyrics"][0].update(b="云", offset=30)
        a["lyrics"][2]["dur"] = 31
        self.assertEqual(audit.inspect(a)["errors"], ["wording@0", "word-delay@0", "time@90"])

    def test_old_and_out_of_range(self):
        a = record("D")
        del a["visible_props"]
        a["motion_samples"][0][2] = 1.2
        r = audit.inspect(a)
        self.assertIsNone(r["visible"])
        self.assertIn("off-screen@10", r["errors"])
        self.assertIn("visibility-not-measured", r["review"])

    def test_static_frame_does_not_block(self):
        a = record("E")
        a["motion_samples"] = [[i, 0, .45, .7, "set", False] for i in range(12)]
        r = audit.inspect(a)
        self.assertIn("same-location", r["review"])
        self.assertFalse(r["errors"])



class MotionTests(unittest.TestCase):
    def test_cut_holds_then_reanchors(self):
        from lustre import pose
        keys = [[0, .2, .4, -6, .9], [10, .6, .6, 6, 1.1], [15, .7, .2, 0, 1, True]]
        self.assertEqual(pose(keys, 5), (.4, .5, 0, 1))
        self.assertEqual(pose(keys, 14), (.6, .6, 6, 1.1))
        self.assertEqual(pose(keys, 15), (.7, .2, 0, 1))
        with self.assertRaises(ValueError):
            pose(keys[::-1], 7)

    def test_two_lines_and_gleam_track_together(self):
        from lustre import phrase
        from unittest.mock import Mock
        draw = Mock()
        cue = {"text": "云里|来信", "motion": [[0, .38, .4, 2, 1], [16, .62, .6, 4, 1]]}
        phrase(draw, cue, 8, 40, "#abcdef", 0)
        prefix, head = draw.text.call_args_list
        self.assertAlmostEqual(prefix.args[1], .5)
        self.assertAlmostEqual(head.args[1], .5)
        self.assertAlmostEqual(head.args[2], .5)
        self.assertEqual(head.args[7], 3)
        draw.spark.assert_called_once()
