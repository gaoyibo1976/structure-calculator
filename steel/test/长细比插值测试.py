import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_critical_temperature_by_R_prime

print("测试长细比中间值的内插计算")
print("=" * 60)

# 测试结构钢构件
print("结构钢构件长细比内插测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

# 测试不同R'值和不同长细比中间值
R_prime_values = [0.30, 0.45, 0.60, 0.75, 0.90]
lambda_values = [30, 75, 125, 175, 275]  # 中间值

for R_prime in R_prime_values:
    for lambda_val in lambda_values:
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_val, 'structural')
        print(f"{R_prime:.2f}\t{lambda_val}\t{Td:.1f}")

print()

# 测试耐火钢构件
print("耐火钢构件长细比内插测试:")
print("R'值\tλ√(fy/235)\t临界温度(℃)")
print("-" * 50)

for R_prime in R_prime_values:
    for lambda_val in lambda_values:
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_val, 'fire_resistant')
        print(f"{R_prime:.2f}\t{lambda_val}\t{Td:.1f}")

print()

# 测试特定长细比区间的内插
print("特定长细比区间内插测试:")
print("R'值\t区间\tλ√(fy/235)\t临界温度(℃)")
print("-" * 60)

# 测试不同R'值的长细比区间内插
R_prime_test = 0.60

# 测试50-100区间
lambda_50_100 = [50, 60, 70, 80, 90, 100]
print(f"{R_prime_test:.2f}\t50-100区间:")
for val in lambda_50_100:
    Td = get_critical_temperature_by_R_prime(R_prime_test, val, 'structural')
    print(f"{R_prime_test:.2f}\t\t{val}\t{Td:.1f}")

print()

# 测试100-150区间
lambda_100_150 = [100, 110, 120, 130, 140, 150]
print(f"{R_prime_test:.2f}\t100-150区间:")
for val in lambda_100_150:
    Td = get_critical_temperature_by_R_prime(R_prime_test, val, 'structural')
    print(f"{R_prime_test:.2f}\t\t{val}\t{Td:.1f}")

print()

# 测试150-200区间
lambda_150_200 = [150, 160, 170, 180, 190, 200]
print(f"{R_prime_test:.2f}\t150-200区间:")
for val in lambda_150_200:
    Td = get_critical_temperature_by_R_prime(R_prime_test, val, 'structural')
    print(f"{R_prime_test:.2f}\t\t{val}\t{Td:.1f}")

print()

# 测试200-250区间
lambda_200_250 = [200, 210, 220, 230, 240, 250, 260]
print(f"{R_prime_test:.2f}\t200-250及以上区间:")
for val in lambda_200_250:
    Td = get_critical_temperature_by_R_prime(R_prime_test, val, 'structural')
    print(f"{R_prime_test:.2f}\t\t{val}\t{Td:.1f}")

print()
print("测试完成！")
