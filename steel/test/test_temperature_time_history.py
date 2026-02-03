import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_steel_temperature_time_history

print("测试钢构件温度时间历史计算")
print("=" * 60)

# 测试无防火保护钢构件温度随时间变化（纤维类火灾）
print("无防火保护钢构件温度随时间变化（纤维类火灾）:")
time_history = get_steel_temperature_time_history(
    fire_type='fiber', F_V=100, time_step=30, total_time=30
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 测试无防火保护钢构件温度随时间变化（烃类火灾）
print("无防火保护钢构件温度随时间变化（烃类火灾）:")
time_history = get_steel_temperature_time_history(
    fire_type='hydrocarbon', F_V=100, time_step=30, total_time=30
)
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 测试有防火保护钢构件温度随时间变化（纤维类火灾）
print("有防火保护钢构件温度随时间变化（纤维类火灾）:")

# 轻质非膨胀型防火保护层
di = 0.02
lam_i = 0.1
insulation_type = 'lightweight'
is_expanding = False

time_history = get_steel_temperature_time_history(
    fire_type='fiber', F_V=100, di=di, lam_i=lam_i, insulation_type=insulation_type, 
    is_expanding=is_expanding, time_step=30, total_time=30
)
print("轻质非膨胀型防火保护层:")
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")

print()

# 轻质膨胀型防火保护层
is_expanding = True

time_history = get_steel_temperature_time_history(
    fire_type='fiber', F_V=100, di=di, lam_i=lam_i, insulation_type=insulation_type, 
    is_expanding=is_expanding, time_step=30, total_time=30
)
print("轻质膨胀型防火保护层:")
for t, temp in time_history:
    print(f"时间={t}min, 钢构件温度={temp:.1f}℃")
