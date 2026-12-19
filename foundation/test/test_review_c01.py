"""C01 实测点与 C02 集成边界，禁止按曲线误差挑选配筋。"""
import csv
import statistics
import unittest

from foundation.validation import curve_compare as cmp
from foundation.validation.review_c01 import review, DATA


class ReviewTests(unittest.TestCase):
    def test_grid_and_gaps(self):
        with (DATA / "gaps.csv").open(encoding="utf8") as f:
            gaps = list(csv.reader(f, strict=True))
        self.assertEqual([len(row) for row in gaps], [7] * 6)
        with (DATA / "grid_observations.csv").open(encoding="utf8") as f:
            obs = list(csv.DictReader(f, strict=True))
        with (DATA / "points.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f, strict=True))
        for axis, train, hold, pixel, metric in (
            ("M", [0, 450, 900, 1500, 2250, 2850], [150, 300, 1050, 1800], "x_px", "m_knm"),
            ("N", [12000, 8000, 4000, 0, -3000, -4000], [2000, -1000, 6000, -2000], "y_px", "n_kn"),
        ):
            data = {int(r["value"]): float(r["px"]) for r in obs if r["axis"] == axis}
            k, h = statistics.linear_regression(train, [data[n] for n in train])
            self.assertLess(max(abs(data[n] - h - k*n) for n in hold), 1.91)
            for r in rows:
                self.assertAlmostEqual((float(r[pixel]) - h) / k, float(r[metric]), delta=0.05)

    def test_coverage_without_crossing(self):
        rows, features = review()
        self.assertEqual(len({(r["series_id"], r["point_id"]) for r in rows}), 76)
        self.assertEqual(len(rows), 76)
        for r in rows:
            self.assertEqual(r["ref_quality"], "uncertain")
            if r["point_id"] == "P15":
                self.assertEqual(r["status"], "OUT_OF_RANGE")
                self.assertEqual(r["calc_m_knm"], "")
            else:
                self.assertLess(abs(r["interpolation_delta_knm"]), 0.026)
        self.assertEqual(len(features), 16)
        missing = [r for r in features if r["quality"] == "missing"]
        self.assertEqual(len(missing), 4)
        self.assertTrue(all(r["delta_n_kn"] == r["delta_m_knm"] == "" for r in missing))

    def test_close_roots_are_not_a_shared_vertex(self):
        pts = [cmp.Point("s", "compression", "C", i, n, m, i+1)
               for i, (n, m) in enumerate([(0, 1), (2, 3), (0, 1.000000001)], 1)]
        value, status, _ = cmp.interpolate_m(1, cmp._segments(pts))
        self.assertIsNone(value)
        self.assertEqual(status, "AMBIGUOUS")
        self.assertEqual(float(cmp._fmt(1.0000000001)), 1.0000000001)
