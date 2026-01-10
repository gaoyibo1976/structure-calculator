"""测试 calc_rect_fc1、calc_rect_fc2 和 calc_rect_fc3 的对比测试"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from concrete.core.beam_rect_fc import calc_rect_fc1
from concrete.core.beam_rect_fc2 import calc_rect_fc2
from concrete.core.beam_rect_fc3 import calc_rect_fc3
from concrete.core.material_params import get_conc_params


def compare_results(fc1_result, fc2_result, fc3_result, test_name, fc_value):
    """对比三个函数的结果"""
    x1, xb1, ξ1, ξb1, Mu1, σs1, σsc1 = fc1_result
    x2, xb2, ξ2, ξb2, Mu2, σs2, σsc2 = fc2_result
    x3, xb3, ξ3, ξb3, Mu3, σs3, σsc3, σc3 = fc3_result  # fc3返回σc
    
    print(f"\n{'='*100}")
    print(f"{test_name}")
    print(f"{'='*100}")
    
    print(f"\n{'参数':<20} {'fc1':<20} {'fc2':<20} {'fc3':<20} {'最大差异':<20}")
    print(f"{'-'*100}")
    
    # 对比各个参数
    params = [
        ('x (mm)', x1, x2, x3),
        ('xb (mm)', xb1, xb2, xb3),
        ('ξ', ξ1, ξ2, ξ3),
        ('ξb', ξb1, ξb2, ξb3),
        ('Mu (kN·m)', Mu1, Mu2, Mu3),
        ('σs (N/mm²)', σs1, σs2, σs3),
        ('σsc (N/mm²)', σsc1, σsc2, σsc3),
        ('σc/fc (N/mm²)', fc_value, fc_value, σc3),  # fc1/fc2输出fc，fc3输出σc
    ]
    
    all_match = True
    for name, val1, val2, val3 in params:
        diff_12 = abs(val1 - val2)
        diff_13 = abs(val1 - val3)
        diff_23 = abs(val2 - val3)
        max_diff = max(diff_12, diff_13, diff_23)
        match = "✓" if max_diff < 0.01 else "✗"
        if max_diff >= 0.01:
            all_match = False
        print(f"{name:<20} {val1:<20.4f} {val2:<20.4f} {val3:<20.4f} {max_diff:<20.4f} {match}")
    
    if all_match:
        print(f"\n✓ 所有参数匹配！")
    else:
        print(f"\n✗ 存在差异！")
    
    return all_match


def main():
    """主测试函数"""
    print("="*100)
    print("抗弯承载力函数对比测试")
    print("测试对象: calc_rect_fc1 vs calc_rect_fc2 vs calc_rect_fc3")
    print("="*100)
    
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
            "name": "测试4: 双筋截面（受拉钢筋=受压钢筋）",
            "params": {
                "b": 250, "h": 500, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 1000, "ast": 35, "Asc": 1000, "asc": 35, "γ": 1.0
            }
        },
                {
            "name": "测试5: 双筋截面（受拉钢筋<受压钢筋）",
            "params": {
                "b": 250, "h": 500, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
                "Ast": 1000, "ast": 35, "Asc": 2000, "asc": 35, "γ": 1.0
            }
        },
        {
            "name": "测试6: 双筋截面（超筋）",
            "params": {
                "b": 300, "h": 600, "fcuk": 30, "fy": "HRB400", "fyc": "HRB400",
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
            
            # 获取fc值
            conc_params = get_conc_params(params["fcuk"])
            fc_value = conc_params["fc"]
            
            # 调用三个函数（使用位置参数以避免 Unicode 字符问题）
            fc1_result = calc_rect_fc1(
                params["b"], params["h"], params["fcuk"], params["fy"], params["fyc"],
                params["Ast"], params["ast"], params["Asc"], params["asc"], params["γ"]
            )
            fc2_result = calc_rect_fc2(
                params["b"], params["h"], params["fcuk"], params["fy"], params["fyc"],
                params["Ast"], params["ast"], params["Asc"], params["asc"], params["γ"]
            )
            fc3_result = calc_rect_fc3(
                params["b"], params["h"], params["fcuk"], params["fy"], params["fyc"],
                params["Ast"], params["ast"], params["Asc"], params["asc"], params["γ"]
            )
            
            # 对比结果
            match = compare_results(fc1_result, fc2_result, fc3_result, name, fc_value)
            results.append((name, match))
            
        except Exception as e:
            print(f"\n✗ {test_case['name']} 测试失败: {e}")
            results.append((test_case['name'], False))
    
    # 汇总结果
    print(f"\n{'='*100}")
    print("测试汇总")
    print(f"{'='*100}")
    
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
