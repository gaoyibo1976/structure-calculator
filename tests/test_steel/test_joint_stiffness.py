# -*- coding: utf-8 -*-
"""GB50017 附录H 无加劲钢管节点刚度公式与旧入口兼容测试。"""
import math
import unittest

import steel.core.joint_stiffness as legacy
from structure_calc.modules.steel import joints


class InertiaTest(unittest.TestCase):

    def test_circular_tube_inertia(self):
        D, t = 200.0, 8.0
        d = D - 2 * t
        expected = math.pi * (D ** 4 - d ** 4) / 64.0
        self.assertAlmostEqual(joints.circular_tube_inertia(D, t), expected, places=7)
        self.assertIs(legacy.calculate_circular_section_inertia, joints.circular_tube_inertia)
        with self.assertRaises(ValueError):
            joints.circular_tube_inertia(20, 10)

    def test_rectangular_tube_inertia_returns_max_of_two_axes(self):
        B, H, t = 200.0, 150.0, 8.0
        b, h = B - 2 * t, H - 2 * t
        Ix = (B * H ** 3 - b * h ** 3) / 12.0
        Iy = (B ** 3 * H - b ** 3 * h) / 12.0
        self.assertAlmostEqual(joints.rectangular_tube_inertia(B, H, t), max(Ix, Iy), places=6)
        self.assertGreater(Iy, Ix)
        with self.assertRaises(ValueError):
            joints.rectangular_tube_inertia(200, 200, 100)


class CircularJointTest(unittest.TestCase):

    def test_circular_t_formula(self):
        D, d, tm, tb, theta = 200.0, 150.0, 8.0, 6.0, 60.0
        beta, gamma, tau = d / D, D / (2 * tm), tb / tm
        E = 206000.0
        s = math.sin(math.radians(theta))
        kn = 0.105 * E * D * s ** -2.36 * gamma ** -1.90 * tau ** -0.12 * math.exp(2.44 * beta)
        km = 0.362 * E * D ** 3 * s ** -1.47 * gamma ** -1.79 * tau ** -0.08 * beta ** 2.29
        r = joints.circular_t_joint_stiffness(D, d, tm, tb, theta)
        self.assertAlmostEqual(r['K_nT'], kn, delta=kn * 1e-14)
        self.assertAlmostEqual(r['K_mT'], km, delta=km * 1e-14)
        self.assertEqual(r['K_ijT'], r['K_nT'])
        self.assertEqual(r['K_imT'], r['K_mT'])

    def test_circular_t_gamma_range_starts_at_10(self):
        # D/t=18→γ=9，不满足附录H T形节点 γ∈[10,50]。
        with self.assertRaises(ValueError):
            joints.circular_t_joint_stiffness(180.0, 120.0, 10.0, 8.0, 60.0)

    def test_circular_x_formulas_use_nested_exponents(self):
        D, d, tm, tb, theta, phi = 200.0, 150.0, 8.0, 6.0, 70.0, 10.0
        beta, gamma, tau = d / D, D / (2 * tm), tb / tm
        E = 206000.0
        s = math.sin(math.radians(theta))
        kn = 0.952 * E * D * s ** -1.74 * gamma ** (0.97 * beta ** 2.58 - 2.65) * math.exp(1.16 * beta)
        km = 0.303 * E * D ** 3 * beta ** 2.35 * gamma ** (0.3 * beta ** 13.62 - 1.75) * s ** (2.89 * beta - 2.52)
        kmo = 2.083 * E * D ** 3 * s ** -1.23 * math.cos(math.radians(phi)) ** 6.85 * gamma ** -2.44 * beta ** 2.27
        r = joints.circular_x_joint_stiffness(D, d, tm, tb, theta, phi)
        for key, expected in (('K_nX', kn), ('K_mX', km), ('K_moX', kmo)):
            self.assertAlmostEqual(r[key], expected, delta=expected * 1e-14)
        self.assertEqual(r['K_ix'], r['K_nX'])
        self.assertEqual(r['K_mx'], r['K_mX'])
        self.assertEqual(r['K_mox'], r['K_moX'])

    def test_circular_x_old_wrong_expressions_are_not_used(self):
        r = joints.circular_x_joint_stiffness(200.0, 150.0, 8.0, 6.0, 70.0, 10.0)
        beta, gamma, tau = 0.75, 12.5, 0.75
        E, D, s = 206000.0, 200.0, math.sin(math.radians(70.0))
        # 旧代码把 γ 指数写成独立 γ^0.97 * β^2.58 * exp...
        wrong_kn = 0.952 * E * D * s ** -1.74 * gamma ** 0.97 * beta ** 2.58 * math.exp(1.16 * beta)
        wrong_km = 0.303 * E * D ** 3 * beta ** 2.35 * gamma ** 0.36 * beta ** 2.62 * s ** -1.75
        self.assertNotAlmostEqual(r['K_nX'], wrong_kn, delta=abs(wrong_kn) * 1e-4)
        self.assertNotAlmostEqual(r['K_mX'], wrong_km, delta=abs(wrong_km) * 1e-4)

    def test_circular_x_phi_affects_only_out_of_plane_term(self):
        a = joints.circular_x_joint_stiffness(200.0, 150.0, 8.0, 6.0, 70.0, 0.0)
        b = joints.circular_x_joint_stiffness(200.0, 150.0, 8.0, 6.0, 70.0, 10.0)
        self.assertEqual(a['K_nX'], b['K_nX'])
        self.assertEqual(a['K_mX'], b['K_mX'])
        self.assertGreater(a['K_moX'], b['K_moX'])

    def test_circular_x_range_validation(self):
        with self.assertRaises(ValueError):
            joints.circular_x_joint_stiffness(200, 150, 8, 6, 59, 0)
        with self.assertRaises(ValueError):
            joints.circular_x_joint_stiffness(200, 150, 8, 6, 70, 31)
        with self.assertRaises(ValueError):
            joints.circular_x_joint_stiffness(200, 150, 8, 10, 70, 0)  # τ=1.25>0.8

    def test_old_function_aliases_are_same_objects(self):
        self.assertIs(legacy.calculate_circular_t_joint_stiffness, joints.circular_t_joint_stiffness)
        self.assertIs(legacy.calculate_circular_x_joint_stiffness, joints.circular_x_joint_stiffness)
        self.assertIs(legacy.calculate_rectangular_t_joint_stiffness, joints.rectangular_t_joint_stiffness)
        self.assertIs(legacy.judge_joint_stiffness, joints.judge_joint_stiffness)


