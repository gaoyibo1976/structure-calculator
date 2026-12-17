# -*- coding: utf-8 -*-
"""钢构件临界温度：规范表查值与双线性/线性插值。"""
import math
import numbers

from structure_calc.config.steel_fire import (
    AXIAL_CRITICAL_TEMPERATURE,
    AXIAL_SLENDERNESS_COLUMNS,
    AXIAL_SLENDERNESS_LABELS,
    BENDING_CRITICAL_TEMPERATURE,
    BENDING_PHI_B_COLUMNS,
    CRITICAL_TEMPERATURE_BY_STRENGTH,
    STEEL_TYPES,
    STRENGTH_LOAD_RATIOS,
)
from structure_calc.utils.interpolation import linear_interpolate


def _check_steel_type(steel_type):
    if steel_type not in STEEL_TYPES:
        raise ValueError("钢材类型输入错误，仅支持 'structural' 或 'fire_resistant'")


def _finite(name, value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('%s 必须为有限数值' % name)
    return value


def critical_temperature_by_strength_ratio(R, steel_type='structural'):
    """按截面强度荷载比 R 查表 7.2.1 得 T'd (℃)；表外按端档取值，不做外推。"""
    _check_steel_type(steel_type)
    R = _finite('强度荷载比 R', R)
    return linear_interpolate(
        R, STRENGTH_LOAD_RATIOS, CRITICAL_TEMPERATURE_BY_STRENGTH[steel_type]
    )


def axial_compression_critical_temperature(R_prime, lambda_fy, steel_type='structural'):
    """
    轴心受压构件按 R'、λ√(fy/235) 查表 7.2.2 得 T''d (℃)。

    R' 方向与长细比方向均线性插值；表外按端档取值。
    lambda_fy 也可传表头标签 '≤50'、'100'、'150'、'200'、'≥250'。
    """
    _check_steel_type(steel_type)
    R_prime = _finite('稳定荷载比 R_prime', R_prime)
    rows = AXIAL_CRITICAL_TEMPERATURE[steel_type]
    columns = [
        linear_interpolate(R_prime, STRENGTH_LOAD_RATIOS, [row[j] for row in rows])
        for j in range(len(AXIAL_SLENDERNESS_COLUMNS))
    ]
    if isinstance(lambda_fy, str):
        if lambda_fy not in AXIAL_SLENDERNESS_LABELS:
            raise ValueError("lambda_fy 标签仅支持 '≤50','100','150','200','≥250'")
        return columns[AXIAL_SLENDERNESS_LABELS[lambda_fy]]
    if isinstance(lambda_fy, bool) or not isinstance(lambda_fy, numbers.Real):
        raise ValueError('lambda_fy 必须为数值或规范表头标签字符串')
    return linear_interpolate(float(lambda_fy), AXIAL_SLENDERNESS_COLUMNS, columns)


def bending_critical_temperature_by_stability_ratio(
        R_prime, phi_b, steel_type='structural'):
    """
    单轴受弯构件按 R'、常温整体稳定系数 φb 查表 7.2.3 得 T''d (℃)。

    先沿 R' 插值各 φb 列，再沿 φb 插值；表外按端档取值。
    R' 或 φb 为 None 表示该稳定项不参与，返回 None。
    """
    _check_steel_type(steel_type)
    if R_prime is None or phi_b is None:
        return None
    R_prime = _finite('稳定荷载比 R_prime', R_prime)
    phi_b = _finite('整体稳定系数 phi_b', phi_b)
    rows = BENDING_CRITICAL_TEMPERATURE[steel_type]
    columns = [
        linear_interpolate(R_prime, STRENGTH_LOAD_RATIOS, [row[j] for row in rows])
        for j in range(len(BENDING_PHI_B_COLUMNS))
    ]
    return linear_interpolate(phi_b, BENDING_PHI_B_COLUMNS, columns)
