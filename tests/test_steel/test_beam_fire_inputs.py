# -*- coding: utf-8 -*-
"""钢梁防火验算的上游输入口径回归：截面形状系数、稳定适用性。"""
import unittest

from steel.core import beam_fire as beam_core


class BeamSectionFactorTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sec = beam_core.welded_h_section(400.0, 200.0, 8.0, 12.0)
        cls.A = cls.sec['A']

    def test_default_mode_follows_exposure_and_no_longer_raises(self):
        value3, mode3, opts = beam_core.section_factor(self.sec, 'three')
        value4, mode4, _ = beam_core.section_factor(self.sec, 'four')
        self.assertEqual(mode3, 'three')
        self.assertEqual(mode4, 'four')
        self.assertAlmostEqual(value3, (2 * 400 + 3 * 200 - 2 * 12) / self.A * 1000.0, places=12)
        self.assertAlmostEqual(value4, (2 * 400 + 4 * 200 - 2 * 12) / self.A * 1000.0, places=12)
        self.assertIn('exact', opts)

    def test_exact_exposed_perimeter_for_both_exposures(self):
        value3, mode3, opts = beam_core.section_factor(self.sec, 'three', 'exact')
        value4, mode4, _ = beam_core.section_factor(self.sec, 'four', 'exact')
        self.assertEqual((mode3, mode4), ('exact', 'exact'))
        self.assertAlmostEqual(value3, opts['exact'], places=12)
        self.assertAlmostEqual(value3, (2 * 400 + 3 * 200 - 2 * 8) / self.A * 1000.0, places=12)
        self.assertAlmostEqual(value4, (2 * 400 + 4 * 200 - 2 * 8) / self.A * 1000.0, places=12)
        # 表9的 -2tf 是偏保守近似；实际无圆角H形周长应扣除腹板厚度两侧。
        self.assertGreater(value4, (2 * 400 + 4 * 200 - 2 * 12) / self.A * 1000.0)

    def test_override_takes_priority(self):
        value, mode, _ = beam_core.section_factor(self.sec, 'four', 'three', fv_override=220)
        self.assertEqual(value, 220.0)
        self.assertEqual(mode, 'override')
        with self.assertRaises(ValueError):
            beam_core.section_factor(self.sec, 'three', 'override')
        for bad in (0, -1, float('nan')):
            with self.assertRaises(ValueError):
                beam_core.section_factor(self.sec, 'three', fv_override=bad)

    def test_invalid_exposure_or_mismatched_table_mode_rejected(self):
        with self.assertRaises(ValueError):
            beam_core.section_factor(self.sec, 'unknown')
        with self.assertRaises(ValueError):
            beam_core.section_factor(self.sec, 'four', 'three')
        with self.assertRaises(ValueError):
            beam_core.section_factor(self.sec, 'three', 'four')
        with self.assertRaises(ValueError):
            beam_core.section_factor(self.sec, 'three', 'unknown')


class NormalTemperatureApplicabilityTest(unittest.TestCase):

    def test_restrained_beam_does_not_fail_hidden_normal_stability_check(self):
        # tf=12时 b1/t=8≤13εk，γx=1.05；取一个强度满足但 M/Wx 略高于 f 的荷载。
        case = dict(beam_core.DEFAULT_CASE)
        case['section'] = {'h': 400, 'b': 200, 'tw': 8, 'tf': 12}
        case['loads'] = dict(case['loads'], live=11.5)
        case['lateral'] = {'mode': 'restrained'}
        result = beam_core.verify_beam(case)
        normal = result['normal']
        self.assertAlmostEqual(result['gamma_x'], 1.05)
        self.assertTrue(normal['strength_ok'])
        self.assertGreater(normal['sigma_st'], normal['f'])  # M/Wx 超过 f
        self.assertFalse(normal['stability_applicable'])
        self.assertTrue(normal['stability_ok'])
        self.assertTrue(normal['ok'])

    def test_braced_beam_still_checks_normal_stability(self):
        case = dict(beam_core.DEFAULT_CASE)
        case['lateral'] = {'mode': 'braced', 'l1_m': 2.85, 'load': 'uniform_top'}
        result = beam_core.verify_beam(case)
        self.assertTrue(result['normal']['stability_applicable'])
        self.assertEqual(result['normal']['stability_ok'],
                         result['normal']['M'] * 1e6 / (result['phi_b'] * result['section']['Wx'])
                         <= result['normal']['f'])


if __name__ == '__main__':
    unittest.main()
