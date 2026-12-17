import sys
import os

# 设置路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from steel.core.cold_formed_steel_functions import (
    calculate_partially_stiffened_plate_stability_coefficient,
    calculate_distortional_buckling_wavelength
)

# 测试参数
psi = 0.5      # 压应力分布不均匀系数
a = 15         # 卷边高度 (mm)
b = 50         # 带卷边板件宽度 (mm)
t = 2.0        # 板件厚度 (mm)
L0 = 2000      # 构件计算长度 (mm)

# 测试畸变屈曲半波长
lambda_d = calculate_distortional_buckling_wavelength(a, b, b, t, psi)
print(f"畸变屈曲半波长 lambda_d = {lambda_d:.2f} mm")
print(f"构件计算长度 L0 = {L0:.2f} mm")
print(f"较小值 lambda_n = {min(lambda_d, L0):.2f} mm")

# 测试部分加劲板件稳定系数
k = calculate_partially_stiffened_plate_stability_coefficient(
    psi=psi,
    a=a,
    b=b,
    t=t,
    L0=L0,
    case_type='support'
)

print(f"\n部分加劲板件稳定系数 k = {k:.4f}")

# 测试另一种情况（最大压应力作用于部分加劲边）
k_edge = calculate_partially_stiffened_plate_stability_coefficient(
    psi=psi,
    a=a,
    b=b,
    t=t,
    L0=L0,
    case_type='edge'
)

print(f"最大压应力作用于部分加劲边时 k = {k_edge:.4f}")
