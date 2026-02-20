"""
冷弯薄壁型钢计算函数测试
"""

import sys
import os
import math

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from steel.core.cold_formed_steel_functions import (
    calculate_stiffened_plate_stability_coefficient,
    calculate_partially_stiffened_plate_stability_coefficient,
    calculate_partially_stiffened_plate_moment_of_inertia,
    calculate_distortional_buckling_wavelength,
    calculate_unstiffened_plate_stability_coefficient,
    calculate_plate_group_constraint_coefficient,
    calculate_effective_width_ratio
)


def print_result(result):
    """打印计算结果"""
    print("=" * 80)
    print("GB/T 50018-2025 5.6 受压板件计算")
    print("=" * 80)
    print("输入参数:")
    print("  板件宽度 b =", result['b'], "mm")
    print("  板件厚度 t =", result['t'], "mm")
    print("  最大压应力 sigma_max =", result['sigma_max'], "N/mm²")
    print("  另一边缘应力 sigma_min =", result['sigma_min'], "N/mm²")
    print("  最大压应力 sigma1 =", result['sigma1'], "N/mm²")
    print("  受压板件稳定系数 k =", result['k'])
    print("  板组约束系数 k1 =", result['k1'])
    print("  板件类型 plate_type =", result['plate_type'])
    print("  是否使用简化方法 use_simple =", result['use_simple'])
    print("  板件受压区宽度 bc =", result['bc'], "mm")
    print("=" * 80)
    print("中间计算结果:")
    print("  压应力分布不均匀系数 ψ =", round(result['psi'], 4))
    print("  αₑ =", round(result['alpha_e'], 4))
    print("  ρₑ =", round(result['rho_e'], 4))
    print("  宽厚比 b/t =", round(result['b_t_ratio'], 4))
    print("  临界值1 18αₑρₑ =", round(result['critical1'], 4))
    print("  临界值2 38αₑρₑ =", round(result['critical2'], 4))
    print("=" * 80)
    print("计算情况:", result['case'])
    print("=" * 80)
    print("最终结果:")
    print("  有效宽厚比 bₑ/t =", round(result['be_t_ratio'], 4))
    print("  有效宽度 bₑ =", round(result['be'], 4), "mm")
    print("  有效宽度分布 b_e1 =", round(result['be1'], 4), "mm")
    print("  有效宽度分布 b_e2 =", round(result['be2'], 4), "mm")
    print("=" * 80)


def test_stiffened_plate_stability_coefficient():
    """测试加劲板件稳定系数计算"""
    print("\n" + "=" * 80)
    print("加劲板件稳定系数测试")
    print("=" * 80)
    
    test_cases = [
        (1.0, "均匀受压 (ψ=1.0)"),
        (0.0, "线性分布受压 (ψ=0.0)"),
        (-1.0, "受弯 (ψ=-1.0)"),
        (0.5, "ψ=0.5"),
        (-0.5, "ψ=-0.5"),
    ]
    
    for psi, desc in test_cases:
        k = calculate_stiffened_plate_stability_coefficient(psi)
        print(f"\n{desc}:")
        print(f"  ψ = {round(psi, 4)}")
        print(f"  k = {round(k, 4)}")


def test_example():
    """测试示例"""
    print("\n" + "=" * 80)
    print("测试示例1：加劲板件，均匀受压 (psi=1.0)，精确方法")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=205,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='stiffened',
        use_simple=False
    )
    print_result(result)
    
    print("\n" + "=" * 80)
    print("测试示例2：加劲板件，psi=0.5，精确方法")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=102.5,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='stiffened',
        use_simple=False
    )
    print_result(result)
    
    print("\n" + "=" * 80)
    print("测试示例3：加劲板件，psi=0.0，精确方法")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=0,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='stiffened',
        use_simple=False
    )
    print_result(result)
    
    print("\n" + "=" * 80)
    print("测试示例4：部分加劲板件，psi=1.0，简化方法")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=205,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='partially_stiffened',
        use_simple=False
    )
    print_result(result)
    
    print("\n" + "=" * 80)
    print("测试示例5：非加劲板件，psi=1.0，简化方法")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=205,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='unstiffened',
        use_simple=False
    )
    print_result(result)
    
    print("\n" + "=" * 80)
    print("测试示例6：受弯，一边压应力一边拉应力 (psi=-1.0)")
    print("=" * 80)
    result = calculate_effective_width_ratio(
        b=60,
        t=2.5,
        sigma_max=205,
        sigma_min=-205,
        sigma1=205,
        k=4.0,
        k1=4.0,
        plate_type='stiffened',
        use_simple=False
    )
    print_result(result)


def test_partially_stiffened_plate_helpers():
    """测试部分加劲板件辅助函数"""
    print("\n" + "=" * 80)
    print("部分加劲板件辅助函数测试")
    print("=" * 80)
    
    a = 10.0
    b = 60.0
    h = 100.0
    t = 2.5
    member_length = 1000.0  # 构件计算长度
    
    print(f"\n测试参数:")
    print(f"  a = {a} mm (卷边高度)")
    print(f"  b = {b} mm (板件宽度)")
    print(f"  h = {h} mm (型钢高度)")
    print(f"  t = {t} mm (板件厚度)")
    print(f"  构件计算长度 = {member_length} mm")
    
    I = calculate_partially_stiffened_plate_moment_of_inertia(a, b, t)
    print(f"\n卷边对卷边板件形心轴的惯性矩 I = {round(I, 4)} mm⁴")
    
    psi_values = [1.0, 0.0, -0.5, -1.0]
    for psi in psi_values:
        lambda_d = calculate_distortional_buckling_wavelength(a, b, h, t, psi)
        lambda_n = min(lambda_d, member_length)
        print(f"\npsi = {psi}:")
        print(f"  畸变屈曲半波长 λd = {round(lambda_d, 4)} mm")
        print(f"  lambda_n = min(λd, 构件计算长度) = {round(lambda_n, 4)} mm")


