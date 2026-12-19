"""G3 官方预览图补充复核：标定、残差和平台读数。"""
import unittest

from foundation.validation import review_r3_clean as review


class CleanPreviewReviewTests(unittest.TestCase):
    def test_calibration(self):
        cal = review.calibration()
        self.assertEqual(len(cal["x"]["grid_px"]), 19)
        self.assertEqual(len(cal["y"]["grid_px"]), 16)
        self.assertEqual(cal["x"]["grid_values"][0], 150)
        self.assertEqual(cal["x"]["grid_values"][-1], 2850)
        self.assertEqual(cal["y"]["grid_values"][0], 12000)
        self.assertEqual(cal["y"]["grid_values"][-1], -3000)
        self.assertLess(cal["x"]["max_abs_residual_px"], 0.5)
        self.assertLess(cal["y"]["max_abs_residual_px"], 0.4)
        self.assertAlmostEqual(cal["x"]["slope_px_per_unit"], 0.39842222, places=6)
        self.assertAlmostEqual(cal["y"]["slope_px_per_unit"], -0.05981162, places=6)
        n, m = review.to_nm(cal["x"]["intercept_px"], cal["y"]["intercept_px"])
        self.assertAlmostEqual(n, 0.0, places=6)
        self.assertAlmostEqual(m, 0.0, places=6)
        n, m = review.to_nm(
            cal["x"]["intercept_px"] + cal["x"]["slope_px_per_unit"] * 100.0,
            cal["y"]["intercept_px"] + cal["y"]["slope_px_per_unit"] * 500.0)
        self.assertAlmostEqual(n, 500.0, places=6)
        self.assertAlmostEqual(m, 100.0, places=6)

    def test_tension_trace_residuals(self):
        rows = review.residuals()
        self.assertEqual(len(rows), 31)
        used = [r for r in rows if r["used"]]
        self.assertEqual(len(used), 30)
        self.assertEqual(used[0]["y_px"], 942)
        self.assertEqual(used[-1]["y_px"], 971)
        self.assertEqual(rows[-1]["y_px"], 972)
        self.assertIsNone(rows[-1]["dm7"])
        summary = review.summary()
        self.assertLess(abs(summary["dm7_mean_knm"]), abs(summary["dm10_mean_knm"]))
        self.assertLess(summary["dm7_rms_knm"], summary["dm10_rms_knm"])
        # 残差仅作诊断；归属仍必须保持未定。
        self.assertEqual(summary["attribution"], "undetermined")

    def test_plateaus(self):
        summary = review.summary()
        self.assertAlmostEqual(summary["upper_plateau_n_kn"], 2288.0, delta=0.1)
        self.assertLess(abs(summary["upper_plateau_minus_hammer_kn"]), 1.0)
        self.assertGreater(abs(summary["upper_plateau_minus_top_press_end_kn"]["7x10.7"]), 100)
        self.assertAlmostEqual(summary["tension_plateau_n_kn"], -535.3, delta=0.1)
        self.assertEqual(summary["candidate_lower_kn"],
                         {"7x10.7": -535.5, "10x9.0": -544.0})
        self.assertIn("禁止按误差最小", summary["note"])


if __name__ == "__main__":
    unittest.main()
