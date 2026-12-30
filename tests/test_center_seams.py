"""Regressions for center seams."""

import json
import unittest
from pathlib import Path

from bordertileatlas import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="center_seams"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class CenterSeamsTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("center_seams.report"))
        self.assertEqual(data, example())

    def test_center_seam_moves_into_context(self):
        got = analyze(example(), ROOT)
        last = got["details"]["windows"][-1]
        self.assertEqual(last["ownership"], [5, 4, 5, 3])
        self.assertEqual(last["local_crop"], [1, 1, 5, 3])
        self.assertEqual(got["summary"]["owned_pixels"], 70)

    def test_full_reconstruction_including_odd_overlap_and_short_tail(self):
        for size in range(1, 19):
            for stride in range(1, 7):
                data = dict(example(), width=size, stride_x=stride)
                windows = analyze(data, ROOT)["details"]["windows"]
                pixels = []
                for plan in windows:
                    x, y, _, _ = plan["window"]
                    u, v, w, h = plan["local_crop"]
                    ax, ay, rw, rh = plan["ownership"]
                    self.assertEqual((x + u, y + v, w, h), (ax, ay, rw, rh))
                    self.assertLessEqual(u + w, plan["valid"][0])
                    self.assertLessEqual(v + h, plan["valid"][1])
                    pixels.extend((xx, yy) for xx in range(ax, ax + w) for yy in range(ay, ay + h))
                self.assertEqual(sorted(pixels), [(x, y) for x in range(size) for y in range(7)])

    def test_single_tile_and_default_mode(self):
        data = example("flagged")
        self.assertEqual(analyze(data, ROOT), analyze(dict(data, ownership_mode="stride"), ROOT))
        single = analyze(dict(data, ownership_mode="center"), ROOT)
        self.assertEqual(single["details"]["windows"][0]["local_crop"], [0, 0, 2, 3])

    def test_invalid_mode(self):
        for mode in (True, None, "blend"):
            with self.assertRaises(ValueError):
                analyze(dict(example(), ownership_mode=mode), ROOT)
