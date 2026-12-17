# -*- coding: utf-8 -*-
"""火灾升温曲线和钢构件温度时程测试。"""
import math
import unittest

from structure_calc.modules.steel.fire.temperature import (
    standard_fire_temperature,
    large_space_fire_temperature,
    steel_temperature_history,
)
from structure_calc.modules.steel.fire.heat_transfer import bare_heat_transfer_coefficient


class StandardFireTemperatureTest(unittest.TestCase):

    def test_fiber_curve_reference_points(self):
        # GB 51249-2017 式6.1.1-1：Tg=20+345·lg(8t+1)，t 为 min
        expected = {0: 20.0, 5: 576.4, 10: 678.4, 30: 841.8, 60: 945.34, 90: 1006.0}
        for t_min, value in expected.items():
            self.assertAlmostEqual(standard_fire_temperature(t_min), value, delta=0.11)

    def test_hydrocarbon_curve_reference_points(self):
        expected = {0: 20.0, 10: 1033.7, 60: 1100.0}
        for t_min, value in expected.items():
            self.assertAlmostEqual(
                standard_fire_temperature(t_min, 'hydrocarbon'), value, delta=0.11
            )

    def test_ambient_is_configurable(self):
        self.assertAlmostEqual(standard_fire_temperature(0, 'fiber', 25), 25.0)
        self.assertAlmostEqual(standard_fire_temperature(60, 'fiber', 25), 950.34, delta=0.11)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            standard_fire_temperature(-1)
        with self.assertRaises(ValueError):
            standard_fire_temperature(10, 'unknown')
        with self.assertRaises(ValueError):
            standard_fire_temperature(float('nan'))


class LargeSpaceFireTemperatureTest(unittest.TestCase):

    def test_time_unit_is_seconds(self):
        # CECS 200:2006 式6.2.2 的 t 为 s。60 min 时时间因子已接近 0.9。
        value = large_space_fire_temperature(3600, 0.0, 500.0, 0.002, b=1.0, eta=1.0, mu=10.0)
        factor = 1 - 0.8 * math.exp(-0.002 * 3600) - 0.2 * math.exp(-0.0002 * 3600)
        self.assertAlmostEqual(value, 20.0 + 500.0 * factor, places=10)
        self.assertGreater(value, 470.0)

    def test_distance_decay(self):
        kwargs = dict(Tz=880.0, beta=0.002, b=1.0, eta=0.6, mu=6.0)
        at_edge = large_space_fire_temperature(600, 1.0, **kwargs)
        far = large_space_fire_temperature(600, 13.0, **kwargs)
        base = 20.0 + 880.0 * (
            1 - 0.8 * math.exp(-0.002 * 600) - 0.2 * math.exp(-0.0002 * 600)
        )
        self.assertAlmostEqual(at_edge, base, places=10)
        self.assertLess(far, at_edge)

    def test_inside_fire_source_uses_full_rise(self):
        kwargs = dict(Tz=500.0, beta=0.002, b=2.0, eta=0.6, mu=6.0)
        inside = large_space_fire_temperature(600, 1.0, **kwargs)
        boundary = large_space_fire_temperature(600, 2.0, **kwargs)
        self.assertAlmostEqual(inside, boundary, places=10)

    def test_mu_none_only_for_full_uniform_rise(self):
        value = large_space_fire_temperature(600, 10.0, 500.0, 0.002, eta=1.0, mu=None)
        self.assertGreater(value, 20.0)
        with self.assertRaises(ValueError):
            large_space_fire_temperature(600, 10.0, 500.0, 0.002, eta=0.8, mu=None)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            large_space_fire_temperature(-1, 0, 500, 0.002)
        with self.assertRaises(ValueError):
            large_space_fire_temperature(10, 0, 500, 0.002, mu=-1)


