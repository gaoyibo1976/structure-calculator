import sys
import os

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_steel_temperature_rate, _get_heat_transfer_no_insulation, _get_heat_transfer_non_lightweight, _get_heat_transfer_expanding, _get_heat_transfer_non_expanding

print("测试钢构件温度变化速率计算")
print("=" * 60)

# 测试参数
Tg = 600  # 火灾温度
Ts = 200  # 钢构件温度
F_V_values = [50, 100, 150, 200]  # 截面系数

# 测试无防火保护时的钢构件温度变化速率
print("无防火保护时的钢构件温度变化速率计算:")
# 计算无防火保护时的综合传热系数
alpha_no_insulation = _get_heat_transfer_no_insulation(Tg, Ts)

for F_V in F_V_values:
    temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, alpha_no_insulation)
    print(f"火灾温度={Tg}℃, 钢构件温度={Ts}℃, 截面系数={F_V}m⁻¹: 温度变化速率 = {temperature_rate:.4f} ℃/s")

print()

# 测试不同火灾温度和钢构件温度对温度变化速率的影响
print("不同火灾温度和钢构件温度对温度变化速率的影响:")
Tg_values = [500, 600, 700, 800, 900]
Ts_values = [100, 200, 300, 400, 500]
F_V = 100  # 使用固定截面系数

for Tg in Tg_values:
    for Ts in Ts_values:
        if Ts < Tg:  # 确保钢构件温度低于火灾温度
            # 计算无防火保护时的综合传热系数
            alpha_no_insulation = _get_heat_transfer_no_insulation(Tg, Ts)
            temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, alpha_no_insulation)
            print(f"火灾温度={Tg}℃, 钢构件温度={Ts}℃, 截面系数={F_V}m⁻¹: 温度变化速率 = {temperature_rate:.4f} ℃/s")

print()

# 测试有防火保护时的钢构件温度变化速率
print("有防火保护时的钢构件温度变化速率计算:")
# 测试参数
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数
F_V = 100  # 截面系数

# 1. 轻质非膨胀型防火保护层
print("1. 轻质非膨胀型防火保护层:")
alpha_non_expanding = _get_heat_transfer_non_expanding(di, lam_i)
temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, alpha_non_expanding)
print(f"温度变化速率 = {temperature_rate:.4f} ℃/s")

# 2. 轻质膨胀型防火保护层
print("2. 轻质膨胀型防火保护层:")
Ri = di / lam_i  # 计算热阻
alpha_expanding = _get_heat_transfer_expanding(Ri)
temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, alpha_expanding)
print(f"温度变化速率 = {temperature_rate:.4f} ℃/s")

# 3. 非轻质防火保护层
print("3. 非轻质防火保护层:")
rho_i = 1500  # 材料密度
c_i = 1000  # 比热容
alpha_non_lightweight = _get_heat_transfer_non_lightweight(di, lam_i, rho_i, c_i, F_V)
temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, alpha_non_lightweight)
print(f"温度变化速率 = {temperature_rate:.4f} ℃/s")
