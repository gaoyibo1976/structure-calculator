from steel.core.structural_steel_high_temp import get_heat_transfer_parameter

print("测试非轻质防火保护层的综合传热系数计算")
print("=" * 60)

# 测试参数
Tg = 600  # 火灾温度
Ts = 200  # 钢构件温度
F_V = 100  # 截面系数

# 非轻质防火保护层参数
di = 0.02  # 保护层厚度
lam_i = 0.1  # 热传导系数
rho_i = 2000  # 材料密度
c_i = 1000  # 比热容

# 测试非轻质防火保护层
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='non_lightweight',
        rho_i=rho_i, c_i=c_i, F_V=F_V
    )
    print(f"非轻质防火保护层: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"非轻质防火保护层测试失败: {e}")

# 测试轻质防火保护层
try:
    alpha = get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='lightweight'
    )
    print(f"轻质防火保护层: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"轻质防火保护层测试失败: {e}")

# 测试无防火保护
try:
    alpha = get_heat_transfer_parameter(Tg, Ts, None, None)
    print(f"无防火保护: 综合传热系数 α = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"无防火保护测试失败: {e}")

# 测试参数验证
try:
    get_heat_transfer_parameter(
        Tg, Ts, di, lam_i, insulation_type='non_lightweight'
    )  # 缺少rho_i和c_i
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")
