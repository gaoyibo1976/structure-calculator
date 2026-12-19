# -*- coding: utf-8 -*-
"""C01 v2 标定复算、误差口径、分段与坐标转换测试（仅标准库）。

运行：
    py -3.12 -m unittest test_c01 -v
"""
from __future__ import annotations

import csv
import json
import math
import os
import unittest
from pathlib import Path

import calibrate as cal_mod

HERE = os.path.dirname(os.path.abspath(__file__))


def p(name):
    return os.path.join(HERE, name)


class CalibrationRecomputeTest(unittest.TestCase):
    def setUp(self):
        self.cal = json.loads(Path(p("calibration.json")).read_text(encoding="utf-8"))
        self.m_obs, self.n_obs = cal_mod.load_observations(p("grid_observations.csv"))

    def test_train_intersections_at_least_4_and_holdout_at_least_2(self):
        self.assertGreaterEqual(len(cal_mod.TRAIN_INTERSECTIONS), 4)
        self.assertGreaterEqual(len(cal_mod.HOLDOUT_INTERSECTIONS), 2)

    def test_holdout_covers_target_curve_area(self):
        near = [(m, n) for m, n in cal_mod.HOLDOUT_INTERSECTIONS
                if m <= 300 and -1000 <= n <= 2000]
        self.assertGreaterEqual(len(near), 2, "留出交点应覆盖 PHC400 目标附近")

    def test_coefficients_recomputed_from_observations_match_json(self):
        train = cal_mod.build_intersections(
            cal_mod.TRAIN_INTERSECTIONS, self.m_obs, self.n_obs)
        a_m, b_m, _, _, _ = cal_mod.least_squares(
            [q["M_kNm"] for q in train], [q["x_px"] for q in train])
        a_n, b_n, _, _, _ = cal_mod.least_squares(
            [q["N_kN"] for q in train], [q["y_px"] for q in train])

        mp = self.cal["mapping"]["x_px"]
        np_ = self.cal["mapping"]["y_px"]
        self.assertAlmostEqual(a_m, mp["intercept"], places=2)
        self.assertAlmostEqual(b_m, mp["slope_per_kNm"], places=5)
        self.assertAlmostEqual(a_n, np_["intercept"], places=2)
        self.assertAlmostEqual(b_n, np_["slope_per_kN"], places=5)

    def test_holdout_residuals_independent_and_small(self):
        # 留出点不参与拟合；实测网格规则，最大残差应在数像素内（回归保护）。
        ho = self.cal["holdout_evaluation"]
        self.assertEqual(len(ho["points"]), len(cal_mod.HOLDOUT_INTERSECTIONS))
        self.assertLessEqual(ho["x_max_abs_px"], 5.0)
        self.assertLessEqual(ho["y_max_abs_px"], 5.0)
        for q in ho["points"]:
            self.assertIn("x_residual_px", q)
            self.assertIn("y_residual_px", q)
            self.assertIn("x_pred_px", q)

    def test_origin_and_local_scale_recorded(self):
        sc = self.cal["scale_check"]
        self.assertAlmostEqual(sc["origin_deviation"]["M0_observed_x"],
                               self.m_obs[0.0]["px"], places=1)
        self.assertAlmostEqual(sc["origin_deviation"]["N0_observed_y"],
                               self.n_obs[0.0]["px"], places=1)
        self.assertTrue(sc["M_spacing_per_150"]["target_local_gaps"])
        self.assertTrue(sc["N_spacing_per_1000"]["target_local_gaps"])

    def test_line_width_measured_and_adopted(self):
        lw = self.cal["uncertainty_budget"]["line_width"]
        self.assertIsNotNone(lw)
        self.assertGreaterEqual(lw["adopted_half_px"], 4.0)


