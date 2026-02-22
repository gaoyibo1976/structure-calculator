"""
基于sectionproperties库的钢构件截面特性计算模块

本模块使用Python的截面特性分析工具sectionproperties，
计算各种钢构件的截面特性。
"""

import math
from typing import Dict, Optional, Tuple

try:
    import sectionproperties as sp
    from sectionproperties.analysis import Section
    from sectionproperties.pre import Geometry
    from sectionproperties.pre.library import (
        channel_section,
        cee_section,
    )
    SECTIONPROPERTIES_AVAILABLE = True
except ImportError:
    SECTIONPROPERTIES_AVAILABLE = False


try:
    import matplotlib
    matplotlib.use('TkAgg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.sans-serif'] = ['SimHei']
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


def c_channel_section_sp(
    h: float,
    b: float,
    t: float,
    r: Optional[float] = None,
    n_r: int = 8,
) -> Dict:
    """
    使用sectionproperties计算普通槽钢（C型钢）截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        t (float): 壁厚 (mm)
        r (float, optional): 外圆角半径 (mm)，默认None（由sectionproperties决定）
        n_r (int): 圆角处的网格点数，默认8
    
    返回:
        dict: 包含截面特性的字典
            - A: 截面面积 (mm²)
            - Ix: 绕x轴惯性矩 (mm⁴)
            - Iy: 绕y轴惯性矩 (mm⁴)
            - ix: 绕x轴回转半径 (mm)
            - iy: 绕y轴回转半径 (mm)
            - Wx: 绕x轴截面模量 (mm³)
            - Wymin: 绕y轴的最小截面模量 (mm³)
            - Wymax: 绕y轴的最大截面模量 (mm³)
            - Zx: 绕x轴塑性截面模量 (mm³)
            - Zy: 绕y轴塑性截面模量 (mm³)
            - Sx: 绕x轴剪切面积 (mm²)
            - Sy: 绕y轴剪切面积 (mm²)
            - xc: 形心x坐标 (mm)
            - yc: 形心y坐标 (mm)
            - q: 每延米重量 (kg/m)
            - h: 截面高度 (mm)
            - b: 翼缘宽度 (mm)
            - t: 壁厚 (mm)
            - geometry: sectionproperties的Geometry对象
            - section: sectionproperties的Section对象
    
    异常:
        ImportError: sectionproperties库未安装
        ValueError: 参数无效
    """
    if not SECTIONPROPERTIES_AVAILABLE:
        raise ImportError(
            "需要安装sectionproperties库才能使用此功能。\n"
            "请运行: pip install sectionproperties"
        )
    
    if h <= 0:
        raise ValueError(f"截面高度必须大于0，当前输入: {h}")
    
    if b <= 0:
        raise ValueError(f"翼缘宽度必须大于0，当前输入: {b}")
    
    if t <= 0:
        raise ValueError(f"壁厚必须大于0，当前输入: {t}")
    
    if t >= b:
        raise ValueError(f"壁厚不能大于或等于翼缘宽度，当前输入: b={b}, t={t}")
    
    if t >= h / 2:
        raise ValueError(f"壁厚不能大于或等于截面高度的一半，当前输入: h={h}, t={t}")
    
    if r is not None and r < 0:
        raise ValueError(f"外圆角半径不能小于0，当前输入: {r}")
    
    if r is not None and r >= min(b, h) / 2:
        raise ValueError(
            f"外圆角半径过大，当前输入: r={r}, "
            f"建议最大值: {min(b, h) / 2}"
        )
    
    geom = channel_section(
        d=h,
        b=b,
        t_f=t,
        t_w=t,
        r=r if r is not None else 0.0,
        n_r=n_r,
    )
    
    geom.create_mesh(mesh_sizes=[t / 2])
    
    section = Section(geometry=geom)
    section.calculate_geometric_properties()
    section.calculate_plastic_properties()
    section.calculate_warping_properties()
    
    A = section.get_area()
    xc, yc = section.get_c()
    Ix, Iy, _ = section.get_ic()
    zx_plus, zx_minus, zy_plus, zy_minus = section.get_z()
    Zx_plus, Zx_minus, Zy_plus, Zy_minus = section.get_zp()
    Sx, Sy = section.get_as()
    
    ix = math.sqrt(Ix / A) if A > 0 else 0.0
    iy = math.sqrt(Iy / A) if A > 0 else 0.0
    
    Wx = min(zx_plus, zx_minus)
    Wymin = min(zy_plus, zy_minus)
    Wymax = max(zy_plus, zy_minus)
    
    Zx = min(Zx_plus, Zx_minus)
    Zy = min(Zy_plus, Zy_minus)
    
    q = A * 7850 / 1000000
    
    return {
        "A": A,
        "Ix": Ix,
        "Iy": Iy,
        "ix": ix,
        "iy": iy,
        "Wx": Wx,
        "Wymin": Wymin,
        "Wymax": Wymax,
        "Zx": Zx,
        "Zy": Zy,
        "Sx": Sx,
        "Sy": Sy,
        "xc": xc,
        "yc": yc,
        "q": q,
        "h": h,
        "b": b,
        "t": t,
        "geometry": geom,
        "section": section,
    }


