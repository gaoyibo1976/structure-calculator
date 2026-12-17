# -*- coding: utf-8 -*-
"""C型檩条弯矩和四角应力的唯一共享实现测试。"""
import math
import unittest
from unittest import mock

import steel.core.c_section_stress as old_stress
import steel.purlin_fire.steel_bridge as bridge
from structure_calc.modules.steel.purlin import bending_moments, c_section_corner_stresses


class PurlinBendingMomentsTest(unittest.TestCase):

    def test_formula_for_multiple_brace_counts(self):
        q, slope, span = 1.59, 5.71, 6.0
        for count in (0, 1, 2, 3, 4, 8):
            mx, my = bending_moments(q, slope, span, count)
            qx = q * math.sin(math.radians(slope))
            qy = q * math.cos(math.radians(slope))
            l0y = span / (count + 1.0)
            self.assertAlmostEqual(mx, qy * span ** 2 / 8.0, places=13)
            self.assertAlmostEqual(my, qx * l0y ** 2 / 8.0, places=13)

    def test_old_and_bridge_names_are_the_same_function(self):
        self.assertIs(old_stress.calculate_bending_moments, bending_moments)
        self.assertIs(bridge.purlin_moments, bending_moments)
        self.assertEqual(bridge.purlin_moments(1.59, 5.71, 6.0, 1),
                         old_stress.calculate_bending_moments(1.59, 5.71, 6.0, 1))

    def test_invalid_brace_count_or_geometry(self):
        for bad in (-1, 1.5, '2', True, None):
            with self.assertRaises((TypeError, ValueError)):
                bending_moments(1.0, 5.0, 6.0, bad)
        with self.assertRaises(ValueError):
            bending_moments(1.0, 5.0, 0.0)
        with self.assertRaises(ValueError):
            bending_moments(-1.0, 5.0, 6.0)
        with self.assertRaises(ValueError):
            bending_moments(float('nan'), 5.0, 6.0)


class PurlinCornerStressTest(unittest.TestCase):

    PROPS = {'A': 900.0, 'Wx1': 54000.0, 'Wx2': 52000.0,
             'Wy1': 12000.0, 'Wy2': 8000.0}

    def test_shared_formula_signs_and_values(self):
        N, Mx, My = 12000.0, 7.0e6, -0.2e6
        p = self.PROPS
        got = c_section_corner_stresses(
            N, Mx, My, p['A'], p['Wx1'], p['Wx2'], p['Wy1'], p['Wy2']
        )
        self.assertAlmostEqual(got['sigma_LU'], N/p['A'] + Mx/p['Wx1'] - My/p['Wy2'])
        self.assertAlmostEqual(got['sigma_RU'], N/p['A'] + Mx/p['Wx1'] + My/p['Wy1'])
        self.assertAlmostEqual(got['sigma_LD'], N/p['A'] - Mx/p['Wx2'] - My/p['Wy2'])
        self.assertAlmostEqual(got['sigma_RD'], N/p['A'] - Mx/p['Wx2'] + My/p['Wy1'])

    def test_bridge_uses_shared_function(self):
        sec = dict(self.PROPS)
        sec['Wx'] = min(sec['Wx1'], sec['Wx2'])
        sec['Wy'] = min(sec['Wy1'], sec['Wy2'])
        got = bridge.section_corner_stress(12000.0, 7.0e6, -0.2e6, sec)
        expected = c_section_corner_stresses(12000.0, 7.0e6, -0.2e6,
                                             900.0, 54000.0, 52000.0, 12000.0, 8000.0)
        self.assertEqual(got, expected)

    def test_old_public_stress_function_delegates_to_shared(self):
        fake = dict(self.PROPS)
        with mock.patch.object(old_stress, 'inward_lipped_channel_section', return_value=fake):
            result = old_stress.calculate_c_section_stress(
                12000.0, 7.0e6, -0.2e6, 200.0, 70.0, 20.0, 2.5
            )
        expected = c_section_corner_stresses(12000.0, 7.0e6, -0.2e6,
                                             900.0, 54000.0, 52000.0, 12000.0, 8000.0)
        for key, value in expected.items():
            self.assertAlmostEqual(result[key], value, places=12)
        self.assertIs(result['section_props'], fake)

    def test_invalid_section_or_load_rejected(self):
        with self.assertRaises(ValueError):
            c_section_corner_stresses(0, 0, 0, 0, 1, 1, 1, 1)
        with self.assertRaises(ValueError):
            c_section_corner_stresses(0, 0, 0, 1, 0, 1, 1, 1)
        with self.assertRaises(ValueError):
            c_section_corner_stresses(float('inf'), 0, 0, 1, 1, 1, 1, 1)
        with self.assertRaises(TypeError):
            c_section_corner_stresses('1', 0, 0, 1, 1, 1, 1, 1)


if __name__ == '__main__':
    unittest.main()
