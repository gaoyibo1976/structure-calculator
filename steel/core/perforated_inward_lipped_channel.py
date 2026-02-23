"""
带孔冷弯内卷边槽钢（C型钢）截面特性计算模块

本模块专门用于计算带孔冷弯内卷边槽钢的截面特性，基于 sectionproperties 库。

主要功能：
    - perforated_inward_lipped_channel_section: 计算带孔 C 型钢的完整截面特性
    - print_perforated_inward_lipped_channel_section: 打印带孔 C 型钢的截面特性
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
from typing import Dict, Optional, List, Tuple

try:
    print("开始导入 sectionproperties 库...")
    import sectionproperties
    print("✓ sectionproperties 库导入成功")
    
    print("导入 Section...")
    from sectionproperties.analysis import Section
    print("✓ Section 导入成功")
    
    print("导入 cee_section...")
    from sectionproperties.pre.library import cee_section
    print("✓ cee_section 导入成功")
    
    print("导入 Geometry...")
    from sectionproperties.pre.geometry import Geometry
    print("✓ Geometry 导入成功")
    
    print("导入 Polygon...")
    from shapely import Polygon
    print("✓ Polygon 导入成功")
    
    _SP = True
except ImportError as e:
    print(f"✗ 导入失败: {e}")
    import traceback
    traceback.print_exc()
    _SP = False
except Exception as e:
    print(f"✗ 发生错误: {e}")
    import traceback
    traceback.print_exc()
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


def _create_hole(
    position: str, 
    start: float, 
    length: float, 
    t: float, 
    h: float, 
    b: float, 
    a: float, 
    r_out: float
) -> Tuple[float, float, float, float]:
    """
    内部辅助函数：创建孔洞的边界框

    坐标系统说明：
        - 原点位于截面外边缘的左下角
        - x轴向右为正
        - y轴向上为正
        - sectionproperties 的 cee_section 创建的是开口向右的 C 型钢

    参数：
        position: 孔洞位置，支持 "web", "top_flange", "bottom_flange"
        start: 孔洞起始位置（距离板件一端的距离）
        length: 孔洞长度
        t: 壁厚
        h: 截面高度
        b: 翼缘宽度
        a: 卷边长度
        r_out: 外圆角半径

    返回：
        tuple: (x1, y1, x2, y2) 孔洞的左下角和右上角坐标
    """
    
    if position == "web":
        # 腹板孔洞：按给定的起始点开洞
        # 确保孔洞不进入上下转角圆弧区域
        # 垂直方向边界（y坐标）
        min_y = r_out  # 下边界，确保不进入下圆弧
        max_y = h - r_out  # 上边界，确保不进入上圆弧
        
        # 腹板孔洞的x坐标（原点在外边缘的左下角点）
        x1 = 0  # 左边界
        x2 = t  # 右边界
        y1 = start  # 起始位置
        y2 = start + length  # 结束位置
        
        # 检查洞口是否进入圆弧区域
        if start < min_y or start + length > max_y:
            raise ValueError(f"腹板孔洞位置或长度无效，会进入圆弧区域。起始位置应≥{min_y}，终点位置应≤{max_y}")
        
        # 确保洞口长度为正
        if length <= 0:
            raise ValueError("腹板孔洞长度必须大于0")
    elif position == "top_flange":
        # 上翼缘孔洞：按给定的起始点开洞
        # 确保孔洞不进入转角圆弧区域
        # 水平方向边界（x坐标）
        # 翼缘洞口位置计算（与卷边尺寸a无关）
        # 最小起始位置：r_out（距离翼缘内侧边缘）
        # 最大终点位置：b - r_out（距离翼缘内侧边缘）
        min_start = r_out
        max_end = b - r_out
        
        # 检查洞口是否进入圆弧区域
        if start < min_start or start + length > max_end:
            raise ValueError(f"上翼缘孔洞位置或长度无效，会进入圆弧区域。起始位置应≥{min_start}，终点位置应≤{max_end}")
        
        # 计算绝对坐标（从腹板左边缘算起）
        x1 = start  # 左边界
        x2 = start + length  # 右边界
        
        # 垂直方向边界（y坐标）
        y1 = h - t  # 下边界
        y2 = h  # 上边界
    elif position == "bottom_flange":
        # 下翼缘孔洞：按给定的起始点开洞
        # 确保孔洞不进入转角圆弧区域
        # 水平方向边界（x坐标）
        # 翼缘洞口位置计算（与卷边尺寸a无关）
        # 最小起始位置：r_out（距离翼缘内侧边缘）
        # 最大终点位置：b - r_out（距离翼缘内侧边缘）
        min_start = r_out
        max_end = b - r_out
        
        # 检查洞口是否进入圆弧区域
        if start < min_start or start + length > max_end:
            raise ValueError(f"下翼缘孔洞位置或长度无效，会进入圆弧区域。起始位置应≥{min_start}，终点位置应≤{max_end}")
        
        # 计算绝对坐标（从腹板左边缘算起）
        x1 = start  # 左边界
        x2 = start + length  # 右边界
        
        # 垂直方向边界（y坐标）
        y1 = 0  # 下边界
        y2 = t  # 上边界
    else:
        raise ValueError(f"Invalid hole position: {position}")
    
    return x1, y1, x2, y2


def perforated_inward_lipped_channel_section(
    h: float, 
    b: float, 
    a: float, 
    t: float, 
    r_out: Optional[float] = None,
    web_hole: Optional[Dict] = None,
    top_flange_hole: Optional[Dict] = None,
    bottom_flange_hole: Optional[Dict] = None
) -> Dict:
    """
    计算带孔向内卷边 C 型钢的截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        a: 卷边长度，单位：mm
        t: 壁厚，单位：mm
        r_out: 外圆角半径，单位：mm，默认 2.5*t
        web_hole: 腹板孔洞参数，字典格式：{"start": float, "length": float}
        top_flange_hole: 上翼缘孔洞参数，字典格式：{"start": float, "length": float}
        bottom_flange_hole: 下翼缘孔洞参数，字典格式：{"start": float, "length": float}

    返回：
        包含截面特性的字典，键包括：
            - A: 截面积 (mm²)
            - Ix, Iy: 对 x/y 轴的惯性矩 (mm⁴)
            - ix, iy: 对 x/y 轴的回转半径 (mm)
            - Wx1, Wx2: x 方向弹性截面模量 (mm³)
            - Wy1, Wy2: y 方向弹性截面模量 (mm³)
            - Wymin, Wymax: y 方向最小/最大弹性截面模量 (mm³)
            - Wpx1, Wpx2: x 方向塑性截面模量 (mm³)
            - Wpy1, Wpy2: y 方向塑性截面模量 (mm³)
            - Sx, Sy: 静矩 (mm³)
            - It: 圣维南扭转常数 (mm⁴)
            - Iw: 翘曲常数 (mm⁶)
            - k: 扭转屈曲系数 (cm⁻¹)
            - q: 线密度 (kg/m)
            - xc, yc: 形心坐标 (mm)
            - z0: 剪心到腹板边缘的距离 (mm)
            - F_V: 形状系数 (m⁻¹)
            - Iy1: 对剪心 y 轴的惯性矩 (mm⁴)
            - x1_se: 剪切中心在主惯性轴1上的坐标 (mm)（相对于形心）
            - y2_se: 剪切中心在主惯性轴2上的坐标 (mm)（相对于形心）
            - e0: 剪心到形心轴的距离 (mm)（取正值）
            - Ww1, Ww2: 翘曲截面模量 (mm⁴)
            - h, b, a, t, r_out: 几何参数 (mm)
            - geometry: sectionproperties 几何对象
            - section: sectionproperties Section 对象
    """
    _section_require()
    r_out = r_out if r_out is not None else 2.5 * t  # 默认圆角半径
    
    # 创建 C 型钢几何模型
    geom = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
    
    # 处理孔洞
    if web_hole or top_flange_hole or bottom_flange_hole:
        # 使用 sectionproperties 库的正确方法来处理孔洞
        from shapely import Polygon
        
        # 获取基础几何的 Shapely 对象
        base_shapely_geom = geom.geom
        
        # 处理腹板孔洞
        if web_hole:
            x1, y1, x2, y2 = _create_hole(
                "web", 
                web_hole["start"], 
                web_hole["length"], 
                t, h, b, a, r_out
            )
            # 创建孔洞的 Polygon 对象
            hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
            # 执行差集操作
            base_shapely_geom = base_shapely_geom.difference(hole)
        
        # 处理上翼缘孔洞
        if top_flange_hole:
            x1, y1, x2, y2 = _create_hole(
                "top_flange", 
                top_flange_hole["start"], 
                top_flange_hole["length"], 
                t, h, b, a, r_out
            )
            # 创建孔洞的 Polygon 对象
            hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
            # 执行差集操作
            base_shapely_geom = base_shapely_geom.difference(hole)
        
        # 处理下翼缘孔洞
        if bottom_flange_hole:
            x1, y1, x2, y2 = _create_hole(
                "bottom_flange", 
                bottom_flange_hole["start"], 
                bottom_flange_hole["length"], 
                t, h, b, a, r_out
            )
            # 创建孔洞的 Polygon 对象
            hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
            # 执行差集操作
            base_shapely_geom = base_shapely_geom.difference(hole)
        
        # 使用基础几何对象创建新的几何对象
        # 确保使用正确的初始化方法
        from sectionproperties.pre.geometry import Geometry, CompoundGeometry
        from shapely.geometry import MultiPolygon
        
        # 检查是否为 MultiPolygon
        if isinstance(base_shapely_geom, MultiPolygon):
            # 对于 MultiPolygon，需要分别创建 Geometry 对象然后组合
            geometries = []
            for part in base_shapely_geom.geoms:
                geometries.append(Geometry(part))
            # 创建 CompoundGeometry
            geom = CompoundGeometry(geometries)
        else:
            # 对于普通 Polygon，直接创建 Geometry
            # 检查 Geometry 类的初始化参数
            import inspect
            sig = inspect.signature(Geometry.__init__)
            params = list(sig.parameters.keys())
            
            # 根据初始化参数选择正确的方法
            if 'geom' in params:
                # 如果接受 geom 参数
                geom = Geometry(geom=base_shapely_geom)
            else:
                # 如果直接接受几何对象
                geom = Geometry(base_shapely_geom)
    
    # 创建网格并计算截面特性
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


def print_perforated_inward_lipped_channel_section(
    h: float, 
    b: float, 
    a: float, 
    t: float, 
    r_out: Optional[float] = None,
    web_hole: Optional[Dict] = None,
    top_flange_hole: Optional[Dict] = None,
    bottom_flange_hole: Optional[Dict] = None,
    unit: str = "cm",
    plot: bool = True
) -> None:
    """
    打印带孔向内卷边槽钢截面特性

    参数：
        h: 截面高度，单位：mm
        b: 翼缘宽度，单位：mm
        a: 卷边长度，单位：mm
        t: 壁厚，单位：mm
        r_out: 外圆角半径，单位：mm，默认 2.5*t
        web_hole: 腹板孔洞参数，字典格式：{"start": float, "length": float}
        top_flange_hole: 上翼缘孔洞参数，字典格式：{"start": float, "length": float}
        bottom_flange_hole: 下翼缘孔洞参数，字典格式：{"start": float, "length": float}
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
        plot: 是否绘制截面图形，默认 True
    """
    p = perforated_inward_lipped_channel_section(
        h, b, a, t, r_out=r_out,
        web_hole=web_hole,
        top_flange_hole=top_flange_hole,
        bottom_flange_hole=bottom_flange_hole
    )
    L, A, I, u = _scale(unit)
    
    # 绘制截面图形
    if plot:
        try:
            print("开始绘制截面图形...")
            print(f"几何对象类型: {type(p['geometry'])}")
            fig = p["geometry"].plot_geometry()
            fig.suptitle("带孔向内卷边槽钢截面")
            fig.tight_layout()
            # 保存图形到文件
            fig.savefig(f"perforated_channel_{h}_{b}_{a}_{t}.png")
            print(f"图形已保存为 perforated_channel_{h}_{b}_{a}_{t}.png")
            # 尝试显示图形
            try:
                fig.show()
                print("图形显示成功！")
            except Exception as e:
                print(f"图形显示时出错（但已保存到文件）: {e}")
        except Exception as e:
            print(f"绘制截面图形时出错: {e}")
            import traceback
            traceback.print_exc()
    
    print("=" * 80)
    print("带孔向内卷边槽钢截面特性（sectionproperties）")
    print("=" * 80)
    print(f"几何参数: h={p['h']:.1f} b={p['b']:.1f} a={p['a']:.1f} t={p['t']:.1f} r_out={p['r_out']:.1f} mm")
    
    # 打印孔洞信息
    if web_hole:
        print(f"腹板孔洞: 起始位置={web_hole['start']:.1f} mm, 长度={web_hole['length']:.1f} mm")
    if top_flange_hole:
        print(f"上翼缘孔洞: 起始位置={top_flange_hole['start']:.1f} mm, 长度={top_flange_hole['length']:.1f} mm")
    if bottom_flange_hole:
        print(f"下翼缘孔洞: 起始位置={bottom_flange_hole['start']:.1f} mm, 长度={bottom_flange_hole['length']:.1f} mm")
    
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
    try:
        # 测试用例1：仅腹板带孔
        print("测试用例1：仅腹板带孔")
        print_perforated_inward_lipped_channel_section(
            h=100, 
            b=50, 
            a=15, 
            t=2.0, 
            web_hole={"start": 20, "length": 40},
            unit="mm",
            plot=True
        )
        
        print("\n" + "=" * 80 + "\n")
        
        # 测试用例2：腹板和上下翼缘都带孔
        print("测试用例2：腹板和上下翼缘都带孔")
        print_perforated_inward_lipped_channel_section(
            h=100, 
            b=50, 
            a=15, 
            t=2.0, 
            web_hole={"start": 20, "length": 40},
            top_flange_hole={"start": 10, "length": 20},
            bottom_flange_hole={"start": 10, "length": 20},
            unit="mm",
            plot=True
        )
        
        print("\n" + "=" * 80 + "\n")
        
        # 测试用例3：无孔洞（验证与原模块结果一致）
        print("测试用例3：无孔洞（验证与原模块结果一致）")
        print_perforated_inward_lipped_channel_section(
            h=100, 
            b=50, 
            a=15, 
            t=2.0, 
            unit="mm",
            plot=True
        )
    except Exception as e:
        print(f"测试过程中出错: {e}")
        import traceback
        traceback.print_exc()
