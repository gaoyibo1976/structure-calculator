# -*- coding: utf-8 -*-
"""
H型钢梁防火验算
焊接H型钢 H400x200x8x8, Q355B
屋面简支钢梁, 三面受火
"""
import sys
import math
import os

os.environ['PYTHONIOENCODING'] = 'utf-8'
sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from steel.core.steel_fire_protection import (
    get_critical_temperature_by_R,
    get_structural_steel_design_strength_at_high_temp,
    get_comprehensive_emissivity,
    get_standard_fire_temperature,
    _get_heat_transfer_no_insulation,
    _get_heat_transfer_non_lightweight,
    _get_heat_transfer_expanding,
    _get_heat_transfer_non_expanding,
    get_steel_temperature_rate,
    get_steel_temperature_time_history_standard,
    get_expanding_coating_equivalent_thermal_resistance,
    get_non_expanding_coating_equivalent_thermal_resistance,
)

# ========== 一、构件基本参数 ==========
print("=" * 60)
print("一、构件基本参数")
print("=" * 60)

H = 400.0
b = 200.0
tw = 8.0
tf = 8.0
L = 11400.0
f = 305.0
fy = 355.0
fire_rating = 1.5
load_code = '2018'  # 可靠性统一标准: '2018'(GB 50068-2018) / '2012'(GB 50009-2012) / '2001'(旧规范)

print(f"可靠性标准版本: GB 50068-{load_code}")

print(f"截面规格: H{H:.0f}x{b:.0f}x{tw:.0f}x{tf:.0f}")
print(f"钢材材质: Q355B, 板厚={tf:.0f}mm <= 16mm, f = {f:.0f} N/mm2, fy = {fy:.0f} N/mm2")
print(f"计算跨度: L = {L/1000:.1f} m")
print(f"耐火极限: {fire_rating} h")
print("受火工况: 三面受火(双侧腹板+下翼缘)")

# ========== 二、截面特性计算 ==========
print()
print("=" * 60)
print("二、截面特性计算")
print("=" * 60)

A = 2 * b * tf + (H - 2 * tf) * tw
print(f"截面面积 A = {2*b}x{tf} + ({H}-2x{tf})x{tw} = {A:.0f} mm2 = {A/100:.2f} cm2")

Ix = (b * H**3) / 12 - ((b - tw) * (H - 2 * tf)**3) / 12
print(f"惯性矩 Ix = {Ix:.3e} mm4")

Wx = Ix / (H / 2)
print(f"截面模量 Wx = {Wx:.0f} mm3 = {Wx/1000:.2f} cm3")

h_w = H - 2 * tf
F_mm = 2 * h_w + 3 * b - 2 * tw
F_m = F_mm / 1000.0
V_m = A / 1e6
F_V = F_m / V_m

print(f"腹板高度 h_w = H - 2tf = {H} - 2x{tf} = {h_w:.0f} mm")
print(f"受火周长 F = 2h_w + 3b - 2tw = 2x{h_w:.0f} + 3x{b:.0f} - 2x{tw:.0f} = {F_mm:.0f} mm")
print(f"  受火面: 腹板两侧 + 上翼缘底面 + 下翼缘顶面 + 下翼缘底面")
print(f"  上翼缘顶面与屋面围护接触, 不受火")
print(f"截面系数 F/V = {F_m:.4f} / {V_m:.6f} = {F_V:.1f} m-1")

# ========== 三、荷载计算 ==========
print()
print("=" * 60)
print("三、荷载计算")
print("=" * 60)

g_k = 2.1
q_k = 3.0

G = A * 78.5 / 1e6
print(f"钢梁自重 = {A:.0f}mm2 x 78.5kN/m3 = {G:.3f} kN/m")

g_k_total = g_k + G
print(f"总恒载标准值 g_k = {g_k} + {G:.3f} = {g_k_total:.3f} kN/m")

psi_f = 0.5
q_fire = g_k_total + psi_f * q_k
print(f"火灾工况荷载(偶然组合, GB 51249-2017):")
print(f"  重要性系数 gamma_0 = 1.0, 永久荷载分项系数 gamma_G = 1.0")
print(f"  活荷载分项系数 gamma_Q = 1.0, 频遇值系数 psi_f = {psi_f}")
print(f"  q_fire = 1.0x{g_k_total:.3f} + 1.0x{psi_f}x{q_k} = {q_fire:.3f} kN/m")

if load_code == '2018':
    gamma_G, gamma_Q = 1.3, 1.5
    code_name = "GB 50068-2018"
    q_basic = gamma_G * g_k_total + gamma_Q * q_k
    print(f"基本组合({code_name}): {gamma_G}x{g_k_total:.3f} + {gamma_Q}x{q_k} = {q_basic:.3f} kN/m")
    print(f"说明: GB 50068-2018 取消永久荷载控制组合, 统一采用 1.3G + 1.5Q")
