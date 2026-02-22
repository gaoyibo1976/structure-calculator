"""
钢构件截面特性计算模块

本模块基于 sectionproperties 库计算常用钢构件的截面几何特性、塑性特性和翘曲特性。

支持的截面类型：
    - 圆管 (Circular Hollow Section, CHS)
    - 向内卷边槽钢 (Inward Lipped Channel Section)
    - 焊接工字钢 (Welded I-Section)

主要计算内容：
    - 几何特性：面积 A、形心坐标 (xc, yc)、惯性矩 Ix/Iy、回转半径 ix/iy
    - 截面模量：弹性截面模量 Wx/Wy、塑性截面模量 Zx/Zy
    - 扭转特性：圣维南扭转常数 It、翘曲常数 Iw
    - 扭转屈曲系数：k = sqrt(G*It/(E*Iw))
    - 翘曲截面模量：Wω1 = Iw/|ω_max|，Wω2 = Iw/|ω_min|
"""

import math
from typing import Dict, List, Optional

try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import (
        circular_hollow_section as sp_chs,
        cee_section,
        i_section,
    )
    _SP = True
except ImportError:
    _SP = False

SECTIONPROPERTIES_AVAILABLE = _SP  # 兼容旧引用，指示 sectionproperties 库是否可用

E = 206000.0  # 钢材弹性模量，单位：MPa
G = 79000.0   # 钢材剪切模量，单位：MPa
DENSITY_STEEL = 7850.0  # 钢材密度，单位：kg/m³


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


def _get_warping_omega(sec: "Section") -> Optional[List[float]]:
    """
    从 Section 对象中获取翘曲函数 ω 在各节点的值

    由于 sectionproperties 不同版本的 API 可能不同，本函数尝试多种方式获取翘曲函数。

    参数：
        sec: sectionproperties.analysis.Section 对象

    返回：
        翘曲函数值列表，或 None（如果无法获取）
    """

    def to_list(v):
        """内部辅助函数：将值转换为列表，失败返回 None"""
        if v is None or not hasattr(v, "__len__") or len(v) == 0:
            return None
        try:
            return list(v)
        except Exception:
            return None

    # 尝试从 section_props 属性获取
    sp = getattr(sec, "section_props", None)
    if sp is not None:
        # 尝试常见的属性名
        for name in ("omega", "psi", "warping_function"):
            o = getattr(sp, name, None)
            out = to_list(o)
            if out is not None:
                return out
        # 遍历字典查找包含关键字的属性
        for key, val in getattr(sp, "__dict__", {}).items():
            if ("omega" in key or "warp" in key or "psi" in key) and val is not None:
                out = to_list(val)
                if out is not None:
                    return out

    # 尝试从 warping_analysis 属性获取
    wa = getattr(sec, "warping_analysis", None)
    if wa is not None:
        # 如果是字典类型
        if isinstance(wa, dict):
            for key in ("omega", "psi", "warping"):
                if key in wa:
                    out = to_list(wa[key])
                    if out is not None:
                        return out
        # 尝试常见的属性名
        for name in ("omega", "psi", "warping_values"):
            o = getattr(wa, name, None)
            out = to_list(o)
            if out is not None:
                return out

    return None


# ===== 圆管截面 =====
def circular_hollow_section(D: float, t: float) -> Dict:
    """
    计算圆管（CHS）的截面特性

    参数：
        D: 外径，单位：mm
        t: 壁厚，单位：mm

    返回：
        包含截面特性的字典，键包括：
            - A: 截面积 (mm²)
            - Ix, Iy: 对 x/y 轴的惯性矩 (mm⁴)
            - ix, iy: 对 x/y 轴的回转半径 (mm)
            - Wx, Wy: 弹性截面模量 (mm³)
            - Zx, Zy: 塑性截面模量 (mm³)
            - Sx, Sy: 静矩 (mm³)
            - Ip: 极惯性矩 (mm⁴)
            - It: 圣维南扭转常数 (mm⁴)
            - Wt: 扭转截面模量 (mm³)
            - Iw: 翘曲常数 (mm⁶)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - D, t, d: 外径、壁厚、内径 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
    """
    _section_require()
    d = D - 2 * t  # 内径
    # 创建几何模型，使用 64 个点进行离散
    geom = sp_chs(d=D, t=t, n=64)
    # 创建网格，网格大小为壁厚的 1/2
    geom.create_mesh(mesh_sizes=[t / 2])
    sec = Section(geometry=geom)
    # 计算截面特性
    sec.calculate_geometric_properties()   # 几何特性：面积、形心、惯性矩、回转半径等
    sec.calculate_plastic_properties()     # 塑性特性：塑性截面模量等
    sec.calculate_warping_properties()     # 翘曲特性：扭转常数、翘曲常数等

    # 获取基本几何特性
    A = sec.get_area()
    xc, yc = sec.get_c()
    Ix, Iy, _ = sec.get_ic()
    # 弹性截面模量（正负方向）
    zx_p, zx_m, zy_p, zy_m = sec.get_z()
    # 塑性截面模量（正负方向）
    Zx_p, Zx_m, Zy_p, Zy_m = sec.get_zp()
    # 静矩
    Sx, Sy = sec.get_as()
    # 扭转特性
    J = sec.get_j()          # 圣维南扭转常数 It
    gamma = sec.get_gamma()  # 翘曲常数 Iw

    # 计算回转半径
    ix = math.sqrt(Ix / A) if A else 0.0
    iy = math.sqrt(Iy / A) if A else 0.0

    return {
        "A": A, "Ix": Ix, "Iy": Iy, "ix": ix, "iy": iy,
        "Wx": min(zx_p, zx_m), "Wy": min(zy_p, zy_m),
        "Ip": Ix + Iy, "It": J, "Wt": J / t if t else 0,
        "q": A * DENSITY_STEEL / 1e6, "xc": xc, "yc": yc, "Av": A,
        "F_V": (math.pi * D / A) * 1000,
        "D": D, "t": t, "d": d,
        "Zx": min(Zx_p, Zx_m), "Zy": min(Zy_p, Zy_m),
        "Sx": Sx, "Sy": Sy, "Iw": gamma,
        "geometry": geom, "section": sec,
    }


