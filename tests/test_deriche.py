"""Regression checks for the archived counts and output comparator."""
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "experiments/deriche"
COMPARE = ROOT / "p2/polybench-c-4.2.1-beta/compare_deriche.py"


class DericheTests(unittest.TestCase):
    def test_archives(self):
        self.assertEqual(subprocess.check_output([sys.executable, LAB / "extract.py"]),
                         (LAB / "counts.csv").read_bytes())
        with (LAB / "counts.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 48)
        for r in rows:
            if r["variant"] == "base" and r["scope"] == "vertical":
                predicted = 0 if r["width"] == "32" else 2 * 720 * 480
                self.assertEqual((int(r["D1mr"]), int(r["D1mw"])), (predicted, predicted))

    def compare(self, a, b, expected):
        with TemporaryDirectory() as folder:
            left, right = (Path(folder) / name for name in ("base", "tile"))
            left.write_text(a)
            right.write_text(b)
            result = subprocess.run([sys.executable, COMPARE, left, right],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_mixed_tolerance(self):
        self.compare("0 1", "9e-7 1.000009", 0)
        self.compare("0 1", "1.1e-6 1", 1)
        self.compare("0 1", "0 1.00002", 1)

    def test_reject_bad_dumps(self):
        for value in ("", "nan", "1 -inf", "1 garbage", "==BEGIN DUMP_ARRAYS==\n1"):
            with self.subTest(value=value):
                self.compare(value, value, 1)
        self.compare("1 2", "1", 1)


if __name__ == "__main__":
    unittest.main()
