# -*- coding: utf-8 -*-
"""
兼容入口：钢结构防火计算旧接口（已弃用，仍保留原名称与签名）。

唯一权威实现位于 structure_calc.modules.steel.fire。本文件不再保存公式或规范表，
只负责旧参数适配、旧返回格式舍入，以及转发到共享函数。

修正提示：
  * 高大空间升温的公开旧接口按文档以 min 接收时间，内部换算为 s 后调用共享库；
    旧实现把 min 直接代入以 s 为单位的 CECS 公式，结果严重偏小。
  * 标准/高大空间温度时程改用同一个增量积分器；Δt>5 s 按 GB 51249 拒绝。
"""
from structure_calc.config.steel_fire import (
    STEEL_THERMAL_EXPANSION as ALPHA_S,
    STEEL_THERMAL_CONDUCTIVITY as LAMBDA_S,
    STEEL_SPECIFIC_HEAT as CS,
    STEEL_DENSITY as RHO_S,
    STEFAN_BOLTZMANN as SIGMA,
    CONVECTION_COEFFICIENT as ALPHA_C,
)
from structure_calc.modules.steel.fire.temperature import (
    standard_fire_temperature,
    large_space_fire_temperature,
    steel_temperature_history,
    lookup_high_space_fire_parameters,
)
from structure_calc.modules.steel.fire.heat_transfer import (
    bare_heat_transfer_coefficient,
    comprehensive_emissivity,
    non_lightweight_protection_alpha,
    protection_heat_transfer_coefficient,
    steel_temperature_rate,
)
from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor,
)
from structure_calc.modules.steel.fire.critical_temperature import (
    critical_temperature_by_strength_ratio,
    axial_compression_critical_temperature,
)
from structure_calc.modules.steel.fire.protection import (
    light_protection_thermal_resistance,
    non_expanding_protection_thermal_resistance,
)
# 保留旧模块中可导入的名称；该旧四参数函数仅为历史接口，新代码应使用
# lookup_high_space_fire_parameters(area, space_height, z, power_type, growth_rate)。
from .high_space_fire_parameters import get_high_space_fire_parameters


def get_standard_fire_temperature(t, fire_type='fiber', Tg0=20):
    """旧接口：标准火灾空气升温，返回沿用旧版保留 1 位小数。新代码用共享库原值。"""
    return round(standard_fire_temperature(t, fire_type, Tg0), 1)


def get_high_space_fire_temperature(t, x, z, Ts, beta, b, eta, mu, Tg0=20):
    """
    旧接口：高大空间火灾空气升温。

    与旧文档一致，t 单位为 min；共享库 large_space_fire_temperature 的 t 为 s，
    两者仅做单位换算。z 不直接进入 CECS 经验式，其影响体现在 Ts(即 Tz) 的选取。
    """
    return round(large_space_fire_temperature(
        t * 60.0, x, Ts, beta, b=b, eta=eta, mu=mu, ambient=Tg0,
    ), 1)


def get_comprehensive_emissivity(emissivity_type):
    """旧接口：按构件类型编号查综合辐射率。"""
    return comprehensive_emissivity(emissivity_type)


def _get_heat_transfer_no_insulation(Tg, Ts, epsilon=None, emissivity_type=3):
    """旧接口：无保护综合传热系数；Tg=Ts 时返回对流项，不再除零报错。"""
    if epsilon is None:
        epsilon = get_comprehensive_emissivity(emissivity_type)
    return bare_heat_transfer_coefficient(Tg, Ts, epsilon)


def _get_heat_transfer_non_lightweight(di, lam_i, rho_i, c_i, F_V):
    """旧接口：非轻质保护层综合传热系数。"""
    return non_lightweight_protection_alpha(di, lam_i, rho_i, c_i, F_V)


def _get_heat_transfer_expanding(Ri):
    """旧接口：膨胀型保护层 α=1/Ri。"""
    return protection_heat_transfer_coefficient({'kind': 'expanding', 'Ri': Ri})


def _get_heat_transfer_non_expanding(di, lam_i):
    """旧接口：非膨胀型轻质保护层 α=λi/di。"""
    return protection_heat_transfer_coefficient({
        'kind': 'non_expanding', 'di': di, 'lam_i': lam_i,
    })


# 签名与旧函数一致，直接复用共享实现。
get_steel_temperature_rate = steel_temperature_rate


