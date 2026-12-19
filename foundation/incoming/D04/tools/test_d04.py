# -*- coding: utf-8 -*-
"""D04 自检（标准库 unittest）。

测试分两类：
  * 纯函数/合成数据：不依赖外部文件，验证算法行为；
  * 交付数据回归：读取本任务产出的 calibration.json、points.csv、line_width.json 等
    （来源：D04/S01..S04，本任务实测产物），验证字段、排序、反算一致性与误差口径。
运行：在 tools 目录执行 `py -3.12 -m unittest test_d04 -v`。
"""
from __future__ import annotations

import csv
import json
import math
import unittest
from pathlib import Path

import numpy as np

from calibrate import least_squares
from d04_config import D04_DIR, PICK_HALF_PX, SAMPLES
from extract import FIELDS as POINT_FIELDS, convert_points
from measure_width import half_width_from_profile
from pick_points import run_centroid

SAMPLES_ORDER = ["S01", "S02", "S03", "S04"]


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class TestPureAlgorithms(unittest.TestCase):
    def test_least_squares_exact_line(self):
        xs = [0.0, 1.0, 2.0, 3.0]
        ys = [2.0 + 3.5 * x for x in xs]
        a, b, rmse, max_abs, resid = least_squares(xs, ys)
        self.assertAlmostEqual(a, 2.0, places=9)
        self.assertAlmostEqual(b, 3.5, places=9)
        self.assertAlmostEqual(rmse, 0.0, places=9)
        self.assertAlmostEqual(max_abs, 0.0, places=9)
        self.assertTrue(all(abs(r) < 1e-9 for r in resid))

    def test_least_squares_rejects_constant_x(self):
        with self.assertRaises(ValueError):
            least_squares([1.0, 1.0], [2.0, 3.0])

    def test_run_centroid_symmetric(self):
        line = np.array([255, 255, 200, 100, 50, 100, 200, 255, 255], dtype=np.uint8)
        runs = run_centroid(line, origin=10, threshold=150)
        self.assertEqual(len(runs), 1)
        self.assertAlmostEqual(runs[0]["center"], 14.0, places=6)
        self.assertEqual(runs[0]["width"], 3)

    def test_run_centroid_threshold_separates_gray(self):
        # 合成例子：中间深色芯 gray=80，两侧浅灰带 gray=130。
        # 阈值150时三段粘连；阈值105时只剩深色芯。
        line = np.array([255, 130, 130, 80, 80, 130, 130, 255], dtype=np.uint8)
        merged = run_centroid(line, origin=0, threshold=150)
        split = run_centroid(line, origin=0, threshold=105)
        self.assertEqual(merged[0]["width"], 6)
        self.assertEqual(split[0]["width"], 2)
        self.assertAlmostEqual(split[0]["center"], 3.5, places=6)

    def test_half_width_box_profile(self):
        s = np.round(np.linspace(-10.0, 10.0, 201), 3)
        vals = np.full_like(s, 255.0)
        vals[np.abs(s) <= 2.0] = 50.0
        rec = half_width_from_profile(s, vals)
        self.assertAlmostEqual(rec["threshold_core_half_px"], 2.0, delta=0.11)
        self.assertAlmostEqual(rec["fwhm_half_px"], 2.0, delta=0.11)
        self.assertEqual(rec["min_gray"], 50.0)

    def test_half_width_rejects_no_dark_core(self):
        s = np.linspace(-5.0, 5.0, 101)
        vals = np.full_like(s, 220.0)
        with self.assertRaises(ValueError):
            half_width_from_profile(s, vals)

    def test_convert_points_synthetic(self):
        cal = {
            "mapping": {
                "x_px": {"intercept": 100.0, "slope_per_kNm": 2.0},
                "y_px": {"intercept": 500.0, "slope_per_kN": -0.5},
            },
            "uncertainty_budget": {
                "normal": {"dn_kN": 10.0, "dm_kNm": 2.0},
                "heavy_overlap": {"dn_kN": 20.0, "dm_kNm": 3.0},
            },
        }
        raw = [
            {"x_px": "200", "y_px": "400", "segment": "s1", "quality": "normal"},
            {"x_px": "300", "y_px": "600", "segment": "s2", "quality": "uncertain"},
        ]
        out = convert_points(raw, cal)
        self.assertEqual([d["n_kn"] for d in out], [200.0, -200.0])  # 按 y 升序
        self.assertEqual([d["m_knm"] for d in out], [50.0, 100.0])
        self.assertEqual(out[0]["dn_kn"], 10.0)
        self.assertEqual(out[1]["dm_knm"], 3.0)
        self.assertEqual(list(out[0].keys()), POINT_FIELDS)

    def test_convert_points_rejects_bad_quality(self):
        cal = {
            "mapping": {"x_px": {"intercept": 0.0, "slope_per_kNm": 1.0},
                        "y_px": {"intercept": 0.0, "slope_per_kN": -1.0}},
            "uncertainty_budget": {"normal": {"dn_kN": 1, "dm_kNm": 1},
                                   "heavy_overlap": {"dn_kN": 1, "dm_kNm": 1}},
        }
        with self.assertRaises(ValueError):
            convert_points([{"x_px": "1", "y_px": "2", "segment": "s",
                             "quality": "unknown"}], cal)


