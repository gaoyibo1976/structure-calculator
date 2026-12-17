# -*- coding: utf-8 -*-
"""验证各模块确实指向唯一共享实现，而不是保留了独立副本。"""
import unittest

import steel.purlin_fire.appendix_d as app_d
import steel.purlin_fire.steel_bridge as bridge
import steel.purlin_fire.table_723 as t723
from steel.core import beam_fire as beam_core
from steel.beam_fire import beam_core as legacy_beam_core
from steel.core.config.appendix_d import lookup
from steel.core.fire import (
    standard_fire_temperature,
    large_space_fire_temperature,
    steel_temperature_history,
    bare_heat_transfer_coefficient,
    protection_heat_transfer_coefficient,
    light_protection_temperature_approx,
    strength_reduction_factor,
    high_temperature_design_strength,
    stability_parameter_alpha_b,
    critical_temperature_by_strength_ratio,
    axial_compression_critical_temperature,
    bending_critical_temperature_by_stability_ratio,
    light_protection_thermal_resistance,
    non_expanding_protection_thermal_resistance,
)


class SharedFireFunctionsTest(unittest.TestCase):

    def test_fire_application_entrypoints_alias_shared_functions(self):
        self.assertIs(bridge.fire_standard, standard_fire_temperature)
        self.assertIs(bridge.fire_large_space, large_space_fire_temperature)
        self.assertIs(bridge.temperature_history, steel_temperature_history)
        self.assertIs(bridge.alpha_bare, bare_heat_transfer_coefficient)
        self.assertIs(bridge.protection_alpha, protection_heat_transfer_coefficient)
        self.assertIs(bridge.temperature_approx_623, light_protection_temperature_approx)
        self.assertIs(bridge.eta_sT, strength_reduction_factor)
        self.assertIs(bridge.steel_high_temp_strength, high_temperature_design_strength)
        self.assertIs(bridge.critical_temperature, critical_temperature_by_strength_ratio)

    def test_beam_and_lookup_tables_use_shared_implementation(self):
        self.assertIs(t723.critical_temperature_723, bending_critical_temperature_by_stability_ratio)
        self.assertIs(app_d.lookup, lookup)
        self.assertIs(app_d.APPENDIX_D, __import__('steel.core.config.appendix_d', fromlist=['APPENDIX_D']).APPENDIX_D)
        self.assertIs(beam_core.alpha_b, stability_parameter_alpha_b)
        self.assertIs(beam_core.critical_temperature_723, bending_critical_temperature_by_stability_ratio)
        self.assertIs(beam_core.ls_lookup, lookup)

    def test_legacy_beam_core_module_is_only_a_wrapper(self):
        for name in ('verify_beam', 'welded_h_section', 'section_factor',
                     'overall_stability_coefficient', 'design_protection', 'refine_design'):
            self.assertIs(getattr(legacy_beam_core, name), getattr(beam_core, name), name)
        self.assertEqual(legacy_beam_core.DEFAULT_CASE, beam_core.DEFAULT_CASE)

    def test_beam_protection_design_uses_shared_resistance_formula(self):
        td, fv, rating_min = 600.0, 200.0, 60.0
        protection, info = beam_core.design_protection(
            {'kind': 'design_expanding'}, td, fv, rating_min
        )
        expected = light_protection_thermal_resistance(td, 20.0, rating_min * 60.0, fv)
        self.assertAlmostEqual(info['Ri_formula'], expected, places=15)
        self.assertAlmostEqual(protection['Ri'], expected, places=15)
        self.assertAlmostEqual(info['alpha_formula'], 1.0 / expected, places=12)

    def test_shared_temperature_history_does_not_round_intermediate_state(self):
        t, Ts, _ = steel_temperature_history('standard', 100.0, 10.0, dt=5.0)
        self.assertTrue(any(abs(v * 1000 - round(v * 1000)) > 1e-7 for v in Ts))


if __name__ == '__main__':
    unittest.main()