class CoordinateTransformTest(unittest.TestCase):
    def setUp(self):
        cal = json.loads(Path(p("calibration.json")).read_text(encoding="utf-8"))
        self.a_m = cal["mapping"]["x_px"]["intercept"]
        self.b_m = cal["mapping"]["x_px"]["slope_per_kNm"]
        self.a_n = cal["mapping"]["y_px"]["intercept"]
        self.b_n = cal["mapping"]["y_px"]["slope_per_kN"]

    def test_roundtrip(self):
        for x, y in [(952.81, 2727.87), (1130.0, 2551.0), (997.4, 2795.0)]:
            m = (x - self.a_m) / self.b_m
            n = (y - self.a_n) / self.b_n
            self.assertAlmostEqual(self.a_m + self.b_m * m, x, places=6)
            self.assertAlmostEqual(self.a_n + self.b_n * n, y, places=6)

    def test_known_axes(self):
        # M=0 约为 N 轴 x≈953；N=0 约为 M 轴 y≈2728。
        self.assertAlmostEqual(self.a_m, 953.4, delta=2.0)
        self.assertAlmostEqual(self.a_n, 2727.9, delta=2.0)
        # 每 150 kN·m 约 177 px，每 1000 kN 约 178 px（首版错误尺度的回归）。
        self.assertAlmostEqual(150 * self.b_m, 177.3, delta=4.0)
        self.assertAlmostEqual(1000 * abs(self.b_n), 177.7, delta=4.0)


class PointsCsvTest(unittest.TestCase):
    EXPECTED_HEADER = ["x_px", "y_px", "n_kn", "m_knm",
                       "dn_kn", "dm_knm", "segment", "quality"]

    def setUp(self):
        with open(p("raw_points_px.csv"), encoding="utf-8-sig", newline="") as f:
            raw = list(csv.DictReader(f))
        self.raw_by_xy = {(f"{float(r['x_px']):.1f}", f"{float(r['y_px']):.1f}"): r
                          for r in raw}
        self.cal = json.loads(Path(p("calibration.json")).read_text(encoding="utf-8"))
        raw_bytes = Path(p("points.csv")).read_bytes()
        self.assertFalse(raw_bytes.startswith(b"\xef\xbb\xbf"), "points.csv 不应带 BOM")
        reader = csv.reader(raw_bytes.decode("utf-8").splitlines())
        self.header = next(reader)
        self.rows = list(csv.DictReader(raw_bytes.decode("utf-8").splitlines()))

    def test_header_and_count(self):
        self.assertEqual(self.header, self.EXPECTED_HEADER)
        self.assertEqual(len(self.rows), len(self.raw_by_xy))
        self.assertGreaterEqual(len(self.rows), 10)

    def test_fields_finite_enum_and_unique(self):
        seen = set()
        prev_n = None
        for i, r in enumerate(self.rows):
            for k in ["x_px", "y_px", "n_kn", "m_knm", "dn_kn", "dm_knm"]:
                self.assertTrue(math.isfinite(float(r[k])), (i, k))
            self.assertGreater(float(r["dn_kn"]), 0)
            self.assertGreater(float(r["dm_knm"]), 0)
            self.assertIn(r["segment"], {"compression", "tension"})
            self.assertIn(r["quality"], {"clear", "uncertain", "missing", "gap"})
            key = (r["x_px"], r["y_px"])
            self.assertNotIn(key, seen, f"重复点 {key}")
            seen.add(key)
            n = float(r["n_kn"])
            if prev_n is not None:
                # 点沿 y 递增描记，N 总体单调下降；N=0 横轴处允许取整符号微扰。
                self.assertLessEqual(n, prev_n + 1.0)
            prev_n = n

    def test_error_bars_match_calibration_budget_by_pick(self):
        for r in self.rows:
            raw = self.raw_by_xy[(r["x_px"], r["y_px"])]
            bud = self.cal["uncertainty_budget"][raw["pick_class"]]
            self.assertEqual(r["dn_kn"], f"{bud['dn_kN']:.1f}")
            self.assertEqual(r["dm_knm"], f"{bud['dm_kNm']:.1f}")

    def test_segments_present(self):
        segs = {r["segment"] for r in self.rows}
        self.assertIn("compression", segs)
        self.assertIn("tension", segs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
