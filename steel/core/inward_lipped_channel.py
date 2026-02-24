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
from typing import Dict, Optional, Tuple, Union, List
import time
import os

# 导入最新版本的 sectionproperties
try:
    from sectionproperties.analysis.section import Section
    from sectionproperties.pre.library.steel_sections import cee_section
    from sectionproperties.pre.geometry import Geometry, CompoundGeometry
    from shapely import Polygon
    from shapely.geometry import MultiPolygon
    _SP = True
except ImportError:
    _SP = False

# 钢材常量定义
E = 206000.0  # 钢材弹性模量，单位：MPa
G = 79000.0   # 钢材剪切模量，单位：MPa
DENSITY_STEEL = 7850.0  # 钢材密度，单位：kg/m³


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
    内部辅助函数：创建孔洞的边界框坐标

    坐标系统说明：
        - 原点位于截面外边缘的左下角
        - x轴向右为正方向
        - y轴向上为正方向
        - sectionproperties 的 cee_section 创建的是开口向右的 C 型钢

    参数：
        position: 孔洞位置，支持 "web"（腹板）, "top_flange"（上翼缘）, "bottom_flange"（下翼缘）
        start: 孔洞起始位置（距离板件一端的距离，单位：mm）
        length: 孔洞长度（单位：mm）
        t: 壁厚（单位：mm）
        h: 截面高度（单位：mm）
        b: 翼缘宽度（单位：mm）
        a: 卷边长度（单位：mm）
        r_out: 外圆角半径（单位：mm）

    返回：
        tuple: (x1, y1, x2, y2) 孔洞的左下角和右上角坐标（单位：mm）

    异常：
        ValueError: 当孔洞位置无效时
        ValueError: 当孔洞长度小于等于0时
        ValueError: 当孔洞进入转角圆弧区域时
    """
    
    if position == "web":
        # 腹板孔洞：按给定的起始点开洞
        # 确保孔洞不进入上下转角圆弧区域
        # 垂直方向边界（y坐标）
        min_y = r_out  # 下边界，确保不进入下圆弧
        max_y = h - r_out  # 上边界，确保不进入上圆弧
        
        # 腹板孔洞的x坐标（原点在外边缘的左下角点）
        x1 = 0  # 左边界
        x2 = t  # 右边界（孔洞宽度等于壁厚）
        y1 = start  # 起始位置（距离下翼缘的距离）
        y2 = start + length  # 结束位置
        
        # 检查洞口是否进入圆弧区域
        if start < min_y or start + length > max_y:
            raise ValueError(
                f"腹板孔洞位置或长度无效，会进入圆弧区域。" 
                f"起始位置应≥{min_y}mm，终点位置应≤{max_y}mm"
            )
        
        # 确保洞口长度为正
        if length <= 0:
            raise ValueError("腹板孔洞长度必须大于0mm")
            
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
            raise ValueError(
                f"上翼缘孔洞位置或长度无效，会进入圆弧区域。" 
                f"起始位置应≥{min_start}mm，终点位置应≤{max_end}mm"
            )
        
        # 计算绝对坐标（从腹板左边缘算起）
        x1 = start  # 左边界（距离腹板的距离）
        x2 = start + length  # 右边界
        
        # 垂直方向边界（y坐标）
        y1 = h - t  # 下边界
        y2 = h  # 上边界（孔洞宽度等于壁厚）
        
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
            raise ValueError(
                f"下翼缘孔洞位置或长度无效，会进入圆弧区域。" 
                f"起始位置应≥{min_start}mm，终点位置应≤{max_end}mm"
            )
        
        # 计算绝对坐标（从腹板左边缘算起）
        x1 = start  # 左边界（距离腹板的距离）
        x2 = start + length  # 右边界
        
        # 垂直方向边界（y坐标）
        y1 = 0  # 下边界
        y2 = t  # 上边界（孔洞宽度等于壁厚）
        
    else:
        raise ValueError(f"无效的孔洞位置: {position}。支持的位置有：'web', 'top_flange', 'bottom_flange'")
    
    return x1, y1, x2, y2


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
    h: float, b: float, a: float, t: float, r_out: Optional[float] = None,
    web_hole: Optional[Union[Dict, List[Dict]]] = None,
    top_flange_hole: Optional[Dict] = None,
    bottom_flange_hole: Optional[Dict] = None
) -> Dict:
    """
    计算向内卷边 C 型钢的完整截面特性

    功能说明：
        本函数基于 sectionproperties 库，计算向内卷边槽钢（C型钢）的毛截面特性和有效净截面特性。
        当指定孔洞参数时，会计算带孔洞的有效净截面特性。

    参数：
        h: 截面高度（单位：mm）
        b: 翼缘宽度（单位：mm）
        a: 卷边长度（单位：mm）
        t: 壁厚（单位：mm）
        r_out: 外圆角半径（单位：mm），默认值为 2.5*t
        web_hole: 腹板孔洞参数，字典格式或字典列表：{"start": float, "length": float}，
                  start 为孔洞起始位置（距离下翼缘的距离，单位：mm），
                  length 为孔洞长度（单位：mm），
                  支持多个孔洞（传入字典列表）
        top_flange_hole: 上翼缘孔洞参数，字典格式：{"start": float, "length": float}，
                        start 为孔洞起始位置（距离腹板的距离，单位：mm），
                        length 为孔洞长度（单位：mm）
        bottom_flange_hole: 下翼缘孔洞参数，字典格式：{"start": float, "length": float}，
                           start 为孔洞起始位置（距离腹板的距离，单位：mm），
                           length 为孔洞长度（单位：mm）

    返回：
        Dict: 包含截面特性的字典，键包括：
            # 毛截面特性（无论是否有孔洞都会返回）
            - A: 毛截面面积 (mm²)
            - Ix, Iy: 毛截面对 x/y 轴的惯性矩 (mm⁴)
            - ix, iy: 毛截面对 x/y 轴的回转半径 (mm)
            - Wx1, Wx2: 毛截面 x 方向弹性截面模量 (mm³)
            - Wy1, Wy2: 毛截面 y 方向弹性截面模量 (mm³)
            - Wymin, Wymax: 毛截面 y 方向最小/最大弹性截面模量 (mm³)
            - Wpx1, Wpx2: 毛截面 x 方向塑性截面模量 (mm³)
            - Wpxmin, Wpxmax: 毛截面 x 方向最小/最大塑性截面模量 (mm³)
            - Wpy1, Wpy2: 毛截面 y 方向塑性截面模量 (mm³)
            - Wpymin, Wpymax: 毛截面 y 方向最小/最大塑性截面模量 (mm³)
            - Sx, Sy: 毛截面静矩 (mm³)
            - It: 毛截面圣维南扭转常数 (mm⁴)
            - Iw: 毛截面翘曲常数 (mm⁶)
            - k: 毛截面扭转屈曲系数 (cm⁻¹)
            - q: 线密度 (kg/m)
            - xc, yc: 毛截面形心坐标 (mm)
            - z0: 剪心到腹板边缘的距离 (mm)
            - F_V: 形状系数 (m⁻¹)
            - Iy1: 对剪心 y 轴的惯性矩 (mm⁴)
            - x1_se: 剪切中心在主惯性轴1上的坐标 (mm)（相对于形心）
            - y2_se: 剪切中心在主惯性轴2上的坐标 (mm)（相对于形心）
            - e0: 剪心到形心轴的距离 (mm)（取正值）
            - Ww1, Ww2: 毛截面翘曲截面模量 (mm⁴)
            - h, b, a, t, r_out: 几何参数 (mm)
            - geometry: 毛截面 sectionproperties 几何对象
            - section: 毛截面 sectionproperties Section 对象
            
            # 仅在有洞口时输出的有效净截面特性
            - Aen: 有效净截面面积 (mm²)
            - xcen, ycen: 有效净截面形心坐标 (mm)
            - Ienx, Ieny: 有效净截面对 x/y 轴的惯性矩 (mm⁴)
            - ienx, ieny: 有效净截面对 x/y 轴的回转半径 (mm)
            - Wenx1, Wenx2: 有效净截面 x 方向弹性截面模量 (mm³)
            - Weny1, Weny2: 有效净截面 y 方向弹性截面模量 (mm³)
            - Wenymin, Wenymax: 有效净截面 y 方向最小/最大弹性截面模量 (mm³)
            - geometry_n: 有效净截面 sectionproperties 几何对象
            - section_n: 有效净截面 sectionproperties Section 对象

    异常：
        ImportError: 当 sectionproperties 库未安装时
        ValueError: 当孔洞参数无效时（如孔洞进入圆弧区域）
    """
    # 检查 sectionproperties 库是否可用
    if not _SP:
        raise ImportError("需要 sectionproperties 库，请运行: pip install sectionproperties")

    # 设置默认圆角半径（如果未指定）
    r_out = r_out if r_out is not None else 2.5 * t  # 默认圆角半径为壁厚的2.5倍
    
    # 步骤1：计算毛截面特性（无孔洞）
    # 创建毛截面几何模型
    geom = cee_section(
        d=h,  # 截面高度
        b=b,  # 翼缘宽度
        l=a,  # 卷边长度
        t=t,  # 壁厚
        r_out=r_out,  # 外圆角半径
        n_r=8  # 圆角处的分段数
    )
    
    # 创建网格（用于有限元分析）
    geom.create_mesh(mesh_sizes=1.0)  # 网格尺寸设为1.0mm
    
    # 创建截面对象并计算特性
    sec = Section(geometry=geom)
    sec.calculate_geometric_properties()   # 计算几何特性（面积、形心、惯性矩等）
    sec.calculate_plastic_properties()     # 计算塑性特性（塑性截面模量等）
    sec.calculate_warping_properties()     # 计算翘曲特性（扭转常数、翘曲常数等）
    
    # 获取毛截面特性
    A = sec.get_area()              # 毛截面面积
    xc, yc = sec.get_c()           # 毛截面形心坐标
    Ix, Iy, _ = sec.get_ic()       # 毛截面对形心轴的惯性矩（Ix为绕x轴，Iy为绕y轴）
    Wx1, Wx2, Wy1, Wy2 = sec.get_z()  # 毛截面弹性截面模量
    Wpx1, Wpx2, Wpy1, Wpy2 = sec.get_zp()  # 毛截面塑性截面模量
    Sx, Sy = sec.get_as()          # 毛截面静矩
    It = sec.get_j()                 # 毛截面圣维南扭转常数
    Iw = sec.get_gamma()         # 毛截面翘曲常数
    
    # 计算毛截面回转半径
    ix = math.sqrt(Ix / A) if A else 0.0  # 绕x轴的回转半径
    iy = math.sqrt(Iy / A) if A else 0.0  # 绕y轴的回转半径
    
    # 计算毛截面形状系数
    # 形状系数 F_V = 周长 / 面积，单位转换为 m⁻¹
    F_V = (2 * h + 2 * b + 2 * a) / A * 1000
    
    # 计算毛截面扭转屈曲系数
    # k = sqrt(G*It/(E*Iw))，单位转换为 cm⁻¹
    k_mm = math.sqrt(G * It / (E * Iw)) if (It and Iw and Iw > 0) else 0.0
    k = (k_mm * 10.0)  # 单位转换：mm⁻¹ → cm⁻¹
    
    # 计算毛截面翘曲截面模量
    Ww1 = 0.0  # 翘曲截面模量1
    Ww2 = 0.0  # 翘曲截面模量2
    if Iw and Iw > 0 and hasattr(sec.section_props, 'omega'):
        import numpy as np
        omega = np.array(sec.section_props.omega)  # 获取翘曲函数值
        tol = 1e-6  # 容差
        valid_omega = omega[np.abs(omega) > tol]  # 过滤掉接近0的值
        omega_pos = valid_omega[valid_omega > 0]  # 正翘曲值
        omega_neg = valid_omega[valid_omega < 0]  # 负翘曲值
        
        if len(omega_pos) > 0 and len(omega_neg) > 0:
            max_pos = np.max(omega_pos)  # 最大正翘曲值
            min_neg = np.min(omega_neg)  # 最小负翘曲值
            abs_values = sorted([np.abs(max_pos), np.abs(min_neg)])  # 按绝对值排序
            omega1 = abs_values[0]  # 较小的绝对值
            omega2 = abs_values[1]  # 较大的绝对值
            
            # 直接计算翘曲截面模量
            Ww1 = Iw / omega1  # 翘曲截面模量1
            Ww2 = Iw / omega2  # 翘曲截面模量2
    
    # 计算毛截面其他特性
    Iy1 = Iy + A * xc**2  # 对剪心 y 轴的惯性矩
    q = A * DENSITY_STEEL / 1e6  # 线密度（kg/m）
    x_se, y_se = sec.get_sc()        # 全局坐标系的剪心坐标
    x1_se = x_se - xc                # 主惯性轴1剪切中心坐标（相对于形心）
    y2_se = y_se - yc                # 主惯性轴2剪切中心坐标（相对于形心）
    e0 = -x1_se                  # e0 是剪心到腹板边缘的距离（取正值）
    
    # 计算毛截面截面模量的最大最小值
    Wymin = min(Wy1, Wy2)    # y方向最小弹性截面模量
    Wymax = max(Wy1, Wy2)    # y方向最大弹性截面模量
    Wpxmin = min(Wpx1, Wpx2)  # x方向最小塑性截面模量
    Wpxmax = max(Wpx1, Wpx2)  # x方向最大塑性截面模量
    Wpymin = min(Wpy1, Wpy2)  # y方向最小塑性截面模量
    Wpymax = max(Wpy1, Wpy2)  # y方向最大塑性截面模量
    
    # 步骤2：准备返回字典，包含毛截面特性
    result = {
        "A": A,          # 毛截面面积 (mm²)
        "Ix": Ix,        # 毛截面对x轴的惯性矩 (mm⁴)
        "Iy": Iy,        # 毛截面对y轴的惯性矩 (mm⁴)
        "ix": ix,        # 毛截面绕x轴的回转半径 (mm)
        "iy": iy,        # 毛截面绕y轴的回转半径 (mm)
        "Wx1": Wx1,      # 毛截面x方向弹性截面模量1 (mm³)
        "Wx2": Wx2,      # 毛截面x方向弹性截面模量2 (mm³)
        "Wy1": Wy1,      # 毛截面y方向弹性截面模量1 (mm³)
        "Wy2": Wy2,      # 毛截面y方向弹性截面模量2 (mm³)
        "Wymin": Wymin,  # 毛截面y方向最小弹性截面模量 (mm³)
        "Wymax": Wymax,  # 毛截面y方向最大弹性截面模量 (mm³)
        "Wpx1": Wpx1,    # 毛截面x方向塑性截面模量1 (mm³)
        "Wpx2": Wpx2,    # 毛截面x方向塑性截面模量2 (mm³)
        "Wpxmin": Wpxmin,  # 毛截面x方向最小塑性截面模量 (mm³)
        "Wpxmax": Wpxmax,  # 毛截面x方向最大塑性截面模量 (mm³)
        "Wpy1": Wpy1,    # 毛截面y方向塑性截面模量1 (mm³)
        "Wpy2": Wpy2,    # 毛截面y方向塑性截面模量2 (mm³)
        "Wpymin": Wpymin,  # 毛截面y方向最小塑性截面模量 (mm³)
        "Wpymax": Wpymax,  # 毛截面y方向最大塑性截面模量 (mm³)
        "Sx": Sx,        # 毛截面x方向静矩 (mm³)
        "Sy": Sy,        # 毛截面y方向静矩 (mm³)
        "It": It,        # 毛截面圣维南扭转常数 (mm⁴)
        "Iw": Iw,        # 毛截面翘曲常数 (mm⁶)
        "k": k,          # 毛截面扭转屈曲系数 (cm⁻¹)
        "q": q,          # 毛截面线密度 (kg/m)
        "xc": xc,        # 毛截面形心x坐标 (mm)
        "yc": yc,        # 毛截面形心y坐标 (mm)
        "z0": xc,        # 剪心到腹板边缘的距离 (mm)
        "F_V": F_V,      # 毛截面形状系数 (m⁻¹)
        "Iy1": Iy1,      # 毛截面对剪心y轴的惯性矩 (mm⁴)
        "x1_se": x1_se,  # 剪切中心在主惯性轴1上的坐标 (mm)（相对于形心）
        "y2_se": y2_se,  # 剪切中心在主惯性轴2上的坐标 (mm)（相对于形心）
        "e0": e0,        # 剪心到形心轴的距离 (mm)
        "Ww1": Ww1,      # 毛截面翘曲截面模量1 (mm⁴)
        "Ww2": Ww2,      # 毛截面翘曲截面模量2 (mm⁴)
        "h": h,          # 截面高度 (mm)
        "b": b,          # 翼缘宽度 (mm)
        "a": a,          # 卷边长度 (mm)
        "t": t,          # 壁厚 (mm)
        "r_out": r_out,  # 外圆角半径 (mm)
        "geometry": geom,  # 毛截面几何对象
        "section": sec,    # 毛截面对象
    }
    
    # 步骤3：判断是否有洞口
    has_holes = web_hole or top_flange_hole or bottom_flange_hole
    
    # 步骤4：如果有洞口，计算有效净截面特性
    if has_holes:
        # 创建基础几何模型（用于开洞）
        geom_base = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
        base_shapely_geom = geom_base.geom  # 获取基础几何的 Shapely 多边形
        
        # 处理腹板孔洞
        if web_hole:
            try:
                # 确保web_hole是列表格式
                web_holes = web_hole if isinstance(web_hole, list) else [web_hole]
                
                # 遍历处理每个孔洞
                for i, hole_data in enumerate(web_holes):
                    # 计算孔洞的边界坐标
                    x1, y1, x2, y2 = _create_hole(
                        "web", 
                        hole_data["start"], 
                        hole_data["length"], 
                        t, h, b, a, r_out
                    )
                    print(f"腹板孔洞 {i+1} 坐标: ({x1}, {y1}) - ({x2}, {y2})")
                    
                    # 创建孔洞多边形
                    hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
                    print(f"孔洞 {i+1} 多边形: {hole}")
                    
                    # 从基础几何中减去孔洞
                    print(f"基础几何类型: {type(base_shapely_geom)}")
                    base_shapely_geom = base_shapely_geom.difference(hole)
                    print(f"差集后的几何类型: {type(base_shapely_geom)}")
            except Exception as e:
                print(f"处理腹板孔洞时出错: {e}")
                import traceback
                traceback.print_exc()
        
        # 处理上翼缘孔洞
        if top_flange_hole:
            try:
                # 计算孔洞的边界坐标
                x1, y1, x2, y2 = _create_hole(
                    "top_flange", 
                    top_flange_hole["start"], 
                    top_flange_hole["length"], 
                    t, h, b, a, r_out
                )
                print(f"上翼缘孔洞坐标: ({x1}, {y1}) - ({x2}, {y2})")
                
                # 创建孔洞多边形并从基础几何中减去
                hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
                base_shapely_geom = base_shapely_geom.difference(hole)
            except Exception as e:
                print(f"处理上翼缘孔洞时出错: {e}")
                import traceback
                traceback.print_exc()
        
        # 处理下翼缘孔洞
        if bottom_flange_hole:
            try:
                # 计算孔洞的边界坐标
                x1, y1, x2, y2 = _create_hole(
                    "bottom_flange", 
                    bottom_flange_hole["start"], 
                    bottom_flange_hole["length"], 
                    t, h, b, a, r_out
                )
                print(f"下翼缘孔洞坐标: ({x1}, {y1}) - ({x2}, {y2})")
                
                # 创建孔洞多边形并从基础几何中减去
                hole = Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
                base_shapely_geom = base_shapely_geom.difference(hole)
            except Exception as e:
                print(f"处理下翼缘孔洞时出错: {e}")
                import traceback
                traceback.print_exc()
        
        # 创建有效净截面几何对象
        if isinstance(base_shapely_geom, MultiPolygon):
            # 对于 MultiPolygon（不连续的几何），需要分别创建 Geometry 对象然后组合
            geometries = []
            for part in base_shapely_geom.geoms:
                geometries.append(Geometry(part))
            # 创建 CompoundGeometry（复合几何）
            geom_net = CompoundGeometry(geometries)
        else:
            # 对于普通 Polygon（连续的几何），直接创建 Geometry
            geom_net = Geometry(base_shapely_geom)
        
        # 计算有效净截面特性
        geom_net.create_mesh(mesh_sizes=1.0)  # 创建网格
        sec_net = Section(geometry=geom_net)  # 创建截面对象
        sec_net.calculate_geometric_properties()   # 计算几何特性
        sec_net.calculate_plastic_properties()     # 计算塑性特性
        
        # 获取有效净截面特性
        Aen = sec_net.get_area()              # 有效净截面面积
        xcen, ycen = sec_net.get_c()           # 有效净截面形心坐标
        Ienx, Ieny, _ = sec_net.get_ic()       # 有效净截面对形心轴的惯性矩
        Wenx1, Wenx2, Weny1, Weny2 = sec_net.get_z()  # 有效净截面弹性截面模量
        
        # 计算有效净截面回转半径
        ienx = math.sqrt(Ienx / Aen) if Aen else 0.0  # 绕x轴的回转半径
        ieny = math.sqrt(Ieny / Aen) if Aen else 0.0  # 绕y轴的回转半径
        
        # 计算有效净截面截面模量的最大最小值
        Wenymin = min(Weny1, Weny2)  # y方向最小弹性截面模量
        Wenymax = max(Weny1, Weny2)  # y方向最大弹性截面模量
        
        # 添加有效净截面特性到返回字典
        result.update({
            "Aen": Aen,        # 有效净截面面积 (mm²)
            "xcen": xcen,      # 有效净截面形心x坐标 (mm)
            "ycen": ycen,      # 有效净截面形心y坐标 (mm)
            "Ienx": Ienx,      # 有效净截面对x轴的惯性矩 (mm⁴)
            "Ieny": Ieny,      # 有效净截面对y轴的惯性矩 (mm⁴)
            "ienx": ienx,      # 有效净截面绕x轴的回转半径 (mm)
            "ieny": ieny,      # 有效净截面绕y轴的回转半径 (mm)
            "Wenx1": Wenx1,    # 有效净截面x方向弹性截面模量1 (mm³)
            "Wenx2": Wenx2,    # 有效净截面x方向弹性截面模量2 (mm³)
            "Weny1": Weny1,    # 有效净截面y方向弹性截面模量1 (mm³)
            "Weny2": Weny2,    # 有效净截面y方向弹性截面模量2 (mm³)
            "Wenymin": Wenymin,  # 有效净截面y方向最小弹性截面模量 (mm³)
            "Wenymax": Wenymax,  # 有效净截面y方向最大弹性截面模量 (mm³)
            "geometry_n": geom_net,  # 有效净截面几何对象
            "section_n": sec_net,    # 有效净截面对象
        })
    
    # 返回包含所有截面特性的字典
    return result


def print_inward_lipped_channel_section(
    h: float, b: float, a: float, t: float,
    r_out: Optional[float] = None, unit: str = "cm",
    web_hole: Optional[Union[Dict, List[Dict]]] = None,
    top_flange_hole: Optional[Dict] = None,
    bottom_flange_hole: Optional[Dict] = None,
    show_plot: bool = False
) -> None:
    """
    打印向内卷边槽钢截面特性

    功能说明：
        本函数调用 inward_lipped_channel_section 计算截面特性，然后以指定单位打印结果。

    参数：
        h: 截面高度（单位：mm）
        b: 翼缘宽度（单位：mm）
        a: 卷边长度（单位：mm）
        t: 壁厚（单位：mm）
        r_out: 外圆角半径（单位：mm），默认值为 2.5*t
        unit: 打印时使用的单位，支持 "mm" 或 "cm"，默认 "cm"
        web_hole: 腹板孔洞参数，字典格式：{"start": float, "length": float}，
                  start 为孔洞起始位置（距离下翼缘的距离，单位：mm），
                  length 为孔洞长度（单位：mm）
        top_flange_hole: 上翼缘孔洞参数，字典格式：{"start": float, "length": float}，
                        start 为孔洞起始位置（距离腹板的距离，单位：mm），
                        length 为孔洞长度（单位：mm）
        bottom_flange_hole: 下翼缘孔洞参数，字典格式：{"start": float, "length": float}，
                           start 为孔洞起始位置（距离腹板的距离，单位：mm），
                           length 为孔洞长度（单位：mm）
        show_plot: 是否显示截面图形，默认 False

    返回：
        None: 无返回值，仅打印结果

    异常：
        ImportError: 当 sectionproperties 库未安装时
        ValueError: 当孔洞参数无效时（如孔洞进入圆弧区域）
    """
    # 调用函数计算截面特性
    p = inward_lipped_channel_section(
        h, b, a, t, r_out=r_out,
        web_hole=web_hole,
        top_flange_hole=top_flange_hole,
        bottom_flange_hole=bottom_flange_hole
    )
    
    # 获取单位换算系数
    L, A, I, u = _scale(unit)  # L: 长度系数, A: 面积系数, I: 惯性矩系数, u: 单位名称
    
    print("=" * 80)
    if web_hole or top_flange_hole or bottom_flange_hole:
        print("带孔向内卷边槽钢截面特性（sectionproperties）")
    else:
        print("向内卷边槽钢截面特性（sectionproperties）")
    print("=" * 80)
    print(f"几何参数: h={p['h']:.1f} b={p['b']:.1f} a={p['a']:.1f} t={p['t']:.1f} r_out={p['r_out']:.1f} mm")
    
    # 打印孔洞信息
    if web_hole:
        # 将单个孔洞转换为列表
        web_holes = web_hole if isinstance(web_hole, list) else [web_hole]
        for i, hole_info in enumerate(web_holes):
            print(f"腹板孔洞 {i+1}: 起始位置={hole_info['start']:.1f} mm, 长度={hole_info['length']:.1f} mm")
    if top_flange_hole:
        print(f"上翼缘孔洞: 起始位置={top_flange_hole['start']:.1f} mm, 长度={top_flange_hole['length']:.1f} mm")
    if bottom_flange_hole:
        print(f"下翼缘孔洞: 起始位置={bottom_flange_hole['start']:.1f} mm, 长度={bottom_flange_hole['length']:.1f} mm")
    
    print("-" * 80)
    print(f"毛截面特性:")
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
    
    # 如果有有效净截面特性，打印有效净截面特性
    if 'Aen' in p:
        print("-" * 80)
        print(f"有效净截面特性:")
        print(f"有效净截面面积 Aen = {p['Aen']/A:.6f} {u}²")
        print(f"有效净截面形心坐标 xcen = {p['xcen']/L:.6f} {u}, ycen = {p['ycen']/L:.6f} {u}")
        print(f"绕x轴惯性矩 Ienx = {p['Ienx']/I:.6f} {u}⁴")
        print(f"绕y轴惯性矩 Ieny = {p['Ieny']/I:.6f} {u}⁴")
        print(f"绕x轴回转半径 ienx = {p['ienx']/L:.6f} {u}")
        print(f"绕y轴回转半径 ieny = {p['ieny']/L:.6f} {u}")
        print(f"绕x轴截面模量 Wenx1 = {p['Wenx1']/(A*L):.6f} {u}³")
        print(f"绕x轴截面模量 Wenx2 = {p['Wenx2']/(A*L):.6f} {u}³")
        print(f"绕y轴截面模量 Weny1 = {p['Weny1']/(A*L):.6f} {u}³")
        print(f"绕y轴截面模量 Weny2 = {p['Weny2']/(A*L):.6f} {u}³")
        print(f"绕y轴最大截面模量 Wenymax = {p['Wenymax']/(A*L):.6f} {u}³")
        print(f"绕y轴最小截面模量 Wenymin = {p['Wenymin']/(A*L):.6f} {u}³")
    
    print("=" * 80)
    
    # 如果需要显示图形
    if show_plot:
        import matplotlib
        # 使用TkAgg后端，支持交互式图形显示
        matplotlib.use('TkAgg')
        import matplotlib.pyplot as plt
        
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 使用黑体显示中文
        plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
        
        print("\n正在显示截面图形...")
        
        # 检查是否有有效净截面
        if 'geometry_n' in p:
            # 显示有效净截面
            fig, ax = plt.subplots(figsize=(10, 6))
            p['geometry_n'].plot_geometry(ax=ax)
            ax.set_title(f"向内卷边槽钢截面 (有效净截面)\nh={h}mm, b={b}mm, a={a}mm, t={t}mm")
        else:
            # 显示毛截面
            fig, ax = plt.subplots(figsize=(10, 6))
            p['geometry'].plot_geometry(ax=ax)
            ax.set_title(f"向内卷边槽钢截面 (毛截面)\nh={h}mm, b={b}mm, a={a}mm, t={t}mm")
        
        # 设置坐标轴
        ax.set_aspect('equal')
        ax.grid(True, linestyle='--', alpha=0.7)
        
        # 添加参数定义和截面特性文本框
        import textwrap
        
        # 参数定义文本
        params_text = f"参数定义:\n" \
                     f"h = {h} mm (截面高度)\n" \
                     f"b = {b} mm (翼缘宽度)\n" \
                     f"a = {a} mm (卷边长度)\n" \
                     f"t = {t} mm (壁厚)\n" \
                     f"r_out = {p.get('r_out', 2.5*t):.1f} mm (圆角半径)"
        
        # 洞口定义文本
        holes_text = "洞口定义:\n"
        if web_hole:
            web_holes = web_hole if isinstance(web_hole, list) else [web_hole]
            for i, hole in enumerate(web_holes):
                holes_text += f"腹板孔洞{i+1}: 起始={hole['start']}mm, 长度={hole['length']}mm\n"
        if top_flange_hole:
            holes_text += f"上翼缘孔洞: 起始={top_flange_hole['start']}mm, 长度={top_flange_hole['length']}mm\n"
        if bottom_flange_hole:
            holes_text += f"下翼缘孔洞: 起始={bottom_flange_hole['start']}mm, 长度={bottom_flange_hole['length']}mm\n"
        if holes_text == "洞口定义:\n":
            holes_text += "无孔洞"
        
        # 截面特性文本（只显示主要特性，使用简单单位表示）
        props_text = f"截面特性 ({u}):\n" \
                     f"A = {p['A']/A:.4f} {u}2 (面积)\n" \
                     f"Ix = {p['Ix']/I:.2f} {u}4 (绕x轴惯性矩)\n" \
                     f"Iy = {p['Iy']/I:.2f} {u}4 (绕y轴惯性矩)\n" \
                     f"ix = {p['ix']/L:.3f} {u} (绕x轴回转半径)\n" \
                     f"iy = {p['iy']/L:.3f} {u} (绕y轴回转半径)"
        
        # 创建右侧文本框
        props = dict(boxstyle='round', facecolor='white', alpha=0.8, edgecolor='gray')
        ax.text(1.02, 0.98, params_text + "\n\n" + holes_text + "\n\n" + props_text, 
                transform=ax.transAxes, fontsize=8, 
                verticalalignment='top', bbox=props)
        
        # 调整图形布局，为右侧文本框留出更多空间
        plt.subplots_adjust(right=0.65)
        
        # 保存图形到文件
        import os
        output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成文件名
        filename = f"inward_lipped_channel_{h}x{b}x{a}x{t}.png"
        filepath = os.path.join(output_dir, filename)
        
        # 保存图形
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        
        # 显示图形
        print(f"图形已保存到: {filepath}")
        print("正在显示图形窗口...")
        plt.show()
        plt.close()


if __name__ == "__main__":
    """测试代码：当直接运行此模块时执行"""
    print("=" * 80)
    print("向内卷边槽钢截面特性测试（带图形输出）")
    print("=" * 80)
    
    # 测试用例：带图形输出的向内卷边槽钢
    try:
        print_inward_lipped_channel_section(
            h=120,  # 截面高度
            b=60,   # 翼缘宽度
            a=20,   # 卷边长度
            t=3.0,  # 壁厚
            web_hole=[
                {"start": 20, "length": 25},
                {"start": 60, "length": 25}
            ],  # 腹板孔洞
            unit="cm",  # 输出单位
            show_plot=True  # 显示图形
        )
        print("\n测试执行成功")
    except Exception as e:
        print(f"\n测试执行失败: {e}")
        import traceback
        traceback.print_exc()
    
    print("=" * 80)



