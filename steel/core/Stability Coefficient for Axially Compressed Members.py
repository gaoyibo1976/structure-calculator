"""
轴心受压构件稳定系数计算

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


if __name__ == "__main__":
    """
    测试模块功能
    """
    print("=== 轴心受压构件稳定系数计算模块测试 ===\n")
    
    # 测试 1: 测试不同截面类型的 alpha 系数获取
    print("1. 测试 get_alpha_coefficients 函数:")
    
    # 测试 a 类截面
    try:
        alpha_a = get_alpha_coefficients('a')
        print(f"   a 类截面系数: {alpha_a}")
    except Exception as e:
        print(f"   a 类截面测试失败: {e}")
    
    # 测试 b 类截面
    try:
        alpha_b = get_alpha_coefficients('b')
        print(f"   b 类截面系数: {alpha_b}")
    except Exception as e:
        print(f"   b 类截面测试失败: {e}")
    
    # 测试 c 类截面 (lambda_n <= 1.05)
    try:
        alpha_c1 = get_alpha_coefficients('c', 1.0)
        print(f"   c 类截面系数 (λₙ=1.0): {alpha_c1}")
    except Exception as e:
        print(f"   c 类截面测试失败: {e}")
    
    # 测试 c 类截面 (lambda_n > 1.05)
    try:
        alpha_c2 = get_alpha_coefficients('c', 1.1)
        print(f"   c 类截面系数 (λₙ=1.1): {alpha_c2}")
    except Exception as e:
        print(f"   c 类截面测试失败: {e}")
    
    # 测试 d 类截面 (lambda_n <= 1.05)
    try:
        alpha_d1 = get_alpha_coefficients('d', 1.0)
        print(f"   d 类截面系数 (λₙ=1.0): {alpha_d1}")
    except Exception as e:
        print(f"   d 类截面测试失败: {e}")
    
    # 测试 d 类截面 (lambda_n > 1.05)
    try:
        alpha_d2 = get_alpha_coefficients('d', 1.1)
        print(f"   d 类截面系数 (λₙ=1.1): {alpha_d2}")
    except Exception as e:
        print(f"   d 类截面测试失败: {e}")
    
    # 测试错误处理
    try:
        get_alpha_coefficients('e')  # 无效截面类型
        print("   无效截面类型测试: 失败 (应该抛出异常)")
    except ValueError as e:
        print(f"   无效截面类型测试: 成功 - {e}")
    
    try:
        get_alpha_coefficients('c')  # c 类截面缺少 lambda_n
        print("   c 类截面缺少 lambda_n 测试: 失败 (应该抛出异常)")
    except ValueError as e:
        print(f"   c 类截面缺少 lambda_n 测试: 成功 - {e}")
    
    print("\n2. 测试 get_stability_coefficient 函数:")
    
    # 测试用例 1: 短构件 (λn ≤ 0.215)
    try:
        phi1 = get_stability_coefficient(10, 235, 'b')
        print(f"   短构件 (λ=10, fy=235, 截面b类): φ = {phi1:.4f}")
    except Exception as e:
        print(f"   短构件测试失败: {e}")
    
    # 测试用例 2: 中等长度构件 (λn > 0.215)
    try:
        phi2 = get_stability_coefficient(50, 235, 'b')
        print(f"   中等长度构件 (λ=50, fy=235, 截面b类): φ = {phi2:.4f}")
    except Exception as e:
        print(f"   中等长度构件测试失败: {e}")
    
    # 测试用例 3: 长构件
    try:
        phi3 = get_stability_coefficient(100, 235, 'b')
        print(f"   长构件 (λ=100, fy=235, 截面b类): φ = {phi3:.4f}")
    except Exception as e:
        print(f"   长构件测试失败: {e}")
    
    # 测试用例 4: 不同截面类型
    try:
        phi4a = get_stability_coefficient(60, 235, 'a')
        phi4b = get_stability_coefficient(60, 235, 'b')
        phi4c = get_stability_coefficient(60, 235, 'c')
        phi4d = get_stability_coefficient(60, 235, 'd')
        print(f"   不同截面类型 (λ=60, fy=235):")
        print(f"     a 类: φ = {phi4a:.4f}")
        print(f"     b 类: φ = {phi4b:.4f}")
        print(f"     c 类: φ = {phi4c:.4f}")
        print(f"     d 类: φ = {phi4d:.4f}")
    except Exception as e:
        print(f"   不同截面类型测试失败: {e}")
    
    # 测试用例 5: 不同屈服强度
    try:
        phi5_235 = get_stability_coefficient(60, 235, 'b')
        phi5_345 = get_stability_coefficient(60, 345, 'b')
        phi5_420 = get_stability_coefficient(60, 420, 'b')
        print(f"   不同屈服强度 (λ=60, 截面b类):")
        print(f"     Q235: φ = {phi5_235:.4f}")
        print(f"     Q345: φ = {phi5_345:.4f}")
        print(f"     Q420: φ = {phi5_420:.4f}")
    except Exception as e:
        print(f"   不同屈服强度测试失败: {e}")
    
    # 测试错误处理
    try:
        get_stability_coefficient(-10, 235, 'b')  # 负长细比
        print("   负长细比测试: 失败 (应该抛出异常)")
    except ValueError as e:
        print(f"   负长细比测试: 成功 - {e}")
    
    try:
        get_stability_coefficient(50, -235, 'b')  # 负屈服强度
        print("   负屈服强度测试: 失败 (应该抛出异常)")
    except ValueError as e:
        print(f"   负屈服强度测试: 成功 - {e}")
    
    print("\n=== 测试完成 ===")

