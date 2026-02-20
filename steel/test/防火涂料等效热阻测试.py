"""
防火涂料计算测试模块

本模块测试防火涂料相关计算函数的正确性，包括：
1. 膨胀型防火涂料的等效热阻计算
2. 非膨胀型防火涂料的等效热阻计算

公式来源: GB 51249-2017《建筑钢结构防火技术规范》
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import (
    get_expanding_coating_equivalent_thermal_resistance,
    get_non_expanding_coating_equivalent_thermal_resistance
)


def test_expanding_coating_basic():
    """
    测试膨胀型防火涂料在不同工况下的等效热阻计算
    """
    print("\n" + "=" * 70)
    print("测试1: 膨胀型防火涂料等效热阻计算")
    print("说明: 测试不同临界温度、耐火时间、截面系数对等效热阻的影响")
    print("=" * 70)
    
    test_cases = [
        {"name": "标准工况", "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "高临界温度(600℃)", "Td": 600, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "低临界温度(400℃)", "Td": 400, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "长耐火时间(2小时)", "Td": 500, "Ts0": 20, "tm": 7200, "Fi_V": 100},
        {"name": "短耐火时间(0.5小时)", "Td": 500, "Ts0": 20, "tm": 1800, "Fi_V": 100},
        {"name": "大截面系数(200m⁻¹)", "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 200},
        {"name": "小截面系数(50m⁻¹)", "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 50}
    ]
    
    for i, case in enumerate(test_cases, 1):
        try:
            Ri = get_expanding_coating_equivalent_thermal_resistance(
                case["Td"], case["Ts0"], case["tm"], case["Fi_V"]
            )
            print(f"\n{i}. {case['name']}:")
            print(f"   临界温度 Td = {case['Td']}℃")
            print(f"   初始温度 Ts0 = {case['Ts0']}℃")
            print(f"   耐火时间 tm = {case['tm']}s ({case['tm']/60:.0f}min)")
            print(f"   截面系数 Fi/V = {case['Fi_V']}m⁻¹")
            print(f"   等效热阻 Ri = {Ri:.6f} m·℃/W")
        except Exception as e:
            print(f"\n{i}. {case['name']}: ❌ 测试失败 - {e}")


def test_expanding_coating_by_fire_resistance_limit():
    """
    测试不同耐火极限下膨胀型防火涂料的等效热阻计算
    """
    print("\n" + "=" * 70)
    print("测试2: 不同耐火极限下膨胀型防火涂料等效热阻计算")
    print("说明: 测试耐火时间从0.5小时到4.0小时对等效热阻的影响")
    print("=" * 70)
    
    Td = 658
    Ts0 = 20
    Fi_V = 133.85
    
    print(f"\n固定参数:")
    print(f"   临界温度 Td = {Td}℃")
    print(f"   初始温度 Ts0 = {Ts0}℃")
    print(f"   截面系数 Fi/V = {Fi_V}m⁻¹")
    
    print(f"\n不同耐火极限下的等效热阻:")
    
    fire_resistance_limits = [
        {"name": "0.5小时", "tm": 1800},
        {"name": "1.0小时", "tm": 3600},
        {"name": "1.5小时", "tm": 5400},
        {"name": "2.0小时", "tm": 7200},
        {"name": "2.5小时", "tm": 9000},
        {"name": "3.0小时", "tm": 10800},
        {"name": "3.5小时", "tm": 12600},
        {"name": "4.0小时", "tm": 14400}
    ]
    
    for i, case in enumerate(fire_resistance_limits, 1):
        try:
            Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, case["tm"], Fi_V)
            print(f"\n{i}. {case['name']}（{case['tm']}s）:")
            print(f"   等效热阻 Ri = {Ri:.6f} m·℃/W")
        except Exception as e:
            print(f"\n{i}. {case['name']}: ❌ 测试失败 - {e}")


def test_non_expanding_coating_basic():
    """
    测试非膨胀型防火涂料在不同工况下的等效热阻计算
    """
    print("\n" + "=" * 70)
    print("测试3: 非膨胀型防火涂料等效热阻计算")
    print("说明: 测试不同涂料厚度、临界温度、耐火时间、截面系数对等效热阻的影响")
    print("=" * 70)
    
    test_cases = [
        {"name": "标准工况(10mm)", "di": 0.01, "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "厚涂料层(20mm)", "di": 0.02, "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "薄涂料层(5mm)", "di": 0.005, "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "高临界温度(600℃)", "di": 0.01, "Td": 600, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "低临界温度(400℃)", "di": 0.01, "Td": 400, "Ts0": 20, "tm": 3600, "Fi_V": 100},
        {"name": "长耐火时间(2小时)", "di": 0.01, "Td": 500, "Ts0": 20, "tm": 7200, "Fi_V": 100},
        {"name": "大截面系数(200m⁻¹)", "di": 0.01, "Td": 500, "Ts0": 20, "tm": 3600, "Fi_V": 200}
    ]
    
    for i, case in enumerate(test_cases, 1):
        try:
            Ri = get_non_expanding_coating_equivalent_thermal_resistance(
                case["di"], case["Td"], case["Ts0"], case["tm"], case["Fi_V"]
            )
            print(f"\n{i}. {case['name']}:")
            print(f"   涂料厚度 di = {case['di']*1000:.1f}mm")
            print(f"   临界温度 Td = {case['Td']}℃")
            print(f"   初始温度 Ts0 = {case['Ts0']}℃")
            print(f"   耐火时间 tm = {case['tm']}s ({case['tm']/60:.0f}min)")
            print(f"   截面系数 Fi/V = {case['Fi_V']}m⁻¹")
            print(f"   等效热阻 Ri = {Ri:.6f} m·℃/W")
        except Exception as e:
            print(f"\n{i}. {case['name']}: ❌ 测试失败 - {e}")


def run_all_tests():
    """
    运行所有测试
    """
    print("\n" + "=" * 70)
    print("防火涂料计算测试")
    print("公式来源: GB 51249-2017《建筑钢结构防火技术规范》")
    print("=" * 70)
    
    test_expanding_coating_basic()
    test_expanding_coating_by_fire_resistance_limit()
    test_non_expanding_coating_basic()
    
    print("\n" + "=" * 70)
    print("所有测试完成")
    print("=" * 70)


def show_menu():
    """
    显示测试菜单
    """
    print("\n" + "=" * 70)
    print("防火涂料等效热阻计算测试菜单")
    print("公式来源: GB 51249-2017《建筑钢结构防火技术规范》")
    print("=" * 70)
    print("\n请选择要运行的测试:")
    print("  0. 运行所有测试")
    print("  1. 膨胀型防火涂料等效热阻计算（不同工况）")
    print("  2. 膨胀型防火涂料等效热阻计算（不同耐火极限）")
    print("  3. 非膨胀型防火涂料等效热阻计算（不同工况）")
    print("  q. 退出")
    print("=" * 70)


if __name__ == "__main__":
    test_functions = {
        "0": run_all_tests,
        "1": test_expanding_coating_basic,
        "2": test_expanding_coating_by_fire_resistance_limit,
        "3": test_non_expanding_coating_basic
    }
    
    show_menu()
    
    while True:
        choice = input("\n请输入选项 (0-4, q退出): ").strip()
        
        if choice.lower() == "q":
            print("\n退出测试程序。")
            break
        
        if choice in test_functions:
            test_functions[choice]()
            print("\n" + "=" * 70)
            print("测试完成")
            print("=" * 70)
            
            another = input("\n是否继续测试？(y/n): ").strip().lower()
            if another != "y":
                print("\n退出测试程序。")
                break
            show_menu()
        else:
            print("\n无效选项，请重新输入。")
