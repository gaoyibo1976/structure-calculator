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
    try:
        # 2.1.x 的 Section 位于 analysis.section 子模块。
        from sectionproperties.analysis.section import Section
    except ImportError:
        from sectionproperties.analysis import Section
    try:
        # sectionproperties 2.1.x 起将钢截面构造器移到 steel_sections 子模块。
        from sectionproperties.pre.library.steel_sections import (
            circular_hollow_section as sp_chs,
            cee_section,
            i_section,
        )
    except ImportError:
        # 兼容仍从 library 顶层导出的旧版本。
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
    # get_s() 才是形心轴塑性截面模量；get_zp() 是主轴弹性模量，
    # get_As()/get_as() 是剪切面积，二者均不可当成塑性模量或静矩。
    Zx, Zy = sec.get_s()
    # 半截面对形心轴的静矩，用于剪应力 Q 计算；圆环两个方向相同。
    Sx = Sy = (D ** 3 - d ** 3) / 12.0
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
        "Zx": Zx, "Zy": Zy,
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
# 从独立模块导入，保持向后兼容
from steel.core.inward_lipped_channel import (
    inward_lipped_channel_section,
    print_inward_lipped_channel_section
)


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
    # get_s() 返回形心轴塑性截面模量，不能误用主轴弹性模量 get_zp()。
    Zx, Zy = sec.get_s()
    h0 = h - 2.0 * tf
    # 双轴对称焊接H形：半个截面对形心轴的静矩解析值（供剪应力Q使用）。
    Sx = b * tf * (h - tf) / 2.0 + h0 ** 2 * tw / 8.0
    Sy = tf * b ** 2 / 4.0 + tw ** 2 * h0 / 8.0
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
        "Zx": Zx, "Zy": Zy, "Sx": Sx, "Sy": Sy,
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
