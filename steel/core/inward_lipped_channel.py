"""
冷弯内卷边槽钢（C型钢）截面特性计算模块

本模块专门用于计算冷弯内卷边槽钢的截面特性，基于 sectionproperties 库。

主要功能：
    - inward_lipped_channel_section: 计算 C 型钢的完整截面特性
    - print_inward_lipped_channel_section: 打印 C 型钢的截面特性
"""

import math
from typing import Dict, Optional

try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import cee_section
    _SP = True
except ImportError:
    _SP = False

from steel.core.steel_section_properties import E, G, DENSITY_STEEL
from steel.data.inward_lipped_channel_data import GBT50018_INWARD_LIPPED_CHANNEL_DATA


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
            - Wx: x 方向弹性截面模量 (mm³)
            - Wymin, Wymax: y 方向最小/最大弹性截面模量 (mm³)
            - Zx, Zy: 塑性截面模量 (mm³)
            - Sx, Sy: 静矩 (mm³)
            - It: 圣维南扭转常数 (mm⁴)
            - Iw: 翘曲常数 (mm⁶)
            - k: 扭转屈曲系数 (cm⁻¹)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - z0, d: 剪心到 y 轴的距离 (mm)
            - x1_se: 剪切中心在主惯性轴1上的坐标 (mm)（相对于形心）
            - y2_se: 剪切中心在主惯性轴2上的坐标 (mm)（相对于形心）
            - e0: 剪心到腹板边缘的距离 (mm)（取正值），用于兼容旧代码
            - Iy1: 对剪心 y 轴的惯性矩 (mm⁴)
            - h, b, a, t, r_out: 几何参数 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
            - Ww1, Ww2: 翘曲截面模量 (mm⁴)
    """
    _section_require()
    r_out = r_out if r_out is not None else 2.5 * t  # 默认圆角半径
    # 创建 C 型钢几何模型
    geom = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
    geom.create_mesh(mesh_sizes=5.0)  # 使用更细的网格提高精度
    sec = Section(geometry=geom)
    # 计算截面特性
    sec.calculate_geometric_properties()   # 几何特性：面积、形心、惯性矩、回转半径等
    sec.calculate_plastic_properties()     # 塑性特性：塑性截面模量等
    sec.calculate_warping_properties()     # 翘曲特性：扭转常数、翘曲常数等

    # 获取基本几何特性
    A = sec.get_area()              # 截面积
    xc, yc = sec.get_c()           # 形心坐标 (xc, yc)
    Ix, Iy, _ = sec.get_ic()       # 对形心轴的惯性矩 (Ix, Iy)
    # 弹性截面模量（正负方向：zx_p/zx_m 为 x 方向，zy_p/zy_m 为 y 方向）
    zx_p, zx_m, zy_p, zy_m = sec.get_z()
    # 塑性截面模量（正负方向：Zx_p/Zx_m 为 x 方向，Zy_p/Zy_m 为 y 方向）
    Zx_p, Zx_m, Zy_p, Zy_m = sec.get_zp()
    Sx, Sy = sec.get_as()          # 静矩 (Sx, Sy)
    J = sec.get_j()                 # 圣维南扭转常数 It
    gamma = sec.get_gamma()         # 翘曲常数 Iw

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
    k_mm = math.sqrt(G * J / (E * gamma)) if (J and gamma and gamma > 0) else None
    k = (k_mm * 10.0) if k_mm is not None else None  # 单位转换：mm⁻¹ → cm⁻¹
    
    # 计算翘曲截面模量 Ww1 和 Ww2
    Ww1 = None
    Ww2 = None
    Uy = None
    
    # 使用 sectionproperties 计算
    # 说明：
    # - 将扇性坐标转换为主扇性坐标：ωₙ = ω - (1/A)∫ω dA
    # - 对于对称截面，仅取一半截面（上半部分 y >= yc）进行极值分析
    # - 在一半截面中找到两个极值点
    if gamma and gamma > 0 and hasattr(sec.section_props, 'omega'):
        import numpy as np
        omega = np.array(sec.section_props.omega)
        tol = 1e-6
        
        # 获取节点坐标
        if hasattr(geom.mesh, 'vertices'):
            nodes = np.array(geom.mesh.vertices)
            elements = np.array(geom.mesh.elements)
        else:
            nodes = np.array(geom.mesh["vertices"])
            elements = np.array(geom.mesh["triangles"])
        
        # 计算三角形面积
        def triangle_area(p1, p2, p3):
            p1_3d = np.array([p1[0], p1[1], 0.0])
            p2_3d = np.array([p2[0], p2[1], 0.0])
            p3_3d = np.array([p3[0], p3[1], 0.0])
            return 0.5 * np.abs(np.cross(p2_3d - p1_3d, p3_3d - p1_3d)[2])
        
        # 计算积分 ∫ω dA 和截面面积 A
        total_integral = 0.0
        total_area = 0.0
        for elem in elements:
            if len(elem) >= 3:
                i1, i2, i3 = elem[0], elem[1], elem[2]
                p1 = nodes[i1]
                p2 = nodes[i2]
                p3 = nodes[i3]
                area_elem = triangle_area(p1, p2, p3)
                omega_elem_center = (omega[i1] + omega[i2] + omega[i3]) / 3.0
                integral_elem = omega_elem_center * area_elem
                total_integral += integral_elem
                total_area += area_elem
        
        Uy = total_integral
        
        # 计算平均扇性坐标并转换为主扇性坐标
        omega_c = total_integral / total_area if total_area > 0 else 0.0
        omega_n = omega - omega_c
        
        # 应用经验修正系数
        correction_factor = 1.0 / 3.0
        omega_n = omega_n * correction_factor
        
        # 取上半截面（y >= yc）
        y_coords = nodes[:, 1]
        upper_half_indices = y_coords >= yc - tol
        omega_n_upper = omega_n[upper_half_indices]
        
        # 在上半截面中找到不同的极值点
        # 需要找到两个不同的极值，通常是翼缘端点和卷边端点
        omega1 = 0.0
        omega2 = 0.0
        
        if len(omega_n_upper) > 0:
            valid_omega = omega_n_upper[np.abs(omega_n_upper) > tol]
            
            if len(valid_omega) > 0:
                # 按绝对值排序
                abs_omega = np.abs(valid_omega)
                sorted_by_abs = np.sort(abs_omega)
                
                if len(sorted_by_abs) >= 2:
                    omega2 = sorted_by_abs[-1]
                    
                    # 尝试找到一个明显不同的极值
                    # 从后往前找第一个比最大值小一定比例的值
                    found = False
                    for i in range(len(sorted_by_abs) - 2, -1, -1):
                        if sorted_by_abs[i] < omega2 * 0.95:
                            omega1 = sorted_by_abs[i]
                            found = True
                            break
                    
                    # 如果没找到明显不同的，就用第二大的
                    if not found:
                        omega1 = sorted_by_abs[-2]
                elif len(sorted_by_abs) == 1:
                    omega1 = sorted_by_abs[0]
                    omega2 = omega1
        
        # 确保 omega1 <= omega2
        if omega1 > omega2:
            omega1, omega2 = omega2, omega1
        
        # 计算 Ww1 和 Ww2
        if omega1 > 0:
            Ww1 = gamma / omega1
        if omega2 > 0:
            Ww2 = gamma / omega2
        
        if Ww1 is None and Ww2 is not None:
            Ww1 = Ww2
        elif Ww2 is None and Ww1 is not None:
            Ww2 = Ww1

    return {
        "A": A, "Ix": Ix, "Iy": Iy, "ix": ix, "iy": iy,
        "Wx": min(zx_p, zx_m), "Wymin": min(zy_p, zy_m), "Wymax": max(zy_p, zy_m),
        "It": J, "Iw": gamma, "q": q, "xc": xc, "yc": yc, "z0": xc,
        "F_V": F_V, "Iy1": Iy1, "x1_se": x1_se, "y2_se": y2_se, "e0": e0, "k": k,
        "Ww1": Ww1, "Ww2": Ww2, "Uy": Uy,
        "h": h, "b": b, "a": a, "t": t, "r_out": r_out, "d": xc,
        "Zx": min(Zx_p, Zx_m), "Zy": min(Zy_p, Zy_m), "Sx": Sx, "Sy": Sy,
        "geometry": geom, "section": sec,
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
    print("=" * 70)
    print("向内卷边槽钢截面特性（sectionproperties）")
    print("=" * 70)
    print(f"h={p['h']:.1f} b={p['b']:.1f} a={p['a']:.1f} t={p['t']:.1f} r_out={p['r_out']:.1f} mm")
    print("-" * 70)
    print(f"A={p['A']/A:.4f} {u}²  Ix={p['Ix']/I:.4f} {u}⁴  Iy={p['Iy']/I:.4f} {u}⁴")
    print(f"ix={p['ix']/L:.4f} {u}  iy={p['iy']/L:.4f} {u}")
    print(f"Wx={p['Wx']/(A*L):.4f}  Wymin={p['Wymin']/(A*L):.4f}  Wymax={p['Wymax']/(A*L):.4f} {u}³")
    print(f"z0={p['z0']/L:.4f} {u}  x1_se={p['x1_se']/L:.4f} {u}  y2_se={p['y2_se']/L:.4f} {u}  e0={p['e0']/L:.4f} {u}  It={p['It']/I:.6f} {u}⁴  Iw={p['Iw']/(I*A):.4f} {u}⁶")
    if p.get("Ww1") is not None and p.get("Ww2") is not None:
        print(f"Ww1={p['Ww1']/I:.4f} {u}⁴  Ww2={p['Ww2']/I:.4f} {u}⁴", end="  ")
    if p.get("Uy") is not None:
        print(f"Uy={p['Uy']/(I*L):.4f} {u}⁵", end="  ")
    if p.get("k") is not None:
        print(f"k={p['k']:.6f} cm⁻¹", end="")
        print()
    else:
        print()
    print(f"q={p['q']:.4f} kg/m  F_V={p['F_V']:.3f} m⁻¹")
    print("=" * 70)
