"""B01 v2 几何函数独立测试（PHC-G1.1）。

运行：项目根目录执行 python -B -m unittest foundation.test.test_geometry
数据来源：
- 参考样例 (400, 95, 308) 来自 foundation/协作/签发/G1/接口与测试.md。
- 其余算例为合成解析算例（圆环闭式解 π·…、缩放律与边界构造），非图集实测值。
- 薄壁近退化算例 (400, 1e-9, 399.999999999) 的期望值由 Decimal 高精度（80 位）与
  100 位 π 常数独立计算，不用被测实现的原公式作自身预期。
- v2 新增：超大整数溢出、薄壁相减消减、非零量下溢三组数值边界回归。
"""
from __future__ import annotations

import dataclasses
import math
import unittest
from decimal import Decimal, localcontext

from foundation.core.geometry import RingGeometry, ring_geometry

REL_TOL = 1e-12

# 100 位 π 常数，仅用于 Decimal 高精度独立参照
_PI_100 = (
    "3.141592653589793238462643383279502884197169399375105820974944592307816406"
    "2862089986280348253421170679"
)


def _decimal_ring(d_mm: str, t_mm: str) -> tuple[Decimal, Decimal, Decimal]:
    """用 80 位十进制精度独立计算圆环 A、I、W（高精度参照，不调用被测实现）。"""
    with localcontext() as ctx:
        ctx.prec = 80
        pi = Decimal(_PI_100)
        d = Decimal(d_mm)
        t = Decimal(t_mm)
        r2 = d / 2
        r1 = r2 - t
        area = pi * t * (d - t)
        i_mm4 = pi * (r2**4 - r1**4) / 4
        w_mm3 = i_mm4 / r2
        return area, i_mm4, w_mm3


def _rel_err(actual: float, expected: Decimal) -> float:
    return float(abs((Decimal(repr(actual)) - expected) / expected))


class TestReferenceSample(unittest.TestCase):
    """G1 签发样例。"""

    def test_sample_400_95_308(self) -> None:
        g = ring_geometry(400, 95, 308)
        expected = (
            200.0,
            105.0,
            154.0,
            91027.64713776426,
            1161171423.8011053,
            5805857.119005526,
        )
        actual = (
            g.r_outer_mm,
            g.r_inner_mm,
            g.rp_mm,
            g.area_mm2,
            g.i_mm4,
            g.w_mm3,
        )
        for got, want in zip(actual, expected):
            self.assertAlmostEqual(got, want, delta=abs(want) * REL_TOL)

    def test_int_and_float_inputs_equivalent(self) -> None:
        g_int = ring_geometry(400, 95, 308)
        g_float = ring_geometry(400.0, 95.0, 308.0)
        self.assertEqual(g_int, g_float)
        for value in dataclasses.astuple(g_int):
            self.assertIs(type(value), float)


