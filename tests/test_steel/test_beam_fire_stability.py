# -*- coding: utf-8 -*-
"""钢梁承载力法中高温整体稳定分支与规范式 7.1.4-2 的集成回归。"""
import unittest

from steel.beam_fire import beam_core
from steel.beam_fire.beam_report import format_report
from structure_calc.modules.steel.fire.material import (
    stability_parameter_alpha_b,
    bending_stability_coefficient_at_high_temp,
)


class BeamFireStabilityTest(unittest.TestCase):

    def _result(self, **lateral):
        case = dict(beam_core.DEFAULT_CASE)
        case['lateral'] = lateral
        return beam_core.verify_beam(case)

    def test_reliable_lateral_restraint_skips_fire_stability_branch(self):
        result = self._result(mode='restrained')
        self.assertEqual(result['phi_b'], 1.0)
        self.assertFalse(result['phi_b_info']['stability_applicable'])
        curve = result['curves']['standard']
        self.assertFalse(curve['stability_applicable'])
        self.assertIsNone(curve['t_stability'])
        self.assertIsNone(curve['phi_bT_at_Tm'])
        self.assertTrue(curve['pass_stability'])
        self.assertEqual(curve['t_capacity'], curve['t_strength'])
        # 强度分支仍然控制，不因跳过无关的稳定分支而变成通过。
        self.assertFalse(curve['pass_capacity'])

    def test_braced_beam_uses_uncorrected_phi_b_in_fire_formula(self):
        result = self._result(mode='braced', l1_m=2.85, load='uniform_top')
        info = result['phi_b_info']
        self.assertTrue(info['stability_applicable'])
        self.assertGreater(info['phi_raw'], 1.0)
        self.assertLess(result['phi_b'], 1.0)  # 常温验算仍使用修正后的 φb'
        self.assertEqual(result['phi_b_raw'], info['phi_raw'])
        curve = result['curves']['standard']
        self.assertTrue(curve['stability_applicable'])
        expected = bending_stability_coefficient_at_high_temp(
            stability_parameter_alpha_b(curve['Tm'], 'structural'), info['phi_raw']
        )
        self.assertAlmostEqual(curve['phi_bT_at_Tm'], expected, places=14)
        # 该工况 Tm>800℃，αb=1.0，因此 φbT(Tm) 与常温修正值同为0.95026。
        self.assertAlmostEqual(curve['phi_bT_at_Tm'], result['phi_b'], places=12)

    def test_manual_phi_b_uses_7_1_4_branches_not_legacy_formula(self):
        result = self._result(mode='manual', phi_b=0.9)
        self.assertTrue(result['phi_b_info']['stability_applicable'])
        curve = result['curves']['standard']
        self.assertIsNotNone(curve['t_stability'])
        expected = bending_stability_coefficient_at_high_temp(
            stability_parameter_alpha_b(curve['Tm'], 'structural'), 0.9
        )
        self.assertAlmostEqual(curve['phi_bT_at_Tm'], expected, places=14)
        self.assertAlmostEqual(expected, 0.7566666666666668, places=12)

    def test_manual_phi_b_at_non_unit_alpha_differs_from_legacy_formula(self):
        case = dict(beam_core.DEFAULT_CASE)
        case['lateral'] = {'mode': 'manual', 'phi_b': 0.9}
        case['protection'] = {'kind': 'expanding', 'Ri': 0.05}
        case['fire_rating_min'] = 20.0
        curve = beam_core.verify_beam(case)['curves']['standard']
        alpha = stability_parameter_alpha_b(curve['Tm'], 'structural')
        self.assertNotAlmostEqual(alpha, 1.0, places=3)
        expected = min(1.07 - 0.282 / (alpha * 0.9), 1.0)
        old_wrong = alpha * (1.07 - 0.282 / 0.9)
        self.assertAlmostEqual(curve['phi_bT_at_Tm'], expected, places=14)
        self.assertGreater(curve['phi_bT_at_Tm'], old_wrong)

    def test_report_states_correct_formula(self):
        text = format_report(self._result(mode='manual', phi_b=0.9))
        self.assertIn('αb·φb≤0.6 时 φbT=αb·φb', text)
        self.assertIn('φbT=min(1.07−0.282/(αb·φb),1.0)', text)
        self.assertIn('即使 φb>0.6 也不先用 φb′ 替换', text)
        restrained = format_report(self._result(mode='restrained'))
        self.assertIn('火灾下也不执行 GB51249 7.1.4 的稳定分支', restrained)


if __name__ == '__main__':
    unittest.main()
