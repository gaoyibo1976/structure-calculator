"""R3 双配筋独立平衡、峰值、截断与接口回归。"""
import csv
import json
import math
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from foundation.core.interaction import PROCESSES, _root
from foundation.main.service import capacity_at_n, interaction_curve, solve_one
from foundation.validation.r3_review import export

INPUT = Path(__file__).resolve().parents[1] / "data/inputs/inputs.json"
# G2 独立复核 p0 的固定值，不能从被测解反推
CASES = {"PHC400AB95/7x10.7": (630, 865.2853392284457),
         "PHC400AB95/10x9.0": (640, 864.4813913391085)}


def independent(key, n):
    """以钢筋拉区合力、剩余预压与受压合力作平衡，二分后用形心距求矩。"""
    ap, p0 = CASES[key]
    concrete = math.pi * (200**2 - 105**2) * 33.746
    lo, hi = 0.0, 1.0
    for _ in range(64):
        x = (lo + hi) / 2
        y = 0.45 * (1 - x)
        net = concrete * x + ap * (400 * x - 1000 * y - (1 - y) * p0)
        if net < n * 1000:
            lo = x
        else:
            hi = x

    def arc(f, radius):
        angle = math.pi * f
        return radius * math.sin(angle) / angle

    b = (concrete * x * arc(x, 152.5) + ap * 400 * x * arc(x, 154)
         + (1000 - p0) * ap * y * arc(y, 154))
    return b / 1e6 - max(0, n) / 50


