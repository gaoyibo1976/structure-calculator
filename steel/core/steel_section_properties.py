"""
钢构件截面特性计算模块

本模块根据GB 50017-2017《钢结构设计标准》，
计算各种钢构件的截面特性。
"""

import math


def circular_hollow_section(D, t):
    """
    计算圆管截面特性
    
    参数:
        D (float): 外径 (mm)
        t (float): 壁厚 (mm)
    
    返回:
        dict: 包含截面特性的字典
            - A: 截面面积 (mm²)
            - Ix: 绕x轴惯性矩 (mm⁴)
            - Iy: 绕y轴惯性矩 (mm⁴)
            - ix: 绕x轴回转半径 (mm)
            - iy: 绕y轴回转半径 (mm)
            - Wx: 绕x轴截面模量 (mm³)
            - Wy: 绕y轴截面模量 (mm³)
            - Ip: 极惯性矩 (mm⁴)
            - It: 抗扭惯性矩 (mm⁴)
            - Wt: 抗扭截面模量 (mm³)
            - q: 每延米重量 (kg/m)
            - xc: 形心x坐标 (mm)
            - yc: 形心y坐标 (mm)
            - Av: 剪切面积 (mm²)
            - F_V: 截面形状系数
            - D: 外径 (mm)
            - t: 壁厚 (mm)
            - d: 内径 (mm)
    
    异常:
        ValueError: 外径或壁厚无效
    """
    if D <= 0:
        raise ValueError(f"外径必须大于0，当前输入: {D}")
    
    if t <= 0:
        raise ValueError(f"壁厚必须大于0，当前输入: {t}")
    
    if t >= D / 2:
        raise ValueError(f"壁厚不能大于或等于外径的一半，当前输入: D={D}, t={t}")
    
    d = D - 2 * t
    
    A = math.pi * (D ** 2 - d ** 2) / 4
    Ix = math.pi * (D ** 4 - d ** 4) / 64
    Iy = Ix
    ix = math.sqrt(Ix / A)
    iy = ix
    Wx = 2 * Ix / D
    Wy = Wx
    Ip = 2 * Ix
    It = Ip
    Wt = 2 * Ix / t
    q = A * 7850 / 1000000
    xc = D / 2
    yc = D / 2
    Av = A
    u = math.pi * D
    F_V = u / A * 1000
    
    return {
        'A': A,
        'Ix': Ix,
        'Iy': Iy,
        'ix': ix,
        'iy': iy,
        'Wx': Wx,
        'Wy': Wy,
        'Ip': Ip,
        'It': It,
        'Wt': Wt,
        'q': q,
        'xc': xc,
        'yc': yc,
        'Av': Av,
        'F_V': F_V,
        'D': D,
        't': t,
        'd': d
    }


