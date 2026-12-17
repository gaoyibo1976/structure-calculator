# -*- coding: utf-8 -*-
"""C型檩条的共用内力和截面应力计算。"""
import math
import numbers


def bending_moments(q, slope_deg, span_m, brace_count=0):
    """
    简支C型檩条双向弯矩 (Mx, My)，单位 kN·m。

    q 为每延米线荷载设计值 (kN/m)，slope_deg 为屋面坡度(度)，
    span_m 为跨度(m)，brace_count 为拉条（平面外支承）数量，可为任意非负整数。
    拉条等间距布置时平面外计算长度 l0y=L/(n+1)：
        Mx = q·cos(θ)·L²/8
        My = q·sin(θ)·l0y²/8
    """
    values = (q, slope_deg, span_m)
    if not all(isinstance(v, numbers.Real) and not isinstance(v, bool) for v in values):
        raise TypeError('q、slope_deg、span_m 必须为数值')
    q, slope_deg, span_m = map(float, values)
    if not all(math.isfinite(v) for v in (q, slope_deg, span_m)):
        raise ValueError('q、slope_deg、span_m 必须为有限数值')
    if q < 0 or span_m <= 0:
        raise ValueError('线荷载不能为负，跨度必须大于 0')
    if isinstance(brace_count, bool) or not isinstance(brace_count, numbers.Real):
        raise TypeError('brace_count 必须为非负整数')
    count = int(brace_count)
    if count != brace_count or count < 0:
        raise ValueError('brace_count 必须为非负整数')
    theta = math.radians(slope_deg)
    qy = q * math.cos(theta)
    qx = q * math.sin(theta)
    l0y = span_m / (count + 1.0)
    return qy * span_m ** 2 / 8.0, qx * l0y ** 2 / 8.0


def c_section_corner_stresses(N, Mx_Nmm, My_Nmm, A, Wx1, Wx2, Wy1, Wy2):
    """
    C型钢在轴力 N 与双向弯矩 Mx、My 下四个角的正应力 (MPa)。

    输入力单位 N，弯矩单位 N·mm，截面特性由 C 型钢截面计算返回。
    返回 sigma_LU / sigma_RU / sigma_LD / sigma_RD，拉应力为正、压应力为负。
    """
    for name, value in (('N', N), ('Mx_Nmm', Mx_Nmm), ('My_Nmm', My_Nmm),
                        ('A', A), ('Wx1', Wx1), ('Wx2', Wx2), ('Wy1', Wy1), ('Wy2', Wy2)):
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise TypeError('%s 必须为数值' % name)
        if not math.isfinite(float(value)):
            raise ValueError('%s 必须为有限数值' % name)
    if A <= 0 or min(Wx1, Wx2, Wy1, Wy2) <= 0:
        raise ValueError('截面面积和截面模量必须大于 0')
    return {
        'sigma_LU': N / A + Mx_Nmm / Wx1 - My_Nmm / Wy2,
        'sigma_RU': N / A + Mx_Nmm / Wx1 + My_Nmm / Wy1,
        'sigma_LD': N / A - Mx_Nmm / Wx2 - My_Nmm / Wy2,
        'sigma_RD': N / A - Mx_Nmm / Wx2 + My_Nmm / Wy1,
    }
