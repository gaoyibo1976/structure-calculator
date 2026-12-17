# -*- coding: utf-8 -*-
"""钢材高温材性和高温稳定参数（GB 51249-2017 5.1.2、表 7.1.4）。"""
import math

from structure_calc.config.steel_fire import (
    ALPHA_B_BY_STEEL_TYPE,
    ALPHA_B_TEMPERATURES,
    MAX_STRENGTH_TEMPERATURE,
    MIN_STRENGTH_TEMPERATURE,
    STEEL_TYPES,
    STRENGTH_PLATEAU_END,
    STRENGTH_POLYNOMIAL_END,
)
from structure_calc.utils.interpolation import linear_interpolate


def strength_reduction_factor(Ts):
    """
    高温下结构钢强度设计值折减系数 ηsT（GB 51249-2017 式 5.1.2-1）。

    返回未舍入的连续值；仅在最终显示或报表时舍入。
    20℃≤Ts≤300℃取1.0；300℃<Ts<800℃按三次式；800℃≤Ts≤1000℃按线性式。
    """
    Ts = float(Ts)
    if not math.isfinite(Ts):
        raise ValueError('钢材温度必须为有限数值')
    if Ts < MIN_STRENGTH_TEMPERATURE or Ts > MAX_STRENGTH_TEMPERATURE:
        raise ValueError(
            '钢材温度 %.1f℃ 超出规范 5.1.2 适用范围 (%s~%s℃)'
            % (Ts, MIN_STRENGTH_TEMPERATURE, MAX_STRENGTH_TEMPERATURE)
        )
    if Ts <= STRENGTH_PLATEAU_END:
        return 1.0
    if Ts < STRENGTH_POLYNOMIAL_END:
        return 1.24e-8 * Ts ** 3 - 2.096e-5 * Ts ** 2 + 9.228e-3 * Ts - 0.2168
    return 0.5 - Ts / 2000.0


def high_temperature_design_strength(f, Ts):
    """高温下钢材强度设计值 fT = ηsT·f (N/mm²)，不舍入。"""
    f = float(f)
    if f < 0:
        raise ValueError('常温强度设计值不能为负')
    return strength_reduction_factor(Ts) * f


def stability_parameter_alpha_b(Ts, steel_type='structural'):
    """GB 51249-2017 表 7.1.4 高温下受弯钢构件稳定验算参数 αb。"""
    if steel_type not in STEEL_TYPES:
        raise ValueError('钢材类型无效：%r' % (steel_type,))
    return linear_interpolate(Ts, ALPHA_B_TEMPERATURES, ALPHA_B_BY_STEEL_TYPE[steel_type])


def steel_material_properties(grade, thickness=2.5):
    """取得常温钢材材性；具体规范数据仍由既有 steel_material_properties 管理。"""
    from steel.core.steel_material_properties import get_steel_material_properties

    return get_steel_material_properties(grade, thickness)
