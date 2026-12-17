# -*- coding: utf-8 -*-
"""防火传热系数、保护层类型与近似升温公式测试。"""
import math
import unittest

from structure_calc.modules.steel.fire.heat_transfer import (
    bare_heat_transfer_coefficient,
    comprehensive_emissivity,
    non_lightweight_protection_alpha,
    protection_heat_transfer_coefficient,
    steel_temperature_rate,
    light_protection_temperature_approx,
)


class BareHeatTransferTest(unittest.TestCase):

    def test_equal_temperature_has_no_singularity(self):
        self.assertEqual(bare_heat_transfer_coefficient(20.0, 20.0, 0.7), 25.0)
        self.assertEqual(bare_heat_transfer_coefficient(500.0, 500.0, 0.7), 25.0)

    def test_formula_matches_independent_calculation(self):
        Tg, Ts, epsilon = 500.0, 20.0, 0.7
        expected = 25.0 + epsilon * 5.67e-8 * (
            (Tg + 273.0) ** 4 - (Ts + 273.0) ** 4
        ) / (Tg - Ts)
        self.assertAlmostEqual(
            bare_heat_transfer_coefficient(Tg, Ts, epsilon), expected, places=10
        )

    def test_invalid_epsilon_rejected(self):
        with self.assertRaises(ValueError):
            bare_heat_transfer_coefficient(500, 20, -0.1)
        with self.assertRaises(ValueError):
            bare_heat_transfer_coefficient(500, 20, 1.1)

    def test_emissivity_type_table(self):
        self.assertEqual(comprehensive_emissivity(1), 0.7)
        self.assertEqual(comprehensive_emissivity(2), 0.5)
        self.assertEqual(comprehensive_emissivity(3), 0.5)
        self.assertEqual(comprehensive_emissivity(4), 0.7)
        self.assertEqual(comprehensive_emissivity(5), 0.7)
        for bad in (0, 6, True, '1'):
            with self.assertRaises(ValueError):
                comprehensive_emissivity(bad)


class ProtectionHeatTransferTest(unittest.TestCase):

    def test_basic_protection_kinds(self):
        self.assertEqual(protection_heat_transfer_coefficient({'kind': 'expanding', 'Ri': 0.05}), 20.0)
        self.assertEqual(
            protection_heat_transfer_coefficient({'kind': 'non_expanding', 'di': 0.02, 'lam_i': 0.1}),
            5.0,
        )
        self.assertEqual(protection_heat_transfer_coefficient({'kind': 'alpha', 'alpha': 8.0}), 8.0)
        self.assertIsNone(protection_heat_transfer_coefficient(None))

    def test_non_lightweight_formula(self):
        di, lam_i, rho_i, c_i, fv = 0.02, 0.1, 400.0, 1000.0, 200.0
        expected = (lam_i / di) / (1.0 + rho_i * c_i * di * fv / (2 * 7850 * 600))
        self.assertAlmostEqual(
            non_lightweight_protection_alpha(di, lam_i, rho_i, c_i, fv), expected, places=12
        )
        self.assertAlmostEqual(
            protection_heat_transfer_coefficient({
                'kind': 'non_light', 'di': di, 'lam_i': lam_i, 'rho_i': rho_i, 'c_i': c_i,
            }, fv), expected, places=12
        )
        with self.assertRaises(ValueError):
            protection_heat_transfer_coefficient({'kind': 'non_light', 'di': di}, None)

    def test_invalid_protection_rejected(self):
        for protection in (
            {'kind': 'unknown'},
            {'kind': 'expanding', 'Ri': 0},
            {'kind': 'non_expanding', 'di': -1, 'lam_i': 0.1},
            {'kind': 'alpha', 'alpha': 0},
        ):
            with self.assertRaises(ValueError):
                protection_heat_transfer_coefficient(protection)

    def test_temperature_rate_formula(self):
        expected = (10.0 / (7850.0 * 600.0)) * 100.0 * (500.0 - 20.0)
        self.assertAlmostEqual(steel_temperature_rate(500, 20, 100, 10), expected, places=12)
        with self.assertRaises(ValueError):
            steel_temperature_rate(500, 20, 0, 10)

    def test_light_protection_approx_formula(self):
        alpha, fv, seconds, t0 = 10.0, 100.0, 3600.0, 20.0
        expected = (math.sqrt(0.044 + 5.0e-5 * alpha * fv) - 0.2) * seconds + t0
        self.assertAlmostEqual(
            light_protection_temperature_approx(alpha, fv, seconds, t0), expected, places=12
        )
        with self.assertRaises(ValueError):
            light_protection_temperature_approx(10, 100, -1)


if __name__ == '__main__':
    unittest.main()
