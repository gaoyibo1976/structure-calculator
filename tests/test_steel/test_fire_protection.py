# -*- coding: utf-8 -*-
"""轻质防火保护层式 7.2.8 反算测试。"""
import math
import unittest

from structure_calc.modules.steel.fire.protection import (
    light_protection_thermal_resistance,
    non_expanding_protection_thermal_resistance,
)


class ProtectionThermalResistanceTest(unittest.TestCase):

    def test_expanding_resistance_formula(self):
        Td, Ts0, tm, fv = 500.0, 20.0, 3600.0, 100.0
        expected = 5e-5 / (((Td - Ts0) / tm + 0.2) ** 2 - 0.044) * fv
        self.assertAlmostEqual(light_protection_thermal_resistance(Td, Ts0, tm, fv), expected, places=12)
        self.assertAlmostEqual(light_protection_thermal_resistance(500, 20, 3600, 100),
                               0.07450331125827812, places=12)

    def test_resistance_is_not_rounded_early(self):
        value = light_protection_thermal_resistance(612.0, 20.0, 5400.0, 133.85)
        self.assertNotEqual(value, round(value, 3))

    def test_non_expanding_wrapper_uses_same_resistance(self):
        args = (612.0, 20.0, 5400.0, 133.85)
        self.assertAlmostEqual(
            non_expanding_protection_thermal_resistance(0.02, *args),
            light_protection_thermal_resistance(*args), places=15
        )
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            light_protection_thermal_resistance(20, 20, 3600, 100)
        with self.assertRaises(ValueError):
            light_protection_thermal_resistance(500, 20, 0, 100)
        with self.assertRaises(ValueError):
            light_protection_thermal_resistance(500, 20, 3600, 0)
        with self.assertRaises(ValueError):
            light_protection_thermal_resistance(float('nan'), 20, 3600, 100)
        with self.assertRaises(ValueError):
            non_expanding_protection_thermal_resistance(0, 500, 20, 3600, 100)


if __name__ == '__main__':
    unittest.main()
