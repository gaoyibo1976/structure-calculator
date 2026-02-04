"""
防火涂料计算测试模块

本模块测试防火涂料相关计算函数的正确性，包括：
1. 膨胀型防火涂料的等效热阻计算
2. 非膨胀型防火涂料的厚度计算
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_expanding_coating_equivalent_thermal_resistance, get_non_expanding_coating_equivalent_thermal_resistance

def test_expanding_coating_equivalent_thermal_resistance():
    """
    测试膨胀型防火涂料的等效热阻计算
    """
    print("\n=== 测试膨胀型防火涂料的等效热阻计算 ===")
    
    # 测试用例1：基本参数
    Td = 500  # 临界温度，单位：℃
    Ts0 = 20  # 初始温度，单位：℃
    t = 60  # 火灾持续时间，单位：min
    F_V = 100  # 截面系数，单位：m^-1
    
    Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, t, F_V)
    print(f"测试用例1 - 临界温度: {Td}℃, 初始温度: {Ts0}℃, 火灾持续时间: {t}min, 截面系数: {F_V}m^-1")
    print(f"等效热阻: {Ri:.6f} m·℃/W")
    
    # 测试用例2：不同临界温度
    Td = 400  # 临界温度，单位：℃
    Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, t, F_V)
    print(f"\n测试用例2 - 临界温度: {Td}℃, 初始温度: {Ts0}℃, 火灾持续时间: {t}min, 截面系数: {F_V}m^-1")
    print(f"等效热阻: {Ri:.6f} m·℃/W")
    
    # 测试用例3：不同火灾持续时间
    Td = 500  # 临界温度，单位：℃
    t = 30  # 火灾持续时间，单位：min
    Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, t, F_V)
    print(f"\n测试用例3 - 临界温度: {Td}℃, 初始温度: {Ts0}℃, 火灾持续时间: {t}min, 截面系数: {F_V}m^-1")
    print(f"等效热阻: {Ri:.6f} m·℃/W")

def test_non_expanding_coating_equivalent_thermal_resistance():
    """
    测试非膨胀型防火涂料的等效热阻计算
    """
    print("\n=== 测试非膨胀型防火涂料的等效热阻计算 ===")
    
    # 测试用例1：基本参数
    di = 0.01  # 涂料厚度，单位：m
    Ts = 500  # 钢构件温度，单位：℃
    Ts0 = 20  # 钢构件初始温度，单位：℃
    t0 = 60  # 火灾持续时间，单位：min
    F_V = 100  # 截面系数，单位：m^-1
    
    Ri = get_non_expanding_coating_equivalent_thermal_resistance(di, Ts, Ts0, t0, F_V)
    print(f"测试用例1 - 涂料厚度: {di}m, 钢构件温度: {Ts}℃, 火灾持续时间: {t0}min, 截面系数: {F_V}m^-1")
    print(f"非膨胀型涂料等效热阻: {Ri:.6f} m·℃/W")
    
    # 测试用例2：不同涂料厚度
    di = 0.02  # 涂料厚度，单位：m
    Ri = get_non_expanding_coating_equivalent_thermal_resistance(di, Ts, Ts0, t0, F_V)
    print(f"\n测试用例2 - 涂料厚度: {di}m, 钢构件温度: {Ts}℃, 火灾持续时间: {t0}min, 截面系数: {F_V}m^-1")
    print(f"非膨胀型涂料等效热阻: {Ri:.6f} m·℃/W")
    
    # 测试用例3：不同火灾持续时间
    di = 0.01  # 涂料厚度，单位：m
    t0 = 30  # 火灾持续时间，单位：min
    Ri = get_non_expanding_coating_equivalent_thermal_resistance(di, Ts, Ts0, t0, F_V)
    print(f"\n测试用例3 - 涂料厚度: {di}m, 钢构件温度: {Ts}℃, 火灾持续时间: {t0}min, 截面系数: {F_V}m^-1")
    print(f"非膨胀型涂料等效热阻: {Ri:.6f} m·℃/W")



if __name__ == "__main__":
    test_expanding_coating_equivalent_thermal_resistance()
    test_non_expanding_coating_equivalent_thermal_resistance()
