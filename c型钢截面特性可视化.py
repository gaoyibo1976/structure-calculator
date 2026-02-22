"""
C型钢截面特性可视化模块

功能：
1. 输出C型钢函数的所有返回值
2. 绘制用户定义的截面图形
3. 输出库函数返回的所有能绘制的计算结果图形
"""
import sys
import os
import numpy as np
from typing import Dict, Optional

# 设置matplotlib中文字体，解决中文字体警告问题
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']

test_dir = os.path.dirname(__file__)
project_root = os.path.dirname(os.path.dirname(test_dir)) if not os.path.basename(test_dir) == '结构计算程序' else test_dir
sys.path.insert(0, project_root)

try:
    from steel.core.inward_lipped_channel import inward_lipped_channel_section
    from sectionproperties.analysis import Section
    _SP = True
except ImportError:
    _SP = False
    print("需要 sectionproperties，请运行: pip install sectionproperties")
    sys.exit(1)


def print_all_return_values(result: Dict, unit: str = "cm") -> None:
    """
    输出C型钢函数的所有返回值

    参数：
        result: inward_lipped_channel_section() 返回的字典
        unit: 单位，支持 "mm" 或 "cm"，默认 "cm"
    """
    print("=" * 100)
    print("C型钢截面特性 - 所有返回值")
    print("=" * 100)
    print()

    # 单位换算
    if unit == "cm":
        L = 10.0  # 长度系数 mm → cm
        A = 100.0  # 面积系数 mm² → cm²
        I = 10000.0  # 惯性矩系数 mm⁴ → cm⁴
        W = 1000.0  # 截面模量系数 mm³ → cm³
        u = "cm"
    else:
        L = 1.0
        A = 1.0
        I = 1.0
        W = 1.0
        u = "mm"

    # 基本几何参数
    print("【基本几何参数】")
    for key in ["h", "b", "a", "t", "r_out"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/L:.2f} {u}")
    print()

    # 面积和密度
    print("【面积和密度】")
    if "A" in result and result["A"] is not None:
        print(f"  A = {result['A']/A:.4f} {u}²")
    if "q" in result and result["q"] is not None:
        print(f"  q = {result['q']:.4f} kg/m")
    if "F_V" in result and result["F_V"] is not None:
        print(f"  F_V = {result['F_V']:.3f} m⁻¹")
    print()

    # 形心坐标
    print("【形心坐标】")
    for key in ["xc", "yc", "z0", "d"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/L:.4f} {u}")
    print()

    # 剪心坐标
    print("【剪心坐标】")
    for key in ["x1_se", "y2_se", "e0"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/L:.4f} {u}")
    print()

    # 惯性矩和回转半径
    print("【惯性矩和回转半径】")
    for key in ["Ix", "Iy", "Iy1"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/I:.4f} {u}⁴")
    for key in ["ix", "iy"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/L:.4f} {u}")
    print()

    # 弹性截面模量
    print("【弹性截面模量】")
    for key in ["Wx", "Wymin", "Wymax"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/W:.4f} {u}³")
    print()

    # 塑性截面模量
    print("【塑性截面模量】")
    for key in ["Zx", "Zy"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/W:.4f} {u}³")
    print()

    # 静矩
    print("【静矩】")
    for key in ["Sx", "Sy"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/W:.4f} {u}³")
    print()

    # 扭转特性
    print("【扭转特性】")
    if "It" in result and result["It"] is not None:
        print(f"  It = {result['It']/I:.6f} {u}⁴")
    if "Iw" in result and result["Iw"] is not None:
        print(f"  Iw = {result['Iw']/(I*A):.4f} {u}⁶")
    if "Uy" in result and result["Uy"] is not None:
        print(f"  Uy = {result['Uy']/(I*L):.4f} {u}⁵")
    if "k" in result and result["k"] is not None:
        print(f"  k = {result['k']:.6f} cm⁻¹")
    print()

    # 翘曲截面模量
    print("【翘曲截面模量】")
    for key in ["Ww1", "Ww2"]:
        if key in result and result[key] is not None:
            print(f"  {key} = {result[key]/I:.4f} {u}⁴")
    print()

    print("=" * 100)


def plot_section_and_results(
    h: float,
    b: float,
    a: float,
    t: float,
    r_out: Optional[float] = None,
    unit: str = "cm"
) -> None:
    """
    绘制用户定义的截面图形和库函数返回的所有能绘制的计算结果图形

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        a: 卷边长度，单位：mm
        t: 壁厚，单位：mm
        r_out: 外圆角半径，单位：mm，默认 2.5*t
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
    """
    print("=" * 100)
    print("C型钢截面特性 - 图形可视化")
    print("=" * 100)
    print()
    print(f"截面参数: h={h:.1f}mm, b={b:.1f}mm, a={a:.1f}mm, t={t:.1f}mm, r_out={r_out if r_out else 2.5*t:.1f}mm")
    print()

    # 计算截面特性
    result = inward_lipped_channel_section(h, b, a, t, r_out=r_out)

    # 输出所有返回值
    print_all_return_values(result, unit=unit)

    # 检查是否有 section 对象用于绘图
    if "section" in result and result["section"] is not None:
        sec = result["section"]

        print()
        print("【绘制图形】")
        print()
        
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei']

        # 1. 绘制截面网格
        print("1. 绘制截面网格...")
        try:
            sec.plot_mesh(title="C型钢截面网格")
            print("   ✓ 截面网格已绘制")
        except Exception as e:
            print(f"   ✗ 绘制截面网格失败: {e}")
        print()

        # 2. 绘制几何特性（形心、剪心等）
        print("2. 绘制几何特性...")
        try:
            sec.plot_centroids(title="C型钢形心")
            print("   ✓ 形心已绘制")
        except Exception as e:
            print(f"   ✗ 绘制形心失败: {e}")
        print()

        # 3. 绘制翘曲函数
        print("3. 绘制翘曲函数...")
        try:
            sec.plot_warping_function(title="C型钢翘曲函数")
            print("   ✓ 翘曲函数已绘制")
        except Exception as e:
            print(f"   ✗ 绘制翘曲函数失败: {e}")
        print()

    print("=" * 100)


def main():
    """
    主函数：示例用法
    """
    print("=" * 100)
    print("C型钢截面特性可视化模块")
    print("=" * 100)
    print()
    print("示例1：输出所有返回值")
    print("-" * 100)

    # 示例1：输出所有返回值
    result = inward_lipped_channel_section(200, 70, 20, 2.5)
    print_all_return_values(result, unit="cm")

    print()
    print("=" * 100)
    print("示例2：绘制图形和输出所有计算结果")
    print("=" * 100)

    # 示例2：绘制图形
    plot_section_and_results(200, 70, 20, 2.5, unit="cm")


if __name__ == "__main__":
    main()
