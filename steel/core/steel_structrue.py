"""
轴心受压构件稳定系数计算模块

本模块根据GB 50017-2017《钢结构设计标准》附录D的D.0.5公式，
计算轴心受压构件的稳定系数Φ。
"""

import math
import numpy as np

# 钢材弹性模量 (N/mm²)
E = 206000

# 截面分类系数 (GB 50017-2017 附录D 表D.0.5)
def get_alpha_coefficients(section_type, lambda_n=None) :
    """
    根据截面类别和λₙ值，返回对应的α₁、α₂、α₃系数
    
    参数:
        section_type: 截面类别，可选值为 'a'、'b'、'c'、'd'（大小写不敏感）
        lambda_n: 用于c类和d类截面的λₙ值，a/b类无需传入，c/d类必须传入
    
    返回:
        tuple: (α₁, α₂, α₃) 对应的三个系数
    
    异常:
        ValueError: 截面类别无效，或c/d类未传入λₙ值
        TypeError: λₙ值不是数字类型
    """
    # 统一截面类别为小写，增强鲁棒性
    section_type = section_type.lower()
    
    # 1. 参数校验：检查截面类别是否有效
    valid_types = ['a', 'b', 'c', 'd']
    if section_type not in valid_types:
        raise ValueError(f"截面类别无效，可选值为{valid_types}，你输入的是：{section_type}")
    
    # 2. 参数校验：c/d类必须传入lambda_n
    if section_type in ['c', 'd'] and lambda_n is None:
        raise ValueError(f"{section_type}类截面必须传入λₙ值")
    
    # 3. 参数校验：lambda_n必须是数字（如果传入）
    if lambda_n is not None and not isinstance(lambda_n, (int, float)):
        raise TypeError(f"λₙ值必须是数字类型，你输入的是：{type(lambda_n)}")
    
    # 4. 根据截面类别和lambda_n返回对应系数
    if section_type == 'a':
        return (0.41, 0.986, 0.152)
    elif section_type == 'b':
        return (0.65, 0.965, 0.300)
    elif section_type == 'c':
        if lambda_n <= 1.05:
            return (0.73, 0.906, 0.595)
        else:
            return (0.73, 1.216, 0.302)
    elif section_type == 'd':
        if lambda_n <= 1.05:
            return (1.35, 0.868, 0.915)
        else:
            return (1.35, 1.375, 0.432)


def get_stability_coefficient(lamda, fy, section_class='b'):
    """
    计算轴心受压构件的稳定系数Φ
    
    参数:
        lamda (float): 构件的长细比
        fy (float): 钢材屈服强度 (N/mm²)
        section_class (str): 截面分类，可选 'a', 'b', 'c', 'd'，默认'b'
    
    返回:
        float: 稳定系数Φ
    
    公式来源: GB 50017-2017 《钢结构设计标准》 附录D D.0.5
    
    计算步骤:
    1. 计算相对长细比: λn = λ/π * √(fy/E)
    2. 根据λn的值选择计算公式
    3. 当λn ≤ 0.215时: Φ = 1 - α1 * λn²
    4. 当λn > 0.215时: Φ = [1 - (α1 + α2*λn + α3*λn²) + √((α1 + α2*λn + α3*λn²)² - 4λn²)] / 2λn²
    """
    if lamda <= 0:
        raise ValueError(f"长细比必须大于0，当前输入: {lamda}")
    
    if fy <= 0:
        raise ValueError(f"屈服强度必须大于0，当前输入: {fy}")
    
    # 计算相对长细比 λn = λ/π * √(fy/E)
    lamda_n = lamda / math.pi * math.sqrt(fy / E)
    
    # 获取截面分类系数
    alpha1, alpha2, alpha3 = get_alpha_coefficients(section_class, lamda_n)
    
    # 根据相对长细比选择计算公式
    if lamda_n <= 0.215:
        # 当λn ≤ 0.215时
        phi = 1 - alpha1 * lamda_n ** 2
    else:
        # 当λn > 0.215时
        term1 = alpha2 + alpha3 * lamda_n + lamda_n ** 2
        term2 = math.sqrt(term1 ** 2 - 4 * lamda_n ** 2)
        phi = (term1 - term2) / (2 * lamda_n ** 2)
    
    return phi