class TestAnalyticCases(unittest.TestCase):
    """合成解析算例：圆环闭式解 π·(整数)。"""

    def test_annulus_400_100_280(self) -> None:
        # r2=200, r1=100, rp=140
        # A = π(200²-100²) = 30000π
        # I = π(200⁴-100⁴)/4 = 375000000π
        # W = I/200 = 1875000π
        g = ring_geometry(400, 100, 280)
        self.assertAlmostEqual(g.r_outer_mm, 200.0, delta=200.0 * REL_TOL)
        self.assertAlmostEqual(g.r_inner_mm, 100.0, delta=100.0 * REL_TOL)
        self.assertAlmostEqual(g.rp_mm, 140.0, delta=140.0 * REL_TOL)
        self.assertAlmostEqual(g.area_mm2, 30000.0 * math.pi, delta=30000.0 * math.pi * REL_TOL)
        self.assertAlmostEqual(g.i_mm4, 375000000.0 * math.pi, delta=375000000.0 * math.pi * REL_TOL)
        self.assertAlmostEqual(g.w_mm3, 1875000.0 * math.pi, delta=1875000.0 * math.pi * REL_TOL)

    def test_non_400_section(self) -> None:
        # 非 400 截面：D=600, t=110, Dp=460 → r2=300, r1=190, rp=230
        # 期望值由闭式解 π 表达式给出，非 400 样例
        g = ring_geometry(600, 110, 460)
        exp_area = math.pi * 110.0 * (600.0 - 110.0)
        exp_i = math.pi * (300.0**4 - 190.0**4) / 4.0
        exp_w = exp_i / 300.0
        self.assertEqual(g.r_outer_mm, 300.0)
        self.assertEqual(g.r_inner_mm, 190.0)
        self.assertEqual(g.rp_mm, 230.0)
        self.assertAlmostEqual(g.area_mm2, exp_area, delta=exp_area * REL_TOL)
        self.assertAlmostEqual(g.i_mm4, exp_i, delta=exp_i * REL_TOL)
        self.assertAlmostEqual(g.w_mm3, exp_w, delta=exp_w * REL_TOL)
        # 对照独立手算常数（π 取 math.pi 前截断不应作为期望，故用相对关系校验量级）
        self.assertGreater(g.area_mm2, 169000.0)
        self.assertLess(g.area_mm2, 170000.0)

    def test_scaling_law(self) -> None:
        """尺寸同比缩放 k 倍：半径 ×k，面积 ×k²，惯性矩 ×k⁴，抵抗矩 ×k³。"""
        base = ring_geometry(400, 95, 308)
        for k in (2.0, 0.5, 3.0):
            g = ring_geometry(400 * k, 95 * k, 308 * k)
            self.assertAlmostEqual(g.r_outer_mm, base.r_outer_mm * k, delta=base.r_outer_mm * k * REL_TOL)
            self.assertAlmostEqual(g.r_inner_mm, base.r_inner_mm * k, delta=base.r_inner_mm * k * REL_TOL)
            self.assertAlmostEqual(g.rp_mm, base.rp_mm * k, delta=base.rp_mm * k * REL_TOL)
            self.assertAlmostEqual(g.area_mm2, base.area_mm2 * k**2, delta=base.area_mm2 * k**2 * REL_TOL)
            self.assertAlmostEqual(g.i_mm4, base.i_mm4 * k**4, delta=base.i_mm4 * k**4 * REL_TOL)
            self.assertAlmostEqual(g.w_mm3, base.w_mm3 * k**3, delta=base.w_mm3 * k**3 * REL_TOL)

    def test_identity_w_equals_i_over_r(self) -> None:
        g = ring_geometry(600, 110, 460)
        self.assertAlmostEqual(g.w_mm3, g.i_mm4 / g.r_outer_mm, delta=g.w_mm3 * REL_TOL)
        # A = π(r2² - r1²) 与 A = πt(D-t) 等价
        self.assertAlmostEqual(
            g.area_mm2,
            math.pi * (g.r_outer_mm**2 - g.r_inner_mm**2),
            delta=g.area_mm2 * REL_TOL,
        )


class TestNumericalBoundaryRegressions(unittest.TestCase):
    """v2 新增：主审首审指出的三组数值边界回归（合成压力算例，非图集尺寸）。"""

    def test_huge_int_converts_to_value_error(self) -> None:
        # 10**400 超出 float 表达范围：float() 抛 OverflowError，应统一转为 ValueError
        with self.assertRaises(ValueError):
            ring_geometry(10**400, 95, 308)
        with self.assertRaises(ValueError):
            ring_geometry(400, 10**400, 308)
        with self.assertRaises(ValueError):
            ring_geometry(400, 95, 10**400)
        with self.assertRaises(ValueError):
            ring_geometry(-(10**400), 95, 308)

    def test_huge_int_still_type_errors_for_bad_types(self) -> None:
        # 非法类型仍为 TypeError，不因超大值分支被误改为 ValueError
        with self.assertRaises(TypeError):
            ring_geometry("1" + "0" * 400, 95, 308)  # type: ignore[arg-type]
        self.assertIs(type(10**400), int)

    def test_big_int_within_float_range_still_accepted(self) -> None:
        # 10**30 在 float 范围内，应正常计算
        g = ring_geometry(10**30, 10**29, 9 * 10**29)
        self.assertTrue(math.isfinite(g.area_mm2))
        self.assertGreater(g.area_mm2, 0.0)

    def test_thin_wall_no_cancellation(self) -> None:
        # (400, 1e-9, 399.999999999)：r2⁴ − r1⁴ 直接相减会有约 1.29e-5 相对误差，
        # 用 I = A·(r2² + r1²)/4 后应对 80 位十进制参照达到 1e-12。
        g = ring_geometry(400, 1e-9, 399.999999999)
        exp_area, exp_i, exp_w = _decimal_ring("400", "1e-9")
        self.assertLess(_rel_err(g.area_mm2, exp_area), REL_TOL)
        self.assertLess(_rel_err(g.i_mm4, exp_i), REL_TOL)
        self.assertLess(_rel_err(g.w_mm3, exp_w), REL_TOL)
        self.assertGreater(g.i_mm4, 0.0)
        self.assertGreater(g.w_mm3, 0.0)
        self.assertTrue(math.isfinite(g.i_mm4))
        self.assertTrue(math.isfinite(g.w_mm3))
        # 确认参照值本身合理（0.02513… 与 1.2566e-4）
        self.assertAlmostEqual(float(exp_i), 0.0251327412285, delta=1e-12)

    def test_thin_wall_decimal_reference_not_self_fulfilling(self) -> None:
        # 独立核对：I 参照值与直接 r2⁴−r1⁴ 的旧公式结果明显不同，避免同式自证
        _, exp_i, exp_w = _decimal_ring("400", "1e-9")
        r2 = 200.0
        r1 = r2 - 1e-9
        old_i = math.pi * (r2**4 - r1**4) / 4.0
        self.assertGreater(_rel_err(old_i, exp_i), 1e-6)  # 旧式确有 1e-5 量级误差
        g = ring_geometry(400, 1e-9, 399.999999999)
        self.assertLess(_rel_err(g.i_mm4, exp_i), REL_TOL)
        self.assertLess(_rel_err(g.w_mm3, exp_w), REL_TOL)

    def test_underflow_to_zero_raises_value_error(self) -> None:
        # (4e-100, 1e-100, 3e-100)：非零截面但 I、W 下溢为 0，不得作为正常结果返回
        with self.assertRaises(ValueError):
            ring_geometry(4e-100, 1e-100, 3e-100)

    def test_small_but_representable_section_accepted(self) -> None:
        # 非零且可表达为有限正数的极小截面仍应正常返回
        g = ring_geometry(4e-50, 1e-50, 3e-50)
        for value in dataclasses.astuple(g):
            self.assertTrue(math.isfinite(value))
            self.assertGreater(value, 0.0)


