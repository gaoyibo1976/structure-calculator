import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_critical_temperature_by_R

print("测试按R确定临界温度")
print("=" * 60)

# 测试结构钢构件
print("结构钢构件临界温度测试:")
print("R值\t临界温度(℃)")
print("-" * 30)

# 测试表格中已有的R值
R_values = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
for R in R_values:
    Td = get_critical_temperature_by_R(R, 'structural')
    print(f"{R:.2f}\t{Td:.1f}")

print()

# 测试需要插值计算的R值
print("结构钢构件插值计算测试:")
print("R值\t临界温度(℃)")
print("-" * 30)

interp_R_values = [0.32, 0.42, 0.58, 0.72, 0.88]
for R in interp_R_values:
    Td = get_critical_temperature_by_R(R, 'structural')
    print(f"{R:.2f}\t{Td:.1f}")

print()

# 测试耐火钢构件
print("耐火钢构件临界温度测试:")
print("R值\t临界温度(℃)")
print("-" * 30)

for R in R_values:
    Td = get_critical_temperature_by_R(R, 'fire_resistant')
    print(f"{R:.2f}\t{Td:.1f}")

print()

# 测试耐火钢构件插值计算
print("耐火钢构件插值计算测试:")
print("R值\t临界温度(℃)")
print("-" * 30)

for R in interp_R_values:
    Td = get_critical_temperature_by_R(R, 'fire_resistant')
    print(f"{R:.2f}\t{Td:.1f}")

print()

# 测试异常情况
print("异常情况测试:")
print("-" * 30)

try:
    # 测试超出范围的R值
    get_critical_temperature_by_R(0.25, 'structural')
except ValueError as e:
    print(f"R=0.25: {e}")

try:
    # 测试超出范围的R值
    get_critical_temperature_by_R(0.95, 'structural')
except ValueError as e:
    print(f"R=0.95: {e}")

try:
    # 测试错误的钢材类型
    get_critical_temperature_by_R(0.5, 'invalid')
except ValueError as e:
    print(f"钢材类型='invalid': {e}")