class SteelTemperatureHistoryTest(unittest.TestCase):

    def test_initial_point_and_final_time(self):
        t, Ts, Tg = steel_temperature_history(
            'standard', 100.0, 1.0, dt=4.0, Ts0=22.0, epsilon=0.5, ambient=18.0
        )
        self.assertEqual(t[0], 0.0)
        self.assertEqual(Ts[0], 22.0)
        self.assertEqual(Tg[0], 18.0)
        self.assertAlmostEqual(t[-1], 1.0, places=12)
        self.assertEqual(len(t), len(Ts))
        self.assertEqual(len(t), len(Tg))
        # 60 s 用 4 s 步长：14 个整步 + 最后 4 s；不应越过设计耐火时间。
        self.assertAlmostEqual(t[-2], 56.0 / 60.0, delta=1e-6)

    def test_bare_steel_matches_gb_table10_within_tolerance(self):
        # GB 51249 条文说明表10：F/V=200、250 m⁻¹，标准火灾、裸钢、ε=0.5。
        table10 = {10: (496, 552), 15: (669, 697), 20: (752, 763),
                   30: (824, 830), 60: (936, 940), 90: (1003, 1004)}
        for fv, col in ((200.0, 0), (250.0, 1)):
            t, Ts, _ = steel_temperature_history('standard', fv, 90, dt=5.0, epsilon=0.5)
            for t_min, values in table10.items():
                index = min(range(len(t)), key=lambda i: abs(t[i] - t_min))
                self.assertLessEqual(abs(Ts[index] - values[col]), 8.0)

    def test_bare_steel_first_step_uses_temperature_dependent_alpha(self):
        t, Ts, Tg = steel_temperature_history('standard', 200.0, 5.0 / 60.0, dt=5.0,
                                              epsilon=0.5, Ts0=20.0)
        self.assertEqual(len(Ts), 2)
        alpha = bare_heat_transfer_coefficient(Tg[1], 20.0, 0.5)
        expected = 20.0 + (alpha / (7850.0 * 600.0)) * 200.0 * (Tg[1] - 20.0) * 5.0
        self.assertAlmostEqual(Ts[1], expected, places=11)

    def test_constant_alpha_protected_case(self):
        t, Ts, _ = steel_temperature_history(
            'standard', 100.0, 1.0, dt=5.0, protection={'kind': 'alpha', 'alpha': 10.0}
        )
        # 均匀温度场每步增量；首步 Tg 由标准曲线给出。
        Tg1 = standard_fire_temperature(5.0 / 60.0)
        expected1 = 20.0 + (10.0 / (7850.0 * 600.0)) * 100.0 * (Tg1 - 20.0) * 5.0
        self.assertAlmostEqual(Ts[1], expected1, places=11)
        self.assertEqual(len(t), 13)

    def test_supported_protection_types(self):
        common = dict(curve='standard', F_V=100.0, t_end_min=1.0, dt=5.0)
        for protection in (
            {'kind': 'expanding', 'Ri': 0.05},
            {'kind': 'non_expanding', 'di': 0.02, 'lam_i': 0.1},
            {'kind': 'non_light', 'di': 0.02, 'lam_i': 0.1, 'rho_i': 400, 'c_i': 1000},
        ):
            _, Ts, _ = steel_temperature_history(protection=protection, **common)
            self.assertGreater(Ts[-1], 20.0)
            self.assertLess(Ts[-1], 1000.0)

    def test_large_space_history_uses_seconds(self):
        params = dict(Tz=500.0, beta=0.002, b=1.0, eta=1.0, mu=10.0, x=0.0)
        t, Ts, Tg = steel_temperature_history(
            'large_space', 100.0, 60.0, dt=5.0, large_space=params,
            protection={'kind': 'alpha', 'alpha': 10.0},
        )
        self.assertAlmostEqual(Tg[-1], large_space_fire_temperature(
            3600.0, 0.0, 500.0, 0.002, b=1.0, eta=1.0, mu=10.0
        ), places=10)
        # 同一算例旧错误口径的末温约34℃，正确单位为秒时约229℃。
        self.assertGreater(Ts[-1], 200.0)

    def test_invalid_step_and_curve_are_rejected(self):
        with self.assertRaises(ValueError):
            steel_temperature_history('standard', 100.0, 1.0, dt=6.0)
        with self.assertRaises(ValueError):
            steel_temperature_history('standard', 100.0, 1.0, dt=0.0)
        with self.assertRaises(ValueError):
            steel_temperature_history('unknown', 100.0, 1.0)
        with self.assertRaises(ValueError):
            steel_temperature_history('large_space', 100.0, 1.0, large_space=None)
        with self.assertRaises(ValueError):
            steel_temperature_history('standard', 0.0, 1.0)


if __name__ == '__main__':
    unittest.main()
