#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
C型钢截面应力计算模块

本模块用于计算C型钢在轴力和弯矩作用下四个角的正应力。
"""

import sys
import os

try:
    current_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(os.path.dirname(current_dir))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
except NameError:
    pass

from steel.core.inward_lipped_channel import inward_lipped_channel_section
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
    Ix = section_props['Ix']    # 绕x轴惯性矩 (mm⁴)
    Iy = section_props['Iy']    # 绕y轴惯性矩 (mm⁴)
    xc = section_props['xc']    # 形心x坐标 (mm)
    yc = section_props['yc']    # 形心y坐标 (mm)

    # 计算四个角的坐标（相对于形心坐标系）
    # 假设坐标系：x轴向右，y轴向上，形心为原点
    # C型钢截面形状：腹板在左侧，翼缘向右伸出，卷边向上/向下
    
    # 左上角坐标
    x1 = -xc  # 腹板左侧到形心的距离
    y1 = h/2 - yc  # 顶部到形心的距离
    
    # 右上角坐标
    x2 = b - xc  # 右侧翼缘到形心的距离
    y2 = h/2 - yc  # 顶部到形心的距离
    
    # 左下角坐标
    x3 = -xc  # 腹板左侧到形心的距离
    y3 = -h/2 - yc  # 底部到形心的距离
    
    # 右下角坐标
    x4 = b - xc  # 右侧翼缘到形心的距离
    y4 = -h/2 - yc  # 底部到形心的距离

    # 计算四个角的正应力 (MPa)
    # 正应力公式：σ = N/A + Mx*y/Ix + My*x/Iy
    # 注意单位转换：1 MPa = 1 N/mm²
    
    sigma1 = (N / A) + (Mx * y1 / Ix) + (My * x1 / Iy)  # 左上角
    sigma2 = (N / A) + (Mx * y2 / Ix) + (My * x2 / Iy)  # 右上角
    sigma3 = (N / A) + (Mx * y3 / Ix) + (My * x3 / Iy)  # 左下角
    sigma4 = (N / A) + (Mx * y4 / Ix) + (My * x4 / Iy)  # 右下角

    # 返回结果
    return {
        'sigma1': sigma1,  # 左上角正应力 (MPa)
        'sigma2': sigma2,  # 右上角正应力 (MPa)
        'sigma3': sigma3,  # 左下角正应力 (MPa)
        'sigma4': sigma4,  # 右下角正应力 (MPa)
        'section_props': section_props  # 截面特性字典
    }


def calculate_c_section_stress_by_type(
    N: float,        # 轴力 (N)
    Mx: float,       # 绕x轴弯矩 (N·mm)
    My: float,       # 绕y轴弯矩 (N·mm)
    section_type: str  # C型钢截面型号
) -> Dict[str, float]:
    """
    根据C型钢截面型号计算四个角的正应力

    参数：
        N: 轴力 (N)
        Mx: 绕x轴弯矩 (N·mm)
        My: 绕y轴弯矩 (N·mm)
        section_type: C型钢截面型号，如 "C100x50x15x2.0"

    返回：
        Dict: 包含四个角正应力的字典

    异常：
        ValueError: 当截面型号格式不正确时
    """
    # 解析截面型号
    try:
        # 解析格式：C{h}x{b}x{a}x{t}
        if not section_type.startswith('C'):
            raise ValueError("截面型号必须以'C'开头")
        
        # 移除'C'并分割参数
        params = section_type[1:].split('x')
        if len(params) != 4:
            raise ValueError("截面型号格式应为'C{h}x{b}x{a}x{t}'")
        
        h = float(params[0])  # 截面高度
        b = float(params[1])  # 翼缘宽度
        a = float(params[2])  # 卷边长度
        t = float(params[3])  # 壁厚
        
    except Exception as e:
        raise ValueError(f"解析截面型号失败: {e}")

    # 调用计算函数
    return calculate_c_section_stress(
        N=N, Mx=Mx, My=My, h=h, b=b, a=a, t=t
    )


if __name__ == "__main__":
    # 测试用例1：基本参数计算
    print("测试用例1：基本参数计算")
    result1 = calculate_c_section_stress(
        N=10000,      # 10kN
        Mx=500000,    # 500N·m
        My=100000,    # 100N·m
        h=100, b=50, a=15, t=2.0
    )
    print(f"左上角应力 sigma1: {result1['sigma1']:.2f} MPa")
    print(f"右上角应力 sigma2: {result1['sigma2']:.2f} MPa")
    print(f"左下角应力 sigma3: {result1['sigma3']:.2f} MPa")
    print(f"右下角应力 sigma4: {result1['sigma4']:.2f} MPa")
    
    # 测试用例2：通过截面型号计算
    print("\n测试用例2：通过截面型号计算")
    result2 = calculate_c_section_stress_by_type(
        N=10000,      # 10kN
        Mx=500000,    # 500N·m
        My=100000,    # 100N·m
        section_type="C100x50x15x2.0"
    )
    print(f"左上角应力 sigma1: {result2['sigma1']:.2f} MPa")
    print(f"右上角应力 sigma2: {result2['sigma2']:.2f} MPa")
    print(f"左下角应力 sigma3: {result2['sigma3']:.2f} MPa")
    print(f"右下角应力 sigma4: {result2['sigma4']:.2f} MPa")
