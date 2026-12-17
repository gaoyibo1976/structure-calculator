# -*- coding: utf-8 -*-
"""轴心受压钢构件常温稳定系数（GB 50017-2017 附录D）。"""
import math
import numbers

from structure_calc.config.steel_stability import (
    AXIAL_STABILITY_CLASS_LIMIT,
    AXIAL_STABILITY_COEFFICIENTS,
    AXIAL_STABILITY_TRANSITION,
    STEEL_ELASTIC_MODULUS,
)


def normalized_slenderness(lamda, fy, elastic_modulus=STEEL_ELASTIC_MODULUS):
    """正则化长细比 λn=(λ/π)·√(fy/E)，λ 为实际长细比、fy 为屈服强度。"""
    if isinstance(lamda, bool) or not isinstance(lamda, numbers.Real):
        raise TypeError('长细比 λ 必须为数值')
    if isinstance(fy, bool) or not isinstance(fy, numbers.Real):
        raise TypeError('屈服强度 fy 必须为数值')
    lamda, fy, elastic_modulus = float(lamda), float(fy), float(elastic_modulus)
    if not all(math.isfinite(v) for v in (lamda, fy, elastic_modulus)):
        raise ValueError('长细比、屈服强度和弹性模量必须为有限数值')
    if lamda <= 0:
        raise ValueError('长细比必须大于 0，当前输入: %r' % lamda)
    if fy <= 0 or elastic_modulus <= 0:
        raise ValueError('屈服强度与弹性模量必须大于 0')
    return lamda / math.pi * math.sqrt(fy / elastic_modulus)


def get_alpha_coefficients(section_type, lambda_n=None):
    """
    GB 50017-2017 表D.0.5 的截面类别系数 (α1, α2, α3)。

    section_type: a/b/c/d（大小写不敏感）。c、d类在 λn>1.05 时使用另一组系数，
    因此必须给出数值 lambda_n；a、b类两组系数相同。
    """
    if not isinstance(section_type, str):
        raise TypeError('截面类别必须为字符串')
    section_type = section_type.strip().lower()
    if section_type not in AXIAL_STABILITY_COEFFICIENTS:
        raise ValueError('截面类别无效，可选值为 %s，输入：%r'
                         % (list(AXIAL_STABILITY_COEFFICIENTS), section_type))
    if section_type in ('c', 'd') and lambda_n is None:
        raise ValueError('%s 类截面必须传入 λn 值' % section_type)
    if lambda_n is not None:
        if isinstance(lambda_n, bool) or not isinstance(lambda_n, numbers.Real):
            raise TypeError('λn 值必须是数值，输入：%r' % (lambda_n,))
        if not math.isfinite(float(lambda_n)) or float(lambda_n) <= 0:
            raise ValueError('λn 值必须为大于 0 的有限数值')
        high = float(lambda_n) > AXIAL_STABILITY_CLASS_LIMIT
    else:
        high = False
    return AXIAL_STABILITY_COEFFICIENTS[section_type]['high' if high else 'low']


def axial_compression_stability_coefficient(lamda, fy, section_class='b'):
    """
    GB 50017-2017 附录D 式(D.0.5) 轴心受压构件常温稳定系数 φ。

    lamda 是构件实际长细比 λ，fy 是钢材屈服强度（不是强度设计值 f）。
    函数内部按 λn=(λ/π)√(fy/E) 计算；不得把已经归一化的 λn 再次传入。
    """
    lamda_n = normalized_slenderness(lamda, fy)
    alpha1, alpha2, alpha3 = get_alpha_coefficients(section_class, lamda_n)
    if lamda_n <= AXIAL_STABILITY_TRANSITION:
        return 1.0 - alpha1 * lamda_n ** 2
    term = alpha2 + alpha3 * lamda_n + lamda_n ** 2
    discriminant = term ** 2 - 4.0 * lamda_n ** 2
    if discriminant < 0 and discriminant > -1e-12:
        discriminant = 0.0
    if discriminant < 0:
        raise ValueError('稳定系数公式判别式为负，请检查输入')
    return (term - math.sqrt(discriminant)) / (2.0 * lamda_n ** 2)
