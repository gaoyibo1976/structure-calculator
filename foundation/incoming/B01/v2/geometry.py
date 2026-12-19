"""PHC 管桩同心圆环毛截面几何（PHC-G1.1 · B01 v2 候选实现）。

v2 相对 v1 仅处理数值边界（接口、frozen 与字段不变）：
1. 超出浮点表达范围的整数（如 10**400）在 float 转换处由 OverflowError 统一转为 ValueError；
   非法类型仍为 TypeError。
2. 惯性矩改用 I = A·(r₂² + r₁²)/4 计算，避免薄壁时 r₂⁴ − r₁⁴ 的相减消减。
3. 合法非零几何量下溢为 0（或结果非有限正数）时抛 ValueError，不返回零值。

只实现同心圆环毛截面的面积、惯性矩、抵抗矩与半径；不包含材料、预应力、
损失或换算截面假定。无文件读写、无全局设置、无隐式状态。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = ["RingGeometry", "ring_geometry"]


@dataclass(frozen=True)
class RingGeometry:
    """同心圆环毛截面几何量，字段顺序与类型由 PHC-G1.1 规定，全部为 float。

    r_outer_mm: 外半径 r2 = D/2，mm
    r_inner_mm: 内半径 r1 = D/2 - t，mm
    rp_mm: 纵筋重心所在圆半径 Dp/2，mm
    area_mm2: 毛截面面积 A = π·t·(D - t)，mm²
    i_mm4: 毛截面惯性矩 I = A·(r2² + r1²)/4，mm⁴
    w_mm3: 毛截面抵抗矩 W = I/r2，mm³
    """

    r_outer_mm: float
    r_inner_mm: float
    rp_mm: float
    area_mm2: float
    i_mm4: float
    w_mm3: float


def _finite_real(name: str, value: float) -> float:
    """校验参数为有限 int/float；bool 与其他类型抛 TypeError，非有限值或超范围整数抛 ValueError。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(
            f"{name} 必须是 int 或 float，实际为 {type(value).__name__}"
        )
    try:
        v = float(value)
    except OverflowError as exc:  # 超出 float 表达范围的整数
        raise ValueError(f"{name} 超出浮点表达范围，收到 {type(value).__name__}") from exc
    if not math.isfinite(v):
        raise ValueError(f"{name} 必须是有限数值，收到 {value!r}")
    return v


def ring_geometry(d_mm: float, t_mm: float, dp_mm: float) -> RingGeometry:
    """计算同心圆环毛截面几何量。

    参数:
        d_mm: 外径 D，mm；须满足 D > 2t > 0。
        t_mm: 壁厚 t，mm。
        dp_mm: 纵筋重心所在圆直径 Dp，mm；须满足 D - 2t < Dp < D。

    返回:
        RingGeometry（frozen dataclass，字段均为 float）。

    异常:
        TypeError: 任一参数为 bool、字符串、None 等非 int/float 类型。
        ValueError: 任一参数非有限（nan/inf）或整数超出浮点范围、尺寸域非法、
            或几何结果非有限正数（上溢或非零量下溢为 0）。
    """
    d = _finite_real("d_mm", d_mm)
    t = _finite_real("t_mm", t_mm)
    dp = _finite_real("dp_mm", dp_mm)

    two_t = 2.0 * t
    if not (two_t > 0.0):
        raise ValueError(f"壁厚 t 必须大于 0，收到 t_mm={t_mm!r}")
    if not (d > two_t):
        raise ValueError(
            f"须满足 D > 2t，收到 d_mm={d_mm!r}、t_mm={t_mm!r}（2t={two_t!r}）"
        )
    inner_d = d - two_t
    if not (inner_d < dp < d):
        raise ValueError(
            f"须满足 D-2t < Dp < D，即 {inner_d!r} < Dp < {d!r}，收到 dp_mm={dp_mm!r}"
        )

    r_outer = d / 2.0
    r_inner = r_outer - t
    rp = dp / 2.0
    try:
        area = math.pi * t * (d - t)
        # 等价于 π(r₂⁴−r₁⁴)/4，但用和式避免薄壁时四次幂相减的消减误差
        i_mm4 = area * (r_outer * r_outer + r_inner * r_inner) / 4.0
        w_mm3 = i_mm4 / r_outer
    except OverflowError as exc:  # 极端大尺寸导致幂溢出
        raise ValueError("尺寸过大导致几何量溢出") from exc

    results = (
        ("r_outer_mm", r_outer),
        ("r_inner_mm", r_inner),
        ("rp_mm", rp),
        ("area_mm2", area),
        ("i_mm4", i_mm4),
        ("w_mm3", w_mm3),
    )
    for name, value in results:
        if not math.isfinite(value):
            raise ValueError(f"{name} 非有限（溢出）")
        if not value > 0.0:
            raise ValueError(f"{name} 非正（非零几何量下溢为 0 或负数）")

    return RingGeometry(
        r_outer_mm=float(r_outer),
        r_inner_mm=float(r_inner),
        rp_mm=float(rp),
        area_mm2=float(area),
        i_mm4=float(i_mm4),
        w_mm3=float(w_mm3),
    )