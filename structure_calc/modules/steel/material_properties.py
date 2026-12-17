# -*- coding: utf-8 -*-
"""钢材常温设计指标查询与厚度分档。"""
import math
import numbers

from structure_calc.config.steel_material import STEEL_MATERIAL_PROPERTIES_DATA
from structure_calc.config.steel_stability import STEEL_ELASTIC_MODULUS

steel_material_properties_data = STEEL_MATERIAL_PROPERTIES_DATA


def _validate_thickness(thickness):
    if isinstance(thickness, bool) or not isinstance(thickness, numbers.Real):
        raise TypeError('板件厚度必须为数值，单位 mm')
    thickness = float(thickness)
    if not math.isfinite(thickness) or thickness <= 0:
        raise ValueError('板件厚度必须为大于0的有限数值，当前输入: %r' % thickness)
    return thickness


def get_thickness_range(thickness, steel_grade):
    """按牌号与板厚返回GB50017表4.4.1的厚度分档名称。"""
    thickness = _validate_thickness(thickness)
    if steel_grade not in STEEL_MATERIAL_PROPERTIES_DATA:
        raise ValueError('钢材牌号无效，可选值为: %s，当前输入: %r'
                         % (list(STEEL_MATERIAL_PROPERTIES_DATA), steel_grade))
    if steel_grade == 'Q235':
        if thickness <= 16:
            return '≤16mm'
        if thickness <= 40:
            return '>16~40mm'
        if thickness <= 100:
            return '>40~100mm'
        return '>100mm'
    if steel_grade in ('Q345', 'Q355'):
        if thickness <= 16:
            return '≤16mm'
        if thickness <= 40:
            return '>16~40mm'
        if thickness <= 63:
            return '>40~63mm'
        if thickness <= 80:
            return '>63~80mm'
        if thickness <= 100:
            return '>80~100mm'
        return '>100mm'
    if thickness <= 16:
        return '≤16mm'
    if thickness <= 40:
        return '>16~40mm'
    if thickness <= 63:
        return '>40~63mm'
    if thickness <= 100:
        return '>63~100mm'
    return '>100mm'


def get_steel_material_properties(steel_grade, thickness=16):
    """获取规范表内的 fy/fu/f/fv/fce、弹性常数及厚度分档。"""
    if steel_grade not in STEEL_MATERIAL_PROPERTIES_DATA:
        raise ValueError('钢材牌号无效，可选值为: %s，当前输入: %r'
                         % (list(STEEL_MATERIAL_PROPERTIES_DATA), steel_grade))
    thickness = _validate_thickness(thickness)
    material = STEEL_MATERIAL_PROPERTIES_DATA[steel_grade]
    band = get_thickness_range(thickness, steel_grade)
    if band not in material['strength']:
        raise ValueError('板件厚度 %.3fmm 超出 %s 材料表范围（上限100mm）'
                         % (thickness, steel_grade))
    strength = material['strength'][band]
    return {
        'grade': material['grade'], 'fy': strength['fy'], 'fu': material['fu'],
        'f': strength['f'], 'fv': strength['fv'], 'fce': material['fce'],
        'E': STEEL_ELASTIC_MODULUS, 'G': 79000.0, 'nu': 0.3,
        'alpha': 1.2e-5, 'rho': 7850.0, 'thickness_range': band,
    }


def print_steel_material_properties(steel_grade, thickness=16):
    """打印钢材材料特性（旧显示接口）。"""
    props = get_steel_material_properties(steel_grade, thickness)
    print('=' * 60)
    print('钢材材料特性')
    print('=' * 60)
    print('牌号: %s' % props['grade'])
    print('板件厚度: %s mm' % thickness)
    print('厚度范围: %s' % props['thickness_range'])
    print('-' * 60)
    print('屈服强度 fy = %s N/mm²' % props['fy'])
    print('抗拉强度 fu = %s N/mm²' % props['fu'])
    print('抗拉、抗压、抗弯强度设计值 f = %s N/mm²' % props['f'])
    print('抗剪强度设计值 fv = %s N/mm²' % props['fv'])
    print('端面承压(刨平顶紧)强度设计值 fce = %s N/mm²' % props['fce'])
    print('-' * 60)
    print('弹性模量 E = %s N/mm²' % props['E'])
    print('剪切模量 G = %s N/mm²' % props['G'])
    print('泊松比 ν = %s' % props['nu'])
    print('线膨胀系数 α = %.2e /°C' % props['alpha'])
    print('密度 ρ = %s kg/m³' % props['rho'])
    print('=' * 60)
