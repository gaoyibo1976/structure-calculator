"""
冷弯内卷边槽钢（C型钢）截面特性计算模块

本模块专门用于计算冷弯内卷边槽钢的截面特性，基于 sectionproperties 库。

主要功能：
    - inward_lipped_channel_section: 计算 C 型钢的完整截面特性
    - print_inward_lipped_channel_section: 打印 C 型钢的截面特性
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

import math
from typing import Dict, Optional

try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import cee_section
    _SP = True
except ImportError:
    _SP = False

from steel.core.steel_section_properties import E, G, DENSITY_STEEL


def _section_require():
    """内部辅助函数：检查 sectionproperties 库是否可用，不可用时抛出 ImportError"""
    if not _SP:
        raise ImportError("需要 sectionproperties，请运行: pip install sectionproperties")


# ===== 单位换算（打印用） =====
_UNIT = {
    "mm": (1, 1, 1),           # 毫米：长度、面积、惯性矩的换算系数均为 1
    "cm": (10, 100, 10000)    # 厘米：长度×10，面积×100，惯性矩×10000
}


def _scale(unit: str):
    """
    内部辅助函数：获取单位换算系数

    参数：
        unit: 单位名称，支持 "mm" 或 "cm"

    返回：
        tuple: (长度系数, 面积系数, 惯性矩系数, 单位名称)
    """
    L, A, I = _UNIT.get(unit, _UNIT["cm"])
    return L, A, I, unit


def inward_lipped_channel_section(
    h: float, b: float, a: float, t: float, r_out: Optional[float] = None
) -> Dict:
    """
    计算向内卷边 C 型钢的截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        a: 卷边长度，单位：mm
        t: 壁厚，单位：mm
        r_out: 外圆角半径，单位：mm，默认 2.5*t

    返回：
        包含截面特性的字典，键包括：
            - A: 截面积 (mm²)
            - Ix, Iy: 对 x/y 轴的惯性矩 (mm⁴)
            - ix, iy: 对 x/y 轴的回转半径 (mm)
            - Wx1, Wx2: x 方向弹性截面模量 (mm³)
            - Wy1, Wy2: y 方向弹性截面模量 (mm³)
            - Wymin, Wymax: y 方向最小/最大弹性截面模量 (mm³)
            - Wpx1, Wpx2: x 方向塑性截面模量 (mm³)
            - Wpxmin, Wpxmax: x 方向最小/最大塑性截面模量 (mm³)
            - Wpy1, Wpy2: y 方向塑性截面模量 (mm³)
            - Wpymin, Wpymax: y 方向最小/最大塑性截面模量 (mm³)
            - Sx, Sy: 静矩 (mm³)
            - It: 圣维南扭转常数 (mm⁴)
            - Iw: 翘曲常数 (mm⁶)
            - k: 扭转屈曲系数 (cm⁻¹)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - z0: 剪心到腹板边缘的距离 (mm)
            - x1_se: 剪切中心在主惯性轴1上的坐标 (mm)（相对于形心）
            - y2_se: 剪切中心在主惯性轴2上的坐标 (mm)（相对于形心）
            - e0: 剪心到形心轴的距离 (mm)（取正值）
            - Iy1: 对剪心 y 轴的惯性矩 (mm⁴)
            - h, b, a, t, r_out: 几何参数 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
            - Ww1, Ww2: 翘曲截面模量 (mm⁴)
            - F_V: 形状系数 (m⁻¹)
    """
    _section_require()
    r_out = r_out if r_out is not None else 2.5 * t  # 默认圆角半径
    # 创建 C 型钢几何模型
    geom = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
    geom.create_mesh(mesh_sizes=1.0)  # 使用更细的网格提高精度
    sec = Section(geometry=geom)
    # 计算截面特性
    sec.calculate_geometric_properties()   # 几何特性：面积、形心、惯性矩、回转半径等
    sec.calculate_plastic_properties()     # 塑性特性：塑性截面模量等
    sec.calculate_warping_properties()     # 翘曲特性：扭转常数、翘曲常数等

    # 获取基本几何特性
    A = sec.get_area()              # 截面积
    xc, yc = sec.get_c()           # 形心坐标 (xc, yc)
    Ix, Iy, _ = sec.get_ic()       # 对形心轴的惯性矩 (Ix, Iy)
    # 弹性截面模量（正负方向：Wx1/Wx2 为 x 方向，Wy1/Wy2 为 y 方向）
    Wx1, Wx2, Wy1, Wy2 = sec.get_z()
    # 塑性截面模量（正负方向：Wpx1/Wpx2 为 x 方向，Wpy1/Wpy2 为 y 方向）
    Wpx1, Wpx2, Wpy1, Wpy2 = sec.get_zp()
    Sx, Sy = sec.get_as()          # 静矩 (Sx, Sy)
    It = sec.get_j()                 # 圣维南扭转常数 It
    Iw = sec.get_gamma()         # 翘曲常数 Iw

    # 计算回转半径
    ix = math.sqrt(Ix / A) if A else 0.0
    iy = math.sqrt(Iy / A) if A else 0.0

    # 计算对剪心轴的惯性矩
    Iy1 = Iy + A * xc**2

    # 线密度
    q = A * DENSITY_STEEL / 1e6
    F_V = (2 * h + 2 * b + 2 * a) / A * 1000

    # 获取剪切中心坐标（全局坐标系）
    x_se, y_se = sec.get_sc()        # 全局坐标系的剪心坐标 (x_se, y_se)
    x1_se = x_se - xc                # 主惯性轴1剪切中心坐标（相对于形心）
    y2_se = y_se - yc                # 主惯性轴2剪切中心坐标（相对于形心）
    e0 = -x1_se                  # e0 是剪心到腹板边缘的距离

    # 计算扭转屈曲系数 k = sqrt(G*It/(E*Iw))
    k_mm = math.sqrt(G * It / (E * Iw)) if (It and Iw and Iw > 0) else 0.0
    k = (k_mm * 10.0)  # 单位转换：mm⁻¹ → cm⁻¹
    
    # 计算截面模量的最大最小值
    Wymin = min(Wy1, Wy2)
    Wymax = max(Wy1, Wy2)
    Wpxmin = min(Wpx1, Wpx2)
    Wpxmax = max(Wpx1, Wpx2)
    Wpymin = min(Wpy1, Wpy2)
    Wpymax = max(Wpy1, Wpy2)
    
    # 计算翘曲截面模量 Ww1 和 Ww2
    Ww1 = 0.0
    Ww2 = 0.0
    
    # 使用 sectionproperties 计算
    # 说明：
    # - sectionproperties 库输出的已经是主扇性坐标，无需转换
    # - 在全截面找扇性坐标的正值最大值和负值最小值
    if Iw and Iw > 0 and hasattr(sec.section_props, 'omega'):
        import numpy as np
        omega = np.array(sec.section_props.omega)
        tol = 1e-6
        
        # 在全截面找正值最大值和负值最小值
        omega1 = 0.0
        omega2 = 0.0
        
        valid_omega = omega[np.abs(omega) > tol]
        omega_pos = valid_omega[valid_omega > 0]
        omega_neg = valid_omega[valid_omega < 0]
        
        if len(omega_pos) > 0 and len(omega_neg) > 0:
            max_pos = np.max(omega_pos)
            min_neg = np.min(omega_neg)
            abs_values = sorted([np.abs(max_pos), np.abs(min_neg)])
            omega1 = abs_values[0]  # 较小的绝对值
            omega2 = abs_values[1]  # 较大的绝对值
        
        # 计算 Ww1 和 Ww2（Ww1 = Iw/较小|ω|，Ww2 = Iw/较大|ω|）
        if omega1 > 0:
            Ww1 = Iw / omega1
        if omega2 > 0:
            Ww2 = Iw / omega2
        
        if Ww1 == 0.0 and Ww2 != 0.0:
            Ww1 = Ww2
        elif Ww2 == 0.0 and Ww1 != 0.0:
            Ww2 = Ww1

    return {
        "A": A,
        "Ix": Ix,
        "Iy": Iy,
        "ix": ix,
        "iy": iy,
        "Wx1": Wx1,
        "Wx2": Wx2,
        "Wy1": Wy1,
        "Wy2": Wy2,
        "Wymin": Wymin,
        "Wymax": Wymax,
        "It": It,
        "Iw": Iw,
        "q": q,
        "xc": xc,
        "yc": yc,
        "z0": xc,
        "F_V": F_V,
        "Iy1": Iy1,
        "x1_se": x1_se,
        "y2_se": y2_se,
        "e0": e0,
        "k": k,
        "Ww1": Ww1,
        "Ww2": Ww2,
        "h": h,
        "b": b,
        "a": a,
        "t": t,
        "r_out": r_out,
        "Wpx1": Wpx1,
        "Wpx2": Wpx2,
        "Wpxmin": Wpxmin,
        "Wpxmax": Wpxmax,
        "Wpy1": Wpy1,
        "Wpy2": Wpy2,
        "Wpymin": Wpymin,
        "Wpymax": Wpymax,
        "Sx": Sx,
        "Sy": Sy,
        "geometry": geom,
        "section": sec,
    }


def print_inward_lipped_channel_section(
    h: float, b: float, a: float, t: float,
    r_out: Optional[float] = None, unit: str = "cm",
) -> None:
    """
    打印向内卷边槽钢截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        a: 卷边长度，单位：mm
        t: 壁厚，单位：mm
        r_out: 外圆角半径，单位：mm，默认 2.5*t
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
    """
    p = inward_lipped_channel_section(h, b, a, t, r_out=r_out)
    L, A, I, u = _scale(unit)
    print("=" * 80)
    print("向内卷边槽钢截面特性（sectionproperties）")
    print("=" * 80)
    print(f"几何参数: h={p['h']:.1f} b={p['b']:.1f} a={p['a']:.1f} t={p['t']:.1f} r_out={p['r_out']:.1f} mm")
    print("-" * 80)
    print(f"截面面积 A      = {p['A']/A:.6f} {u}²")
    print(f"线密度 q        = {p['q']:.4f} kg/m")
    print(f"形心坐标 xc    = {p['xc']/L:.6f} {u}, yc = {p['yc']/L:.6f} {u}")
    print(f"形心至腹板边缘 z0 = {p['z0']/L:.6f} {u}")
    print(f"剪心坐标 x1_se  = {p['x1_se']/L:.6f} {u}, y2_se = {p['y2_se']/L:.6f} {u}")
    print(f"剪心至腹板边缘 e0 = {p['e0']/L:.6f} {u}")
    print(f"绕x轴惯性矩 Ix = {p['Ix']/I:.6f} {u}⁴")
    print(f"绕y轴惯性矩 Iy = {p['Iy']/I:.6f} {u}⁴")
    print(f"对平行y轴惯性矩 Iy1 = {p['Iy1']/I:.6f} {u}⁴")
    print(f"绕x轴回转半径 ix = {p['ix']/L:.6f} {u}")
    print(f"绕y轴回转半径 iy = {p['iy']/L:.6f} {u}")
    print(f"绕x轴截面模量 Wx1 = {p['Wx1']/(A*L):.6f} {u}³")
    print(f"绕x轴截面模量 Wx2 = {p['Wx2']/(A*L):.6f} {u}³")
    print(f"绕y轴截面模量 Wy1 = {p['Wy1']/(A*L):.6f} {u}³")
    print(f"绕y轴截面模量 Wy2 = {p['Wy2']/(A*L):.6f} {u}³")
    print(f"绕y轴最大截面模量 Wymax = {p['Wymax']/(A*L):.6f} {u}³")
    print(f"绕y轴最小截面模量 Wymin = {p['Wymin']/(A*L):.6f} {u}³")
    print(f"绕x轴塑性截面模量 Wpx1 = {p['Wpx1']/(A*L):.6f} {u}³")
    print(f"绕x轴塑性截面模量 Wpx2 = {p['Wpx2']/(A*L):.6f} {u}³")
    print(f"绕x轴最小塑性截面模量 Wpxmin = {p['Wpxmin']/(A*L):.6f} {u}³")
    print(f"绕x轴最大塑性截面模量 Wpxmax = {p['Wpxmax']/(A*L):.6f} {u}³")
    print(f"绕y轴塑性截面模量 Wpy1 = {p['Wpy1']/(A*L):.6f} {u}³")
    print(f"绕y轴塑性截面模量 Wpy2 = {p['Wpy2']/(A*L):.6f} {u}³")
    print(f"绕y轴最小塑性截面模量 Wpymin = {p['Wpymin']/(A*L):.6f} {u}³")
    print(f"绕y轴最大塑性截面模量 Wpymax = {p['Wpymax']/(A*L):.6f} {u}³")
    print(f"静矩 Sx = {p['Sx']/(A*L):.6f} {u}³, Sy = {p['Sy']/(A*L):.6f} {u}³")
    print(f"圣维南扭转常数 It = {p['It']/I:.6f} {u}⁴")
    print(f"扇性惯性矩 Iw = {p['Iw']/(I*A):.6f} {u}⁶")
    print(f"扇性截面模量 Ww1 = {p['Ww1']/I:.6f} {u}⁴")
    print(f"扇性截面模量 Ww2 = {p['Ww2']/I:.6f} {u}⁴")
    print(f"扭转系数 k = {p['k']:.6f} cm⁻¹")
    print(f"F_V = {p['F_V']:.3f} m⁻¹")
    print("=" * 80)


if __name__ == "__main__":
    print_inward_lipped_channel_section(100, 50, 15, 2.0, unit="mm")
