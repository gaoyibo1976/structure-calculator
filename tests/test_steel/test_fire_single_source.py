# -*- coding: utf-8 -*-
"""验证各模块确实指向唯一共享实现，而不是保留了独立副本。"""
import unittest

import steel.core.high_space_fire_parameters as old_high_space
import steel.core.steel_fire_protection as old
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

    def test_old_fixed_alpha_history_calls_shared_integrator(self):
        new_t, new_Ts, _ = steel_temperature_history(
            'standard', 100.0, 1.0, dt=5.0, protection={'kind': 'alpha', 'alpha': 10.0}
        )
        old_history = old.get_steel_temperature_time_history_standard(
            alpha=10.0, F_V=100.0, time_step=5.0, total_time=1.0
        )
        self.assertEqual([t for t, _ in old_history], new_t)
        for (_, old_ts), new_value in zip(old_history, new_Ts):
            self.assertAlmostEqual(old_ts, new_value, places=12)

    def test_old_high_space_history_is_corrected_not_minute_bug(self):
        history = old.get_steel_temperature_time_history_high_space(
            alpha=10.0, F_V=100.0, time_step=5.0, total_time=60.0,
            Ts_high=500.0, beta=0.002, b=1.0, eta=1.0, mu=10.0,
        )
        # 修正后空气升温以 s 计；60min 的钢温约229℃，旧错误口径仅约34℃。
        self.assertGreater(history[-1][1], 200.0)
        params = {'Tz': 500.0, 'beta': 0.002, 'b': 1.0, 'eta': 1.0, 'mu': 10.0, 'x': 0.0}
        t, ts, _ = steel_temperature_history(
            'large_space', 100.0, 60.0, dt=5.0, protection={'kind': 'alpha', 'alpha': 10.0},
            large_space=params,
        )
        self.assertAlmostEqual(history[-1][1], ts[-1], places=12)
        self.assertAlmostEqual(history[-1][0], t[-1], places=12)

    def test_legacy_wrappers_only_format_results(self):
        self.assertEqual(old.get_standard_fire_temperature(60), round(standard_fire_temperature(60), 1))
        self.assertEqual(old.get_high_space_fire_temperature(
            60.0, 0.0, 0.0, 500.0, 0.002, 1.0, 1.0, 10.0
        ), round(large_space_fire_temperature(3600.0, 0.0, 500.0, 0.002, 1.0, 1.0, 10.0), 1))
        self.assertEqual(old.get_structural_steel_design_strength_at_high_temp(100.0, 500.0),
                         (round(strength_reduction_factor(500.0), 3),
                          round(high_temperature_design_strength(100.0, 500.0), 1)))
        self.assertEqual(old.get_critical_temperature_by_R(0.325),
                         round(critical_temperature_by_strength_ratio(0.325), 1))
        self.assertEqual(old.get_critical_temperature_by_R_prime(0.60, 225),
                         round(axial_compression_critical_temperature(0.60, 225), 1))
        self.assertAlmostEqual(old.get_expanding_coating_equivalent_thermal_resistance(500, 20, 3600, 100),
                               light_protection_thermal_resistance(500, 20, 3600, 100), places=15)
        self.assertAlmostEqual(old.get_non_expanding_coating_equivalent_thermal_resistance(0.02, 500, 20, 3600, 100),
                               non_expanding_protection_thermal_resistance(0.02, 500, 20, 3600, 100), places=15)

    def test_old_wrappers_use_same_air_temperature_and_boundary_fixes(self):
        self.assertEqual(old.get_high_space_fire_temperature(
            60.0, 0.0, 0.0, 500.0, 0.002, 1.0, 1.0, 10.0
        ), 471.0)
        # 旧实现 Tg=Ts 时除零报错；共享实现返回对流项。
        self.assertEqual(old._get_heat_transfer_no_insulation(20.0, 20.0, 0.7), 25.0)

    def test_old_parameter_lookup_delegates_to_complete_table(self):
        result = old_high_space.get_high_space_fire_parameters(6000, 12, 'large', 'fast')
        self.assertEqual(result, {'Tz': 410.0, 'eta': 0.4, 'mu': 7.8, 'beta': 0.0018})
        self.assertEqual(result, {'Tz': lookup(6000, 12, 12, 'large', 'fast')['Tz'],
                                  'eta': lookup(6000, 12, 12, 'large', 'fast')['eta'],
                                  'mu': lookup(6000, 12, 12, 'large', 'fast')['mu'],
                                  'beta': lookup(6000, 12, 12, 'large', 'fast')['beta']})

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