class InteractionTests(unittest.TestCase):
    def test_review_package(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            export(dest)
            with (dest / "points.csv").open(encoding="utf8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 524)
            self.assertEqual(len({(r["series_id"], r["segment"], r["seq"]) for r in rows}), 524)
            self.assertTrue(all(r["status"] == "OK" for r in rows))
            self.assertEqual(len(json.loads((dest / "bounds.json").read_text(encoding="utf8"))), 4)
            self.assertTrue(ET.parse(dest / "curves.svg").getroot().tag.endswith("svg"))

    def test_tighter_search_and_process_equivalence(self):
        from foundation.core.models import SIGNED, Material
        from foundation.core.interaction import Envelope
        for spec in SIGNED:
            env = Envelope.build(spec, Material(), "top_press")
            peak, end, _ = env.bounds()
            for f, a, b, root in [(env.gradient, 0, env.axial_cap_kn, peak),
                                  (env.external, peak.n_kn, env.axial_cap_kn, end)]:
                tight = _root(f, a, b, width=1e-12)
                self.assertAlmostEqual(root.n_kn, tight.n_kn, delta=1e-10)
            for n in (-300, 0, 800, 2000):
                a = capacity_at_n(INPUT, spec.key, "hammer", n)
                b = capacity_at_n(INPUT, spec.key, "side_press", n)
                self.assertEqual(a["m_knm"], b["m_knm"])
                self.assertEqual(a["upper_kn"], b["upper_kn"])

    def test_forward_inverse_and_independent(self):
        for key in CASES:
            for process in PROCESSES:
                data = interaction_curve(INPUT, key, process, 32)
                self.assertEqual(data["status"], "OK")
                self.assertEqual(len(data["points"]), 67)
                for p in data["points"]:
                    n = p["n_kn"]
                    self.assertAlmostEqual(p["m_knm"], independent(key, n), delta=1e-9)
                    self.assertLessEqual(abs(p["residual_n"]), 1e-6)
                    self.assertLessEqual(abs(p["residual_nmm"]), 1e-3)
                    self.assertGreaterEqual(p["m_knm"], 0)
                    inv = capacity_at_n(INPUT, key, process, n)
                    self.assertEqual(inv["status"], "OK")
                    self.assertAlmostEqual(p["m_knm"], inv["m_knm"], delta=1e-9)
                json.dumps(data, allow_nan=False)

    def test_branches_zero_and_eccentricity(self):
        for key in CASES:
            curve = interaction_curve(INPUT, key, "hammer")
            pure = solve_one(INPUT, key)["values"]["mr_knm"]
            self.assertEqual([p["branch"] for p in curve["points"] if p["n_kn"] == 0],
                             ["tension", "compression"])
            self.assertAlmostEqual(capacity_at_n(INPUT, key, "hammer", 0)["m_knm"], pure)
            for n in (-300, 0, 800, 1000, 2000):
                p = capacity_at_n(INPUT, key, "hammer", n)
                self.assertAlmostEqual(p["internal_knm"] - p["m_knm"], max(0, n) * 0.02)
                self.assertAlmostEqual(p["m_knm"], independent(key, n), delta=1e-9)

    def test_edges_and_plateaus(self):
        for key, (ap, _) in CASES.items():
            for process in PROCESSES:
                result = interaction_curve(INPUT, key, process)
                lo, hi = result["lower_kn"], result["upper_kn"]
                self.assertAlmostEqual(lo, -0.85 * ap)
                for n in (lo, lo + 1e-6, hi - 1e-6, hi):
                    self.assertEqual(capacity_at_n(INPUT, key, process, n)["status"], "OK")
                for n in (lo - 1e-6, hi + 1e-6):
                    bad = capacity_at_n(INPUT, key, process, n)
                    self.assertEqual(bad["status"], "OUT_OF_DOMAIN")
                    self.assertNotIn("m_knm", bad)
                self.assertGreater(result["platforms"][0]["m_max_knm"], 0)
                if process == "top_press":
                    self.assertEqual(result["upper_control"], "ZERO_MOMENT")
                    self.assertLess(hi, result["axial_cap_kn"])
                    self.assertEqual(len(result["platforms"]), 1)
                    self.assertAlmostEqual(independent(key, hi), 0, delta=1e-9)
                    self.assertEqual(result["points"][-1]["m_knm"], 0)
                    self.assertEqual(capacity_at_n(INPUT, key, process, 2500)["status"], "OUT_OF_DOMAIN")
                else:
                    self.assertEqual(result["upper_control"], "AXIAL_CAP")
                    self.assertEqual(hi, result["axial_cap_kn"])
                    self.assertEqual(len(result["platforms"]), 2)
                    self.assertGreater(result["points"][-1]["m_knm"], 0)

    def test_peak_by_independent_ternary_search(self):
        for key in CASES:
            coarse = interaction_curve(INPUT, key, "hammer", 3)
            dense = interaction_curve(INPUT, key, "top_press", 512)
            peak = coarse["peak"]
            lo, hi = 0, coarse["upper_kn"]
            for _ in range(75):
                a, b = (2 * lo + hi) / 3, (lo + 2 * hi) / 3
                if independent(key, a) < independent(key, b):
                    lo = a
                else:
                    hi = b
            self.assertAlmostEqual(peak["n_kn"], (lo + hi) / 2, delta=1e-4)
            self.assertAlmostEqual(peak["m_knm"], independent(key, lo), delta=1e-9)
            self.assertAlmostEqual(peak["n_kn"], dense["peak"]["n_kn"], delta=1e-9)
            for curve in (coarse, dense):
                self.assertEqual(curve["peak"]["m_knm"], max(p["m_knm"] for p in curve["points"]))
                self.assertLessEqual(curve["peak_search"]["width_kn"], 1e-10)

    def test_no_default_or_unsupported_mode(self):
        key = next(iter(CASES))
        for n in (True, float("nan"), -math.inf, 10**400, "800", None):
            self.assertEqual(capacity_at_n(INPUT, key, "hammer", n)["status"], "INVALID_INPUT")
        for steps in (1, -1, 10001, None, True, 3.5):
            self.assertEqual(interaction_curve(INPUT, key, "hammer", steps)["status"], "INVALID_INPUT")
        self.assertEqual(interaction_curve(INPUT, key, "auto")["status"], "INVALID_INPUT")
        self.assertEqual(interaction_curve(INPUT, "PHC400AB95", "hammer")["status"], "AMBIGUOUS")
        self.assertEqual(interaction_curve(INPUT, "other", "hammer")["status"], "INVALID_INPUT")

    def test_root_direction_and_fail_closed(self):
        for sign in (-1, 1):
            f = lambda x: sign * (x - 3)
            self.assertAlmostEqual(_root(f, 0, 5).n_kn, 3)
            self.assertEqual(_root(f, 0, 3).n_kn, 3)
            self.assertEqual(_root(f, 3, 5).n_kn, 3)
            with self.assertRaises(ArithmeticError):
                _root(f, 4, 5)
            with self.assertRaises(ArithmeticError):
                _root(f, 0, 5, limit=1)
        with patch("foundation.core.interaction._root", side_effect=ArithmeticError("未收敛")):
            result = interaction_curve(INPUT, next(iter(CASES)), "hammer")
            self.assertEqual(result["status"], "NON_CONVERGED")
            self.assertNotIn("points", result)