def _legacy_fixed_alpha_history(alpha, curve, fire_type='fiber', Tg0=20, F_V=100,
                                time_step=5, total_time=60, Ts0=20, large_space=None):
    """旧时程接口共用适配：固定 α 用 protection={'kind':'alpha'} 传入同一积分器。"""
    protection = None if alpha is None else {'kind': 'alpha', 'alpha': alpha}
    t_list, Ts_list, _ = steel_temperature_history(
        curve, F_V, total_time, dt=time_step, Ts0=Ts0, protection=protection,
        fire_type=fire_type, large_space=large_space, ambient=Tg0,
    )
    return list(zip(t_list, Ts_list))


def get_steel_temperature_time_history_standard(
        alpha, fire_type='fiber', Tg0=20, F_V=100, time_step=5,
        total_time=60, Ts0=20):
    """
    旧接口：标准火灾下钢构件温度时程 [(t_min, Ts), ...]。

    数值由共享增量积分器计算且不再逐步舍入；alpha=None 时按裸钢逐步重算 α。
    旧调用若 time_step>5 将按 GB 51249 报错，请改用合规步长。
    """
    return _legacy_fixed_alpha_history(
        alpha, 'standard', fire_type=fire_type, Tg0=Tg0, F_V=F_V,
        time_step=time_step, total_time=total_time, Ts0=Ts0,
    )


def get_steel_temperature_time_history_high_space(
        alpha, Tg0=20, F_V=100, time_step=5, total_time=60, Ts0=20,
        x=0, z=0, Ts_high=500, beta=0.1, b=1, eta=1, mu=10):
    """
    旧接口：高大空间火灾下钢构件温度时程 [(t_min, Ts), ...]。

    内部把 total_time(min) 交给共享库，后者按 s 计算空气升温；z 的影响已包含在
    调用者给定的 Ts_high(即 Tz) 中。alpha=None 时按裸钢逐步重算 α。
    """
    params = {'Tz': Ts_high, 'beta': beta, 'b': b, 'eta': eta, 'mu': mu, 'x': x}
    return _legacy_fixed_alpha_history(
        alpha, 'large_space', Tg0=Tg0, F_V=F_V, time_step=time_step,
        total_time=total_time, Ts0=Ts0, large_space=params,
    )


def get_structural_steel_design_strength_at_high_temp(f, Ts):
    """旧接口：返回旧版舍入格式 (η保留3位, fT保留1位)；新代码用共享库未舍入值。"""
    eta = strength_reduction_factor(Ts)
    return round(eta, 3), round(eta * f, 1)


def get_critical_temperature_by_R(R, steel_type='structural'):
    """旧接口：表 7.2.1 临界温度，保留旧版 1 位小数舍入。"""
    return round(critical_temperature_by_strength_ratio(R, steel_type), 1)


def get_critical_temperature_by_R_prime(R_prime, lambda_fy, steel_type='structural'):
    """
    旧接口：表 7.2.2 轴心受压临界温度，保留旧版 1 位小数舍入。

    实际插值由共享库完成；已修正旧实现漏掉 200<λ√(fy/235)<250 区间插值的问题。
    """
    return round(axial_compression_critical_temperature(R_prime, lambda_fy, steel_type), 1)


def get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, tm, Fi_V):
    """旧接口：膨胀型保护层等效热阻 Ri；tm 单位 s，Ts0=None 时取 20℃。"""
    if Ts0 is None:
        Ts0 = 20
    return light_protection_thermal_resistance(Td, Ts0, tm, Fi_V)


def get_non_expanding_coating_equivalent_thermal_resistance(di, Td, Ts0, tm, Fi_V):
    """旧接口：非膨胀型保护层等效热阻 Ri；随后由 di=Ri·λi 求等效导热系数。"""
    if Ts0 is None:
        Ts0 = 20
    return non_expanding_protection_thermal_resistance(di, Td, Ts0, tm, Fi_V)


__all__ = [
    'ALPHA_S', 'LAMBDA_S', 'CS', 'RHO_S', 'SIGMA', 'ALPHA_C',
    'get_standard_fire_temperature', 'get_high_space_fire_temperature',
    'get_comprehensive_emissivity', '_get_heat_transfer_no_insulation',
    '_get_heat_transfer_non_lightweight', '_get_heat_transfer_expanding',
    '_get_heat_transfer_non_expanding', 'get_steel_temperature_rate',
    'get_steel_temperature_time_history_standard',
    'get_steel_temperature_time_history_high_space',
    'get_structural_steel_design_strength_at_high_temp',
    'get_critical_temperature_by_R', 'get_critical_temperature_by_R_prime',
    'get_expanding_coating_equivalent_thermal_resistance',
    'get_non_expanding_coating_equivalent_thermal_resistance',
    'get_high_space_fire_parameters', 'lookup_high_space_fire_parameters',
]