def print_circular_hollow_section(D: float, t: float, unit: str = "cm") -> None:
    """
    打印圆管截面特性

    参数：
        D: 外径，单位：mm
        t: 壁厚，单位：mm
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
    """
    p = circular_hollow_section(D, t)
    L, A, I, u = _scale(unit)
    print("=" * 70)
    print("圆管截面特性（sectionproperties）")
    print("=" * 70)
    print(f"D={D:.1f} mm, t={t:.1f} mm, d={p['d']:.1f} mm")
    print("-" * 70)
    print(f"A={p['A']/A:.4f} {u}²  Ix={p['Ix']/I:.4f} {u}⁴  Iy={p['Iy']/I:.4f} {u}⁴")
    print(f"ix={p['ix']/L:.4f} {u}  iy={p['iy']/L:.4f} {u}")
    print(f"Wx={p['Wx']/(A*L):.4f} {u}³  Wy={p['Wy']/(A*L):.4f} {u}³")
    print(f"It={p['It']/I:.6f} {u}⁴  Iw={p['Iw']/(I*A):.4f} {u}⁶  q={p['q']:.4f} kg/m")
    print("=" * 70)


# ===== 向内卷边槽钢截面 =====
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
            - Ww1, Ww2: 翘曲截面模量 (mm⁴)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - z0, d: 剪心到 y 轴的距离 (mm)
            - e0: 剪心 x 坐标 (mm)
            - Iy1: 对剪心 y 轴的惯性矩 (mm⁴)
            - h, b, a, t, r_out: 几何参数 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
    """
    _section_require()
    r_out = r_out if r_out is not None else 2.5 * t  # 默认圆角半径
    # 创建 C 型钢几何模型
    geom = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
    geom.create_mesh(mesh_sizes=0)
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
    z0 = xc
    Iy1 = Iy + A * z0**2

    # 线密度
    q = A * DENSITY_STEEL / 1e6
    F_V = (2 * h + 2 * b + 2 * a) / A * 1000

    # 获取剪心坐标
    x_se, _ = sec.get_sc()        # 剪心坐标 (x_se, y_se)
    e0 = x_se

    # 计算扭转屈曲系数 k = sqrt(G*It/(E*Iw))
    k_mm = math.sqrt(G * J / (E * gamma)) if (J and gamma and gamma > 0) else None
    k = (k_mm / 10.0) if k_mm is not None else None  # 单位转换：mm⁻¹ → cm⁻¹

    # 计算翘曲截面模量 Wω1 = Iw/|ω_max|，Wω2 = Iw/|ω_min|
    Ww1, Ww2 = None, None
    omega_vals = _get_warping_omega(sec)
    if omega_vals and gamma and gamma > 0:
        om_max, om_min = max(omega_vals), min(omega_vals)
        if abs(om_max) > 1e-12:
            Ww1 = gamma / abs(om_max)
        if abs(om_min) > 1e-12:
            Ww2 = gamma / abs(om_min)

    return {
        "A": A, "Ix": Ix, "Iy": Iy, "ix": ix, "iy": iy,
        "Wx": min(zx_p, zx_m), "Wymin": min(zy_p, zy_m), "Wymax": max(zy_p, zy_m),
        "It": J, "Iw": gamma, "q": q, "xc": xc, "yc": yc, "z0": z0,
        "F_V": F_V, "Iy1": Iy1, "e0": e0, "k": k, "Ww1": Ww1, "Ww2": Ww2,
        "h": h, "b": b, "a": a, "t": t, "r_out": r_out, "d": z0,
        "Zx": min(Zx_p, Zx_m), "Zy": min(Zy_p, Zy_m), "Sx": Sx, "Sy": Sy,
        "Uy": gamma, "geometry": geom, "section": sec,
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
    print(f"z0={p['z0']/L:.4f} {u}  e0={p['e0']/L:.4f} {u}  It={p['It']/I:.6f} {u}⁴  Iw={p['Iw']/(I*A):.4f} {u}⁶")
    if p.get("k") is not None:
        print(f"k={p['k']:.6f} cm⁻¹", end="")
        if p.get("Ww1") is not None:
            print(f"  Wω1={p['Ww1']/1e4:.4f} {u}⁴", end="")
        if p.get("Ww2") is not None:
            print(f"  Wω2={p['Ww2']/1e4:.4f} {u}⁴", end="")
        print()
    print(f"q={p['q']:.4f} kg/m  F_V={p['F_V']:.3f} m⁻¹")
    print("=" * 70)


# ===== 焊接工字钢截面 =====
def welded_i_section(h: float, b: float, tw: float, tf: float) -> Dict:
    """
    计算焊接工字钢的截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        tw: 腹板厚度，单位：mm
        tf: 翼缘厚度，单位：mm

    返回：
        包含截面特性的字典，键包括：
            - A: 截面积 (mm²)
            - Ix, Iy: 对 x/y 轴的惯性矩 (mm⁴)
            - ix, iy: 对 x/y 轴的回转半径 (mm)
            - Wx, Wy: 弹性截面模量 (mm³)
            - Zx, Zy: 塑性截面模量 (mm³)
            - Sx, Sy: 静矩 (mm³)
            - Ip: 极惯性矩 (mm⁴)
            - It: 圣维南扭转常数 (mm⁴)
            - Wt: 扭转截面模量 (mm³)
            - Iw: 翘曲常数 (mm⁶)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - Av: 腹板剪切面积 (mm²)
            - h, b, tw, tf: 几何参数 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
    """
    _section_require()
    # 创建工字钢几何模型，圆角半径 r=0（焊接截面）
    geom = i_section(d=h, b=b, t_f=tf, t_w=tw, r=0, n_r=8)
    # 创建网格，网格大小为最小壁厚的 1/2
    geom.create_mesh(mesh_sizes=[min(tw, tf) / 2])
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

    # 扭转截面模量
    Wt = J / max(tf, tw) if J else 0
    # 腹板剪切面积
    Av = (h - 2 * tf) * tw
    # 周长
    u = 4 * b + 2 * (h - 2 * tf)

    return {
        "A": A, "Ix": Ix, "Iy": Iy, "ix": ix, "iy": iy,
        "Wx": min(zx_p, zx_m), "Wy": min(zy_p, zy_m),
        "Ip": Ix + Iy, "It": J, "Wt": Wt, "q": A * DENSITY_STEEL / 1e6,
        "xc": xc, "yc": yc, "Av": Av, "F_V": u / A * 1000,
        "h": h, "b": b, "tw": tw, "tf": tf,
        "Zx": min(Zx_p, Zx_m), "Zy": min(Zy_p, Zy_m), "Sx": Sx, "Sy": Sy,
        "Iw": gamma, "geometry": geom, "section": sec,
    }


def print_welded_i_section(h: float, b: float, tw: float, tf: float, unit: str = "cm") -> None:
    """
    打印焊接工字钢截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        tw: 腹板厚度，单位：mm
        tf: 翼缘厚度，单位：mm
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
    """
    p = welded_i_section(h, b, tw, tf)
    L, A, I, u = _scale(unit)
    print("=" * 70)
    print("焊接工字钢截面特性（sectionproperties）")
    print("=" * 70)
    print(f"h={p['h']:.1f} b={p['b']:.1f} tw={p['tw']:.1f} tf={p['tf']:.1f} mm")
    print("-" * 70)
    print(f"A={p['A']/A:.4f} {u}²  Ix={p['Ix']/I:.4f} {u}⁴  Iy={p['Iy']/I:.4f} {u}⁴")
    print(f"ix={p['ix']/L:.4f} {u}  iy={p['iy']/L:.4f} {u}")
    print(f"Wx={p['Wx']/(A*L):.4f}  Wy={p['Wy']/(A*L):.4f} {u}³  It={p['It']/I:.6f} {u}⁴  q={p['q']:.4f} kg/m")
    print("=" * 70)
