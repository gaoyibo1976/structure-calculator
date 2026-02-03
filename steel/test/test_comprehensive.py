import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_structural_steel_design_strength_at_high_temp, get_steel_temperature_time_history

print("测试综合功能")
print("=" * 60)

# 测试纤维类火灾下Q355钢材强度随时间变化（无防火保护）
print("纤维类火灾下Q355钢材强度随时间变化（无防火保护）:")
time_history = get_steel_temperature_time_history(
    fire_type='fiber', F_V=100, time_step=30, total_time=30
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
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"时间={t}min, 温度={temp:.1f}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"时间={t}min, 温度={temp:.1f}℃, 超出钢材温度计算范围")

print()

# 测试烃类火灾下Q355钢材强度随时间变化（无防火保护）
print("烃类火灾下Q355钢材强度随时间变化（无防火保护）:")
time_history = get_steel_temperature_time_history(
    fire_type='hydrocarbon', F_V=100, time_step=30, total_time=30
)
for t, temp in time_history:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"时间={t}min, 温度={temp:.1f}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"时间={t}min, 温度={temp:.1f}℃, 超出钢材温度计算范围")
