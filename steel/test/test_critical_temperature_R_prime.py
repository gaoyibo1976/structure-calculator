import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_critical_temperature_by_R_prime

print("测试根据R'计算临界温度")
print("=" * 60)

# 测试结构钢构件
print("结构钢构件临界温度测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

# 测试不同R'值和不同λ√(fy/235)区间
R_prime_values = [0.30, 0.45, 0.60, 0.75, 0.90]
lambda_intervals = ['≤50', '100', '150', '200', '≥250']

for R_prime in R_prime_values:
    for lambda_interval in lambda_intervals:
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_interval, 'structural')
        print(f"{R_prime:.2f}\t{lambda_interval}\t{Td:.1f}")

print()

# 测试耐火钢构件
print("耐火钢构件临界温度测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

for R_prime in R_prime_values:
    for lambda_interval in lambda_intervals:
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_interval, 'fire_resistant')
        print(f"{R_prime:.2f}\t{lambda_interval}\t{Td:.1f}")

print()

# 测试数值类型的lambda_fy
print("数值类型lambda_fy测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

lambda_fy_values = [30, 75, 125, 175, 275]  # 对应不同区间的数值

for R_prime in R_prime_values[:3]:  # 测试前3个R'值
    for lambda_fy in lambda_fy_values:
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_fy, 'structural')
        print(f"{R_prime:.2f}\t{lambda_fy}\t{Td:.1f}")

print()

# 测试插值计算
print("插值计算测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

interp_R_prime_values = [0.32, 0.48, 0.62, 0.78, 0.88]

for R_prime in interp_R_prime_values:
    Td = get_critical_temperature_by_R_prime(R_prime, '150', 'structural')
    print(f"{R_prime:.2f}\t150\t{Td:.1f}")

print()

# 测试异常情况
print("异常情况测试:")
print("-" * 30)

try:
    # 测试超出范围的R'值
    get_critical_temperature_by_R_prime(0.25, '100', 'structural')
except ValueError as e:
    print(f"R'=0.25: {e}")

try:
    # 测试超出范围的R'值
    get_critical_temperature_by_R_prime(0.95, '100', 'structural')
except ValueError as e:
    print(f"R'=0.95: {e}")

try:
    # 测试错误的lambda_fy区间
    get_critical_temperature_by_R_prime(0.50, '125', 'structural')
except ValueError as e:
    print(f"lambda_fy='125': {e}")

try:
    # 测试错误的钢材类型
    get_critical_temperature_by_R_prime(0.50, '100', 'invalid')
except ValueError as e:
    print(f"钢材类型='invalid': {e}")
