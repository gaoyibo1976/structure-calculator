# -*- coding: utf-8 -*-
"""钢结构防火升温中的传热系数和温度变化速率。"""
import math

from structure_calc.config.steel_fire import (
    COMPREHENSIVE_EMISSIVITY_BY_TYPE,
    CONVECTION_COEFFICIENT,
    STEEL_DENSITY,
    STEEL_SPECIFIC_HEAT,
    STEFAN_BOLTZMANN,
)


def _positive(name, value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError('%s 必须为大于 0 的有限数值，当前为 %r' % (name, value))
    return value


def bare_heat_transfer_coefficient(Tg, Ts, epsilon=0.7):
    """无保护钢构件综合传热系数 α=αc+αr (W/(m²·℃))，GB 51249 式 6.2.1-3。"""
    Tg, Ts, epsilon = float(Tg), float(Ts), float(epsilon)
    if not (math.isfinite(Tg) and math.isfinite(Ts) and math.isfinite(epsilon)):
        raise ValueError('温度与辐射率必须为有限数值')
    if not 0 <= epsilon <= 1:
        raise ValueError('综合辐射率 epsilon 应在 [0, 1] 内')
    if abs(Tg - Ts) < 1e-12:
        return float(CONVECTION_COEFFICIENT)
    TgK, TsK = Tg + 273.0, Ts + 273.0
    radiation = epsilon * STEFAN_BOLTZMANN * (TgK ** 4 - TsK ** 4) / (Tg - Ts)
    return CONVECTION_COEFFICIENT + radiation


def comprehensive_emissivity(emissivity_type):
    """按 GB 51249-2017 表 6.2.1 的构件类型编号取综合辐射率。"""
    if isinstance(emissivity_type, bool) or emissivity_type not in COMPREHENSIVE_EMISSIVITY_BY_TYPE:
        raise ValueError('emissivity_type 参数错误，仅支持 1~5 的整数')
    return COMPREHENSIVE_EMISSIVITY_BY_TYPE[emissivity_type]


def non_lightweight_protection_alpha(di, lam_i, rho_i, c_i, F_V):
    """非轻质防火保护层综合传热系数，GB 51249 式 6.2.2-2。"""
    di = _positive('保护层厚度 di', di)
    lam_i = _positive('保护层导热系数 lam_i', lam_i)
    rho_i = _positive('保护层密度 rho_i', rho_i)
    c_i = _positive('保护层比热容 c_i', c_i)
    F_V = _positive('截面形状系数 F_V', F_V)
    denominator = 1.0 + rho_i * c_i * di * F_V / (2.0 * STEEL_DENSITY * STEEL_SPECIFIC_HEAT)
    return (lam_i / di) / denominator


def protection_heat_transfer_coefficient(protection, F_V=None):
    """
    有保护层时的综合传热系数 α (W/(m²·℃))，GB 51249 式 6.2.2-2~4。

    protection=None 表示裸钢，返回 None（裸钢的 α 随温度变化，不能作为常数）。
    dict 的 kind 支持 expanding / non_expanding / non_light / alpha。
    """
    if protection is None:
        return None
    if not isinstance(protection, dict):
        raise TypeError('protection 必须为 None 或 dict')
    kind = protection.get('kind')
    if kind == 'expanding':
        return 1.0 / _positive('等效热阻 Ri', protection['Ri'])
    if kind == 'non_expanding':
        return (_positive('导热系数 lam_i', protection['lam_i'])
                / _positive('保护层厚度 di', protection['di']))
    if kind == 'non_light':
        if F_V is None:
            raise ValueError('non_light 保护层需要提供 F_V')
        return non_lightweight_protection_alpha(
            protection['di'], protection['lam_i'],
            protection['rho_i'], protection['c_i'], F_V,
        )
    if kind == 'alpha':
        return _positive('综合传热系数 alpha', protection['alpha'])
    raise ValueError('未知防火保护类型: %r' % (kind,))


def steel_temperature_rate(Tg, Ts, F_V, alpha):
    """钢构件温度变化速率 (℃/s)：α/(ρs·cs)·(F/V)·(Tg-Ts)。"""
    F_V = _positive('截面形状系数 F_V', F_V)
    alpha = _positive('综合传热系数 alpha', alpha)
    return (alpha / (STEEL_DENSITY * STEEL_SPECIFIC_HEAT)) * F_V * (float(Tg) - float(Ts))


def light_protection_temperature_approx(alpha, F_V, t_sec, Ts0=20.0):
    """
    标准火灾下轻质保护层钢构件温度近似式，GB 51249 式 6.2.3。

    t_sec 单位 s；适用 Ts≤700℃。本函数不截断结果，由调用者判断适用性。
    """
    alpha = _positive('综合传热系数 alpha', alpha)
    F_V = _positive('截面形状系数 F_V', F_V)
    t_sec = float(t_sec)
    if not math.isfinite(t_sec) or t_sec < 0:
        raise ValueError('时间 t_sec 必须为非负有限数值')
    return (math.sqrt(0.044 + 5.0e-5 * alpha * F_V) - 0.2) * t_sec + float(Ts0)
