import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bordertileatlas import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "bordertileatlas",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "bordertileatlas", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_exact_ownership(self):
        from collections import Counter

        for w in range(1, 10):
            for h in range(1, 9):
                r = analyze(dict(GOOD, width=w, height=h), ROOT)
                seen = Counter()
                for part in r["details"]["windows"]:
                    x, y, ww, hh = part["ownership"]
                    seen.update((i, j) for i in range(x, x + ww) for j in range(y, y + hh))
                self.assertEqual(seen, Counter({(i, j): 1 for i in range(w) for j in range(h)}))

    def test_small(self):
        self.assertEqual(analyze(BAD, ROOT)["summary"]["padded_pixels"], 58)

    def test_stride(self):
        with self.assertRaises(ValueError):
            analyze(dict(GOOD, stride_x=5), ROOT)
