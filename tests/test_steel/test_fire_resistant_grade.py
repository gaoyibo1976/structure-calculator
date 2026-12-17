# -*- coding: utf-8 -*-
"""耐火钢选项必须贯穿高温强度、稳定参数和临界温度的回归测试。"""
import unittest

from steel.beam_fire import beam_core
from steel.purlin_fire import verify as purlin_verify
from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor,
    high_temperature_design_strength,
    stability_parameter_alpha_b,
)


class FireResistantGradeIntegrationTest(unittest.TestCase):

    def test_beam_capacity_uses_fire_resistant_strength(self):
        case = dict(beam_core.DEFAULT_CASE)
        case['steel_type'] = 'fire_resistant'
        case['lateral'] = {'mode': 'manual', 'phi_b': 0.9}
        case['fire_rating_min'] = 20.0
        case['protection'] = {'kind': 'expanding', 'Ri': 0.05}
        result = beam_core.verify_beam(case)
        curve = result['curves']['standard']
        Tm = curve['Tm']
        self.assertLess(Tm, 1000.0)
        expected_eta = strength_reduction_factor(Tm, 'fire_resistant')
        old_wrong_eta = strength_reduction_factor(Tm, 'structural')
        self.assertNotAlmostEqual(expected_eta, old_wrong_eta, places=3)
        self.assertAlmostEqual(curve['eta_at_Tm'], expected_eta, places=14)
        self.assertAlmostEqual(curve['fT_at_Tm'],
                               high_temperature_design_strength(result['material']['f'], Tm,
                                                                'fire_resistant'), places=12)
        self.assertIsNotNone(curve['phi_bT_at_Tm'])
        wrong_fT = high_temperature_design_strength(result['material']['f'], Tm, 'structural')
        self.assertGreater(curve['fT_at_Tm'], wrong_fT)

    def test_beam_stability_parameter_uses_fire_resistant_table(self):
        case = dict(beam_core.DEFAULT_CASE)
        case['steel_type'] = 'fire_resistant'
        case['lateral'] = {'mode': 'manual', 'phi_b': 0.9}
        case['fire_rating_min'] = 20.0
        case['protection'] = {'kind': 'expanding', 'Ri': 0.05}
        result = beam_core.verify_beam(case)
        curve = result['curves']['standard']
        self.assertAlmostEqual(curve['phi_bT_at_Tm'], min(
            1.07 - 0.282 / (stability_parameter_alpha_b(curve['Tm'], 'fire_resistant') * 0.9), 1.0
        ), places=14)

    def test_purlin_helpers_propagate_fire_resistant_type(self):
        self.assertAlmostEqual(purlin_verify._safe_eta(600.0, 'fire_resistant'),
                               strength_reduction_factor(600.0, 'fire_resistant'), places=15)
        self.assertAlmostEqual(purlin_verify._safe_eta(600.0, 'structural'),
                               strength_reduction_factor(600.0, 'structural'), places=15)
        out_of_scope = purlin_verify._safe_eta(1001.0, 'fire_resistant')
        self.assertEqual(out_of_scope, 0.0)


if __name__ == '__main__':
    unittest.main()
