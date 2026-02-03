from steel.core.structural_steel_high_temp import get_heat_transfer_parameter

# 测试无防火保护情况
try:
    alpha = get_heat_transfer_parameter(Tg=500, Ts=20, di=None, lam_i=None, emissivity_type=3)
    print(f"无防火保护: 综合传热系数 α = {alpha} W/(m²·℃)")
except Exception as e:
    print(f"无防火保护测试失败: {e}")

# 测试非轻质防火保护层
try:
    lam_eq = get_heat_transfer_parameter(di=0.02, lam_i=0.1, insulation_type='non_lightweight')
    print(f"非轻质防火保护层: 等效热传导系数 λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"非轻质防火保护层测试失败: {e}")

# 测试轻质非膨胀型防火保护层
try:
    lam_eq = get_heat_transfer_parameter(di=0.02, lam_i=0.1, insulation_type='lightweight', is_expanding=False, rho_i=400)
    print(f"轻质非膨胀型防火保护层: 等效热传导系数 λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"轻质非膨胀型防火保护层测试失败: {e}")

# 测试轻质膨胀型防火保护层
try:
    lam_eq = get_heat_transfer_parameter(di=0.02, lam_i=0.1, insulation_type='lightweight', is_expanding=True, k=10)
    print(f"轻质膨胀型防火保护层: 等效热传导系数 λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"轻质膨胀型防火保护层测试失败: {e}")

# 测试参数验证
try:
    get_heat_transfer_parameter(Tg=500, di=None, lam_i=None)  # 缺少Ts
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")

try:
    get_heat_transfer_parameter(di=0.02)  # 缺少lam_i
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")
