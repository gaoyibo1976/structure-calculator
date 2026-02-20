from steel.core.structural_steel_high_temp import get_insulation_thermal_conductivity

# 测试非轻质防火保护层
try:
    lam_eq = get_insulation_thermal_conductivity(0.02, 0.1, 'non_lightweight')
    print(f"非轻质防火保护层: λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"非轻质防火保护层测试失败: {e}")

# 测试轻质非膨胀型防火保护层
try:
    lam_eq = get_insulation_thermal_conductivity(0.02, 0.1, 'lightweight', False, rho_i=400)
    print(f"轻质非膨胀型防火保护层: λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"轻质非膨胀型防火保护层测试失败: {e}")

# 测试轻质膨胀型防火保护层
try:
    lam_eq = get_insulation_thermal_conductivity(0.02, 0.1, 'lightweight', True, k=10)
    print(f"轻质膨胀型防火保护层: λ_eq = {lam_eq} W/(m·℃)")
except Exception as e:
    print(f"轻质膨胀型防火保护层测试失败: {e}")

# 测试参数验证
try:
    get_insulation_thermal_conductivity(0.02, 0.1, 'lightweight', False)  # 缺少rho_i
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")

try:
    get_insulation_thermal_conductivity(0.02, 0.1, 'lightweight', True)  # 缺少k
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")