def inward_lipped_channel_section_sp(
    h: float,
    b: float,
    a: float,
    t: float,
    r_out: Optional[float] = None,
    n_r: int = 8,
) -> Dict:
    """
    使用sectionproperties计算向内卷边槽钢截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        a (float): 卷边高度 (mm)
        t (float): 壁厚 (mm)
        r_out (float, optional): 外圆角半径 (mm)，默认None
        n_r (int): 圆角处的网格点数，默认8
    
    返回:
        dict: 包含截面特性的字典
            - A: 截面面积 (mm²)
            - Ix: 绕x轴惯性矩 (mm⁴)
            - Iy: 绕y轴惯性矩 (mm⁴)
            - ix: 绕x轴回转半径 (mm)
            - iy: 绕y轴回转半径 (mm)
            - Wx: 绕x轴截面模量 (mm³)
            - Wymin: 绕y轴的最小截面模量 (mm³)
            - Wymax: 绕y轴的最大截面模量 (mm³)
            - Zx: 绕x轴塑性截面模量 (mm³)
            - Zy: 绕y轴塑性截面模量 (mm³)
            - It: 抗扭惯性矩 (mm⁴)
            - Iw: 扇性惯性矩 (mm⁶)
            - xc: 形心x坐标 (mm)
            - yc: 形心y坐标 (mm)
            - q: 每延米重量 (kg/m)
            - h: 截面高度 (mm)
            - b: 翼缘宽度 (mm)
            - a: 卷边高度 (mm)
            - t: 壁厚 (mm)
            - geometry: sectionproperties的Geometry对象
            - section: sectionproperties的Section对象
    
    异常:
        ImportError: sectionproperties库未安装
        ValueError: 参数无效
    """
    if not SECTIONPROPERTIES_AVAILABLE:
        raise ImportError(
            "需要安装sectionproperties库才能使用此功能。\n"
            "请运行: pip install sectionproperties"
        )
    
    if h <= 0:
        raise ValueError(f"截面高度必须大于0，当前输入: {h}")
    
    if b <= 0:
        raise ValueError(f"翼缘宽度必须大于0，当前输入: {b}")
    
    if a <= 0:
        raise ValueError(f"卷边高度必须大于0，当前输入: {a}")
    
    if t <= 0:
        raise ValueError(f"壁厚必须大于0，当前输入: {t}")
    
    if a >= b:
        raise ValueError(f"卷边高度不能大于或等于翼缘宽度，当前输入: b={b}, a={a}")
    
    if t >= b:
        raise ValueError(f"壁厚不能大于或等于翼缘宽度，当前输入: b={b}, t={t}")
    
    if t >= h / 2:
        raise ValueError(f"壁厚不能大于或等于截面高度的一半，当前输入: h={h}, t={t}")
    
    if t >= a:
        raise ValueError(f"壁厚不能大于或等于卷边高度，当前输入: a={a}, t={t}")
    
    if r_out is not None and r_out < 0:
        raise ValueError(f"外圆角半径不能小于0，当前输入: {r_out}")
    
    geom = cee_section(
        d=h,
        b=b,
        l=a,
        t=t,
        r_out=r_out if r_out is not None else 0.0,
        n_r=n_r,
    )
    
    geom.create_mesh(mesh_sizes=[t / 2])
    
    section = Section(geometry=geom)
    section.calculate_geometric_properties()
    section.calculate_plastic_properties()
    section.calculate_warping_properties()
    
    A = section.get_area()
    xc, yc = section.get_c()
    Ix, Iy, _ = section.get_ic()
    zx_plus, zx_minus, zy_plus, zy_minus = section.get_z()
    Zx_plus, Zx_minus, Zy_plus, Zy_minus = section.get_zp()
    It = section.get_j()
    Iw = section.get_gamma()
    
    ix = math.sqrt(Ix / A) if A > 0 else 0.0
    iy = math.sqrt(Iy / A) if A > 0 else 0.0
    
    Wx = min(zx_plus, zx_minus)
    Wymin = min(zy_plus, zy_minus)
    Wymax = max(zy_plus, zy_minus)
    
    Zx = min(Zx_plus, Zx_minus)
    Zy = min(Zy_plus, Zy_minus)
    
    q = A * 7850 / 1000000
    
    return {
        "A": A,
        "Ix": Ix,
        "Iy": Iy,
        "ix": ix,
        "iy": iy,
        "Wx": Wx,
        "Wymin": Wymin,
        "Wymax": Wymax,
        "Zx": Zx,
        "Zy": Zy,
        "It": It,
        "Iw": Iw,
        "xc": xc,
        "yc": yc,
        "q": q,
        "h": h,
        "b": b,
        "a": a,
        "t": t,
        "geometry": geom,
        "section": section,
    }


