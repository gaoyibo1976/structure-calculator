from steel.core.structural_steel_high_temp import get_heat_transfer_parameter

print("测试Tg=Ts时的错误处理")
print("=" * 50)

try:
    # 测试Tg=Ts的情况
    get_heat_transfer_parameter(500, 500, None, None)
    print("❌ 错误：应该抛出异常")
except ValueError as e:
    print(f"✅ 正确：{e}")

print("\n测试Tg≠Ts的情况")
try:
    # 测试正常情况
    alpha = get_heat_transfer_parameter(600, 200, None, None)
    print(f"✅ 正常：综合传热系数 = {alpha:.2f} W/(m²·℃)")
except Exception as e:
    print(f"❌ 错误：{e}")
