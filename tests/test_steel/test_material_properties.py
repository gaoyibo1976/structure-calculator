# -*- coding: utf-8 -*-
"""GB50017-2017 表4.4.1 钢材材料属性逐行核对。"""
import unittest

from structure_calc.modules.steel.material_properties import (
    get_thickness_range, get_steel_material_properties,
)
from structure_calc.config.steel_material import STEEL_MATERIAL_PROPERTIES_DATA
from structure_calc.config.steel_stability import STEEL_ELASTIC_MODULUS
import steel.core.steel_material_properties as legacy


class MaterialPropertiesTest(unittest.TestCase):

    # 每条：(该档上限厚度, 档名, fy, f, fv)。依官方表4.4.1原图逐行录入。
    OFFICIAL = {
        'Q235': (370, 320, [
            (16, '≤16mm', 235, 215, 125),
            (40, '>16~40mm', 225, 205, 120),
            (100, '>40~100mm', 215, 200, 115),
        ]),
        'Q345': (470, 400, [
            (16, '≤16mm', 345, 305, 175),
            (40, '>16~40mm', 335, 295, 170),
            (63, '>40~63mm', 325, 290, 165),
            (80, '>63~80mm', 315, 280, 160),
            (100, '>80~100mm', 305, 270, 155),
        ]),
        'Q390': (490, 415, [
            (16, '≤16mm', 390, 345, 200),
            (40, '>16~40mm', 370, 330, 190),
            (63, '>40~63mm', 350, 310, 180),
            (100, '>63~100mm', 330, 295, 170),
        ]),
        'Q420': (520, 440, [
            (16, '≤16mm', 420, 375, 215),
            (40, '>16~40mm', 400, 355, 205),
            (63, '>40~63mm', 380, 320, 185),
            (100, '>63~100mm', 360, 305, 175),
        ]),
        'Q460': (550, 470, [
            (16, '≤16mm', 460, 410, 235),
            (40, '>16~40mm', 440, 390, 225),
            (63, '>40~63mm', 420, 355, 205),
            (100, '>63~100mm', 400, 340, 195),
        ]),
    }

    def test_every_official_table_row(self):
        for grade, (fu, fce, rows) in self.OFFICIAL.items():
            for thickness, band, fy, f, fv in rows:
                with self.subTest(grade=grade, thickness=thickness):
                    p = get_steel_material_properties(grade, thickness)
                    self.assertEqual(p['grade'], grade)
                    self.assertEqual(p['thickness_range'], band)
                    self.assertEqual((p['fy'], p['f'], p['fv']), (fy, f, fv))
                    self.assertEqual((p['fu'], p['fce']), (fu, fce))
                    self.assertEqual(get_thickness_range(thickness, grade), band)
                    self.assertEqual(p['E'], STEEL_ELASTIC_MODULUS)
                    self.assertEqual((p['G'], p['nu'], p['alpha'], p['rho']),
                                     (79000.0, 0.3, 1.2e-5, 7850.0))

    def test_q420_above_63_mm_yield_strength_is_360_not_400(self):
        p = get_steel_material_properties('Q420', 70)
        self.assertEqual(p['thickness_range'], '>63~100mm')
        self.assertEqual(p['fy'], 360)
        # 防回归：旧表该档误写400，导致屈服强度随厚度反向升高。
        self.assertLess(p['fy'], get_steel_material_properties('Q420', 63)['fy'])
        self.assertEqual((p['f'], p['fv'], p['fu'], p['fce']), (305, 175, 520, 440))

    def test_thickness_boundaries(self):
        expected = {
            'Q235': [(16, '≤16mm'), (16.0001, '>16~40mm'), (40, '>16~40mm'),
                     (40.0001, '>40~100mm'), (100, '>40~100mm'), (100.0001, '>100mm')],
            'Q345': [(16, '≤16mm'), (40, '>16~40mm'), (63, '>40~63mm'),
                     (80, '>63~80mm'), (100, '>80~100mm')],
            'Q355': [(16, '≤16mm'), (40, '>16~40mm'), (63, '>40~63mm'),
                     (80, '>63~80mm'), (100, '>80~100mm')],
            'Q390': [(16, '≤16mm'), (40, '>16~40mm'), (63, '>40~63mm'), (100, '>63~100mm')],
            'Q420': [(16, '≤16mm'), (40, '>16~40mm'), (63, '>40~63mm'), (100, '>63~100mm')],
            'Q460': [(16, '≤16mm'), (40, '>16~40mm'), (63, '>40~63mm'), (100, '>63~100mm')],
        }
        for grade, cases in expected.items():
            for thickness, band in cases:
                self.assertEqual(get_thickness_range(thickness, grade), band, (grade, thickness))

    def test_q355_extension_is_internally_consistent(self):
        # Q355不在2017版表4.4.1印刷行中，是现行牌号扩展，保留并检查单调递减。
        rows = [STEEL_MATERIAL_PROPERTIES_DATA['Q355']['strength'][b]
                for b in ('≤16mm', '>16~40mm', '>40~63mm', '>63~80mm', '>80~100mm')]
        for key in ('fy', 'f', 'fv'):
            vals = [r[key] for r in rows]
            self.assertEqual(vals, sorted(vals, reverse=True))
            self.assertTrue(all(isinstance(v, int) for v in vals))

    def test_data_shape_and_invalid_inputs(self):
        for grade, mat in STEEL_MATERIAL_PROPERTIES_DATA.items():
            self.assertEqual(mat['grade'], grade)
            for band, row in mat['strength'].items():
                self.assertTrue(set(row) == {'fy', 'f', 'fv'}, (grade, band))
        with self.assertRaises(ValueError):
            get_steel_material_properties('Q999', 20)
        with self.assertRaises(ValueError):
            get_thickness_range(20, 'Q999')
        for bad in (0, -1, -0.001, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                get_thickness_range(bad, 'Q235')
            with self.assertRaises(ValueError):
                get_steel_material_properties('Q235', bad)
        for bad in ('20', None, True):
            with self.assertRaises((TypeError, ValueError)):
                get_thickness_range(bad, 'Q235')
        with self.assertRaises(ValueError):
            get_steel_material_properties('Q235', 101)
        self.assertEqual(get_thickness_range(101, 'Q235'), '>100mm')

    def test_legacy_entry_points_share_the_same_data_and_functions(self):
        self.assertIs(legacy.steel_material_properties_data, STEEL_MATERIAL_PROPERTIES_DATA)
        self.assertIs(legacy.get_steel_material_properties, get_steel_material_properties)
        self.assertIs(legacy.get_thickness_range, get_thickness_range)
        from structure_calc.modules.steel.fire.material import steel_material_properties
        self.assertEqual(steel_material_properties('Q420', 70), get_steel_material_properties('Q420', 70))
        # 耐火计算封装旧默认厚度2.5mm保持不变。
        self.assertEqual(steel_material_properties('Q235')['fy'], 235)


if __name__ == '__main__':
    unittest.main()
