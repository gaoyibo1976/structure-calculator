# -*- coding: utf-8 -*-
"""
轴心受压圆钢管耐火验算示例（GB 51249-2017 第7章）。

本示例只负责组织输入、调用共享计算库并打印结果；不再自行实现稳定系数、
高温折减或 αc 查表。计算口径：
  * 常温稳定系数 φ：GB50017 附录D，用实际长细比 λ 和屈服强度 fy；
  * 临界温度法：Td=min(表7.2.1 强度比 R, 表7.2.2 稳定比 R')；
  * 承载力法：高温强度折减按5.1.2，高温稳定系数 φT=αc·φ 按7.1.2。
"""
import math
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_material_properties import get_steel_material_properties
from steel.core.steel_section_properties import circular_hollow_section
from structure_calc.modules.steel.stability import axial_compression_stability_coefficient
from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor,
    high_temperature_axial_stability_coefficient,
    axial_compression_stability_parameter,
)
from structure_calc.modules.steel.fire.critical_temperature import (
    critical_temperature_by_strength_ratio,
    axial_compression_critical_temperature,
)
from structure_calc.modules.steel.fire.protection import light_protection_thermal_resistance
from structure_calc.modules.steel.fire.temperature import (
    standard_fire_temperature,
    steel_temperature_history,
)


def run_example():
    PI = math.pi
    # ==================== 参数输入区 ====================
    D = 121.0       # 圆管外径 mm
    t = 8.0         # 壁厚 mm
    L0 = 6000.0     # 计算长度 mm
    N = 100.0       # 轴心压力设计值 kN
    Ts0 = 20.0      # 初始温度 ℃
    tm = 90.0       # 设计耐火极限 min
    record_interval = 5.0  # min，打印间隔
    dt_sec = 5.0    # s，增量法时间步长（GB51249 要求≤5s）
    steel_grade = 'Q235'
    steel_type = 'structural'

    # ==================== 材料与截面 ====================
    material = get_steel_material_properties(steel_grade, t)
    f, fy, E = material['f'], material['fy'], material['E']
    section = circular_hollow_section(D, t)
    A, ix, F_V = section['A'], section['ix'], section['F_V']
    An = A * 0.98  # 示例净截面折减
    lambda_ = L0 / ix
    lambda_n = lambda_ / PI * math.sqrt(fy / E)
    lambda_fy = lambda_ * math.sqrt(fy / 235.0)

    # GB50017：实际长细比 λ + 屈服强度 fy；不是归一化长细比 λn 或设计强度 f。
    phi = axial_compression_stability_coefficient(lambda_, fy, 'b')

    # ==================== 临界温度法 ====================
    R = N * 1000.0 / (An * f)
    R_prime = N * 1000.0 / (phi * A * f)
    Td_strength = critical_temperature_by_strength_ratio(R, steel_type)
    Td_stability = axial_compression_critical_temperature(R_prime, lambda_fy, steel_type)
    Td = min(Td_strength, Td_stability)

    # ==================== 防火保护与升温 ====================
    Ri = light_protection_thermal_resistance(Td, Ts0, tm * 60.0, F_V)
    alpha = 1.0 / Ri
    t_list, Ts_list, _ = steel_temperature_history(
        'standard', F_V, tm, dt=dt_sec, Ts0=Ts0,
        protection={'kind': 'expanding', 'Ri': Ri}, fire_type='fiber', ambient=20.0,
    )
    final_Ts = Ts_list[-1]

    def safe_eta(temp):
        try:
            return strength_reduction_factor(temp, steel_type)
        except ValueError:
            return 0.0

    # ==================== 输出时程 ====================
    rows = []
    last_recorded = -record_interval
    for t_min, Ts in zip(t_list, Ts_list):
        if t_min - last_recorded >= record_interval - 1e-9 or t_min == t_list[-1] and t_min > last_recorded:
            eta = safe_eta(Ts)
            Tg = standard_fire_temperature(t_min, 'fiber', 20.0)
            rows.append('t = %.2f min, Tg = %.3f ℃, Ts = %.3f ℃, η = %.4f, f(Ts) = %.2f N/mm²'
                        % (t_min, Tg, Ts, eta, eta * f))
            last_recorded = t_min
    temperature_history_str = '\n'.join(rows)

    # ==================== 承载力法 ====================
    eta_final = safe_eta(final_Ts)
    f_T_final = eta_final * f
    phi_T_final = high_temperature_axial_stability_coefficient(
        final_Ts, lambda_fy, phi, steel_type
    )
    alpha_c_final = axial_compression_stability_parameter(final_Ts, lambda_fy, steel_type)
    sigma_stability = N * 1000.0 / (phi_T_final * A)
    sigma_net = N * 1000.0 / An
    stability_passed = sigma_stability <= f_T_final
    net_passed = sigma_net <= f_T_final
    critical_passed = final_Ts <= Td

    print('f = %.0f N/mm², fy = %.0f N/mm², A = %.2f mm², An = %.2f mm², F/V = %.2f m⁻¹'
          % (f, fy, A, An, F_V))
    print('λ = %.4f, λn = %.4f, λ√(fy/235) = %.2f' % (lambda_, lambda_n, lambda_fy))
    print('常温稳定系数 φ = %.4f' % phi)
    print("R = %.4f, R' = %.4f" % (R, R_prime))
    print("T'd(强度) = %.2f ℃, T''d(稳定) = %.2f ℃, Td = %.2f ℃"
          % (Td_strength, Td_stability, Td))
    print('等效热阻 Ri = %.6f m²·℃/W, α = %.3f W/(m²·℃)' % (Ri, alpha))
    print(temperature_history_str)
    print('设计耐火极限 %.0f min：最终钢温 Ts = %.3f ℃，%s'
          % (tm, final_Ts, '临界温度法通过' if critical_passed else '临界温度法不通过'))
    print('最终温度 ηsT = %.4f, fT = %.2f N/mm², αc = %.4f, φT = %.4f'
          % (eta_final, f_T_final, alpha_c_final, phi_T_final))
    print('强度验算（净截面）: σ = %.2f N/mm² ≤ fT = %.2f N/mm² → %s'
          % (sigma_net, f_T_final, '通过' if net_passed else '不通过'))
    print('稳定验算: σ = N/(φT·A) = %.2f N/mm² ≤ fT = %.2f N/mm² → %s'
          % (sigma_stability, f_T_final, '通过' if stability_passed else '不通过'))
    return {
        'lambda': lambda_, 'phi': phi, 'R': R, 'R_prime': R_prime, 'Td': Td,
        'Ri': Ri, 'final_Ts': final_Ts, 'alpha_c': alpha_c_final, 'phi_T': phi_T_final,
        'critical_passed': critical_passed, 'stability_passed': stability_passed,
        'net_passed': net_passed,
    }


if __name__ == '__main__':
    run_example()
