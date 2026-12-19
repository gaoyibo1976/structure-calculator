# -*- coding: utf-8 -*-
"""圆管/焊接工字钢截面接口：新版 sectionproperties 兼容及特性键物理含义。"""
import math
import unittest
from tests.test_steel.section_helpers import shear_areas

from steel.core import steel_section_properties as sp


class SectionPropertiesCompatibilityTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.chs = sp.circular_hollow_section(121.0, 8.0)
        cls.welded = sp.welded_i_section(400.0, 200.0, 8.0, 12.0)

    def test_sectionproperties_is_importable_with_installed_version(self):
        self.assertTrue(sp.SECTIONPROPERTIES_AVAILABLE)
        self.assertTrue(callable(sp.sp_chs))
        self.assertTrue(callable(sp.i_section))

    def test_circular_section_analytical_values_and_semantics(self):
        D, t = 121.0, 8.0
        d = D - 2 * t
        p = self.chs
        # n=64内接多边形离散，和理想圆解析值有约千分之一量级差异。
        self.assertAlmostEqual(p['A'], math.pi * (D ** 2 - d ** 2) / 4.0,
                               delta=0.002 * math.pi * (D ** 2 - d ** 2) / 4.0)
        self.assertAlmostEqual(p['Ix'], math.pi * (D ** 4 - d ** 4) / 64.0,
                               delta=0.004 * math.pi * (D ** 4 - d ** 4) / 64.0)
        self.assertAlmostEqual(p['Iy'], p['Ix'], places=6)
        expected_s = (D ** 3 - d ** 3) / 12.0
        self.assertAlmostEqual(p['Sx'], expected_s, places=8)
        self.assertAlmostEqual(p['Sy'], expected_s, places=8)
        self.assertGreater(p['Sx'], shear_areas(p['section'])[0] * 10)  # 旧错误是剪切面积
        self.assertAlmostEqual(p['Zx'], p['section'].get_s()[0], places=6)
        self.assertGreater(p['Zx'], p['Wx'])

    def test_welded_section_analytical_values_and_semantics(self):
        h, b, tw, tf = 400.0, 200.0, 8.0, 12.0
        h0 = h - 2.0 * tf
        A = 2.0 * b * tf + h0 * tw
        Ix = (b * h ** 3 - (b - tw) * h0 ** 3) / 12.0
        Iy = 2.0 * tf * b ** 3 / 12.0 + h0 * tw ** 3 / 12.0
        Sx = b * tf * (h - tf) / 2.0 + h0 ** 2 * tw / 8.0
        Sy = tf * b ** 2 / 4.0 + tw ** 2 * h0 / 8.0
        p = self.welded
        for key, expected in (('A', A), ('Ix', Ix), ('Iy', Iy), ('Sx', Sx), ('Sy', Sy)):
            self.assertAlmostEqual(p[key], expected, delta=max(1e-6, abs(expected) * 1e-10))
        self.assertAlmostEqual(p['Zx'], p['section'].get_s()[0], places=6)
        self.assertAlmostEqual(p['Zy'], p['section'].get_s()[1], places=6)
        self.assertGreater(p['Zx'], p['Wx'])
        self.assertGreater(p['Zy'], p['Wy'])
        # 旧实现返回的是剪切面积，不可能是静矩。
        self.assertAlmostEqual(p['Sx'], 606976.0, places=6)
        self.assertAlmostEqual(p['Sy'], 123008.0, places=6)

    def test_print_helpers_are_callable_after_import_compatibility(self):
        # 这里只确认调用路径能完成；打印内容由既有接口负责。
        # __call__ 不在单元测试中做输出捕获，避免把大段打印混入结果。
        self.assertTrue(callable(sp.print_circular_hollow_section))
        self.assertTrue(callable(sp.print_welded_i_section))


if __name__ == '__main__':
    unittest.main()