elif load_code == '2012':
    gamma_G1, gamma_Q1 = 1.3, 1.5
    gamma_G2, gamma_Q2, psi_c = 1.35, 1.5, 0.7
    code_name = "GB 50009-2012"
    q_basic1 = gamma_G1 * g_k_total + gamma_Q1 * q_k
    q_basic2 = gamma_G2 * g_k_total + gamma_Q2 * psi_c * q_k
    q_basic = max(q_basic1, q_basic2)
    print(f"基本组合1(可变控制, {code_name}): {gamma_G1}x{g_k_total:.3f} + {gamma_Q1}x{q_k} = {q_basic1:.3f} kN/m")
    print(f"基本组合2(永久控制, {code_name}): {gamma_G2}x{g_k_total:.3f} + {gamma_Q2}x{psi_c}x{q_k} = {q_basic2:.3f} kN/m")
    print(f"基本组合控制值 q_basic = {q_basic:.3f} kN/m")
elif load_code == '2001':
    gamma_G1, gamma_Q1 = 1.2, 1.4
    gamma_G2, gamma_Q2, psi_c = 1.35, 1.4, 0.7
    code_name = "GB 50009-2001"
    q_basic1 = gamma_G1 * g_k_total + gamma_Q1 * q_k
    q_basic2 = gamma_G2 * g_k_total + gamma_Q2 * psi_c * q_k
    q_basic = max(q_basic1, q_basic2)
    print(f"基本组合1(可变控制, {code_name}): {gamma_G1}x{g_k_total:.3f} + {gamma_Q1}x{q_k} = {q_basic1:.3f} kN/m")
    print(f"基本组合2(永久控制, {code_name}): {gamma_G2}x{g_k_total:.3f} + {gamma_Q2}x{psi_c}x{q_k} = {q_basic2:.3f} kN/m")
    print(f"基本组合控制值 q_basic = {q_basic:.3f} kN/m")
else:
    raise ValueError("load_code 仅支持 '2018', '2012' 或 '2001'")

q_design = q_fire

# ========== 四、弯矩和常温抗弯承载力 ==========
print()
print("=" * 60)
print("四、跨中弯矩与常温抗弯承载力")
print("=" * 60)

M = q_design * (L/1000)**2 / 8
print(f"跨中弯矩 M = qL2/8 = {q_design:.3f} x ({L/1000:.1f})2 / 8 = {M:.2f} kN·m")

gamma_x = 1.05
M_rd = gamma_x * f * Wx / 1e6
print(f"截面塑性发展系数 gamma_x = {gamma_x} (H型钢对x轴)")
print(f"常温抗弯承载力 M_rd = gamma_x * f * Wx = {gamma_x} x {f:.0f} x {Wx:.0f} / 1e6 = {M_rd:.2f} kN·m")

# ========== 五、截面强度荷载比 ==========
print()
print("=" * 60)
print("五、截面强度荷载比与临界温度")
print("=" * 60)

R = M / M_rd
print(f"截面强度荷载比 R = M / M_rd = {M:.2f} / {M_rd:.2f} = {R:.4f}")

Td = get_critical_temperature_by_R(R, steel_type='structural')
print(f"临界温度 Td = {Td:.1f} deg C")

# ========== 六、无防火保护验算 ==========
print()
print("=" * 60)
print("六、无防火保护验算")
print("=" * 60)

Ts0 = 20.0
emissivity_type = 3
epsilon = get_comprehensive_emissivity(emissivity_type)
print(f"构件类型: {emissivity_type} (上翼缘与屋面接触, 三面受火)")
print(f"综合辐射率 epsilon = {epsilon}")

time_step = 5
total_time = 120

time_history = get_steel_temperature_time_history_standard(
    epsilon=epsilon,
    fire_type='fiber',
    F_V=F_V,
    time_step=time_step,
    total_time=total_time,
    Ts0=Ts0
)

fire_time_to_critical = None
for t_min, Ts in time_history:
    if Ts >= Td:
        fire_time_to_critical = t_min
        break

print()
print("标准火灾下钢构件温度随时间变化:")
print(f"{'时间(min)':>10} {'钢材温度(degC)':>14}")
print("-" * 28)
for i, (t_min, Ts) in enumerate(time_history):
    if i % (30 / time_step) == 0 or t_min == total_time or (fire_time_to_critical and abs(t_min - fire_time_to_critical) < 0.1):
        print(f"{t_min:>10.1f} {Ts:>14.1f}")