def print_circular_hollow_section(D, t, unit='cm'):
    """
    打印圆管截面特性
    
    参数:
        D (float): 外径 (mm)
        t (float): 壁厚 (mm)
        unit (str): 输出单位，可选 'mm' 或 'cm'，默认 'cm'
    """
    props = circular_hollow_section(D, t)
    
    if unit == 'mm':
        len_scale = 1
        area_scale = 1
        moment_scale = 1
        unit_str = 'mm'
    elif unit == 'cm':
        len_scale = 10
        area_scale = 100
        moment_scale = 10000
        unit_str = 'cm'
    else:
        raise ValueError(f"单位无效，可选值为 'mm' 或 'cm'，当前输入: {unit}")
    
    print("=" * 60)
    print("圆管截面特性")
    print("=" * 60)
    print(f"外径 D = {D:.1f} mm")
    print(f"壁厚 t = {t:.1f} mm")
    print(f"内径 d = {props['d']:.1f} mm")
    print("-" * 60)
    print(f"截面面积 A = {props['A']/area_scale:.1f} {unit_str}²")
    print(f"惯性矩 Ix = {props['Ix']/moment_scale:.1f} {unit_str}⁴")
    print(f"惯性矩 Iy = {props['Iy']/moment_scale:.1f} {unit_str}⁴")
    print(f"回转半径 ix = {props['ix']/len_scale:.1f} {unit_str}")
    print(f"回转半径 iy = {props['iy']/len_scale:.1f} {unit_str}")
    print(f"截面模量 Wx = {props['Wx']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"截面模量 Wy = {props['Wy']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"极惯性矩 Ip = {props['Ip']/moment_scale:.1f} {unit_str}⁴")
    print(f"抗扭惯性矩 It = {props['It']/moment_scale:.1f} {unit_str}⁴")
    print(f"抗扭截面模量 Wt = {props['Wt']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"每延米重量 q = {props['q']:.1f} kg/m")
    print(f"形心坐标 xc = {props['xc']/len_scale:.1f} {unit_str}")
    print(f"形心坐标 yc = {props['yc']/len_scale:.1f} {unit_str}")
    print(f"剪切面积 Av = {props['Av']/area_scale:.1f} {unit_str}²")
    print(f"截面形状系数 F_V = {props['F_V']:.3f} m⁻¹")
    print("=" * 60)


def inward_lipped_channel_section(h, b, a, t):
    """
    计算向内卷边槽钢截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        a (float): 卷边高度 (mm)
        t (float): 壁厚 (mm)
    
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
            - It: 抗扭惯性矩 (mm⁴)
            - Iw: 扇性惯性矩 (mm⁶)
            - Uy: 扇性静矩 (mm⁵)
            - q: 每延米重量 (kg/m)
            - xc: 形心x坐标 (mm)
            - yc: 形心y坐标 (mm)
            - z0: 形心到腹板左边缘的距离 (mm)
            - d: 扇性特性参数 (mm)
            - e0: 扇心到形心的距离 (mm)
            - F_V: 截面形状系数
            - h: 截面高度 (mm)
            - b: 翼缘宽度 (mm)
            - a: 卷边高度 (mm)
            - t: 壁厚 (mm)
    
    公式来源: GB/T 50018-2025 《冷弯型钢结构技术标准》 附录D.2.6、6.2.2
    
    异常:
        ValueError: 参数无效
    """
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
    
    if t >= h/2:
        raise ValueError(f"壁厚不能大于或等于截面高度的一半，当前输入: h={h}, t={t}")
    
    if t >= a:
        raise ValueError(f"壁厚不能大于或等于卷边高度，当前输入: a={a}, t={t}")
    
    # 外轮廓尺寸转中线尺寸
    h1 = h - t
    b1 = b - t
    a1 = a - 0.5 * t
    
    # 计算截面面积（规范算法）
    A = (h1 + 2 * b1 + 2 * a1) * t
        
    # 公式 (D.2.6-2) 形心到腹板左边缘的距离 z0
    z0 = b1 * (b1 + 2 * a1) / (h1 + 2 * b1 + 2 * a1)
    xc = z0  # 形心x坐标
    yc = h / 2  # 形心y坐标
    
    # 公式 (D.2.6-3) 绕x轴惯性矩 Ix
    Ix = (
        (1 / 12) * h1 ** 3 * t
        + (1 / 2) * b1 * h1 ** 2 * t
        + (1 / 6) * a1 ** 3 * t
        + (1 / 2) * a1 * (h1 - a1) ** 2 * t
    )
    
    # 公式 (D.2.6-4) 绕y轴惯性矩 Iy（绕形心轴）
    Iy = (
        h1 * z0 ** 2 * t
        + (1 / 6) * b1 ** 3 * t
        + 2 * b1 * (b1 / 2 - z0) ** 2 * t
        + 2 * a1 * (b1 - z0) ** 2 * t
    )
    
    # 回转半径计算
    ix = math.sqrt(Ix / A)
    iy = math.sqrt(Iy / A)
    
    # 截面模量计算
    Wx = 2 * Ix / h
    Wymin = min(Iy / z0, Iy / (b1 - z0))  # 绕y轴的最小截面模量
    Wymax = max(Iy / z0, Iy / (b1 - z0))  # 绕y轴的最大截面模量
    
    # 公式 (D.2.6-5) 抗扭惯性矩 It
    It = (1 / 3) * (h1 + 2 * b1 + 2 * a1) * t ** 3
    
    # 公式 (D.2.6-7) 扇性特性参数 d
    term_d = (1 / 4) * b1 * h1 ** 2 + (1 / 2) * a1 * h1 ** 2 - (2 / 3) * a1 ** 3
    d = b1 * (term_d * t) / Ix
    
    # 公式 (D.2.6-8) 扇心到形心的距离 e0
    e0 = d + z0
    
    # 公式 (D.2.6-9) 扇性静矩 Uy
    term_uy_part1 = (
        ((b1 - z0) ** 4) / 2
        - (z0 ** 4) / 2
        - (z0 ** 3) * h1
        + ((b1 - z0) ** 2) * (h1 ** 2) / 4
        - (z0 ** 2) * (h1 ** 2) / 4
        - (z0) * (h1 ** 3) / 12
    )
    term_uy_part2 = (
        2 * a1 * ((b1 - z0) ** 3)
        + 2 * (b1 - z0) * (
            (a1 ** 3) / 3
            - (a1 ** 2) * h1 / 2
            + a1 * (h1 ** 2) / 4
        )
    )
    Uy = t * (term_uy_part1 + term_uy_part2)
    
    # 公式 (D.2.6-6) 扇性惯性矩 Iw
    term1 = (d ** 2 * h1 ** 3 * t) / 12
    term2 = (h1 ** 2 * t / 6) * (d ** 3 + (b1 - d) ** 3)
    term3_part1 = 3 * h1 ** 2 * (d - b1) ** 2
    term3_part2 = 6 * h1 * a1 * (d ** 2 - b1 ** 2)
    term3_part3 = 4 * a1 ** 2 * (d + b1) ** 2
    term3 = (a1 / 6) * (term3_part1 - term3_part2 + term3_part3) * t
    Iw = term1 + term2 + term3
    
    # 每延米重量
    q = A * 7850 / 1000000
    
    # 截面形状系数（截面周长/面积）
    u = 2 * h + 2 * b + 2 * a
    F_V = u / A * 1000
    
    return {
        'A': A,
        'Ix': Ix,
        'Iy': Iy,
        'ix': ix,
        'iy': iy,
        'Wx': Wx,
        'Wymin': Wymin,
        'Wymax': Wymax,
        'It': It,
        'Iw': Iw,
        'Uy': Uy,
        'q': q,
        'xc': xc,
        'yc': yc,
        'z0': z0,
        'd': d,
        'e0': e0,
        'F_V': F_V,
        'h': h,
        'b': b,
        'a': a,
        't': t
    }


def print_inward_lipped_channel_section(h, b, a, t, unit='cm'):
    """
    打印向内卷边槽钢截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        a (float): 卷边高度 (mm)
        t (float): 壁厚 (mm)
        unit (str): 输出单位，可选 'mm' 或 'cm'，默认 'cm'
    """
    props = inward_lipped_channel_section(h, b, a, t)
    
    if unit == 'mm':
        len_scale = 1
        area_scale = 1
        moment_scale = 1
        unit_str = 'mm'
    elif unit == 'cm':
        len_scale = 10
        area_scale = 100
        moment_scale = 10000
        unit_str = 'cm'
    else:
        raise ValueError(f"单位无效，可选值为 'mm' 或 'cm'，当前输入: {unit}")
    
    print("=" * 60)
    print("向内卷边槽钢截面特性")
    print("公式来源: GB/T 50018-2025 附录D.2.6、6.2.2")
    print("=" * 60)
    print(f"截面高度 h = {h:.1f} mm")
    print(f"翼缘宽度 b = {b:.1f} mm")
    print(f"卷边高度 a = {a:.1f} mm")
    print(f"壁厚 t = {t:.1f} mm")
    print("-" * 60)
    print(f"截面面积 A = {props['A']/area_scale:.2f} {unit_str}²")
    print(f"惯性矩 Ix = {props['Ix']/moment_scale:.1f} {unit_str}⁴")
    print(f"惯性矩 Iy = {props['Iy']/moment_scale:.1f} {unit_str}⁴")
    print(f"回转半径 ix = {props['ix']/len_scale:.1f} {unit_str}")
    print(f"回转半径 iy = {props['iy']/len_scale:.1f} {unit_str}")
    print(f"截面模量 Wx = {props['Wx']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"截面模量 Wymin (最小值) = {props['Wymin']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"截面模量 Wymax (最大值) = {props['Wymax']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"抗扭惯性矩 It = {props['It']/moment_scale:.4f} {unit_str}⁴")
    print(f"扇性惯性矩 Iw = {props['Iw']/(moment_scale*area_scale):.1f} {unit_str}⁶")
    print(f"扇性静矩 Uy = {props['Uy']/(moment_scale*len_scale):.1f} {unit_str}⁵")
    print(f"每延米重量 q = {props['q']:.2f} kg/m")
    print(f"形心坐标 xc = {props['xc']/len_scale:.3f} {unit_str}")
    print(f"形心坐标 yc = {props['yc']/len_scale:.1f} {unit_str}")
    print(f"形心到腹板边缘 z0 = {props['z0']/len_scale:.3f} {unit_str}")
    print(f"扇性参数 d = {props['d']/len_scale:.3f} {unit_str}")
    print(f"扇心到形心 e0 = {props['e0']/len_scale:.3f} {unit_str}")
    print(f"截面形状系数 F_V = {props['F_V']:.3f} m⁻¹")
    print("=" * 60)


def welded_i_section(h, b, tw, tf):
    """
    计算焊接工字钢截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        tw (float): 腹板厚度 (mm)
        tf (float): 翼缘厚度 (mm)
    
    返回:
        dict: 包含截面特性的字典
            - A: 截面面积 (mm²)
            - Ix: 绕x轴惯性矩 (mm⁴)
            - Iy: 绕y轴惯性矩 (mm⁴)
            - ix: 绕x轴回转半径 (mm)
            - iy: 绕y轴回转半径 (mm)
            - Wx: 绕x轴截面模量 (mm³)
            - Wy: 绕y轴截面模量 (mm³)
            - Ip: 极惯性矩 (mm⁴)
            - It: 抗扭惯性矩 (mm⁴)
            - Wt: 抗扭截面模量 (mm³)
            - q: 每延米重量 (kg/m)
            - xc: 形心x坐标 (mm)
            - yc: 形心y坐标 (mm)
            - Av: 剪切面积 (mm²)
            - F_V: 截面形状系数
            - h: 截面高度 (mm)
            - b: 翼缘宽度 (mm)
            - tw: 腹板厚度 (mm)
            - tf: 翼缘厚度 (mm)
    
    异常:
        ValueError: 参数无效
    """
    if h <= 0:
        raise ValueError(f"截面高度必须大于0，当前输入: {h}")
    
    if b <= 0:
        raise ValueError(f"翼缘宽度必须大于0，当前输入: {b}")
    
    if tw <= 0:
        raise ValueError(f"腹板厚度必须大于0，当前输入: {tw}")
    
    if tf <= 0:
        raise ValueError(f"翼缘厚度必须大于0，当前输入: {tf}")
    
    if tw >= b:
        raise ValueError(f"腹板厚度不能大于或等于翼缘宽度，当前输入: b={b}, tw={tw}")
    
    if 2 * tf >= h:
        raise ValueError(f"2倍翼缘厚度不能大于或等于截面高度，当前输入: h={h}, tf={tf}")
    
    A = 2 * b * tf + (h - 2 * tf) * tw
    Ix = (b * h ** 3 - (b - tw) * (h - 2 * tf) ** 3) / 12
    Iy = (2 * tf * b ** 3 + (h - 2 * tf) * tw ** 3) / 12
    ix = math.sqrt(Ix / A)
    iy = math.sqrt(Iy / A)
    Wx = 2 * Ix / h
    Wy = 2 * Iy / b
    Ip = Ix + Iy
    
    It = (1 / 3) * (2 * b * tf ** 3 + (h - 2 * tf) * tw ** 3)
    Wt = It / max(tf, tw)
    
    q = A * 7850 / 1000000
    xc = b / 2
    yc = h / 2
    Av = (h - 2 * tf) * tw
    u = 4 * b + 2 * (h - 2 * tf)
    F_V = u / A * 1000
    
    return {
        'A': A,
        'Ix': Ix,
        'Iy': Iy,
        'ix': ix,
        'iy': iy,
        'Wx': Wx,
        'Wy': Wy,
        'Ip': Ip,
        'It': It,
        'Wt': Wt,
        'q': q,
        'xc': xc,
        'yc': yc,
        'Av': Av,
        'F_V': F_V,
        'h': h,
        'b': b,
        'tw': tw,
        'tf': tf
    }


def inward_lipped_channel_section_precise(h, b, a, t, r):
    """
    计算向内卷边槽钢截面特性（考虑转角圆弧的精确公式）
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        a (float): 卷边高度 (mm)
        t (float): 壁厚 (mm)
        r (float): 内圆角半径 (mm)，建议最小值为 0.5*t
    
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
            - It: 抗扭惯性矩 (mm⁴)
            - Iw: 扇性惯性矩 (mm⁶)
            - Uy: 扇性静矩 (mm⁵)
            - Iy1: 对平行于y轴的轴的惯性矩 (mm⁴)
            - k: 翘曲刚度系数
            - Ww1: 扇性截面模量1 (mm⁴)
            - Ww2: 扇性截面模量2 (mm⁴)
            - q: 每延米重量 (kg/m)
            - z0: 形心z坐标（以腹板中心线为z=0）(mm)
            - d: 扇性特性参数 (mm)
            - e0: 扇心到形心的距离 (mm)
            - yc: 形心y坐标（以截面中心为y=0）(mm)
            - h: 截面高度 (mm)
            - b: 翼缘宽度 (mm)
            - a: 卷边高度 (mm)
            - t: 壁厚 (mm)
            - r: 内圆角半径 (mm)
    
    公式来源: 用户提供的精确计算公式
    """
    if h <= 0:
        raise ValueError(f"截面高度必须大于0，当前输入: {h}")
    
    if b <= 0:
        raise ValueError(f"翼缘宽度必须大于0，当前输入: {b}")
    
    if a <= 0:
        raise ValueError(f"卷边高度必须大于0，当前输入: {a}")
    
    if t <= 0:
        raise ValueError(f"壁厚必须大于0，当前输入: {t}")
    
    if r is None:
        raise ValueError(f"内圆角半径r不能为空，必须传入有效值")
    
    if r < 0.5 * t:
        raise ValueError(f"内圆角半径r不能小于 0.5*t，当前输入: r={r}, t={t}, 建议最小值: {0.5*t}")
    
    if r > b / 2:
        raise ValueError(f"内圆角半径r不能大于 b/2，当前输入: r={r}, b={b}, 最大值: {b/2}")
    
    if r > a - t / 2:
        raise ValueError(f"内圆角半径r不能大于 a-t/2，当前输入: r={r}, a={a}, t={t}, 最大值: {a-t/2}")
    
    # 验证各直线段长度为正
    if h <= 2 * r + t:
        raise ValueError(f"截面高度必须大于 2r+t，当前输入: h={h}, r={r}, t={t}")
    if b <= 2 * r + t:
        raise ValueError(f"翼缘宽度必须大于 2r+t，当前输入: b={b}, r={r}, t={t}")
    if a <= r + t / 2:
        raise ValueError(f"卷边高度必须大于 r+t/2，当前输入: a={a}, r={r}, t={t}")
    
    # 外轮廓尺寸转中线尺寸
    h1 = h - t
    b1 = b - t
    a1 = a - t / 2
    r1 = r + t / 2
    
    # 1. 截面面积 A
    A = t * (h + 2 * b + 2 * a + (2 * math.pi - 8) * r + (math.pi - 8) * t)
    
    # 2. 形心坐标 z0（至腹板中心线的距离，yc=0）
    numerator_z0 = b1 * (b1 + 2 * a1 + (math.pi - 4) * r1)
    denominator = h1 + 2 * b1 + 2 * a1 + (2 * math.pi - 8) * r1
    z0 = numerator_z0 / denominator
    yc = 0.0
    
    # 3. 对 x 轴（水平对称轴）的惯性矩 Ix（使用新方法，误差更小）
    # 圆弧段基础常数
    a_arc = (math.pi / 2) * r1 * t
    c_arc = (2 * r1) / math.pi
    i_arc_self = (math.pi / 8 - 2 / math.pi) * (r1**3) * t
    y_bar = h1 / 2
    
    # 腹板
    ix_web = (t * (h1 - 2 * r1)**3) / 12
    # 翼缘（考虑移轴）
    ix_flanges = 2 * (( (b1 - 2 * r1) * t**3 / 12 ) + (t * (b1 - 2 * r1) * (y_bar)**2))
    # 卷边（考虑移轴）
    dist_y_lip = (h1 - a1 - r1) / 2
    ix_lips = 2 * (( t * (a1 - r1)**3 / 12 ) + (t * (a1 - r1) * dist_y_lip**2))
    # 圆弧（考虑移轴）
    dist_y_arc = h1 / 2 - r1 + c_arc
    ix_arcs = 4 * (i_arc_self + a_arc * dist_y_arc**2)
    
    Ix = ix_web + ix_flanges + ix_lips + ix_arcs
    
    # 4. 对 y 轴（竖直轴）的惯性矩 Iy（保持旧方法，误差更小）
    # 先计算对腹板中心线（x=0）的惯性矩 Iy0
    term_Iy0_1 = t ** 3 / 12 * (h1 - 2 * r1)
    term_Iy0_2 = 2 * t * (b1 - 2 * r1) * (b1 ** 2 / 4 + (b1 - 2 * r1) ** 2 / 12)
    term_Iy0_3 = 2 * t * (a1 - r1) * (b1 ** 2 + t ** 2 / 12)
    term_Iy0_4 = 2 * t * r1 ** 3 * (3 * math.pi / 4 - 2)
    term_Iy0_5 = 2 * t * r1 * (math.pi / 2 * (b1 - r1) ** 2 + 2 * (b1 - r1) * r1 + math.pi / 4 * r1 ** 2)
    Iy0 = term_Iy0_1 + term_Iy0_2 + term_Iy0_3 + term_Iy0_4 + term_Iy0_5
    Iy = Iy0 - A * z0 ** 2
    
    # 5. 回转半径
    ix = math.sqrt(Ix / A)
    iy = math.sqrt(Iy / A)
    
    # 6. 截面模量
    Wx = 2 * Ix / h
    x_max = t / 2 + b - z0
    x_min = z0 + t / 2
    Wymax = Iy / x_min
    Wymin = Iy / x_max
    
    # 每延米重量
    q = A * 7850 / 1000000
    
    # 抗扭惯性矩 It
    It = (1 / 3) * (h1 + 2 * b1 + 2 * a1) * t ** 3
    
    # 扇性特性参数 d
    term_d = (1 / 4) * b1 * h1 ** 2 + (1 / 2) * a1 * h1 ** 2 - (2 / 3) * a1 ** 3
    d = b1 * (term_d * t) / Ix
    
    # 扇心到形心的距离 e0
    e0 = d + z0
    
    # 扇性静矩 Uy
    term_uy_part1 = (
        ((b1 - z0) ** 4) / 2
        - (z0 ** 4) / 2
        - (z0 ** 3) * h1
        + ((b1 - z0) ** 2) * (h1 ** 2) / 4
        - (z0 ** 2) * (h1 ** 2) / 4
        - (z0) * (h1 ** 3) / 12
    )
    term_uy_part2 = (
        2 * a1 * ((b1 - z0) ** 3)
        + 2 * (b1 - z0) * (
            (a1 ** 3) / 3
            - (a1 ** 2) * h1 / 2
            + a1 * (h1 ** 2) / 4
        )
    )
    Uy = t * (term_uy_part1 + term_uy_part2)
    
    # 扇性惯性矩 Iw
    term1 = (d ** 2 * h1 ** 3 * t) / 12
    term2 = (h1 ** 2 * t / 6) * (d ** 3 + (b1 - d) ** 3)
    term3_part1 = 3 * h1 ** 2 * (d - b1) ** 2
    term3_part2 = 6 * h1 * a1 * (d ** 2 - b1 ** 2)
    term3_part3 = 4 * a1 ** 2 * (d + b1) ** 2
    term3 = (a1 / 6) * (term3_part1 - term3_part2 + term3_part3) * t
    Iw = term1 + term2 + term3
    
    # 对 y1 轴的惯性矩 Iy1（用于计算翘曲刚度系数 k）
    Iy1 = Iy0
    
    # 翘曲刚度系数 k
    k = Iy / Iy1
    
    # 扇性截面模量 Ww1, Ww2
    Ww1 = Iw / e0
    Ww2 = Iw / (b1 - e0)
    
    return {
        'A': A,
        'Ix': Ix,
        'Iy': Iy,
        'ix': ix,
        'iy': iy,
        'Wx': Wx,
        'Wymin': Wymin,
        'Wymax': Wymax,
        'It': It,
        'Iw': Iw,
        'Uy': Uy,
        'Iy1': Iy1,
        'k': k,
        'Ww1': Ww1,
        'Ww2': Ww2,
        'q': q,
        'z0': z0,
        'd': d,
        'e0': e0,
        'yc': yc,
        'h': h,
        'b': b,
        'a': a,
        't': t,
        'r': r
    }





def print_welded_i_section(h, b, tw, tf, unit='cm'):
    """
    打印焊接工字钢截面特性
    
    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        tw (float): 腹板厚度 (mm)
        tf (float): 翼缘厚度 (mm)
        unit (str): 输出单位，可选 'mm' 或 'cm'，默认 'cm'
    """
    props = welded_i_section(h, b, tw, tf)
    
    if unit == 'mm':
        len_scale = 1
        area_scale = 1
        moment_scale = 1
        unit_str = 'mm'
    elif unit == 'cm':
        len_scale = 10
        area_scale = 100
        moment_scale = 10000
        unit_str = 'cm'
    else:
        raise ValueError(f"单位无效，可选值为 'mm' 或 'cm'，当前输入: {unit}")
    
    print("=" * 60)
    print("焊接工字钢截面特性")
    print("=" * 60)
    print(f"截面高度 h = {h:.1f} mm")
    print(f"翼缘宽度 b = {b:.1f} mm")
    print(f"腹板厚度 tw = {tw:.1f} mm")
    print(f"翼缘厚度 tf = {tf:.1f} mm")
    print("-" * 60)
    print(f"截面面积 A = {props['A']/area_scale:.1f} {unit_str}²")
    print(f"惯性矩 Ix = {props['Ix']/moment_scale:.1f} {unit_str}⁴")
    print(f"惯性矩 Iy = {props['Iy']/moment_scale:.1f} {unit_str}⁴")
    print(f"回转半径 ix = {props['ix']/len_scale:.1f} {unit_str}")
    print(f"回转半径 iy = {props['iy']/len_scale:.1f} {unit_str}")
    print(f"截面模量 Wx = {props['Wx']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"截面模量 Wy = {props['Wy']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"极惯性矩 Ip = {props['Ip']/moment_scale:.1f} {unit_str}⁴")
    print(f"抗扭惯性矩 It = {props['It']/moment_scale:.1f} {unit_str}⁴")
    print(f"抗扭截面模量 Wt = {props['Wt']/(area_scale*len_scale):.1f} {unit_str}³")
    print(f"每延米重量 q = {props['q']:.1f} kg/m")
    print(f"形心坐标 xc = {props['xc']/len_scale:.1f} {unit_str}")
    print(f"形心坐标 yc = {props['yc']/len_scale:.1f} {unit_str}")
    print(f"剪切面积 Av = {props['Av']/area_scale:.1f} {unit_str}²")
    print(f"截面形状系数 F_V = {props['F_V']:.3f} m⁻¹")
    print("=" * 60)

