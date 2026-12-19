# -*- coding: utf-8 -*-
"""C型钢及带孔C型钢：静矩、塑性模量不得再误用剪切面积或弹性模量。"""
import contextlib
import io
import unittest
import warnings
from tests.test_steel.section_helpers import shear_areas as get_shear_areas

from steel.core.inward_lipped_channel import inward_lipped_channel_section
from steel.core.perforated_inward_lipped_channel import perforated_inward_lipped_channel_section


class ChannelSectionPropertiesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            cls.gross = inward_lipped_channel_section(100, 50, 15, 2)
            cls.net = inward_lipped_channel_section(
                100, 50, 15, 2,
                web_hole=[{'start': 15, 'length': 20}, {'start': 45, 'length': 20},
                          {'start': 75, 'length': 20}],
            )
            cls.perforated = perforated_inward_lipped_channel_section(
                100, 50, 15, 2, web_hole={'start': 15, 'length': 20}
            )

    def test_gross_static_moments_are_not_shear_areas(self):
        p = self.gross
        shear_areas = get_shear_areas(p['section'])
        self.assertAlmostEqual(p['yc'], 50.0, places=7)
        # 对称槽钢上半截面对形心轴的静矩：约 A/2·36.9mm。
        self.assertAlmostEqual(p['Sx'], 7931.01981894, places=5)
        self.assertGreater(p['Sx'], 20.0 * max(shear_areas))
        self.assertAlmostEqual(p['Sy'], 3577.99082642, places=5)
        self.assertGreater(p['Sy'], 15.0 * max(shear_areas))

    def test_net_section_static_moments_follow_actual_holes(self):
        p = self.net
        self.assertIn('Aen', p)
        self.assertIn('Snx', p)
        self.assertLess(p['Aen'], p['A'])
        self.assertGreater(p['Snx'], 0.0)
        self.assertGreater(p['Sny'], 0.0)
        self.assertAlmostEqual(p['Snx'], 6586.65527854, places=5)
        self.assertAlmostEqual(p['Sny'], 2552.26938498, places=5)
        # 受孔洞影响，净截面静矩不应与剪切面积混淆，也不应照抄毛截面。
        self.assertNotAlmostEqual(p['Snx'], p['Sx'], places=2)

    def test_perforated_plastic_moduli_come_from_get_s(self):
        p = self.perforated
        sec = p['section']
        sxx, syy = sec.get_s()
        self.assertAlmostEqual(p['Wpx1'], sxx, places=8)
        self.assertAlmostEqual(p['Wpx2'], sxx, places=8)
        self.assertAlmostEqual(p['Wpy1'], syy, places=8)
        self.assertAlmostEqual(p['Wpy2'], syy, places=8)
        self.assertAlmostEqual(p['Wpxmin'], sxx, places=8)
        self.assertAlmostEqual(p['Wpymax'], syy, places=8)
        # 塑性模量应大于同方向弹性模量，旧值实际只是弹性主轴模量。
        self.assertGreater(p['Wpx1'], min(p['Wx1'], p['Wx2']))
        self.assertGreater(p['Wpy1'], min(p['Wy1'], p['Wy2']))
        self.assertNotAlmostEqual(p['Wpx1'], p['Wx1'], places=2)

    def test_perforated_static_moments_use_actual_hole_geometry(self):
        p = self.perforated
        self.assertAlmostEqual(p['Sx'], 7386.29719887, places=5)
        self.assertAlmostEqual(p['Sy'], 3290.94631923, places=5)
        self.assertNotEqual(p['Sx'], get_shear_areas(p['section'])[0])
        self.assertLess(p['A'], self.gross['A'])

    def test_imports_and_both_functions_are_operational(self):
        self.assertIn('section', self.gross)
        self.assertIn('Wpx1', self.perforated)
        self.assertTrue(callable(inward_lipped_channel_section))
        self.assertTrue(callable(perforated_inward_lipped_channel_section))


if __name__ == '__main__':
    unittest.main()
