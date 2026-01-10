"""测试 calc_rect_fc1 和 calc_rect_fc2 的对比测试"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from concrete.core.beam_rect_fc import calc_rect_fc1
from concrete.core.beam_rect_fc2 import calc_rect_fc2


def compare_results(fc1_result, fc2_result, test_name):
    """对比两个函数的结果"""
    x1, xb1, ξ1, ξb1, Mu1, σs1, σsc1 = fc1_result
    x2, xb2, ξ2, ξb2, Mu2, σs2, σsc2 = fc2_result
    
    print(f"\n{'='*80}")
    print(f"{test_name}")
    print(f"{'='*80}")
    
    print(f"\n{'参数':<20} {'calc_rect_fc1':<20} {'calc_rect_fc2':<20} {'差异':<20}")
    print(f"{'-'*80}")
    
    # 对比各个参数
    params = [
        ('x (mm)', x1, x2),
        ('xb (mm)', xb1, xb2),
        ('ξ', ξ1, ξ2),
        ('ξb', ξb1, ξb2),
        ('Mu (kN·m)', Mu1, Mu2),
        ('σs (N/mm²)', σs1, σs2),
        ('σsc (N/mm²)', σsc1, σsc2),
    ]
    
    all_match = True
    for name, val1, val2 in params:
        diff = abs(val1 - val2)
        match = "✓" if diff < 0.01 else "✗"
        if diff >= 0.01:
            all_match = False
        print(f"{name:<20} {val1:<20.4f} {val2:<20.4f} {diff:<20.4f} {match}")
    
    if all_match:
        print(f"\n✓ 所有参数匹配！")
    else:
        print(f"\n✗ 存在差异！")
    
    return all_match


def main():
    """主测试函数"""
    print("="*80)
    print("抗弯承载力函数对比测试")
    print("测试对象: calc_rect_fc1 vs calc_rect_fc2")
    print("="*80)
    
    # 准备5个截面数据
    test_cases = [
        {
            "name": "测试1: 适筋截面（单筋）",
            "params": {
                "b": 250, "h": 500, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 2000, "ast": 35, "Asc": 0, "asc": 35, "γ": 1.0
            }
        },
        {
            "name": "测试2: 超筋截面（单筋）",
            "params": {
                "b": 250, "h": 500, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 5000, "ast": 35, "Asc": 0, "asc": 35, "γ": 1.0
            }
        },
        {
            "name": "测试3: 双筋截面（适筋）",
            "params": {
                "b": 300, "h": 600, "fcuk": 35, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 4000, "ast": 40, "Asc": 2000, "asc": 40, "γ": 1.0
            }
        },
        {
            "name": "测试4: 少筋截面",
            "params": {
                "b": 250, "h": 500, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 500, "ast": 35, "Asc": 0, "asc": 35, "γ": 1.0
            }
        },
        {
            "name": "测试5: 双筋截面（超筋）",
            "params": {
                "b": 300, "h": 600, "fcuk": 40, "fy": "HRB500", "fyc": "HRB500",
                "Ast": 6000, "ast": 40, "Asc": 3000, "asc": 40, "γ": 1.0
            }
        }
    ]
    
    # 执行测试
    results = []
    for i, test_case in enumerate(test_cases, 1):
        try:
            params = test_case["params"]
            name = test_case["name"]
            
            # 调用两个函数（使用位置参数以避免 Unicode 字符问题）
            fc1_result = calc_rect_fc1(
                params["b"], params["h"], params["fcuk"], params["fy"], params["fyc"],
                params["Ast"], params["ast"], params["Asc"], params["asc"], params["γ"]
            )
            fc2_result = calc_rect_fc2(
                params["b"], params["h"], params["fcuk"], params["fy"], params["fyc"],
                params["Ast"], params["ast"], params["Asc"], params["asc"], params["γ"]
            )
            
            # 对比结果
            match = compare_results(fc1_result, fc2_result, name)
            results.append((name, match))
            
        except Exception as e:
            print(f"\n✗ {test_case['name']} 测试失败: {e}")
            results.append((test_case['name'], False))
    
    # 汇总结果
    print(f"\n{'='*80}")
    print("测试汇总")
    print(f"{'='*80}")
    
    passed = sum(1 for _, match in results if match)
    total = len(results)
    
    for name, match in results:
        status = "✓ 通过" if match else "✗ 失败"
        print(f"{name:<40} {status}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n✓ 所有测试通过！")
    else:
        print(f"\n✗ {total - passed} 个测试失败！")


if __name__ == "__main__":
    main()
