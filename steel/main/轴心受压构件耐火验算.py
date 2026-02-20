# 导入对数函数
from math import log10
# 导入系统模块
import sys
# 导入操作系统模块
import os
# 导入数学模块
import math

# 将项目根目录添加到系统路径中，以便导入其他模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 导入钢材材料属性获取函数
from steel.core.steel_material_properties import get_steel_material_properties
# 导入圆管截面属性计算函数
from steel.core.steel_section_properties import circular_hollow_section
# 导入稳定性系数计算函数
from steel.core.steel_structrue import get_stability_coefficient
# 导入防火保护相关函数
from steel.core.steel_fire_protection import (
    get_critical_temperature_by_R_prime,  # 根据稳定荷载比计算临界温度
    get_expanding_coating_equivalent_thermal_resistance,  # 计算膨胀型防火涂料的等效热阻
    _get_heat_transfer_expanding,  # 计算综合传热系数
    get_steel_temperature_time_history_standard,  # 计算标准火灾下钢构件温度随时间变化
    get_structural_steel_design_strength_at_high_temp,  # 计算高温下结构钢的设计强度
    get_standard_fire_temperature  # 计算标准火灾温度
)

# ==================== 参数输入区 ====================
# 定义圆周率常量
PI = math.pi

# 圆管截面参数
D = 121  # 圆管截面外径（mm）
t = 8    # 圆管截面壁厚（mm）

# 构件参数
L0 = 6000  # 构件计算长度（mm）
N = 100     # 轴心压力设计值（kN）

# 火灾参数
Ts0 = 20  # 初始温度（℃）
tm = 90   # 耐火极限设计时间（min）
time_step = 5  # 时间步长（min）

# 材料参数
steel_grade = 'Q235'  # 钢材牌号

# ==================== 计算区 ====================
# 获取钢材材料属性
material_properties = get_steel_material_properties(steel_grade, t)
f = material_properties['f']        # 设计强度（N/mm²）
fy = material_properties['fy']      # 屈服强度（N/mm²）
E = material_properties['E']        # 弹性模量（N/mm²）

# 计算圆管截面属性
section_properties = circular_hollow_section(D, t)
A = section_properties['A']      # 截面面积（mm²）
An = A * 0.98                   # 净截面面积（考虑0.98的折减系数）
ix = section_properties['ix']    # 截面回转半径（mm）
F_V = section_properties['F_V']  # 截面形状系数（m⁻¹）

# 计算构件长细比
lambda_ = L0 / ix
# 计算归一化长细比
lambda_n = lambda_ / PI * math.sqrt(fy / E)

# 计算截面稳定性系数（截面类别为b类）
psi = get_stability_coefficient(lambda_n, f, "b")

# 计算荷载比
R = N * 1000 / (An * f)

# 计算稳定荷载比
R_prime = N * 1000 / (psi * A * f)

# 计算λ√(fy/235)
lambda_fy = lambda_ * math.sqrt(fy / 235)

# 计算临界温度（℃）
Td = get_critical_temperature_by_R_prime(R_prime, lambda_fy, 'structural')

# 计算膨胀型防火涂料的等效热阻（m²·℃/W）
Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, tm * 60, F_V)
print(f"膨胀型防火涂料的等效热阻 Ri = {Ri:.4f} m²·℃/W")

#Ri = 0.1

# 计算综合传热系数（W/(m²·℃)）
alpha = _get_heat_transfer_expanding(Ri)

# 计算标准火灾下钢构件温度随时间变化的历史记录
time_history = get_steel_temperature_time_history_standard(
    alpha=alpha,  # 综合传热系数
    fire_type='fiber',  # 火灾类型：纤维类火灾
    Tg0=20,  # 初始环境温度
    F_V=F_V,  # 截面形状系数
    time_step=time_step * 60,  # 时间步长（s），转换为秒
    total_time=tm,  # 总时间（min）
    Ts0=Ts0  # 初始钢构件温度
)

# 获取最终钢构件温度（℃）
final_Ts = time_history[-1][1]

# 准备温度历史记录字符串
temperature_history_lines = []
# 遍历温度历史记录（每隔指定时间步记录一次）
last_recorded_time = -time_step  # 确保记录初始时间点
for t, Ts in time_history:
    # 检查是否达到记录间隔
    if t - last_recorded_time >= time_step - 0.01:  # 减去0.01以处理浮点数精度问题
        # 计算高温下钢材的强度折减系数和设计强度
        eta, f_T = get_structural_steel_design_strength_at_high_temp(f, Ts)
        # 计算环境温度
        Tg = get_standard_fire_temperature(t, 'fiber', 20)
        # 格式化输出当前时刻的温度和强度信息
        temperature_history_lines.append(f"t = {t:.0f} min, Tg = {Tg:.3f} ℃, Ts = {Ts:.3f} ℃, η = {eta:.3f}, f(Ts) = {f_T:.1f} N/mm²")
        last_recorded_time = t
