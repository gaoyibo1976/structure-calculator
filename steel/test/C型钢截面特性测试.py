#!/usr/bin/env python3
"""
对比两种方法计算冷弯内卷边槽钢的截面特性：
1. sectionproperties库（外圆角半径3.0t）
2. GBT 50018-2025标准数据

按 sectionproperties 文档 Geometric Analysis 的流程：
  几何 → create_mesh(mesh_sizes=0) → Section() → calculate_geometric_properties()
  → 截面特性调用与输出；本测试用截面特性数据库对输出结果进行校核。
"""

import sys
import os

# 确保能正确导入
test_dir = os.path.dirname(__file__)
project_root = os.path.dirname(os.path.dirname(test_dir))
sys.path.insert(0, project_root)

from steel.core.steel_section_properties import inward_lipped_channel_section
from steel.data.inward_lipped_channel_data import GBT50018_INWARD_LIPPED_CHANNEL_DATA


def run_geometric_analysis_display(h, b, a, t, section_name, r_out=None):
    """
    按文档方式完成向内卷边 C 型钢的截面特性调用与输出。
    流程：几何 → 网格(mesh_sizes=0) → Section → calculate_geometric_properties → display_results。
    """
    if r_out is None:
        r_out = 3.0 * t
    props = inward_lipped_channel_section(h, b, a, t, r_out=r_out)
    sec = props["section"]
    print("\n" + "=" * 70)
    print(f"Section properties 原生输出 — {section_name}")
    print("(Geometric Analysis 流程: geom → mesh → Section → calculate_geometric_properties)")
    print("=" * 70)
    sec.display_results(fmt=".2f")  # 使用 sectionproperties 库原生方法显示所有截面特性
    print("=" * 70)


def compare_section(h, b, a, t, gbt50018_key, section_name):
    """对比两种方法计算单个截面的截面特性（表格形式）"""
    
    print("\n" + "=" * 100)
    print(f"【{section_name}】")
    print("=" * 100)
    r_out = 3.0 * t
    print(f"截面参数: h={h}mm, b={b}mm, a={a}mm, t={t}mm, r_out={r_out:.1f}mm (外圆角半径3.0t)")
    print("-" * 100)
    print(f"{'截面特性':<30} {'sectionproperties':>15} {'GBT 50018-2025':>15} {'差异(%)':>10}")
    print("-" * 100)
    
    # 1. sectionproperties库
    props_sp = inward_lipped_channel_section(h, b, a, t, r_out=r_out)
    
    # 2. GBT 50018-2025标准数据
    props_gbt = GBT50018_INWARD_LIPPED_CHANNEL_DATA.get(gbt50018_key)
    
    # 定义所有需要对比的特性
    properties = [
        # 名称, 单位, sp键名, gbt键名, gbt单位转换系数
        ('截面面积 A', 'cm²', 'A', 'A', 0.01),
        ('线密度 q', 'kg/m', 'q', 'q', 1.0),
        ('形心坐标 xc', 'cm', 'xc', None, 0.1),
        ('形心坐标 yc', 'cm', 'yc', None, 0.1),
        ('形心至腹板边缘 z0', 'cm', 'z0', 'x0', 0.1),
        ('绕x轴惯性矩 Ix', 'cm⁴', 'Ix', 'Ix', 0.0001),
        ('绕x轴回转半径 ix', 'cm', 'ix', 'ix', 0.1),
        ('绕x轴截面模量 Wx', 'cm³', 'Wx', 'Wx', 0.001),
        ('绕y轴惯性矩 Iy', 'cm⁴', 'Iy', 'Iy', 0.0001),
        ('绕y轴回转半径 iy', 'cm', 'iy', 'iy', 0.1),
        ('绕y轴最大截面模量 Wymax', 'cm³', 'Wymax', 'Wymax', 0.001),
        ('绕y轴最小截面模量 Wymin', 'cm³', 'Wymin', 'Wymin', 0.001),
    ]
    
    # 只有当gbt数据中有这些特性时才添加
    if 'Iy1' in props_gbt:
        properties.append(('对平行y轴惯性矩 Iy1', 'cm⁴', 'Iy1', 'Iy1', 0.0001))
    if 'e0' in props_gbt:
        properties.append(('剪心坐标 e0', 'cm', 'e0', 'e0', 0.1))
    if 'It' in props_gbt:
        properties.append(('圣维南扭转常数 It', 'cm⁴', 'It', 'It', 0.0001))
    if 'Iw' in props_gbt:
        properties.append(('扇性惯性矩 Iw', 'cm⁶', 'Iw', 'Iw', 1e-06))
    if 'k' in props_gbt:
        properties.append(('扭转系数 k', '-', 'k', 'k', 1.0))
    if 'Ww1' in props_gbt:
        properties.append(('扇性截面模量 Ww1', 'cm⁴', 'Ww1', 'Ww1', 0.0001))
    if 'Ww2' in props_gbt:
        properties.append(('扇性截面模量 Ww2', 'cm⁴', 'Ww2', 'Ww2', 0.0001))
    
    # 打印每行数据
    for prop_name, unit, sp_key, gbt_key, conv_factor in properties:
        # 获取 sp 值（可能为 None，如 k/Ww1/Ww2 库不提供）并转换到输出单位
        raw_sp = props_sp.get(sp_key)
        if raw_sp is None:
            val_sp_str = '-'
            val_sp = None
        else:
            val_sp = raw_sp * conv_factor if conv_factor != 1.0 else raw_sp
            val_sp_str = f'{val_sp:.4f}'

        # 获取 gbt 值
        val_gbt = props_gbt.get(gbt_key)

        if val_gbt is None:
            diff_str = '-'
            val_gbt_str = '-'
        else:
            val_gbt_str = f'{val_gbt:.4f}'
            if val_sp is None:
                diff_str = '-'
            elif val_sp != 0:
                diff = ((val_gbt - val_sp) / val_sp) * 100
                diff_str = f'{diff:+.2f}'
            else:
                diff_str = 'N/A'

        full_name = f'{prop_name} ({unit})'
        print(f'{full_name:<30} {val_sp_str:>15} {val_gbt_str:>15} {diff_str:>10}')
    
    print("=" * 100)


def compare_all_methods():
    """对比两种方法计算单个截面的截面特性：C200×70×20×2.5"""
    
    print("\n" + "=" * 100)
    print("冷弯内卷边槽钢截面特性对比")
    print("方法1: sectionproperties库（外圆角半径3.0t）")
    print("方法2: GBT 50018-2025标准数据")
    print("=" * 100)

    # 只对比 C200×70×20×2.5
    target_section = "C200×70×20×2.5"
    
    if target_section not in GBT50018_INWARD_LIPPED_CHANNEL_DATA:
        print(f"错误：未找到截面 {target_section}")
        return
    
    data = GBT50018_INWARD_LIPPED_CHANNEL_DATA[target_section]
    
    # 按文档方式输出 sectionproperties 的 display_results
    run_geometric_analysis_display(
        data["h"], data["b"], data["a"], data["t"],
        target_section,
        r_out=3.0 * data["t"],
    )
    
    # 对比这个截面
    compare_section(data["h"], data["b"], data["a"], data["t"], target_section, target_section)


if __name__ == "__main__":
    compare_all_methods()
