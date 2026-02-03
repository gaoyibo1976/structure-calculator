import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_structural_steel_design_strength_at_high_temp

print("测试钢材高温强度计算")
print("=" * 60)

# 测试Q355钢材在不同温度下的设计强度
print("测试Q355钢材在不同温度下的设计强度:")
temperatures = [20, 200, 300, 400, 500, 550, 600, 650, 700, 750, 800]
for temp in temperatures:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
        print(f"温度={temp}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"温度={temp}℃, 超出钢材温度计算范围")

print()

# 测试Q235钢材在不同温度下的设计强度
print("测试Q235钢材在不同温度下的设计强度:")
temperatures = [20, 200, 300, 400, 500, 550, 600, 650, 700, 750, 800]
for temp in temperatures:
    if temp <= 1000:
        eta, strength = get_structural_steel_design_strength_at_high_temp(235, temp)
        print(f"温度={temp}℃, 折减系数η={eta:.3f}, 设计强度={strength:.1f} N/mm²")
    else:
        print(f"温度={temp}℃, 超出钢材温度计算范围")
