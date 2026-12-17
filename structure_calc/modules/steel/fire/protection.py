# -*- coding: utf-8 -*-
"""轻质防火保护层参数设计（GB 51249-2017 7.2.8）。"""
import math


def light_protection_thermal_resistance(Td, Ts0, tm, Fi_V):
    """
    由临界温度反算轻质保护层所需等效热阻 Ri (m²·℃/W)，式 7.2.8-1。

    Td、Ts0 单位 ℃，耐火时间 tm 单位 s，截面形状系数 Fi_V 单位 m⁻¹。
    返回未舍入的 Ri；设计厚度取 di = Ri·λi。
    """
    Td, Ts0, tm, Fi_V = float(Td), float(Ts0), float(tm), float(Fi_V)
    if not all(math.isfinite(v) for v in (Td, Ts0, tm, Fi_V)):
        raise ValueError('等效热阻计算的输入必须为有限数值')
    if tm <= 0:
        raise ValueError('耐火时间 tm 必须为正数')
    if Fi_V <= 0:
        raise ValueError('截面系数 Fi_V 必须为正数')
    if Td <= Ts0:
        raise ValueError('临界温度 Td 必须大于初始温度 Ts0')
    term = (Td - Ts0) / tm + 0.2
    denominator = term ** 2 - 0.044
    if denominator <= 0:
        raise ValueError('式 7.2.8 分母非正，请检查临界温度、初始温度和耐火时间')
    return 5.0e-5 / denominator * Fi_V


def non_expanding_protection_thermal_resistance(di, Td, Ts0, tm, Fi_V):
    """非膨胀型轻质保护层的等效热阻 Ri；厚度用于校核正数，式 7.2.8 中最终由 di=Ri·λi 反算。"""
    di = float(di)
    if not math.isfinite(di) or di <= 0:
        raise ValueError('保护层厚度 di 必须为正数')
    return light_protection_thermal_resistance(Td, Ts0, tm, Fi_V)
