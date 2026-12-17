import sys
import os

# 设置路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from steel.core.cold_formed_steel_functions import (
    calculate_partially_stiffened_plate_stability_coefficient
)

# 测试参数
psi = 0.5      # 压应力分布不均匀系数
a = 15         # 卷边高度 (mm)
b = 50         # 带卷边板件宽度 (mm)
t = 2.0        # 板件厚度 (mm)
L0 = 2000      # 构件计算长度 (mm)

# 测试情况1: sigma_a > sigma_b (应该使用 'support' 模式)
sigma_a = 100.0  # 上翼缘第一个应力值 (N/mm²)
sigma_b = 50.0   # 上翼缘第二个应力值 (N/mm²)
print("测试情况1: sigma_a > sigma_b")
print(f"sigma_a = {sigma_a:.1f} N/mm²")
print(f"sigma_b = {sigma_b:.1f} N/mm²")
print(f"预期: case_type = 'support'")

try:
    k1 = calculate_partially_stiffened_plate_stability_coefficient(
        psi=psi,
        a=a,
        b=b,
        t=t,
        L0=L0,
        sigma_a=sigma_a,
        sigma_b=sigma_b
    )
    print(f"部分加劲板件稳定系数 k = {k1:.4f}")
except Exception as e:
    print(f"错误: {e}")

print("\n" + "-" * 60 + "\n")

# 测试情况2: sigma_a < sigma_b (应该使用 'edge' 模式)
sigma_a = 50.0   # 上翼缘第一个应力值 (N/mm²)
sigma_b = 100.0  # 上翼缘第二个应力值 (N/mm²)
print("测试情况2: sigma_a < sigma_b")
print(f"sigma_a = {sigma_a:.1f} N/mm²")
print(f"sigma_b = {sigma_b:.1f} N/mm²")
print(f"预期: case_type = 'edge'")

try:
    k2 = calculate_partially_stiffened_plate_stability_coefficient(
        psi=psi,
        a=a,
        b=b,
        t=t,
        L0=L0,
        sigma_a=sigma_a,
        sigma_b=sigma_b
    )
    print(f"部分加劲板件稳定系数 k = {k2:.4f}")
except Exception as e:
    print(f"错误: {e}")

print("\n" + "-" * 60 + "\n")

# 测试情况3: sigma_a == sigma_b (应该使用 'edge' 模式)
sigma_a = 75.0   # 上翼缘第一个应力值 (N/mm²)
sigma_b = 75.0   # 上翼缘第二个应力值 (N/mm²)
print("测试情况3: sigma_a == sigma_b")
print(f"sigma_a = {sigma_a:.1f} N/mm²")
print(f"sigma_b = {sigma_b:.1f} N/mm²")
print(f"预期: case_type = 'edge'")

try:
    k3 = calculate_partially_stiffened_plate_stability_coefficient(
        psi=psi,
        a=a,
        b=b,
        t=t,
        L0=L0,
        sigma_a=sigma_a,
        sigma_b=sigma_b
    )
    print(f"部分加劲板件稳定系数 k = {k3:.4f}")
except Exception as e:
    print(f"错误: {e}")
