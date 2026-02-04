import os
import sys

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import (
    _get_heat_transfer_no_insulation,
    _get_heat_transfer_non_lightweight,
    _get_heat_transfer_expanding,
    _get_heat_transfer_non_expanding
)

print("测试综合热传递系数计算")
print("=" * 70)

# 测试无防火保护情况
print("\n1. 无防火保护:")
try:
    # 测试不同火灾温度下的综合传热系数
    for Tg in [300, 500, 800]:
        alpha = _get_heat_transfer_no_insulation(Tg=Tg, Ts=20, emissivity_type=3)
        print(f"   Tg={Tg}℃: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"   测试失败: {e}")

# 测试非轻质防火保护层
print("\n2. 非轻质防火保护层:")
try:
    # 测试不同厚度下的综合传热系数
    for di in [0.01, 0.02, 0.03]:
        alpha = _get_heat_transfer_non_lightweight(di=di, lam_i=0.1, rho_i=1000, c_i=1000, F_V=100)
        print(f"   厚度={di*1000:.0f}mm: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"   测试失败: {e}")

# 测试非膨胀型防火保护层
print("\n3. 非膨胀型防火保护层:")
try:
    # 测试不同厚度下的综合传热系数
    for di in [0.01, 0.02, 0.03]:
        alpha = _get_heat_transfer_non_expanding(di=di, lam_i=0.1)
        print(f"   厚度={di*1000:.0f}mm: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"   测试失败: {e}")

# 测试膨胀型防火保护层
print("\n4. 膨胀型防火保护层:")
try:
    # 测试不同热阻下的综合传热系数
    for Ri in [0.1, 0.2, 0.3]:
        alpha = _get_heat_transfer_expanding(Ri=Ri)
        print(f"   热阻={Ri:.2f} m·℃/W: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"   测试失败: {e}")

print("\n" + "=" * 70)
print("测试完成")