class TestDomainErrors(unittest.TestCase):
    """尺寸域与实参校验。"""

    def test_zero_thickness(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(400, 0, 308)

    def test_negative_thickness(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(400, -10, 308)

    def test_non_positive_inner_diameter(self) -> None:
        # t = D/2 → 内径 0；t > D/2 → 内径为负
        with self.assertRaises(ValueError):
            ring_geometry(400, 200, 308)
        with self.assertRaises(ValueError):
            ring_geometry(400, 250, 308)

    def test_non_positive_outer_diameter(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(0, 10, 5)
        with self.assertRaises(ValueError):
            ring_geometry(-400, 95, -100)

    def test_dp_at_lower_boundary_rejected(self) -> None:
        # D-2t = 400-200 = 200
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, 200)

    def test_dp_at_upper_boundary_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, 400)

    def test_dp_outside_bounds_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, 199.999)
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, 400.001)
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, 0)
        with self.assertRaises(ValueError):
            ring_geometry(400, 100, -50)

    def test_dp_just_inside_bounds_accepted(self) -> None:
        g = ring_geometry(400, 100, 200.001)
        self.assertAlmostEqual(g.rp_mm, 100.0005, delta=1e-12)
        g2 = ring_geometry(400, 100, 399.999)
        self.assertAlmostEqual(g2.rp_mm, 199.9995, delta=1e-12)

    def test_non_finite_values(self) -> None:
        bad_values = (float("nan"), float("inf"), float("-inf"))
        for bad in bad_values:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    ring_geometry(bad, 95, 308)
                with self.assertRaises(ValueError):
                    ring_geometry(400, bad, 308)
                with self.assertRaises(ValueError):
                    ring_geometry(400, 95, bad)

    def test_overflow_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            ring_geometry(1e200, 1e199, 9e199)


class TestTypeErrors(unittest.TestCase):
    """bool 与文本拒绝。"""

    def test_bool_rejected(self) -> None:
        for flag in (True, False):
            for args in (
                (flag, 95, 308),
                (400, flag, 308),
                (400, 95, flag),
            ):
                with self.subTest(args=args):
                    with self.assertRaises(TypeError):
                        ring_geometry(*args)

    def test_str_rejected(self) -> None:
        for args in (
            ("400", 95, 308),
            (400, "95", 308),
            (400, 95, "308"),
            ("400.0", "95.0", "308.0"),
        ):
            with self.subTest(args=args):
                with self.assertRaises(TypeError):
                    ring_geometry(*args)

    def test_other_non_numeric_rejected(self) -> None:
        with self.assertRaises(TypeError):
            ring_geometry(None, 95, 308)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            ring_geometry(400, [95], 308)  # type: ignore[arg-type]


class TestResultObject(unittest.TestCase):
    """返回对象契约：frozen dataclass、字段顺序与类型。"""

    def test_field_order_and_types(self) -> None:
        g = ring_geometry(400, 95, 308)
        self.assertIsInstance(g, RingGeometry)
        names = [f.name for f in dataclasses.fields(RingGeometry)]
        self.assertEqual(
            names,
            ["r_outer_mm", "r_inner_mm", "rp_mm", "area_mm2", "i_mm4", "w_mm3"],
        )
        for f in dataclasses.fields(RingGeometry):
            self.assertEqual(f.type, "float")
            self.assertIs(type(getattr(g, f.name)), float)

    def test_frozen(self) -> None:
        g = ring_geometry(400, 95, 308)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            g.area_mm2 = 0.0  # type: ignore[misc]

    def test_pure_repeatable(self) -> None:
        a = ring_geometry(400, 95, 308)
        b = ring_geometry(600, 110, 460)
        c = ring_geometry(400, 95, 308)
        self.assertEqual(a, c)
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()