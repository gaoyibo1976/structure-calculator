import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_comprehensive_emissivity, get_heat_transfer_parameter

print("测试综合传热系数计算")
print("=" * 60)

# 测试不同构件类型的综合辐射率
print("不同构件类型的综合辐射率计算:")
for i in range(1, 6):
    epsilon = get_comprehensive_emissivity(i)
    if i == 1:
        print(f"1: 四面受火的钢柱: 综合辐射率 ε = {epsilon}")
    elif i == 2:
        print(f"2: 上翼缘埋于混凝土楼板内的钢梁: 综合辐射率 ε = {epsilon}")
    elif i == 3:
        print(f"3: 上翼缘宽高比≥0.5的钢梁: 综合辐射率 ε = {epsilon}")
    elif i == 4:
        print(f"4: 上翼缘宽高比<0.5的钢梁: 综合辐射率 ε = {epsilon}")
    elif i == 5:
        print(f"5: 箱梁、格构梁: 综合辐射率 ε = {epsilon}")

print()

# 测试参数
Tg = 600  # 火灾温度
Ts = 200  # 钢构件温度

# 测试无防火保护层时的综合传热系数
print("无防火保护层时的综合传热系数计算:")
for i in range(1, 6):
    alpha = get_heat_transfer_parameter(Tg, Ts, None, None, emissivity_type=i)
    if i == 1:
        print(f"1: 四面受火的钢柱: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
    elif i == 2:
        print(f"2: 上翼缘埋于混凝土楼板内的钢梁: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
    elif i == 3:
        print(f"3: 上翼缘宽高比≥0.5的钢梁: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
    elif i == 4:
        print(f"4: 上翼缘宽高比<0.5的钢梁: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
    elif i == 5:
        print(f"5: 箱梁、格构梁: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")

print()

# 测试非轻质防火保护层时的综合传热系数
print("非轻质防火保护层时的综合传热系数计算:")
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数
rho_i = 1500  # 材料密度
c_i = 1000  # 比热容
F_V = 100  # 截面系数
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='non_lightweight',
        rho_i=rho_i, c_i=c_i, F_V=F_V
    )
    print(f"非轻质防火保护层: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"非轻质防火保护层测试失败: {e}")

print()

# 测试轻质防火保护层时的综合传热系数
print("轻质防火保护层时的综合传热系数计算:")

# 轻质膨胀型防火涂料
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='lightweight',
        is_expanding=True
    )
    print(f"轻质膨胀型防火涂料: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"轻质膨胀型防火涂料测试失败: {e}")

# 轻质非膨胀型防火涂料
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='lightweight',
        is_expanding=False
    )
    print(f"轻质非膨胀型防火涂料: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"轻质非膨胀型防火涂料测试失败: {e}")
