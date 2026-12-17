# -*- coding: utf-8 -*-
"""钢材高温强度折减和稳定参数测试。"""
import unittest

from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor,
    high_temperature_design_strength,
    stability_parameter_alpha_b,
    bending_stability_coefficient_at_high_temp,
    axial_compression_stability_parameter,
    high_temperature_axial_stability_coefficient,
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

    def test_fire_resistant_steel_uses_its_own_piecewise_formula(self):
        def expected(Ts):
            if Ts < 700.0:
                return 6.0 * (Ts - 768.0) / (5.0 * (Ts - 918.0))
            return (1000.0 - Ts) / (8.0 * (Ts - 600.0))
        for temp in (20.0, 100.0, 300.0, 500.0, 600.0, 699.9, 700.0,
                     750.0, 800.0, 900.0, 1000.0):
            self.assertAlmostEqual(
                strength_reduction_factor(temp, 'fire_resistant'), expected(temp), places=12
            )

    def test_fire_resistant_strength_differs_from_structural_steel(self):
        # 低中温段耐火钢保留强度更多；不能共用普通结构钢的三次式。
        self.assertAlmostEqual(strength_reduction_factor(600, 'fire_resistant'), 1008.0 / 1590.0)
        self.assertAlmostEqual(strength_reduction_factor(600, 'structural'), 0.4528, places=9)
        self.assertGreater(strength_reduction_factor(600, 'fire_resistant'),
                           strength_reduction_factor(600, 'structural'))
        # 300℃两者已不同：普通钢仍为1.0，耐火钢按5.1.4降至约0.909。
        self.assertEqual(strength_reduction_factor(300, 'structural'), 1.0)
        self.assertAlmostEqual(strength_reduction_factor(300, 'fire_resistant'), 2808.0 / 3090.0)
        # 900℃耐火钢折减系数可以低于普通钢，公式并未规定单调高于普通钢。
        self.assertAlmostEqual(strength_reduction_factor(900, 'fire_resistant'), 100.0 / 2400.0)
        self.assertAlmostEqual(strength_reduction_factor(900, 'structural'), 0.05)

    def test_fire_resistant_region_boundaries_and_design_strength(self):
        # 规范在700℃处分段取值，左极限约0.37431，700℃按第二式为0.375。
        self.assertAlmostEqual(strength_reduction_factor(699.999999999, 'fire_resistant'),
                               0.37431192660929213, places=7)
        self.assertAlmostEqual(strength_reduction_factor(700.0, 'fire_resistant'),
                               0.375, places=12)
        self.assertAlmostEqual(strength_reduction_factor(1000.0, 'fire_resistant'), 0.0, places=12)
        self.assertAlmostEqual(
            high_temperature_design_strength(305.0, 600.0, 'fire_resistant'),
            305.0 * 1008.0 / 1590.0, places=12
        )

    def test_invalid_steel_type_rejected(self):
        with self.assertRaises(ValueError):
            strength_reduction_factor(500.0, 'invalid')
        with self.assertRaises(ValueError):
            high_temperature_design_strength(100.0, 500.0, 'invalid')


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


class HighTemperatureAxialStabilityTest(unittest.TestCase):

    def test_table_712_reference_values(self):
        self.assertEqual(axial_compression_stability_parameter(20, 100, 'structural'), 1.0)
        self.assertEqual(axial_compression_stability_parameter(50, 250, 'fire_resistant'), 1.0)
        self.assertEqual(axial_compression_stability_parameter(100, 10, 'structural'), 0.998)
        self.assertEqual(axial_compression_stability_parameter(800, 250, 'structural'), 1.0)
        self.assertEqual(axial_compression_stability_parameter(550, 150, 'fire_resistant'), 1.073)
        self.assertEqual(axial_compression_stability_parameter(800, 250, 'fire_resistant'), 2.149)

    def test_double_linear_interpolation(self):
        # T=100，λ√档位10→0.998、50→0.995，中点30为0.9965。
        self.assertAlmostEqual(
            axial_compression_stability_parameter(100, 30, 'structural'), 0.9965, places=12
        )
        # T=125在100与150正中，λ档100列：结构钢(.988+.979)/2=.9835。
        self.assertAlmostEqual(
            axial_compression_stability_parameter(125, 100, 'structural'), 0.9835, places=12
        )
        # 耐火钢 T=575在550、600中点，λ档150： (1.073+1.136)/2=1.1045。
        self.assertAlmostEqual(
            axial_compression_stability_parameter(575, 150, 'fire_resistant'), 1.1045, places=12
        )

    def test_clamping_and_high_temperature_coefficient(self):
        self.assertEqual(axial_compression_stability_parameter(80, 5, 'structural'),
                         axial_compression_stability_parameter(80, 10, 'structural'))
        self.assertEqual(axial_compression_stability_parameter(80, 500, 'structural'),
                         axial_compression_stability_parameter(80, 250, 'structural'))
        self.assertEqual(axial_compression_stability_parameter(900, 100, 'structural'),
                         axial_compression_stability_parameter(800, 100, 'structural'))
        self.assertAlmostEqual(
            high_temperature_axial_stability_coefficient(550, 150, 0.5, 'fire_resistant'),
            0.5 * 1.073, places=12
        )
        self.assertAlmostEqual(
            high_temperature_axial_stability_coefficient(600, 100, 0.8, 'structural'),
            0.8 * 1.050, places=12
        )

    def test_invalid_axial_parameters(self):
        for args in ((500, 0), (500, -1), (float('nan'), 100), (500, float('inf'))):
            with self.assertRaises(ValueError):
                axial_compression_stability_parameter(*args)
        with self.assertRaises(ValueError):
            axial_compression_stability_parameter(500, 100, 'invalid')
        for phi in (0, -0.1, 1.01, float('nan')):
            with self.assertRaises(ValueError):
                high_temperature_axial_stability_coefficient(500, 100, phi)


if __name__ == '__main__':
    unittest.main()
