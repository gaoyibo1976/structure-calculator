# -*- coding: utf-8 -*-
"""规范表 7.2.1、7.2.2、7.2.3 临界温度查表与插值测试。"""
import unittest

from structure_calc.modules.steel.fire.critical_temperature import (
    critical_temperature_by_strength_ratio,
    axial_compression_critical_temperature,
    bending_critical_temperature_by_stability_ratio,
)


class StrengthRatioCriticalTemperatureTest(unittest.TestCase):

    def test_table_721_values(self):
        structural = (663, 641, 621, 601, 581, 562, 542, 523, 502, 481, 459, 435, 407)
        fire_resistant = (718, 706, 694, 679, 661, 641, 618, 590, 557, 517, 466, 401, 313)
        ratios = (0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90)
        for R, ts, tf in zip(ratios, structural, fire_resistant):
            self.assertAlmostEqual(critical_temperature_by_strength_ratio(R, 'structural'), ts)
            self.assertAlmostEqual(critical_temperature_by_strength_ratio(R, 'fire_resistant'), tf)

    def test_linear_interpolation_and_clamping(self):
        self.assertAlmostEqual(critical_temperature_by_strength_ratio(0.325), 652.0)
        self.assertAlmostEqual(critical_temperature_by_strength_ratio(0.875), 421.0)
        self.assertEqual(critical_temperature_by_strength_ratio(0.25), 663.0)
        self.assertEqual(critical_temperature_by_strength_ratio(0.95), 407.0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            critical_temperature_by_strength_ratio(0.5, 'invalid')
        with self.assertRaises(ValueError):
            critical_temperature_by_strength_ratio(float('nan'))


class AxialCompressionCriticalTemperatureTest(unittest.TestCase):

    def test_table_722_values(self):
        # R'=0.30，结构钢：λ√(fy/235)=≤50,100,150,200,≥250
        self.assertEqual(axial_compression_critical_temperature(0.30, '≤50'), 661.0)
        self.assertEqual(axial_compression_critical_temperature(0.30, 100), 660.0)
        self.assertEqual(axial_compression_critical_temperature(0.30, 250), 658.0)
        # 耐火钢在长细比增大时临界温度可以升高，不能误认为数据错误。
        self.assertEqual(axial_compression_critical_temperature(0.30, '≤50', 'fire_resistant'), 721.0)
        self.assertEqual(axial_compression_critical_temperature(0.30, '≥250', 'fire_resistant'), 786.0)

    def test_r_prime_interpolation(self):
        # R'=0.625 在 0.60 与 0.65 两行正中。
        self.assertAlmostEqual(
            axial_compression_critical_temperature(0.625, '200', 'structural'), 548.0
        )

    def test_slenderness_interpolation_all_ranges(self):
        self.assertEqual(axial_compression_critical_temperature(0.60, 50), 544.0)
        self.assertEqual(axial_compression_critical_temperature(0.60, 75), 548.5)
        self.assertEqual(axial_compression_critical_temperature(0.60, 125), 554.5)
        self.assertEqual(axial_compression_critical_temperature(0.60, 175), 557.5)
        # 回归：旧实现漏掉 200~250 区间插值，225 直接取了 ≥250 的 560。
        self.assertAlmostEqual(axial_compression_critical_temperature(0.60, 225), 559.5)
        self.assertAlmostEqual(axial_compression_critical_temperature(0.60, 240), 559.8)
        self.assertAlmostEqual(
            axial_compression_critical_temperature(0.60, 225, 'fire_resistant'), 688.5
        )

    def test_slenderness_clamping(self):
        self.assertEqual(axial_compression_critical_temperature(0.60, 30), 544.0)
        self.assertEqual(axial_compression_critical_temperature(0.60, 300), 560.0)
        self.assertEqual(axial_compression_critical_temperature(0.60, '≥250'), 560.0)

    def test_invalid_inputs(self):
        for bad in ('125', '250', True, None):
            with self.assertRaises(ValueError):
                axial_compression_critical_temperature(0.60, bad)
        with self.assertRaises(ValueError):
            axial_compression_critical_temperature(0.60, 100, 'invalid')
        with self.assertRaises(ValueError):
            axial_compression_critical_temperature(float('inf'), 100)


class BendingStabilityCriticalTemperatureTest(unittest.TestCase):

    def test_table_723_values(self):
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.30, 0.9), 663.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.90, 1.0), 405.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.30, 0.5), 657.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.90, 0.5), 302.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.90, 0.6, 'fire_resistant'), 267.0)

    def test_bilinear_interpolation(self):
        # R'=0.60 列：φb=.6 ->557，φb=.7 ->553，中点555。
        self.assertAlmostEqual(
            bending_critical_temperature_by_stability_ratio(0.60, 0.65), 555.0
        )
        # R'=.625 在 .60 与 .65 行间，φb=.69 在 .6/.7 之间。
        cols_60 = (557, 553)
        cols_65 = (536, 532)
        values_at_rho = [(a + b) / 2 for a, b in zip(cols_60, cols_65)]
        expected = values_at_rho[0] + 0.9 * (values_at_rho[1] - values_at_rho[0])
        self.assertAlmostEqual(
            bending_critical_temperature_by_stability_ratio(0.625, 0.69), expected
        )

    def test_clamping_and_optional_stability_term(self):
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.30, 0.4), 657.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.30, 1.2), 664.0)
        self.assertEqual(bending_critical_temperature_by_stability_ratio(0.25, 0.9), 663.0)
        self.assertIsNone(bending_critical_temperature_by_stability_ratio(None, 0.9))
        self.assertIsNone(bending_critical_temperature_by_stability_ratio(0.6, None))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            bending_critical_temperature_by_stability_ratio(0.6, 0.8, 'invalid')
        with self.assertRaises(ValueError):
            bending_critical_temperature_by_stability_ratio(float('nan'), 0.8)


if __name__ == '__main__':
    unittest.main()