def print_section_properties_sp(
    props: Dict,
    unit: str = "cm",
    title: str = "截面特性（sectionproperties）",
) -> None:
    """
    打印使用sectionproperties计算的截面特性
    
    参数:
        props (dict): 截面特性字典
        unit (str): 输出单位，可选 'mm' 或 'cm'，默认 'cm'
        title (str): 打印标题
    """
    if unit == "mm":
        len_scale = 1
        area_scale = 1
        moment_scale = 1
        unit_str = "mm"
    elif unit == "cm":
        len_scale = 10
        area_scale = 100
        moment_scale = 10000
        unit_str = "cm"
    else:
        raise ValueError(f"单位无效，可选值为 'mm' 或 'cm'，当前输入: {unit}")
    
    print("=" * 70)
    print(title)
    print("计算方法: sectionproperties")
    print("=" * 70)
    
    if "h" in props:
        print(f"截面高度 h = {props['h']:.1f} mm")
    if "b" in props:
        print(f"翼缘宽度 b = {props['b']:.1f} mm")
    if "a" in props:
        print(f"卷边高度 a = {props['a']:.1f} mm")
    if "t" in props:
        print(f"壁厚 t = {props['t']:.1f} mm")
    
    print("-" * 70)
    print(f"截面面积 A = {props['A']/area_scale:.4f} {unit_str}²")
    print(f"惯性矩 Ix = {props['Ix']/moment_scale:.4f} {unit_str}⁴")
    print(f"惯性矩 Iy = {props['Iy']/moment_scale:.4f} {unit_str}⁴")
    print(f"回转半径 ix = {props['ix']/len_scale:.4f} {unit_str}")
    print(f"回转半径 iy = {props['iy']/len_scale:.4f} {unit_str}")
    print(f"弹性截面模量 Wx = {props['Wx']/(area_scale*len_scale):.4f} {unit_str}³")
    print(f"弹性截面模量 Wymin = {props['Wymin']/(area_scale*len_scale):.4f} {unit_str}³")
    print(f"弹性截面模量 Wymax = {props['Wymax']/(area_scale*len_scale):.4f} {unit_str}³")
    
    if "Zx" in props and "Zy" in props:
        print(f"塑性截面模量 Zx = {props['Zx']/(area_scale*len_scale):.4f} {unit_str}³")
        print(f"塑性截面模量 Zy = {props['Zy']/(area_scale*len_scale):.4f} {unit_str}³")
    
    if "Sx" in props and "Sy" in props:
        print(f"剪切面积 Sx = {props['Sx']/area_scale:.4f} {unit_str}²")
        print(f"剪切面积 Sy = {props['Sy']/area_scale:.4f} {unit_str}²")
    
    if "It" in props:
        print(f"抗扭惯性矩 It = {props['It']/moment_scale:.6f} {unit_str}⁴")
    
    if "Iw" in props:
        print(f"扇性惯性矩 Iw = {props['Iw']/(moment_scale*area_scale):.4f} {unit_str}⁶")
    
    print(f"形心坐标 xc = {props['xc']/len_scale:.4f} {unit_str}")
    print(f"形心坐标 yc = {props['yc']/len_scale:.4f} {unit_str}")
    print(f"每延米重量 q = {props['q']:.4f} kg/m")
    print("=" * 70)


