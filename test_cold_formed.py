from steel.core.cold_formed_steel_functions import calculate_partially_stiffened_plate_stability_coefficient

# 测试函数
result = calculate_partially_stiffened_plate_stability_coefficient(
    psi=0.5,      # 压应力分布不均匀系数
    a=15,         # 卷边高度 (mm)
    b=50,         # 带卷边板件宽度 (mm)
    t=2.0,        # 板件厚度 (mm)
    L0=2000,      # 构件计算长度 (mm)
    case_type='support'  # 情况类型
)

print(f"部分加劲板件稳定系数 k = {result:.4f}")
