import sys
import os

# 添加core目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))

import importlib.util
import os

# 动态导入模块
module_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core", "Stability Coefficient for Axially Compressed Members.py")
spec = importlib.util.spec_from_file_location("stability_module", module_path)
stability_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stability_module)

# 从动态导入的模块中获取函数
get_alpha_coefficients = stability_module.get_alpha_coefficients
get_stability_coefficient = stability_module.get_stability_coefficient

print("=" * 60)
print("轴心受压构件稳定系数测试")
print("=" * 60)

fy = 235
lamda = 36.25

print(f"\n钢材屈服强度 fy = {fy} N/mm²")
print(f"长细比 λ = {lamda}")
print("-" * 60)

for section_type in ['a', 'b', 'c', 'd']:
    lamda_n = lamda / 3.141592653589793 * (fy / 206000) ** 0.5
    alpha1, alpha2, alpha3 = get_alpha_coefficients(section_type, lamda_n)
    phi = get_stability_coefficient(lamda, fy, section_type)
    
    print(f"\n{section_type.upper()}类截面:")
    print(f"  λₙ = {lamda_n:.3f}")
    print(f"  α₁ = {alpha1:.3f}")
    print(f"  α₂ = {alpha2:.3f}")
    print(f"  α₃ = {alpha3:.3f}")
    print(f"  Φ  = {phi:.4f}")

print("\n" + "=" * 60)