if fire_time_to_critical:
    print(f"\n钢材达到临界温度 {Td:.1f}degC 的时间: {fire_time_to_critical:.1f} min = {fire_time_to_critical/60:.2f} h")
    if fire_time_to_critical >= fire_rating * 60:
        print(f"验算结果: [OK] 无防火保护, 耐火时间 {fire_time_to_critical/60:.2f}h >= 要求的 {fire_rating}h, 满足要求")
    else:
        print(f"验算结果: [FAIL] 无防火保护, 耐火时间 {fire_time_to_critical/60:.2f}h < 要求的 {fire_rating}h, 需要防火保护")
else:
    print(f"\n在 {total_time} min 内钢材温度未达到临界温度 {Td:.1f}degC")
    last_Ts = time_history[-1][1]
    print(f"计算结束时钢材温度 = {last_Ts:.1f}degC")

# ========== 七、防火保护设计 ==========
print()
print("=" * 60)
print("七、防火保护设计")
print("=" * 60)

tm_s = fire_rating * 3600
print(f"设计耐火时间 tm = {tm_s:.0f} s ({fire_rating} h)")

# 7.1 膨胀型防火涂料：计算所需等效热阻
print()
print("--- 7.1 膨胀型防火涂料 (GB 51249-2017 式7.2.8) ---")
Ri_expanding = None
try:
    Ri_expanding = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, tm_s, F_V)
    print(f"所需等效热阻 Ri = {Ri_expanding:.4f} m·degC/W")
    print(f"说明: 达到临界温度 {Td:.1f}degC 所需热阻, 选型时产品等效热阻应 >= {Ri_expanding:.4f}")
except Exception as e:
    print(f"计算失败: {e}")

# 7.1b 闭环校核：把 7.2.8 反算的 Ri 代回 6.2.2 验算 tm 时刻温度与余量
if Ri_expanding is not None:
    alpha_check = _get_heat_transfer_expanding(Ri_expanding)
    hist_check = get_steel_temperature_time_history_standard(
        alpha=alpha_check,
        fire_type='fiber',
        F_V=F_V,
        time_step=5,
        total_time=fire_rating * 60,
        Ts0=Ts0
    )
    T_at_tm_check = hist_check[-1][1]
    print(f"闭环校核: Ri={Ri_expanding:.4f} -> alpha={alpha_check:.2f} W/(m2*degC), "
          f"tm时刻钢材温度={T_at_tm_check:.1f}degC, 余量={Td - T_at_tm_check:.1f}degC")
    print("提示: 式7.2.8为临界解(余量趋零), 选型时等效热阻应按 7.3 表向上取档")

# 7.2 非膨胀型防火涂料（厚型）：给定厚度验算
print()
print("--- 7.2 非膨胀型厚型防火涂料验算 ---")
lam_i = 0.116  # 热传导系数 W/(m·degC), 典型值 0.07-0.2
rho_i = 400.0  # 密度 kg/m3, 典型值 200-600
c_i = 1047.0   # 比热容 J/(kg·degC), 典型值 1000-1100

for di_mm in [10, 15, 20, 25, 30, 40, 50]:
    di = di_mm / 1000.0
    alpha_protected = _get_heat_transfer_non_lightweight(di, lam_i, rho_i, c_i, F_V)
    
    time_history_protected = get_steel_temperature_time_history_standard(
        alpha=alpha_protected,
        fire_type='fiber',
        F_V=F_V,
        time_step=5,
        total_time=fire_rating * 60,
        Ts0=Ts0
    )
    
    T_s_at_tm = time_history_protected[-1][1]
    ok_mark = "OK" if T_s_at_tm < Td else "FAIL"
    line = "  厚度 {:2d}mm: alpha={:.2f} W/(m2*degC), tm时刻钢材温度={:.1f}degC [{}]".format(
        di_mm, alpha_protected, T_s_at_tm, ok_mark)
    print(line)

# 7.3 膨胀型防火涂料（轻质）：给定等效热阻验算
print()
print("--- 7.3 膨胀型防火涂料验算 ---")
Ri_list = [0.05, 0.08, 0.10, 0.15, 0.20, 0.22, 0.25]
if Ri_expanding is not None:
    Ri_list = sorted(set(Ri_list + [round(Ri_expanding, 4)]))
for Ri_test in Ri_list:
    alpha_protected = _get_heat_transfer_expanding(Ri_test)
    
    time_history_protected = get_steel_temperature_time_history_standard(
        alpha=alpha_protected,
        fire_type='fiber',
        F_V=F_V,
        time_step=5,
        total_time=fire_rating * 60,
        Ts0=Ts0
    )
    
    T_s_at_tm = time_history_protected[-1][1]
    ok_mark = "OK" if T_s_at_tm < Td else "FAIL"
    line = "  Ri={:.4f} m*degC/W: alpha={:.2f} W/(m2*degC), tm时刻钢材温度={:.1f}degC [{}]".format(
        Ri_test, alpha_protected, T_s_at_tm, ok_mark)
    print(line)

print()
print("=" * 60)
print("验算完成")
print("=" * 60)
