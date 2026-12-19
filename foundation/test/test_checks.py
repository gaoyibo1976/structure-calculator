"""R5 组合判定：图集工况、标准组合抗裂、缺失条件与边界。"""
import unittest
from pathlib import Path

from foundation.core.checks import CalculationOptions, LoadCase, check_load as core_check
from foundation.core.interaction import Envelope
from foundation.core.models import Material, SIGNED
from foundation.core.section import solve_section
from foundation.main.service import (capacity_at_n, check_load, interaction_curve,
                                      solve_many, solve_one)

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "foundation/data/inputs/full_phc.json"
KEY = "PHC400AB95/7x10.7"
PILE = SIGNED[0]
MATERIAL = Material()


def options(**changes: object) -> CalculationOptions:
    values = dict(process="hammer", environment="二b", section_region="pile_body",
                  needs_buckling=False, eta=1.0, eta_source="unit-test-confirmed",
                  moment_basis="first_order_untreated")
    values.update(changes)
    return CalculationOptions(**values)  # type: ignore[arg-type]


def by_id(result: dict, check_id: str) -> dict:
    return next(check for check in result["checks"] if check["id"] == check_id)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.values = solve_section(PILE, MATERIAL)
        self.model = Envelope.build(PILE, MATERIAL, "hammer")

    def test_design_capacity_pass_and_fail_use_absolute_moment(self):
        capacity = self.model.external(800.0)
        standard = LoadCase(0.0, self.values["mcr2_knm"])
        good = core_check(PILE, MATERIAL, options(), design=LoadCase(800.0, capacity),
                          standard=standard)
        self.assertEqual(good["status"], "OK")
        self.assertEqual(good["mode"], "atlas")
        self.assertEqual(good["conclusion"], "PASS")
        self.assertEqual(by_id(good, "design_bearing")["status"], "PASS")
        for moment in (capacity + 1e-6, -(capacity + 1e-6)):
            bad = core_check(PILE, MATERIAL, options(), design=LoadCase(800.0, moment),
                             standard=standard)
            self.assertEqual(by_id(bad, "design_bearing")["status"], "FAIL")
            self.assertEqual(bad["conclusion"], "FAIL")

    def test_standard_crack_levels_by_environment(self):
        standard = LoadCase(0.0, 50.0)
        level2 = core_check(PILE, MATERIAL, options(), standard=standard)
        self.assertEqual(by_id(level2, "service_bending")["control_level"], 2)
        self.assertEqual(by_id(level2, "service_bending")["status"], "PASS")
        self.assertIn("design", level2["missing"])
        self.assertEqual(level2["conclusion"], "UNDETERMINED")
        self.assertGreater(self.values["mcr2_knm"], 50.0)
        self.assertLess(self.values["mcr1_knm"], 50.0)

        level1 = core_check(PILE, MATERIAL, options(environment="三a"), standard=standard)
        self.assertEqual(by_id(level1, "service_bending")["control_level"], 1)
        self.assertEqual(by_id(level1, "service_bending")["status"], "FAIL")
        self.assertEqual(level1["conclusion"], "FAIL")

        bad_env = core_check(PILE, MATERIAL, options(environment="一类"), standard=standard)
        self.assertEqual(bad_env["conclusion"], "UNDETERMINED")
        self.assertTrue(all(c["status"] == "UNVERIFIED" for c in bad_env["checks"]
                            if c["category"] == "serviceability"))

    def test_axial_tension_demand_not_compression_abs(self):
        limit = self.values["ncr2_kn"]
        ok = core_check(PILE, MATERIAL, options(), standard=LoadCase(-limit, 0.0))
        self.assertEqual(by_id(ok, "service_axial_tension")["status"], "PASS")
        fail = core_check(PILE, MATERIAL, options(), standard=LoadCase(-limit - 0.01, 0.0))
        self.assertEqual(by_id(fail, "service_axial_tension")["status"], "FAIL")
        compressed = core_check(PILE, MATERIAL, options(), standard=LoadCase(1000.0, 0.0))
        self.assertEqual(by_id(compressed, "service_axial_tension")["demand_tension_kn"], 0.0)
        self.assertEqual(by_id(compressed, "service_axial_tension")["status"], "PASS")

    def test_environment_2a_never_passes_without_extra_checks(self):
        result = core_check(PILE, MATERIAL, options(environment="二a"),
                            standard=LoadCase(0.0, 50.0))
        self.assertEqual(by_id(result, "service_bending")["status"], "PASS")
        self.assertEqual(by_id(result, "quasi_permanent_tensile_stress")["status"], "UNVERIFIED")
        self.assertEqual(by_id(result, "general_crack_width")["status"], "UNVERIFIED")
        self.assertIn("quasi_permanent", result["missing"])
        self.assertEqual(result["conclusion"], "UNDETERMINED")

    def test_missing_standard_and_prerequisites_are_unverified(self):
        result = core_check(PILE, MATERIAL, options(), design=LoadCase(0.0, 0.0))
        self.assertEqual(by_id(result, "service_standard")["status"], "UNVERIFIED")
        self.assertIn("standard", result["missing"])
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        no_env = core_check(PILE, MATERIAL, options(environment=None), standard=LoadCase(0.0, 0.0))
        self.assertIn("environment", no_env["missing"])
        self.assertEqual(no_env["conclusion"], "UNDETERMINED")
        blocked = core_check(PILE, MATERIAL, options(needs_buckling=True),
                             design=LoadCase(0.0, 0.0), standard=LoadCase(0.0, self.values["mcr2_knm"]))
        self.assertEqual(by_id(blocked, "design_bearing")["status"], "UNVERIFIED")
        self.assertIn("压屈", by_id(blocked, "design_bearing")["reason"])
        self.assertEqual(blocked["conclusion"], "UNDETERMINED")
        for key, value in (("eta", 1.2), ("moment_basis", "already_amplified"),
                           ("section_region", "end_zone")):
            res = core_check(PILE, MATERIAL, options(**{key: value}),
                             design=LoadCase(0.0, 0.0), standard=LoadCase(0.0, 0.0))
            self.assertEqual(by_id(res, "design_bearing")["status"], "UNVERIFIED", key)

    def test_top_press_out_of_envelope_reports_pure_compression_separately(self):
        vals = solve_section(PILE, MATERIAL)
        result = core_check(PILE, MATERIAL, options(process="top_press"),
                            design=LoadCase(2500.0, 0.0),
                            standard=LoadCase(0.0, vals["mcr2_knm"]))
        self.assertEqual(by_id(result, "design_bearing")["status"], "OUT_OF_DOMAIN")
        self.assertEqual(by_id(result, "design_pure_compression")["status"], "PASS")
        self.assertLess(2500.0, vals["nr_top_kn"])
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        too_high = core_check(PILE, MATERIAL, options(process="top_press"),
                              design=LoadCase(vals["nr_top_kn"] + 1.0, 0.0),
                              standard=LoadCase(0.0, vals["mcr2_knm"]))
        self.assertEqual(by_id(too_high, "design_pure_compression")["status"], "FAIL")
        self.assertEqual(too_high["conclusion"], "FAIL")

    def test_eccentric_stress_is_q17_diagnostic_only(self):
        standard = LoadCase(800.0, 50.0)
        result = core_check(PILE, MATERIAL, options(), standard=standard)
        diag = result["diagnostics"]["standard_eccentric_stress"]
        expected_plus = 50.0e6 / self.values["w0_mm3"] - 800.0e3 / self.values["a0_mm2"]
        expected_minus = -50.0e6 / self.values["w0_mm3"] - 800.0e3 / self.values["a0_mm2"]
        self.assertAlmostEqual(diag["edge_plus_m_mpa"], expected_plus, places=12)
        self.assertAlmostEqual(diag["edge_minus_m_mpa"], expected_minus, places=12)
        self.assertAlmostEqual(diag["max_edge_load_tension_mpa"], max(expected_plus, expected_minus), places=12)
        self.assertEqual(diag["tension_positive_mpa"], True)
        self.assertEqual(diag["axial_tension_demand_kn"], 0.0)
        # 诊断本身不产生 PASS/FAIL 结论，也不把无 M 的情况当“满足”。
        self.assertNotIn("eccentric_stress", [c["id"] for c in result["checks"]])

    def test_service_wrapper_input_states(self):
        ambiguous = check_load(INPUT, "PHC400AB95", options())
        self.assertEqual(ambiguous["status"], "AMBIGUOUS")
        self.assertEqual(ambiguous["conclusion"], "UNDETERMINED")
        invalid = check_load(INPUT, "PHC400AB95/NOPE", options())
        self.assertEqual(invalid["status"], "INVALID_INPUT")
        bad_process = check_load(INPUT, KEY, options(process="nope"))
        self.assertEqual(bad_process["status"], "INVALID_INPUT")
        bad_mode = check_load(INPUT, KEY, options(mode="design"))
        self.assertEqual(bad_mode["status"], "INVALID_INPUT")
        with self.assertRaises(ValueError):
            LoadCase(float("nan"), 0.0)
        with self.assertRaises(ValueError):
            LoadCase(0.0, True)  # bool 不是实数输入

    def test_ambiguous_candidates_are_same_pile_type_only(self):
        expected = ["PHC400AB95/7x10.7", "PHC400AB95/10x9.0"]
        results = [solve_one(INPUT, "PHC400AB95"), solve_many(INPUT, ["PHC400AB95"])[0],
                   capacity_at_n(INPUT, "PHC400AB95", "hammer", 0.0),
                   interaction_curve(INPUT, "PHC400AB95", "hammer", 4),
                   check_load(INPUT, "PHC400AB95", options())]
        for result in results:
            self.assertEqual(result["status"], "AMBIGUOUS")
            self.assertEqual(result.get("candidates"), expected)
        self.assertEqual(solve_one(INPUT, "PHC500C100")["candidates"],
                         ["PHC500C100/13x12.6", "PHC500C100/11x14.0"])
        self.assertEqual(solve_one(INPUT, "PHC300A70")["candidates"],
                         ["PHC300A70/6x7.1"])


if __name__ == "__main__":
    unittest.main()
