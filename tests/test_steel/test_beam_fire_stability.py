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


class BeamBetaBTableTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sec = beam_core.welded_h_section(400.0, 200.0, 8.0, 8.0)
        cls.fy = 355.0
        cls.span = 11.4

    def _phi(self, **lateral):
        return beam_core.overall_stability_coefficient(self.sec, self.fy, self.span, lateral)

    def test_no_lateral_support_items_1_to_4(self):
        # ξ=l1·tf/(b·h)=1.14≤2.0。
        cases = {'uniform_top': 0.69 + 0.13 * 1.14,
                 'uniform_bottom': 1.73 - 0.20 * 1.14,
                 'point_top': 0.73 + 0.18 * 1.14,
                 'point_bottom': 2.23 - 0.28 * 1.14}
        for load, expected in cases.items():
            _, info = self._phi(mode='braced', l1_m=self.span, load=load)
            self.assertAlmostEqual(info['beta_b'], expected, places=12)
            self.assertEqual(info['interior_support_count'], 0)

    def test_one_midspan_support_items_5_to_7(self):
        expected = {'uniform_top': 1.15, 'uniform_bottom': 1.40,
                    'point_top': 1.75, 'point_bottom': 1.75}
        for load, beta in expected.items():
            _, info = self._phi(mode='braced', l1_m=self.span / 2.0, load=load)
            self.assertAlmostEqual(info['beta_b'], beta, places=12)
            self.assertEqual(info['interior_support_count'], 1)
            self.assertIn('项次', info['beta_source'])

    def test_multiple_equidistant_supports_items_8_to_9(self):
        for n_segments in (3, 4, 5):
            expected = {'uniform_top': 1.20, 'uniform_bottom': 1.40,
                        'point_top': 1.20, 'point_bottom': 1.40}
            for load, beta in expected.items():
                _, info = self._phi(
                    mode='braced', l1_m=self.span / n_segments, load=load
                )
                self.assertAlmostEqual(info['beta_b'], beta, places=12)
                self.assertEqual(info['interior_support_count'], n_segments - 1)

    def test_old_error_uniform_top_one_support_used_1_20_now_1_15(self):
        phi, info = self._phi(mode='braced', l1_m=self.span / 2.0, load='uniform_top')
        self.assertEqual(info['beta_b'], 1.15)
        self.assertIn('项次5', info['beta_source'])
        # 人工给旧的1.20作对照，φb_raw与βb成线性比例。
        _, old_info = self._phi(mode='braced', l1_m=self.span / 2.0, load='uniform_top',
                                beta_b=1.20)
        self.assertAlmostEqual(info['phi_raw'] / old_info['phi_raw'], 1.15 / 1.20, places=12)
        self.assertLess(phi, beam_core.overall_stability_coefficient(
            self.sec, self.fy, self.span,
            {'mode': 'braced', 'l1_m': self.span / 2.0, 'load': 'uniform_top', 'beta_b': 1.20}
        )[0])

    def test_auto_beta_requires_equal_spacing_but_manual_override_is_allowed(self):
        with self.assertRaises(ValueError):
            self._phi(mode='braced', l1_m=3.0, load='uniform_top')
        _, info = self._phi(mode='braced', l1_m=3.0, load='uniform_top', beta_b=1.1)
        self.assertEqual(info['beta_b'], 1.1)
        self.assertEqual(info['beta_source'], '人工指定')
        for bad in (0, -1.0, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                self._phi(mode='braced', l1_m=self.span, load='uniform_top', beta_b=bad)

    def test_integrated_beam_result_uses_corrected_beta_and_critical_temperature(self):
        base = dict(beam_core.DEFAULT_CASE)
        case = dict(base, lateral={'mode': 'braced', 'l1_m': 5.7, 'load': 'uniform_top'})
        result = beam_core.verify_beam(case)
        info = result['phi_b_info']
        self.assertEqual(info['beta_b'], 1.15)
        self.assertEqual(info['interior_support_count'], 1)
        self.assertEqual(result['phi_b_raw'], info['phi_raw'])
        self.assertAlmostEqual(result['R_prime'],
                               result['sigma_stability'] / result['material']['f'], places=14)
        report = format_report(result)
        self.assertIn('项次5（跨度中点一个侧向支承点）', report)


if __name__ == '__main__':
    unittest.main()