class RectangularJointTest(unittest.TestCase):

    def test_rectangular_t_formulas_use_main_tube_thickness(self):
        b, h, bb, hb, tm, tb = 200.0, 200.0, 150.0, 150.0, 8.0, 6.0
        beta, eta, t, E = bb / b, hb / b, tm, 206000.0
        mu1 = (2.06 - 1.75 * beta) * (1.09 * eta ** 2 - 1.37 * eta + 1.43)
        kn = (2.0 * E * t ** 3 / (b ** 2 * (1 - beta) ** 3)
              * ((1 + beta) * (1 - beta) ** 1.5 + 2 * eta + math.sqrt(1 - beta)) * mu1)
        km = (5.49e8 * (beta ** 3 - 1.298 * beta ** 2 + 0.59 * beta - 0.073)
              * (eta ** 2 + 0.066 * eta + 0.1) * (t ** 2 - 1.659 * t + 0.711))
        r = joints.rectangular_t_joint_stiffness(b, h, bb, hb, tm, tb)
        self.assertAlmostEqual(r['K_n'], kn, delta=kn * 1e-14)
        self.assertAlmostEqual(r['K_m'], km, delta=km * 1e-14)
        self.assertGreater(r['K_n'], 1e5)
        self.assertGreater(r['K_m'], 1e8)
        # t 是主管壁厚；改变支管壁厚不应改变公式值（范围合法性仍校验）。
        r2 = joints.rectangular_t_joint_stiffness(b, h, bb, hb, tm, 8.0)
        self.assertEqual(r['K_n'], r2['K_n'])
        self.assertEqual(r['K_m'], r2['K_m'])
        # 改变主管壁厚应明显改变结果。
        r3 = joints.rectangular_t_joint_stiffness(b, h, bb, hb, 10.0, tb)
        self.assertNotAlmostEqual(r['K_n'], r3['K_n'], delta=abs(r['K_n']) * 1e-3)
        self.assertNotAlmostEqual(r['K_m'], r3['K_m'], delta=abs(r['K_m']) * 1e-3)

    def test_rectangular_beta_limit(self):
        with self.assertRaises(ValueError):
            joints.rectangular_t_joint_stiffness(200, 200, 172, 150, 8, 6)  # β=.86
        with self.assertRaises(ValueError):
            joints.rectangular_t_joint_stiffness(200, 200, 170, 150, 0, 6)


class JointClassificationTest(unittest.TestCase):

    def test_even_span_threshold_60_over_1_plus_G(self):
        G = 2.0
        threshold = 60.0 / (1 + G)
        self.assertEqual(joints.judge_joint_stiffness(threshold * 100, 100, G, 4), '刚接')
        self.assertEqual(joints.judge_joint_stiffness((threshold - 1e-9) * 100, 100, G, 4), '半刚接')

    def test_odd_span_center_and_other_nodes(self):
        G = 2.0
        other = 60.0 / (1 + G)
        center = 1080.0 * G / ((3 * G + 1) * (3 * G + 4))
        self.assertEqual(joints.judge_joint_stiffness(center * 100, 100, G, 3, True), '刚接')
        self.assertEqual(joints.judge_joint_stiffness((center - 1e-9) * 100, 100, G, 3, True), '半刚接')
        self.assertEqual(joints.judge_joint_stiffness(other * 100, 100, G, 3, False), '刚接')
        self.assertEqual(joints.judge_joint_stiffness((other - 1e-9) * 100, 100, G, 3, False), '半刚接')

    def test_member_stiffness_and_invalid_inputs(self):
        self.assertEqual(joints.member_line_stiffness(206000.0, 1.0e8, 3000.0), 206000.0 * 1e8 / 3000.0)
        self.assertAlmostEqual(legacy.calculate_member_stiffness(206000.0, 1.0e8, 3000.0),
                               joints.member_line_stiffness(206000.0, 1.0e8, 3000.0), places=9)
        for bad in (0, -1, float('nan')):
            with self.assertRaises(ValueError):
                joints.judge_joint_stiffness(bad, 100, 1.0, 4)
        with self.assertRaises(ValueError):
            joints.judge_joint_stiffness(100, 100, 1.0, 0)


if __name__ == '__main__':
    unittest.main()
