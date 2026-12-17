# -*- coding: utf-8 -*-
"""GB50017 附录D 轴压稳定系数及旧入口兼容测试。"""
import importlib.util
import math
import os
import unittest

import steel.core as old_core
from structure_calc.modules.steel.stability import (
    normalized_slenderness,
    get_alpha_coefficients,
    axial_compression_stability_coefficient,
)


class AxialStabilityCoefficientTest(unittest.TestCase):

    def test_normalized_slenderness_formula_and_validation(self):
        expected = 60.0 / math.pi * math.sqrt(235.0 / 206000.0)
        self.assertAlmostEqual(normalized_slenderness(60, 235), expected, places=14)
        for args in ((-1, 235), (0, 235), (60, 0), (float('nan'), 235), (60, float('inf'))):
            with self.assertRaises(ValueError):
                normalized_slenderness(*args)
        with self.assertRaises(TypeError):
            normalized_slenderness('60', 235)
        with self.assertRaises(TypeError):
            normalized_slenderness(True, 235)

    def test_alpha_coefficients_by_class(self):
        self.assertEqual(get_alpha_coefficients('A'), (0.41, 0.986, 0.152))
        self.assertEqual(get_alpha_coefficients('b'), (0.65, 0.965, 0.300))
        self.assertEqual(get_alpha_coefficients('c', 1.0), (0.73, 0.906, 0.595))
        self.assertEqual(get_alpha_coefficients('c', 1.0500001), (0.73, 1.216, 0.302))
        self.assertEqual(get_alpha_coefficients('d', 1.05), (1.35, 0.868, 0.915))
        self.assertEqual(get_alpha_coefficients('d', 1.06), (1.35, 1.375, 0.432))
        for bad in ('e', '', 'b2', None):
            with self.assertRaises((ValueError, TypeError)):
                get_alpha_coefficients(bad)
        for cls in ('c', 'd'):
            with self.assertRaises(ValueError):
                get_alpha_coefficients(cls)
            with self.assertRaises((TypeError, ValueError)):
                get_alpha_coefficients(cls, '1.1')
            with self.assertRaises(ValueError):
                get_alpha_coefficients(cls, float('nan'))

    def test_matches_gb50017_table_d_integer_rows(self):
        # 表D中按 λ/εk 离散列出；fy=235时 εk=1，λ=60对应表中第60行。
        self.assertAlmostEqual(axial_compression_stability_coefficient(60, 235, 'a'), 0.883, places=3)
        self.assertAlmostEqual(axial_compression_stability_coefficient(60, 235, 'b'), 0.807, places=3)
        self.assertAlmostEqual(axial_compression_stability_coefficient(60, 235, 'c'), 0.709, places=3)
        # 四类柱子曲线对同一长细比应满足 a≥b≥c≥d。
        values = [axial_compression_stability_coefficient(60, 235, c) for c in 'abcd']
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertGreater(values[0], values[1])
        self.assertGreater(values[1], values[2])
        self.assertGreater(values[2], values[3])

    def test_short_member_branch(self):
        lamda = 10.0
        lamda_n = lamda / math.pi * math.sqrt(235.0 / 206000.0)
        expected = 1.0 - 0.65 * lamda_n ** 2
        self.assertLess(lamda_n, 0.215)
        self.assertAlmostEqual(axial_compression_stability_coefficient(lamda, 235, 'b'),
                               expected, places=15)

    def test_same_lambda_over_epsilon_gives_same_phi(self):
        # fy变化时，按 λ/εk 相同的原则换算实际长细比，稳定系数应一致。
        lam_235 = 80.0
        lam_345 = lam_235 * math.sqrt(235.0 / 345.0)
        self.assertAlmostEqual(axial_compression_stability_coefficient(lam_235, 235, 'b'),
                               axial_compression_stability_coefficient(lam_345, 345, 'b'), places=13)

    def test_design_strength_is_not_accepted_as_yield_strength_conceptually(self):
        # 函数内部用φ与fy/E的归一化关系；传入设计强度215会得到与fy235不同的错误结果。
        correct = axial_compression_stability_coefficient(60, 235, 'b')
        wrong = axial_compression_stability_coefficient(60, 215, 'b')
        self.assertNotAlmostEqual(correct, wrong, places=3)

    def test_old_file_and_package_exports_are_aliases(self):
        self.assertIs(old_core.get_stability_coefficient, axial_compression_stability_coefficient)
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            'steel', 'core', 'Stability Coefficient for Axially Compressed Members.py')
        spec = importlib.util.spec_from_file_location('legacy_stability_module', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertIs(module.get_stability_coefficient, axial_compression_stability_coefficient)
        self.assertIs(module.get_alpha_coefficients, get_alpha_coefficients)
        self.assertEqual(module.E, 206000.0)


if __name__ == '__main__':
    unittest.main()
