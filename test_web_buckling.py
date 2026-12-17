#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试腹板屈曲范围计算函数
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append('.')

from steel.core.c_section_stress import calculate_web_buckling_range

if __name__ == "__main__":
    # 测试用例：计算腹板屈曲范围
    print("测试用例：计算腹板屈曲范围")
    print("=" * 80)
    
    # 截面参数
    h = 300         # 截面高度 (mm) - 增大截面高度
    b = 70          # 翼缘宽度 (mm)
    a = 20          # 卷边长度 (mm)
    t = 1.5         # 壁厚 (mm) - 减小壁厚
    
    # 测试场景1：sigma_min为负（部分受拉）
    print("测试场景1：sigma_min为负（部分受拉）")
    print("-" * 60)
    test_sigma_max = 100.0  # MPa
    test_sigma_min = -50.0  # MPa
    
    # 假设左上角和右上角的应力
    test_sigma_LU = 80.0   # MPa
    test_sigma_RU = 60.0   # MPa
    
    # 计算腹板屈曲范围
    buckling_range = calculate_web_buckling_range(
        sigma_min=test_sigma_min,
        sigma_max=test_sigma_max,
        h=h,
        b=b,
        a=a,
        t=t,
        sigma_LU=test_sigma_LU,
        sigma_RU=test_sigma_RU
    )
    
    # 打印结果
    print(f"输入参数：")
    print(f"sigma_max: {test_sigma_max:.2f} MPa")
    print(f"sigma_min: {test_sigma_min:.2f} MPa")
    print(f"截面高度 h: {h:.2f} mm")
    print(f"翼缘宽度 b: {b:.2f} mm")
    print(f"卷边长度 a: {a:.2f} mm")
    print(f"壁厚 t: {t:.2f} mm")
    print("\n计算结果：")
    print(f"上边缘有效宽度 be1: {buckling_range['be1']:.2f} mm")
    print(f"下边缘有效宽度 be2: {buckling_range['be2']:.2f} mm")
    print(f"中和轴位置: {buckling_range['neutral_axis']:.2f} mm (从顶部算起)")
    print(f"洞口顶部坐标: {buckling_range['hole_top']:.2f} mm")
    print(f"洞口底部坐标: {buckling_range['hole_bottom']:.2f} mm")
    print(f"洞口高度: {buckling_range['hole_height']:.2f} mm")
    
    # 测试场景2：sigma_min为正（全部受压）
    print("\n测试场景2：sigma_min为正（全部受压）")
    print("-" * 60)
    test_sigma_max = 100.0  # MPa
    test_sigma_min = 30.0   # MPa
    
    # 假设左上角和右上角的应力
    test_sigma_LU2 = 90.0   # MPa
    test_sigma_RU2 = 70.0   # MPa
    
    # 计算腹板屈曲范围
    buckling_range2 = calculate_web_buckling_range(
        sigma_min=test_sigma_min,
        sigma_max=test_sigma_max,
        h=h,
        b=b,
        a=a,
        t=t,
        sigma_LU=test_sigma_LU2,
        sigma_RU=test_sigma_RU2
    )
    
    # 打印结果
    print(f"输入参数：")
    print(f"sigma_max: {test_sigma_max:.2f} MPa")
    print(f"sigma_min: {test_sigma_min:.2f} MPa")
    print(f"截面高度 h: {h:.2f} mm")
    print(f"翼缘宽度 b: {b:.2f} mm")
    print(f"卷边长度 a: {a:.2f} mm")
    print(f"壁厚 t: {t:.2f} mm")
    print("\n计算结果：")
    print(f"上边缘有效宽度 be1: {buckling_range2['be1']:.2f} mm")
    print(f"下边缘有效宽度 be2: {buckling_range2['be2']:.2f} mm")
    print(f"中和轴位置: {buckling_range2['neutral_axis']:.2f} mm (从顶部算起)")
    print(f"洞口顶部坐标: {buckling_range2['hole_top']:.2f} mm")
    print(f"洞口底部坐标: {buckling_range2['hole_bottom']:.2f} mm")
    print(f"洞口高度: {buckling_range2['hole_height']:.2f} mm")
    
    print("\n" + "=" * 80)
    print("测试完成")
