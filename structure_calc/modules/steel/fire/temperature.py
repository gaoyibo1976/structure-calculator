# -*- coding: utf-8 -*-
"""火灾空气升温和钢构件温度时程（GB 51249-2017 6.1、6.2，CECS 200:2006 6.2）。"""
import math

from structure_calc.config.appendix_d import lookup as lookup_high_space_fire_parameters
from structure_calc.config.steel_fire import AMBIENT_TEMPERATURE
from .heat_transfer import (
    bare_heat_transfer_coefficient,
    protection_heat_transfer_coefficient,
    steel_temperature_rate,
)


def standard_fire_temperature(t_min, fire_type='fiber', ambient=AMBIENT_TEMPERATURE):
    """室内标准火灾空气升温 (℃)。t_min 单位 min，GB 51249 式 6.1.1，不舍入。"""
    t_min, ambient = float(t_min), float(ambient)
    if not math.isfinite(t_min) or t_min < 0:
        raise ValueError('标准火灾时间 t_min 必须为非负有限数值')
    if not math.isfinite(ambient):
        raise ValueError('初始环境温度必须为有限数值')
    if fire_type == 'fiber':
        return ambient + 345.0 * math.log10(8.0 * t_min + 1.0)
    if fire_type == 'hydrocarbon':
        return ambient + 1080.0 * (1.0 - 0.325 * math.exp(-t_min / 6.0)
                                   - 0.675 * math.exp(-2.5 * t_min))
    raise ValueError("火灾类型输入错误，仅支持 'fiber' 或 'hydrocarbon'")


def large_space_fire_temperature(t_sec, x, Tz, beta, b=0.0, eta=1.0, mu=None,
                                 ambient=AMBIENT_TEMPERATURE):
    """
    高大空间火灾空气升温 (℃)，CECS 200:2006 式 6.2.2。

    t_sec 单位 s，beta 单位 1/s；Tz 为火源中心高度处最高空气升温 (℃)。
    x 为测点与火源中心水平距离，b 为火源中心至最外边缘距离，均以 m 计。
    mu=None 仅在 η=1.0（无水平衰减）时允许。
    """
    t_sec, x, Tz, beta, b, eta = map(
        float, (t_sec, x, Tz, beta, b, eta)
    )
    ambient = float(ambient)
    for name, value in (('t_sec', t_sec), ('x', x), ('Tz', Tz), ('beta', beta),
                        ('b', b), ('eta', eta), ('ambient', ambient)):
        if not math.isfinite(value):
            raise ValueError('%s 必须为有限数值' % name)
    if t_sec < 0 or beta < 0 or b < 0:
        raise ValueError('时间、火灾增长系数和火源边缘距离不能为负')
    time_factor = 1.0 - 0.8 * math.exp(-beta * t_sec) - 0.2 * math.exp(-0.1 * beta * t_sec)
    if x < b:
        distance_factor = 1.0
    elif mu is None:
        if abs(eta - 1.0) > 1e-12:
            raise ValueError('eta 不等于 1.0 时必须提供水平衰减系数 mu')
        distance_factor = 1.0
    else:
        mu = float(mu)
        if not math.isfinite(mu) or mu <= 0:
            raise ValueError('水平衰减系数 mu 必须为大于 0 的有限数值')
        distance_factor = eta + (1.0 - eta) * math.exp(-(x - b) / mu)
    return ambient + Tz * time_factor * distance_factor


def steel_temperature_history(curve, F_V, t_end_min, dt=5.0, Ts0=20.0,
                              protection=None, epsilon=0.7, fire_type='fiber',
                              large_space=None, ambient=AMBIENT_TEMPERATURE):
    """
    钢构件温度时程（增量法，GB 51249 6.2.1/6.2.2，Δt≤5 s）。

    无保护时每步按当前 Tg、Ts 重算 α=αc+αr；有保护时按保护层类型取 α。
    最后一步自动缩短以准确停在 t_end_min，不越过设计耐火时间。
    返回 (t_min_list, Ts_list, Tg_list)，温度均未舍入。
    """
    curve_types = ('standard', 'large_space')
    if curve not in curve_types:
        raise ValueError('未知曲线类型: %r' % (curve,))
    dt = float(dt)
    t_end_min = float(t_end_min)
    F_V = float(F_V)
    if not 0 < dt <= 5.0:
        raise ValueError('时间步长应满足 0 < Δt ≤ 5 s（GB 51249 6.2.1）')
    if not math.isfinite(t_end_min) or t_end_min < 0:
        raise ValueError('设计耐火时间 t_end_min 必须为非负有限数值')
    if not math.isfinite(F_V) or F_V <= 0:
        raise ValueError('截面形状系数 F_V 必须为大于 0 的有限数值')
    if curve == 'large_space':
        if not isinstance(large_space, dict):
            raise ValueError('large_space 曲线需要提供参数字典')
        needed = ('Tz', 'beta', 'x', 'eta')
        missing = [key for key in needed if key not in large_space]
        if missing:
            raise ValueError('large_space 缺少参数: %s' % ', '.join(missing))

    fixed_alpha = protection_heat_transfer_coefficient(protection, F_V)
    total_seconds = t_end_min * 60.0
    steps = int(math.ceil(total_seconds / dt)) if total_seconds > 0 else 0
    t_list, Ts_list, Tg_list = [0.0], [float(Ts0)], [float(ambient)]
    Ts, elapsed = float(Ts0), 0.0
    for _ in range(steps):
        step = min(dt, total_seconds - elapsed)
        t_sec = elapsed + step
        t_min = t_sec / 60.0
        if curve == 'standard':
            Tg = standard_fire_temperature(t_min, fire_type, ambient)
        else:
            p = large_space
            Tg = large_space_fire_temperature(
                t_sec, p['x'], p['Tz'], p['beta'], b=p.get('b', 0.0),
                eta=p['eta'], mu=p.get('mu'), ambient=ambient,
            )
        alpha = fixed_alpha if fixed_alpha is not None else bare_heat_transfer_coefficient(Tg, Ts, epsilon)
        Ts += steel_temperature_rate(Tg, Ts, F_V, alpha) * step
        elapsed = t_sec
        t_list.append(round(t_min, 6))
        Ts_list.append(Ts)
        Tg_list.append(Tg)
    return t_list, Ts_list, Tg_list