def plot_section_sp(
    props: Dict,
    title: str = "截面",
    show: bool = True,
) -> None:
    """
    绘制截面图形
    
    参数:
        props (dict): 截面特性字典（必须包含geometry或section）
        title (str): 图形标题
        show (bool): 是否立即显示图形，默认True
    """
    if not SECTIONPROPERTIES_AVAILABLE:
        raise ImportError(
            "需要安装sectionproperties库才能使用此功能。\n"
            "请运行: pip install sectionproperties"
        )
    
    if not MATPLOTLIB_AVAILABLE:
        raise ImportError(
            "需要安装matplotlib库才能使用此功能。\n"
            "请运行: pip install matplotlib"
        )
    
    geom = props.get("geometry")
    if geom:
        geom.plot_geometry(title=title)
    else:
        section_obj = props.get("section")
        if section_obj and hasattr(section_obj, "geometry"):
            section_obj.geometry.plot_geometry(title=title)
        else:
            raise ValueError("props字典中没有找到geometry对象")
    
    if show:
        plt.show()


def compare_section_properties(
    props1: Dict,
    props2: Dict,
    label1: str = "方法1",
    label2: str = "方法2",
    unit: str = "cm",
) -> None:
    """
    对比两种方法计算的截面特性
    
    参数:
        props1 (dict): 第一种方法的截面特性
        props2 (dict): 第二种方法的截面特性
        label1 (str): 第一种方法的标签
        label2 (str): 第二种方法的标签
        unit (str): 输出单位，可选 'mm' 或 'cm'，默认 'cm'
    """
    if unit == "mm":
        len_scale = 1
        area_scale = 1
        moment_scale = 1
        unit_str = "mm"
    elif unit == "cm":
        len_scale = 10
        area_scale = 100
        moment_scale = 10000
        unit_str = "cm"
    else:
        raise ValueError(f"单位无效，可选值为 'mm' 或 'cm'，当前输入: {unit}")
    
    print("=" * 80)
    print(f"截面特性对比: {label1} vs {label2}")
    print("=" * 80)
    
    keys_to_compare = [
        ("A", "截面面积", area_scale, f"{unit_str}²"),
        ("Ix", "惯性矩 Ix", moment_scale, f"{unit_str}⁴"),
        ("Iy", "惯性矩 Iy", moment_scale, f"{unit_str}⁴"),
        ("ix", "回转半径 ix", len_scale, f"{unit_str}"),
        ("iy", "回转半径 iy", len_scale, f"{unit_str}"),
        ("Wx", "截面模量 Wx", area_scale * len_scale, f"{unit_str}³"),
        ("Wymin", "截面模量 Wymin", area_scale * len_scale, f"{unit_str}³"),
    ]
    
    for key, name, scale, u in keys_to_compare:
        if key in props1 and key in props2:
            v1 = props1[key] / scale
            v2 = props2[key] / scale
            diff = v2 - v1
            rel_diff = (diff / v1 * 100) if v1 != 0 else 0
            print(f"{name}:")
            print(f"  {label1} = {v1:.6f} {u}")
            print(f"  {label2} = {v2:.6f} {u}")
            print(f"  差值 = {diff:+.6f} {u} ({rel_diff:+.4f}%)")
            print()
    
    print("=" * 80)
