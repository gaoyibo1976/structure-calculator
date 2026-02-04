import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_steel_temperature_time_history, _get_heat_transfer_no_insulation, _get_heat_transfer_non_expanding, _get_heat_transfer_expanding

print("测试钢构件温度时间历史计算")
print("=" * 60)

# 测试参数
Tg0 = 20  # 初始火灾温度
F_V = 100  # 截面系数
time_step = 30  # 时间步长（秒）
total_time = 30  # 总计算时间（分钟）
Ts0 = 20  # 钢构件初始温度

# 测试无防火保护钢构件温度随时间变化（纤维类火灾）
print("无防火保护钢构件温度随时间变化（纤维类火灾）:")
# 计算无防火保护时的综合传热系数（使用初始温度）
alpha_no_insulation = _get_heat_transfer_no_insulation(Tg0 + 100, Ts0)  # 使用一个初始温度差

time_history = get_steel_temperature_time_history(
    alpha_no_insulation, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 测试无防火保护钢构件温度随时间变化（烃类火灾）
print("无防火保护钢构件温度随时间变化（烃类火灾）:")
time_history = get_steel_temperature_time_history(
    alpha_no_insulation, fire_type='hydrocarbon', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 测试有防火保护钢构件温度随时间变化（纤维类火灾）
print("有防火保护钢构件温度随时间变化（纤维类火灾）:")

# 测试参数
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数

# 1. 轻质非膨胀型防火保护层
print("1. 轻质非膨胀型防火保护层:")
alpha_non_expanding = _get_heat_transfer_non_expanding(di, lam_i)
time_history = get_steel_temperature_time_history(
    alpha_non_expanding, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 2. 轻质膨胀型防火保护层
print("2. 轻质膨胀型防火保护层:")
Ri = di / lam_i  # 计算热阻
alpha_expanding = _get_heat_transfer_expanding(Ri)
time_history = get_steel_temperature_time_history(
    alpha_expanding, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")
