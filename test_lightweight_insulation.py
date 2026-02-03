from steel.core.structural_steel_high_temp import get_heat_transfer_parameter

print("测试轻质防火保护层的综合传热系数计算")
print("=" * 60)

# 测试参数
Tg = 600  # 火灾温度
Ts = 200  # 钢构件温度

# 轻质防火保护层参数
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数

# 测试轻质膨胀型防火涂料
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='lightweight',
        is_expanding=True
    )
    print(f"轻质膨胀型防火涂料: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"轻质膨胀型防火涂料测试失败: {e}")

# 测试轻质非膨胀型防火涂料
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='lightweight',
        is_expanding=False
    )
    print(f"轻质非膨胀型防火涂料: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"轻质非膨胀型防火涂料测试失败: {e}")
