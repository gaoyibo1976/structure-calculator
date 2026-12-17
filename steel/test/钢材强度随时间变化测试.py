import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_structural_steel_design_strength_at_high_temp, get_steel_temperature_time_history_standard, _get_heat_transfer_no_insulation, _get_heat_transfer_non_expanding

print("测试综合功能")
print("=" * 60)

# 测试参数
Tg0 = 20  # 初始火灾温度
F_V = 100  # 截面系数
time_step = 30  # 时间步长（秒）
total_time = 30  # 总计算时间（分钟）
Ts0 = 20  # 钢构件初始温度

# 计算无防火保护时的综合传热系数（使用初始温度）
alpha_no_insulation = _get_heat_transfer_no_insulation(Tg0 + 100, Ts0)  # 使用一个初始温度差

# 测试纤维类火灾下Q355钢材强度随时间变化（无防火保护）
print("纤维类火灾下Q355钢材强度随时间变化（无防火保护）:")
time_history = get_steel_temperature_time_history_standard(
    alpha_no_insulation, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"时间={t}min, 温度={temp:.1f}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"时间={t}min, 温度={temp:.1f}℃, 超出钢材温度计算范围")

print()

# 测试纤维类火灾下Q355钢材强度随时间变化（有防火保护）
print("纤维类火灾下Q355钢材强度随时间变化（有防火保护）:")

# 轻质非膨胀型防火保护层
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数
alpha_non_expanding = _get_heat_transfer_non_expanding(di, lam_i)

time_history = get_steel_temperature_time_history_standard(
    alpha_non_expanding, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
print("轻质非膨胀型防火保护层:")
for t, temp in time_history:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"时间={t}min, 温度={temp:.1f}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"时间={t}min, 温度={temp:.1f}℃, 超出钢材温度计算范围")

print()

# 测试烃类火灾下Q355钢材强度随时间变化（无防火保护）
print("烃类火灾下Q355钢材强度随时间变化（无防火保护）:")
time_history = get_steel_temperature_time_history_standard(
    alpha_no_insulation, fire_type='hydrocarbon', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"时间={t}min, 温度={temp:.1f}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"时间={t}min, 温度={temp:.1f}℃, 超出钢材温度计算范围")