# 将温度历史记录列表转换为字符串
temperature_history_str = "\n".join(temperature_history_lines)

# 判断耐火验算是否通过
if final_Ts <= Td:
    # 验算通过
    verification_result = f"耐火验算通过: Ts = {final_Ts:.3f} ℃ ≤ Td = {Td:.3f} ℃"
else:
    # 验算不通过
    verification_result = f"耐火验算不通过: Ts = {final_Ts:.3f} ℃ > Td = {Td:.3f} ℃"

# 计算最终钢构件温度下的强度折减系数和设计强度
eta_final, f_T_final = get_structural_steel_design_strength_at_high_temp(f, final_Ts)

# 计算高温下的稳定性系数（高温下钢材屈服强度降低，导致归一化长细比增大）
if eta_final <= 0:
    raise ValueError(f"强度折减系数eta_final为零或负值（eta_final={eta_final}），无法计算高温下的稳定性系数。钢构件温度过高（{final_Ts:.1f}℃），已超过钢材强度极限。")
lambda_n_final = lambda_n / math.sqrt(eta_final)
psi_final = get_stability_coefficient(lambda_n_final, f, "b")

# 计算稳定应力（使用毛截面面积，考虑稳定系数）
sigma_stability = N * 1000 / (psi_final * A)  # 稳定应力（N/mm²）

# 计算高温下设计强度
f_R = eta_final * f  # 高温下设计强度（N/mm²）

# 整体稳定性验算
if sigma_stability <= f_R:
    stability_verification_result = f"整体稳定性验算通过: σ = {sigma_stability:.2f} N/mm² ≤ η·f = {f_R:.2f} N/mm²"
else:
    stability_verification_result = f"整体稳定性验算不通过: σ = {sigma_stability:.2f} N/mm² > η·f = {f_R:.2f} N/mm²"

# 净截面强度验算
f_R_net = eta_final * f  # 高温下净截面设计强度（N/mm²）
sigma_net = N * 1000 / An  # 净截面应力（N/mm²）
if sigma_net <= f_R_net:
    net_section_verification_result = f"净截面强度验算通过: σ = {sigma_net:.2f} N/mm² ≤ η·f = {f_R_net:.2f} N/mm²"
else:
    net_section_verification_result = f"净截面强度验算不通过: σ = {sigma_net:.2f} N/mm² > η·f = {f_R_net:.2f} N/mm²"

# 综合验算结果
if sigma_stability <= f_R and sigma_net <= f_R_net:
    strength_verification_result = "强度验算通过"
else:
    strength_verification_result = "强度验算不通过"

# 输出完整的计算结果
print(f"""f = {f} N/mm²
截面面积 A = {A:.2f} mm²
惯性矩 Ix = {ix:.2f} mm⁴
截面形状系数 F_V = {F_V:.2f}
回转半径 i = {ix:.2f} mm
长细比 λ = {lambda_:.4f}
归一化长细比 λn = {lambda_n:.4f}
截面稳定性系数 psi = {psi:.4f}
荷载比 R = {R:.2f}
稳定荷载比 R' = {R_prime:.2f}
λ√(fy/235) = {lambda_fy:.2f}
临界温度 Td = {Td:.1f} ℃
膨胀型防火涂料的等效热阻 Ri = {Ri:.6f} m²·℃/W
综合传热系数 α = {alpha:.2f} W/(m²·℃)

钢构件温度随时间变化:
{temperature_history_str}

最终钢构件温度 Ts = {final_Ts:.3f} ℃
{verification_result}

最终温度下钢材强度计算:
最终温度下强度折减系数 η = {eta_final:.3f}
最终温度下钢材设计强度 f(Ts) = {f_T_final:.1f} N/mm²

整体稳定性验算:
稳定应力 σ = N/(ψ·A) = {sigma_stability:.2f} N/mm²
最终温度下归一化长细比 λn = {lambda_n_final:.4f}
最终温度下稳定性系数 ψ = {psi_final:.4f}
高温下设计强度 η·f = {f_R:.2f} N/mm²
{stability_verification_result}

净截面强度验算:
净截面应力 σ = N/An = {sigma_net:.2f} N/mm²
高温下设计强度 η·f = {f_R_net:.2f} N/mm²
{net_section_verification_result}

综合验算结果:
{strength_verification_result}""")