def test_partially_stiffened_plate_stability_coefficient():
    """测试部分加劲板件稳定系数计算"""
    print("\n" + "=" * 80)
    print("部分加劲板件稳定系数测试")
    print("=" * 80)
    
    a = 10.0
    b = 60.0
    h = 100.0
    t = 2.5
    member_length = 1000.0  # 构件计算长度
    
    print(f"\n测试参数:")
    print(f"  a = {a} mm (卷边高度)")
    print(f"  b = {b} mm (板件宽度)")
    print(f"  h = {h} mm (型钢高度)")
    print(f"  t = {t} mm (板件厚度)")
    print(f"  构件计算长度 = {member_length} mm")
    
    psi_values = [1.0, 0.5, 0.0, -0.5, -1.0]
    
    for psi in psi_values:
        print(f"\npsi = {psi}:")
        
        # 计算畸变屈曲半波长
        lambda_d = calculate_distortional_buckling_wavelength(a, b, h, t, psi)
        print(f"  畸变屈曲半波长 λd = {round(lambda_d, 4)} mm")
        
        # 计算 lambda_n = min(lambda_d, 构件计算长度)
        lambda_n = min(lambda_d, member_length)
        print(f"  lambda_n = min(λd, 构件计算长度) = {round(lambda_n, 4)} mm")
        
        # 情况1：最大压应力作用于支承边
        k_support = calculate_partially_stiffened_plate_stability_coefficient(
            psi, a, b, t, lambda_n, case_type='support'
        )
        print(f"  case_type='support' (最大压应力作用于支承边): k = {round(k_support, 4)}")
        
        # 情况2：最大压应力作用于部分加劲边
        k_edge = calculate_partially_stiffened_plate_stability_coefficient(
            psi, a, b, t, lambda_n, case_type='edge'
        )
        print(f"  case_type='edge' (最大压应力作用于部分加劲边): k = {round(k_edge, 4)}")
        
        # 加劲板件对比
        k_stiffened = calculate_stiffened_plate_stability_coefficient(psi)
        print(f"  加劲板件对比: k = {round(k_stiffened, 4)}")


def test_unstiffened_plate_stability_coefficient():
    """测试非加劲板件稳定系数计算"""
    print("\n" + "=" * 80)
    print("非加劲板件稳定系数测试")
    print("=" * 80)
    
    psi_values = [1.0, 0.5, 0.0, -0.2, -0.4, -0.5, -1.0]
    
    for psi in psi_values:
        print(f"\npsi = {psi}:")
        
        # 情况1：最大压应力作用于支承边
        k_support = calculate_unstiffened_plate_stability_coefficient(
            psi, case_type='support'
        )
        print(f"  case_type='support' (最大压应力作用于支承边): k = {round(k_support, 4)}")
        
        # 情况2：最大压应力作用于自由边
        k_free = calculate_unstiffened_plate_stability_coefficient(
            psi, case_type='free'
        )
        print(f"  case_type='free' (最大压应力作用于自由边): k = {round(k_free, 4)}")


def test_plate_group_constraint_coefficient():
    """测试板组约束系数计算"""
    print("\n" + "=" * 80)
    print("板组约束系数测试")
    print("=" * 80)
    
    xi_values = [0.5, 0.8, 1.1, 1.5, 2.0, 3.0, 5.0]
    plate_types = ['stiffened', 'partially_stiffened', 'unstiffened']
    
    for plate_type in plate_types:
        print(f"\n板件类型: {plate_type}")
        print("-" * 60)
        
        for xi in xi_values:
            k1 = calculate_plate_group_constraint_coefficient(
                xi, plate_type=plate_type, one_side_tension=False
            )
            print(f"  xi = {xi}, k1 = {round(k1, 4)}")
    
    # 测试 one_side_tension 情况
    print("\n只有一边有邻接板件且邻接板件受拉:")
    print("-" * 60)
    for plate_type in plate_types:
        k1 = calculate_plate_group_constraint_coefficient(
            xi=1.0, plate_type=plate_type, one_side_tension=True
        )
        print(f"  {plate_type}: k1 = {k1}")
    
    # 测试上限值 k1'
    print("\n上限值 k1' 测试（xi 很小，k1 会超过上限）:")
    print("-" * 60)
    
    xi_small = 0.1  # xi 很小，计算出的 k1 会很大
    for plate_type in plate_types:
        if plate_type == 'stiffened':
            k1_prime = 1.7
        elif plate_type == 'partially_stiffened':
            k1_prime = 2.4
        else:
            k1_prime = 3.0
        
        k1 = calculate_plate_group_constraint_coefficient(
            xi_small, plate_type=plate_type, one_side_tension=False
        )
        print(f"  {plate_type}:")
        print(f"    xi = {xi_small}")
        print(f"    无上限的 k1 = {round(1.0/math.sqrt(xi_small), 4)}")
        print(f"    上限值 k1' = {k1_prime}")
        print(f"    实际 k1 = {k1}")
        print(f"    是否取上限: {'是' if k1 == k1_prime else '否'}")





if __name__ == "__main__":
    test_stiffened_plate_stability_coefficient()
    test_partially_stiffened_plate_helpers()
    test_partially_stiffened_plate_stability_coefficient()
    test_unstiffened_plate_stability_coefficient()
    test_plate_group_constraint_coefficient()
    test_example()
