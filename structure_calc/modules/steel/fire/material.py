# -*- coding: utf-8 -*-
"""钢材高温材性和高温稳定参数（GB 51249-2017 5.1.2、表 7.1.4）。"""
import math

from structure_calc.config.steel_fire import (
    ALPHA_C_BY_STEEL_TYPE,
    ALPHA_C_SLENDERNESS_COLUMNS,
    ALPHA_C_TEMPERATURES,
    ALPHA_B_BY_STEEL_TYPE,
    ALPHA_B_TEMPERATURES,
    MAX_STRENGTH_TEMPERATURE,
    MIN_STRENGTH_TEMPERATURE,
    STEEL_TYPES,
    STRENGTH_PLATEAU_END,
    STRENGTH_POLYNOMIAL_END,
)
from structure_calc.utils.interpolation import linear_interpolate


def strength_reduction_factor(Ts, steel_type='structural'):
    """
    高温下钢材屈服强度折减系数 ηsT（GB 51249-2017 5.1.2、5.1.4）。

    返回未舍入的连续值；仅在最终显示或报表时舍入。
    steel_type='structural'：普通结构钢，采用式5.1.2-2；
    steel_type='fire_resistant'：耐火钢，采用式5.1.4：
        20≤Ts<700℃：  ηsT = 6(Ts-768) / [5(Ts-918)]
        700≤Ts≤1000℃：ηsT = (1000-Ts) / [8(Ts-600)]
    对普通结构钢：20~300℃取1.0；300<Ts<800℃按三次式；800~1000℃按线性式。
    """
    Ts = float(Ts)
    if not math.isfinite(Ts):
        raise ValueError('钢材温度必须为有限数值')
    if Ts < MIN_STRENGTH_TEMPERATURE or Ts > MAX_STRENGTH_TEMPERATURE:
        raise ValueError(
            '钢材温度 %.1f℃ 超出规范 5.1.2 适用范围 (%s~%s℃)'
            % (Ts, MIN_STRENGTH_TEMPERATURE, MAX_STRENGTH_TEMPERATURE)
        )
    if steel_type not in STEEL_TYPES:
        raise ValueError('钢材类型无效：%r' % (steel_type,))
    if steel_type == 'fire_resistant':
        if Ts < 700.0:
            return 6.0 * (Ts - 768.0) / (5.0 * (Ts - 918.0))
        return (1000.0 - Ts) / (8.0 * (Ts - 600.0))
    if Ts <= STRENGTH_PLATEAU_END:
        return 1.0
    if Ts < STRENGTH_POLYNOMIAL_END:
        return 1.24e-8 * Ts ** 3 - 2.096e-5 * Ts ** 2 + 9.228e-3 * Ts - 0.2168
    return 0.5 - Ts / 2000.0


def high_temperature_design_strength(f, Ts, steel_type='structural'):
    """高温下钢材强度设计值 fT = ηsT·f (N/mm²)，不舍入。"""
    f = float(f)
    if f < 0:
        raise ValueError('常温强度设计值不能为负')
    return strength_reduction_factor(Ts, steel_type) * f


def stability_parameter_alpha_b(Ts, steel_type='structural'):
    """GB 51249-2017 表 7.1.4 高温下受弯钢构件稳定验算参数 αb。"""
    if steel_type not in STEEL_TYPES:
        raise ValueError('钢材类型无效：%r' % (steel_type,))
    return linear_interpolate(Ts, ALPHA_B_TEMPERATURES, ALPHA_B_BY_STEEL_TYPE[steel_type])


def bending_stability_coefficient_at_high_temp(alpha_b, phi_b):
    """
    高温下受弯钢构件的整体稳定系数 φbT，GB 51249-2017 式 7.1.4-2。

        φbT = αb·φb                                    (αb·φb ≤ 0.6)
        φbT = min(1.07 - 0.282/(αb·φb), 1.0)          (αb·φb > 0.6)

    alpha_b 为表7.1.4参数；phi_b 为 GB50017 常温计算所得未修正 φb。
    按第7.1.4条符号说明，即使 φb>0.6 也直接传入原 φb，不先替换成 φb'。
    分支和修正都针对乘积 αb·φb，不能在 αb 外再乘一次修正值。
    """
    alpha_b = float(alpha_b)
    phi_b = float(phi_b)
    if not (math.isfinite(alpha_b) and math.isfinite(phi_b) and alpha_b > 0 and phi_b > 0):
        raise ValueError('alpha_b 和 phi_b 必须为大于 0 的有限数值')
    product = alpha_b * phi_b
    if product <= 0.6:
        return product
    return min(1.07 - 0.282 / product, 1.0)


def axial_compression_stability_parameter(Ts, reduced_slenderness,
                                           steel_type='structural'):
    """
    高温下轴心受压钢构件的稳定验算参数 αc，GB 51249 表7.1.2。

    reduced_slenderness 为 λ√(fy/235)，其中 fy 为常温下钢材屈服强度标准值。
    表内温度、长细比双向线性插值；温度<=50℃取1.0，表外按端档取值。
    αc 可以大于1（规范对某些高温/耐火钢工况给出大于1的强度提高参数）。
    """
    if steel_type not in STEEL_TYPES:
        raise ValueError('钢材类型无效：%r' % (steel_type,))
    Ts, reduced_slenderness = float(Ts), float(reduced_slenderness)
    if not (math.isfinite(Ts) and math.isfinite(reduced_slenderness)):
        raise ValueError('温度与长细比参数必须为有限数值')
    if reduced_slenderness <= 0:
        raise ValueError('λ√(fy/235) 必须大于 0')
    rows = ALPHA_C_BY_STEEL_TYPE[steel_type]
    at_slenderness_columns = [
        linear_interpolate(Ts, ALPHA_C_TEMPERATURES, [row[j] for row in rows])
        for j in range(len(ALPHA_C_SLENDERNESS_COLUMNS))
    ]
    return linear_interpolate(
        reduced_slenderness, ALPHA_C_SLENDERNESS_COLUMNS, at_slenderness_columns
    )


def high_temperature_axial_stability_coefficient(Ts, reduced_slenderness, phi,
                                                  steel_type='structural'):
    """高温下轴心受压钢构件的稳定系数 φT=αc·φ（GB 51249 式7.1.2-2）。"""
    phi = float(phi)
    if not math.isfinite(phi) or not 0.0 < phi <= 1.0:
        raise ValueError('常温轴压稳定系数 φ 应在 (0, 1] 区间')
    alpha_c = axial_compression_stability_parameter(Ts, reduced_slenderness, steel_type)
    return alpha_c * phi


def steel_material_properties(grade, thickness=2.5):
    """取得常温钢材材性；具体规范数据仍由既有 steel_material_properties 管理。"""
    from steel.core.steel_material_properties import get_steel_material_properties

    return get_steel_material_properties(grade, thickness)
