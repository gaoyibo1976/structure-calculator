#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
C型钢截面应力计算模块

本模块用于计算C型钢在轴力和弯矩作用下四个角的正应力。
"""

import sys
import os
import math

PI = math.pi

try:
    current_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(os.path.dirname(current_dir))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
except NameError:
    pass

from steel.core.inward_lipped_channel import inward_lipped_channel_section
from steel.core.cold_formed_steel_functions import calculate_effective_width_ratio, calculate_stiffened_plate_stability_coefficient, calculate_plate_group_constraint_coefficient, calculate_partially_stiffened_plate_stability_coefficient
from typing import Dict, Tuple, Optional

def calculate_c_section_stress(
    N: float,        # 轴力 (N)
    Mx: float,       # 绕x轴弯矩 (N·mm)
    My: float,       # 绕y轴弯矩 (N·mm)
    h: float,        # 截面高度 (mm)
    b: float,        # 翼缘宽度 (mm)
    a: float,        # 卷边长度 (mm)
    t: float,        # 壁厚 (mm)
    r_out: Optional[float] = None,  # 外圆角半径 (mm)
    web_hole: Optional[Dict] = None  # 腹板孔洞参数
) -> Dict[str, float]:
    """
    计算C型钢四个角的正应力

    功能说明：
        本函数基于截面特性计算C型钢在轴力和弯矩作用下四个角的正应力。
        使用已有的inward_lipped_channel_section函数获取截面特性。

    参数：
        N: 轴力 (N)
        Mx: 绕x轴弯矩 (N·mm)
        My: 绕y轴弯矩 (N·mm)
        h: 截面高度 (mm)
        b: 翼缘宽度 (mm)
        a: 卷边长度 (mm)
        t: 壁厚 (mm)
        r_out: 外圆角半径 (mm)，默认值为2.5*t
        web_hole: 腹板孔洞参数，字典格式或字典列表

    返回：
        Dict: 包含四个角正应力的字典，键包括：
            - sigma1: 左上角正应力 (MPa)
            - sigma2: 右上角正应力 (MPa)
            - sigma3: 左下角正应力 (MPa)
            - sigma4: 右下角正应力 (MPa)
            - section_props: 截面特性字典

    异常：
        ImportError: 当sectionproperties库未安装时
        ValueError: 当孔洞参数无效时
    """
    # 获取截面特性
    section_props = inward_lipped_channel_section(
        h=h, b=b, a=a, t=t, r_out=r_out, web_hole=web_hole
    )

    # 从截面特性中获取需要的参数
    A = section_props['A']      # 截面面积 (mm²)
    Wx1 = section_props['Wx1']  # 绕x轴截面模量1 (mm³)
    Wx2 = section_props['Wx2']  # 绕x轴截面模量2 (mm³)
    Wy1 = section_props['Wy1']  # 绕y轴截面模量1 (mm³)
    Wy2 = section_props['Wy2']  # 绕y轴截面模量2 (mm³)

    # 直接计算四个角的正应力 (MPa)
    # 正应力公式：σ = N/A ± Mx/Wx ± My/Wy
    # 注意单位转换：1 MPa = 1 N/mm²
    sigma_LU = N/A + Mx/Wx1 - My/Wy2  # 左上角：轴力 + 顶部弯矩 + 左侧弯矩（左侧受压）
    sigma_RU = N/A + Mx/Wx1 + My/Wy1  # 右上角：轴力 + 顶部弯矩 + 右侧弯矩（右侧受拉）
    sigma_LD = N/A - Mx/Wx2 - My/Wy2  # 左下角：轴力 + 底部弯矩（受压） + 左侧弯矩（受压）
    sigma_RD = N/A - Mx/Wx2 + My/Wy1  # 右下角：轴力 + 底部弯矩（受压） + 右侧弯矩（受拉）

    # 返回结果
    return {
        'sigma_LU': sigma_LU,  # 左上角正应力 (MPa)
        'sigma_RU': sigma_RU,  # 右上角正应力 (MPa)
        'sigma_LD': sigma_LD,  # 左下角正应力 (MPa)
        'sigma_RD': sigma_RD,  # 右下角正应力 (MPa)
        'section_props': section_props  # 截面特性字典
    }





def calculate_bending_moments(
    q: float,        # 每延米荷载 (kN/m)
    slope: float,    # 屋面坡度 (度)
    l0x: float,      # 平面内计算长度 (m)
    brace_count: int = 0  # 拉条数量，支持0、1、2
) -> Tuple[float, float]:
    """
    计算C型檩条的Mx和My弯矩

    参数：
        q: 每延米荷载 (kN/m)
        slope: 屋面坡度 (度)
        l0x: 平面内计算长度 (m)
        brace_count: 拉条数量，支持0、1、2，默认为0

    返回：
        Tuple[float, float]: (Mx, My)，分别为绕x轴和y轴的弯矩 (kN·m)
    """
    # 计算x轴和y轴方向的荷载
    qx = q * math.sin(slope * PI / 180)    #x轴荷载 (kN/m)
    qy = q * math.cos(slope * PI / 180)    #y轴荷载 (kN/m)
    
    # 计算x轴弯矩（平面内弯矩）
    Mx = qy * l0x ** 2 / 8    #x轴弯矩 (kN·m)
    
    # 验证拉条数量
    if brace_count not in [0, 1, 2]:
        raise ValueError("拉条数量必须为0、1或2")
    
    # 计算平面外计算长度：平面内计算长度/(拉条数量+1)
    l0y = l0x / (brace_count + 1)
    
    # 计算y轴弯矩（平面外弯矩）
    My = qx * l0y ** 2 / 8    #y轴弯矩 (kN·m)
    
    return Mx, My


def calculate_c_purlin_internal_forces_and_stress(
    q: float,        # 每延米荷载 (kN/m)
    slope: float,    # 屋面坡度 (度)
    l0x: float,      # 平面内计算长度 (m)
    brace_count: int, # 拉条数量
    h: float,        # 截面高度 (mm)
    b: float,        # 翼缘宽度 (mm)
    a: float,        # 卷边长度 (mm)
    t: float         # 壁厚 (mm)
) -> tuple:
    """
    计算C型檩条内力及应力
    
    参数：
        q: 每延米荷载 (kN/m)
        slope: 屋面坡度 (度)
        l0x: 平面内计算长度 (m)
        brace_count: 拉条数量
        h: 截面高度 (mm)
        b: 翼缘宽度 (mm)
        a: 卷边长度 (mm)
        t: 壁厚 (mm)
    
    返回：
        tuple: ((Mx, My), (sigma_LU, sigma_RU, sigma_LD, sigma_RD))
            - Mx, My: 弯矩 (kN·m)
            - sigma_LU, sigma_RU, sigma_LD, sigma_RD: 四个角的应力 (MPa)
    """
    # 计算弯矩
    Mx, My = calculate_bending_moments(
        q=q,
        slope=slope,
        l0x=l0x,
        brace_count=brace_count
    )
    
    # 转换弯矩单位为N·mm
    Mx_nmm = Mx * 1000 * 1000
    My_nmm = My * 1000 * 1000
    
    # 计算应力
    stress_result = calculate_c_section_stress(
        N=0,
        Mx=Mx_nmm,
        My=My_nmm,
        h=h,
        b=b,
        a=a,
        t=t
    )
    
    # 提取应力值
    sigma_LU, sigma_RU, sigma_LD, sigma_RD = [stress_result[key] for key in ['sigma_LU', 'sigma_RU', 'sigma_LD', 'sigma_RD']]
    
    # 返回结果
    return (Mx, My), (sigma_LU, sigma_RU, sigma_LD, sigma_RD)


def calculate_web_buckling_range(
    sigma_min: float,    # 最小应力 (MPa)
    sigma_max: float,    # 最大应力 (MPa)
    h: float,            # 截面高度 (mm)
    b: float,            # 翼缘宽度 (mm)
    a: float,            # 卷边长度 (mm)
    t: float,            # 壁厚 (mm)
    sigma_LU: float,     # 左上角应力 (MPa)
    sigma_RU: float      # 右上角应力 (MPa)
) -> Dict[str, float]:
    """
    计算腹板（属于加劲板件）的屈曲范围

    参数：
        sigma_min: 最小应力 (MPa)，压应力为正，拉应力为负
        sigma_max: 最大应力 (MPa)，压应力为正
        h: 截面高度 (mm)
        b: 翼缘宽度 (mm)
        a: 卷边长度 (mm)
        t: 壁厚 (mm)
        sigma_LU: 左上角应力 (MPa)
        sigma_RU: 右上角应力 (MPa)

    返回：
        Dict: 包含腹板洞口位置和大小的字典
            - hole_top: 洞口顶部坐标 (mm)
            - hole_bottom: 洞口底部坐标 (mm)
            - hole_height: 洞口高度 (mm)
            - be1: 上边缘有效宽度 (mm)
            - be2: 下边缘有效宽度 (mm)
            - neutral_axis: 中和轴位置 (mm)，从截面顶部算起
    """
    # 计算psi
    psi = sigma_min / sigma_max
    
    # 计算腹板宽度（对于C型钢，腹板宽度近似等于截面高度）
    web_width = h
    
    # 计算加劲板件的稳定系数k
    k = calculate_stiffened_plate_stability_coefficient(psi)
    
    # 计算板组约束系数k1
    # 对于腹板，邻接板件是上翼缘
    # 计算上翼缘的应力分布
    # 假设上翼缘的最大压应力为sigma_LU（左上角应力），最小应力为sigma_RU（右上角应力）
    sigma_max_f = max(sigma_LU, sigma_RU)
    sigma_min_f = min(sigma_LU, sigma_RU)
    
    # 计算上翼缘的psi值
    psi_f = sigma_min_f / sigma_max_f
    
    # 计算上翼缘的受压稳定系数kc（邻接板件的稳定系数）
    # 上翼缘属于部分加劲板件，使用calculate_partially_stiffened_plate_stability_coefficient
    # 暂时使用腹板高度作为lambda_n的近似值
    lambda_n = h
    kc = calculate_partially_stiffened_plate_stability_coefficient(
        psi=psi_f,
        a=a,
        b=b,
        t=t,
        lambda_n=lambda_n,
        case_type='support'
    )
    
    # 按照公式5.6.4-3计算xi
    xi = b / (web_width * math.sqrt(k / kc))
    
    # 计算板组约束系数k1
    k1 = calculate_plate_group_constraint_coefficient(xi, plate_type='stiffened')
    
    # 调用calculate_effective_width_ratio计算有效宽厚比
    effective_width_result = calculate_effective_width_ratio(
        b=web_width,
        t=t,
        sigma_max=sigma_max,
        sigma_min=sigma_min,
        sigma1=sigma_max,  # 直接使用sigma_max
        k=k,
        k1=k1,
        plate_type='stiffened'
    )
    
    # 获取be1和be2
    be1 = effective_width_result['be1']
    be2 = effective_width_result['be2']
    
    # 计算中和轴位置（从截面顶部算起）
    if sigma_min >= 0:
        # 当sigma_min大于0时，整个截面都受压，中和轴位置取在截面底部
        neutral_axis = h
    else:
        # 当sigma_min小于0时，根据相似三角形原理计算中和轴位置
        # 应力分布为线性，sigma_max在顶部，sigma_min在底部
        # 中和轴位置y满足：sigma_max / y = |sigma_min| / (h - y)
        neutral_axis = (sigma_max * h) / (sigma_max + abs(sigma_min))
    
    # 计算be1的下边缘位置（从截面顶部算起）
    be1_bottom = be1
    
    # 计算be2的上边缘位置（从截面顶部算起）
    if sigma_min >= 0:
        # 当sigma_min大于0时，be2从截面下边缘算起
        be2_top = h - be2
    else:
        # 当sigma_min小于0时，be2从中和轴位置向上算起
        be2_top = neutral_axis - be2
    
    # 计算腹板屈曲范围（洞口高度）
    hole_top = be1_bottom
    hole_bottom = be2_top
    hole_height = hole_bottom - hole_top
    
    # 确保洞口高度为正值
    if hole_height < 0:
        hole_height = 0
        hole_top = 0
        hole_bottom = 0
    
    # 返回结果
    return {
        'hole_top': hole_top,        # 洞口顶部坐标 (mm)
        'hole_bottom': hole_bottom,  # 洞口底部坐标 (mm)
        'hole_height': hole_height,  # 洞口高度 (mm)
        'be1': be1,                  # 上边缘有效宽度 (mm)
        'be2': be2,                  # 下边缘有效宽度 (mm)
        'neutral_axis': neutral_axis  # 中和轴位置 (mm)
    }


if __name__ == "__main__":
    # 测试用例：计算弯矩和应力
    print("测试用例：计算弯矩和应力")
    print("=" * 80)
    
    # 计算参数
    q = 1.59        # 每延米荷载 (kN/m)
    slope = 5.71    # 屋面坡度 (度)
    l0x = 6.0       # 平面内计算长度 (m)
    brace_count = 1 # 拉条数量
    
    # 截面参数
    h = 180         # 截面高度 (mm)
    b = 70          # 翼缘宽度 (mm)
    a = 20          # 卷边长度 (mm)
    t = 2.2         # 壁厚 (mm)
    
    # 打印输入参数
    print("输入参数：")
    print(f"每延米荷载 q: {q:.2f} kN/m")
    print(f"屋面坡度 slope: {slope:.2f} 度")
    print(f"平面内计算长度 l0x: {l0x:.1f} m")
    print(f"拉条数量 brace_count: {brace_count}")
    print(f"截面型号：C{h}x{b}x{a}x{t}")
    print("=" * 80)
    
    # 运行测试
    (Mx, My), (sigma_LU, sigma_RU, sigma_LD, sigma_RD) = calculate_c_purlin_internal_forces_and_stress(
        q=q,
        slope=slope,
        l0x=l0x,
        brace_count=brace_count,
        h=h,
        b=b,
        a=a,
        t=t
    )
    
    # 打印结果
    print("\n弯矩计算结果：")
    print(f"Mx: {Mx:.2f} kN·m")
    print(f"My: {My:.2f} kN·m")
    
    print("\n应力计算结果：")
    print(f"左上角应力 sigma_LU: {sigma_LU:.2f} MPa")
    print(f"右上角应力 sigma_RU: {sigma_RU:.2f} MPa")
    print(f"左下角应力 sigma_LD: {sigma_LD:.2f} MPa")
    print(f"右下角应力 sigma_RD: {sigma_RD:.2f} MPa")
    
    # 测试腹板屈曲范围计算
    print("\n测试用例：计算腹板屈曲范围")
    print("=" * 80)
    
    # 假设sigma_max和sigma_min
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
    
    print("=" * 80)
    

