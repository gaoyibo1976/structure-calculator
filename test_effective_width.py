
"""
测试修改后的有效宽度计算函数
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from steel.core.cold_formed_steel_functions import calculate_effective_width_ratio


def test_effective_width():
    """测试不同 psi 值和板件类型的有效宽度计算"""
    print("=" * 80)
    print("测试 GB/T 50018-2025 5.6.8 有效宽度分布")
    print("=" * 80)
    
    # 测试参数
    b = 60.0
    t = 2.5
    sigma_max = 205.0
    sigma1 = 205.0
    k = 4.0
    k1 = 4.0
    
    plate_types = ['stiffened', 'partially_stiffened', 'unstiffened']
    psi_values = [1.0, 0.5, 0.0, -0.5, -1.0]
    
    for plate_type in plate_types:
        print(f"\n\n板件类型: {plate_type}")
        print("-" * 80)
        
        for psi in psi_values:
            sigma_min = sigma_max * psi
            result = calculate_effective_width_ratio(
                b, t, sigma_max, sigma_min, sigma1, k, k1,
                plate_type=plate_type,
                use_simple=False
            )
            
            print(f"\npsi = {psi}:")
            print(f"  be = {round(result['be'], 4)} mm")
            print(f"  be1 = {round(result['be1'], 4)} mm")
            print(f"  be2 = {round(result['be2'], 4)} mm")
            
            # 验证 be1 + be2 = be
            if abs(result['be1'] + result['be2'] - result['be']) > 1e-6:
                print(f"  警告: be1 + be2 = {round(result['be1'] + result['be2'], 4)} ≠ be = {round(result['be'], 4)}")


if __name__ == "__main__":
    test_effective_width()
