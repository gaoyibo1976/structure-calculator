# -*- coding: utf-8 -*-
"""钢材高温强度折减和稳定参数测试。"""
import unittest

from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor,
    high_temperature_design_strength,
    stability_parameter_alpha_b,
    bending_stability_coefficient_at_high_temp,
)


class StrengthReductionTest(unittest.TestCase):

    def test_plateau_region(self):
        for temp in (20.0, 100.0, 300.0):
            self.assertEqual(strength_reduction_factor(temp), 1.0)

    def test_polynomial_region(self):
        for temp, expected in ((400, 0.9144), (500, 0.7072), (600, 0.4528), (700, 0.2256)):
            self.assertAlmostEqual(strength_reduction_factor(temp), expected, places=9)
        eta = 1.24e-8 * 650.0 ** 3 - 2.096e-5 * 650.0 ** 2 + 9.228e-3 * 650.0 - 0.2168
        self.assertAlmostEqual(strength_reduction_factor(650.0), eta, places=12)

    def test_linear_region_and_boundaries(self):
        self.assertAlmostEqual(strength_reduction_factor(800.0), 0.1, places=12)
        self.assertAlmostEqual(strength_reduction_factor(900.0), 0.05, places=12)
        self.assertAlmostEqual(strength_reduction_factor(1000.0), 0.0, places=12)
        # 分段边界连续
        self.assertAlmostEqual(strength_reduction_factor(300.000001), 1.0, places=6)
        self.assertAlmostEqual(strength_reduction_factor(799.999999), 0.1, places=6)

    def test_design_strength_keeps_full_precision(self):
        value = high_temperature_design_strength(215.0, 500.0)
        self.assertAlmostEqual(value, 215.0 * strength_reduction_factor(500.0), places=12)
        self.assertNotEqual(value, round(value, 1))

    def test_out_of_scope_temperature_rejected(self):
        for temp in (19.99, 1000.01, float('inf'), float('nan')):
            with self.assertRaises(ValueError):
                strength_reduction_factor(temp)


class HighTemperatureStabilityParameterTest(unittest.TestCase):

    def test_table_values(self):
        self.assertEqual(stability_parameter_alpha_b(20), 1.0)
        self.assertEqual(stability_parameter_alpha_b(500), 1.027)
        self.assertEqual(stability_parameter_alpha_b(800), 1.0)
        self.assertEqual(stability_parameter_alpha_b(500, 'fire_resistant'), 1.052)
        self.assertEqual(stability_parameter_alpha_b(800, 'fire_resistant'), 2.640)

    def test_linear_interpolation_and_clamping(self):
        self.assertAlmostEqual(stability_parameter_alpha_b(225), (0.949 + 0.929) / 2.0)
        self.assertEqual(stability_parameter_alpha_b(0), 1.0)
        self.assertEqual(stability_parameter_alpha_b(900), 1.0)

    def test_invalid_steel_type(self):
        with self.assertRaises(ValueError):
            stability_parameter_alpha_b(500, 'invalid')


class HighTemperatureBendingStabilityCoefficientTest(unittest.TestCase):

    def test_lower_branch_is_product_without_extra_correction(self):
        # GB51249 式7.1.4-2：αb·φb≤0.6 时 φbT=αb·φb。
        self.assertAlmostEqual(bending_stability_coefficient_at_high_temp(1.0, 0.5), 0.5)
        self.assertAlmostEqual(bending_stability_coefficient_at_high_temp(0.9, 0.5), 0.45)
        self.assertAlmostEqual(bending_stability_coefficient_at_high_temp(0.6, 0.5), 0.3)

    def test_upper_branch_is_correction_of_product(self):
        # αb·φb>0.6 时 φbT=min(1.07-0.282/(αb·φb),1.0)。
        self.assertAlmostEqual(
            bending_stability_coefficient_at_high_temp(0.8, 0.8), 0.629375, places=12
        )
        self.assertAlmostEqual(
            bending_stability_coefficient_at_high_temp(1.0, 1.0), 0.788, places=12
        )
        self.assertAlmostEqual(
            bending_stability_coefficient_at_high_temp(0.905, 1.0),
            0.7583977900552488, places=12
        )
        # 不能把修正值再在外层乘一次 αb。
        self.assertNotAlmostEqual(
            bending_stability_coefficient_at_high_temp(0.8, 0.8), 0.8 * 0.8
        )

    def test_boundary_and_one_cap(self):
        self.assertAlmostEqual(bending_stability_coefficient_at_high_temp(0.6, 1.0), 0.6)
        self.assertAlmostEqual(
            bending_stability_coefficient_at_high_temp(0.600001, 1.0),
            1.07 - 0.282 / 0.600001, places=12
        )
        self.assertLessEqual(bending_stability_coefficient_at_high_temp(5.0, 1.0), 1.0)
        self.assertEqual(bending_stability_coefficient_at_high_temp(5.0, 1.0), 1.0)
        self.assertAlmostEqual(
            bending_stability_coefficient_at_high_temp(2.64, 1.0), 0.9631818181818183, places=12
        )

    def test_invalid_values_rejected(self):
        for alpha_b, phi_b in ((0, 0.5), (1, 0), (-1, 0.5), (1, -0.5),
                               (float('nan'), 0.5), (1, float('inf'))):
            with self.assertRaises(ValueError):
                bending_stability_coefficient_at_high_temp(alpha_b, phi_b)


if __name__ == '__main__':
    unittest.main()