class TestDeliveredSamples(unittest.TestCase):
    def test_fixed_sample_manifest(self):
        self.assertEqual(sorted(SAMPLES), SAMPLES_ORDER)
        expected = {"S01": ("PHC500AB120", 30), "S02": ("PHC600B130", 31),
                    "S03": ("PHC1000C130", 32), "S04": ("PHC1200AB150", 30)}
        for sid, (label, page) in expected.items():
            self.assertEqual(SAMPLES[sid]["chart_label"], label)
            self.assertEqual(SAMPLES[sid]["figure_pdf_page"], page)

    def test_line_width_feeds_calibration_budget(self):
        for sid in SAMPLES_ORDER:
            sdir = D04_DIR / sid
            lw = json.loads((sdir / "line_width.json").read_text(encoding="utf-8"))
            cal = json.loads((sdir / "calibration.json").read_text(encoding="utf-8"))
            halves = [m["threshold_core_half_px"] for m in lw["measurements"]]
            adopted = cal["uncertainty_budget"]["line_width"]["adopted_half_px"]
            self.assertAlmostEqual(adopted, round(max(halves), 1), places=6)
            self.assertGreater(adopted, 0.0)
            # 预算随 normal/heavy_overlap 增大
            nb = cal["uncertainty_budget"]["normal"]
            hb = cal["uncertainty_budget"]["heavy_overlap"]
            self.assertGreater(hb["dn_kN"], nb["dn_kN"])
            self.assertGreater(hb["dm_kNm"], nb["dm_kNm"])

    def test_points_files_schema_sorted_and_invertible(self):
        for sid in SAMPLES_ORDER:
            sdir = D04_DIR / sid
            pts = load_csv(sdir / "points.csv")
            raw = load_csv(sdir / "raw_points_px.csv")
            self.assertGreater(len(pts), 0, sid)
            self.assertEqual(len(pts), len(raw), sid)
            with (sdir / "points.csv").open(encoding="utf-8", newline="") as f:
                header = next(csv.reader(f))
            self.assertEqual(header, POINT_FIELDS, sid)
            ys = [float(r["y_px"]) for r in pts]
            self.assertEqual(ys, sorted(ys), sid)
            cal = json.loads((sdir / "calibration.json").read_text(encoding="utf-8"))
            a_m = cal["mapping"]["x_px"]["intercept"]
            b_m = cal["mapping"]["x_px"]["slope_per_kNm"]
            a_n = cal["mapping"]["y_px"]["intercept"]
            b_n = cal["mapping"]["y_px"]["slope_per_kN"]
            for p in pts:
                self.assertAlmostEqual(float(p["n_kn"]),
                                       (float(p["y_px"]) - a_n) / b_n, places=1)
                self.assertAlmostEqual(float(p["m_knm"]),
                                       (float(p["x_px"]) - a_m) / b_m, places=1)
                self.assertIn(p["quality"], ("normal", "uncertain"))
                self.assertGreater(float(p["dn_kn"]), 0.0)
                self.assertGreater(float(p["dm_knm"]), 0.0)

    def test_calibration_holdout_residuals_within_page_tolerance(self):
        # 回归检查：留出交点最大残差应小于 2 px（本任务实测最大 1.44 px）。
        for sid in SAMPLES_ORDER:
            cal = json.loads((D04_DIR / sid / "calibration.json").read_text(encoding="utf-8"))
            self.assertLess(cal["holdout_evaluation"]["x_max_abs_px"], 2.0, sid)
            self.assertLess(cal["holdout_evaluation"]["y_max_abs_px"], 2.0, sid)
            self.assertGreater(cal["mapping"]["x_px"]["slope_per_kNm"], 0.0)
            self.assertLess(cal["mapping"]["y_px"]["slope_per_kN"], 0.0)

    def test_selfcheck_all_ok(self):
        for sid in SAMPLES_ORDER:
            rows = load_csv(D04_DIR / sid / "selfcheck.csv")
            self.assertGreater(len(rows), 0, sid)
            self.assertTrue(all(r["status"] == "ok" for r in rows), sid)

    def test_errors_match_quality_budget(self):
        for sid in SAMPLES_ORDER:
            sdir = D04_DIR / sid
            cal = json.loads((sdir / "calibration.json").read_text(encoding="utf-8"))
            nb = cal["uncertainty_budget"]["normal"]
            hb = cal["uncertainty_budget"]["heavy_overlap"]
            for p in load_csv(sdir / "points.csv"):
                b = nb if p["quality"] == "normal" else hb
                self.assertEqual(float(p["dn_kn"]), b["dn_kN"])
                self.assertEqual(float(p["dm_knm"]), b["dm_kNm"])


if __name__ == "__main__":
    unittest.main()
