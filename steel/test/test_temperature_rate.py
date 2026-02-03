import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_steel_temperature_rate

print("测试钢构件温度变化速率计算")
print("=" * 60)

# 测试无防火保护时的钢构件温度变化速率
print("无防火保护时的钢构件温度变化速率计算:")
Tg_values = [500, 600, 700, 800, 900]
Ts_values = [100, 200, 300, 400, 500]
F_V_values = [50, 100, 150, 200]

for Tg in Tg_values:
    for Ts in Ts_values:
        if Ts < Tg:  # 确保钢构件温度低于火灾温度
            temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V_values[1])  # 使用F_V=100
            print(f"火灾温度={Tg}℃, 钢构件温度={Ts}℃, 截面系数=100m⁻¹: 温度变化速率 = {temperature_rate:.4f} ℃/s")

print()

# 测试不同截面系数对温度变化速率的影响
print("不同截面系数对温度变化速率的影响:")
Tg = 600
Ts = 200
for F_V in F_V_values:
    temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V)
    print(f"火灾温度={Tg}℃, 钢构件温度={Ts}℃, 截面系数={F_V}m⁻¹: 温度变化速率 = {temperature_rate:.4f} ℃/s")

print()

# 测试有防火保护时的钢构件温度变化速率
print("有防火保护时的钢构件温度变化速率计算:")
# 轻质非膨胀型防火保护层
di = 0.02
lam_i = 0.1
insulation_type = 'lightweight'
is_expanding = False

temperature_rate = get_steel_temperature_rate(
    Tg, Ts, F_V_values[1], di=di, lam_i=lam_i, insulation_type=insulation_type, is_expanding=is_expanding
)
print(f"轻质非膨胀型防火保护层: 温度变化速率 = {temperature_rate:.4f} ℃/s")

# 轻质膨胀型防火保护层
is_expanding = True

temperature_rate = get_steel_temperature_rate(
    Tg, Ts, F_V_values[1], di=di, lam_i=lam_i, insulation_type=insulation_type, is_expanding=is_expanding
)
print(f"轻质膨胀型防火保护层: 温度变化速率 = {temperature_rate:.4f} ℃/s")

# 非轻质防火保护层
insulation_type = 'non_lightweight'
rho_i = 1500
c_i = 1000

temperature_rate = get_steel_temperature_rate(
    Tg, Ts, F_V_values[1], di=di, lam_i=lam_i, insulation_type=insulation_type, 
    rho_i=rho_i, c_i=c_i
)
print(f"非轻质防火保护层: 温度变化速率 = {temperature_rate:.4f} ℃/s")
