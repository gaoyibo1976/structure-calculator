#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
钢结构节点刚度验算模块

本模块基于《钢结构设计标准》附录H，实现无加劲钢管直接焊接节点的刚度计算和判别。
"""

import math
from typing import Dict, Optional


# 钢材常量定义
E = 206000.0  # 弹性模量 (N/mm²)


def calculate_circular_section_inertia(D: float, t: float) -> float:
    """
    计算圆钢管截面惯性矩
    
    参数：
        D: 外径 (mm)
        t: 壁厚 (mm)
        
    返回：
        float: 截面惯性矩 (mm⁴)
    """
    d = D - 2 * t
    if d <= 0:
        raise ValueError(f"内径d={d}mm必须大于0")
    return math.pi * (D ** 4 - d ** 4) / 64


def calculate_rectangular_section_inertia(B: float, H: float, t: float) -> float:
    """
    计算方钢管截面惯性矩（绕截面形心轴）
    
    参数：
        B: 外宽度 (mm)
        H: 外高度 (mm)
        t: 壁厚 (mm)
        
    返回：
        float: 截面惯性矩 (mm⁴)，取绕x轴和绕y轴的较大值
    """
    b = B - 2 * t
    h = H - 2 * t
    if b <= 0 or h <= 0:
        raise ValueError(f"截面尺寸无效，b={b}mm或h={h}mm必须大于0")
    
    Ix = (B * H ** 3 - b * h ** 3) / 12
    Iy = (B ** 3 * H - b ** 3 * h) / 12
    
    return max(Ix, Iy)


def calculate_circular_t_joint_stiffness(
    D: float,        # 主管外径 (mm)
    d: float,        # 支管外径 (mm)
    t_main: float,   # 主管壁厚 (mm)
    t_branch: float, # 支管壁厚 (mm)
    theta: float     # 主支管轴线夹角 (度)
) -> Dict[str, float]:
    """
    计算平面T形（或Y形）圆钢管节点的刚度
    
    参数：
        D: 主管外径 (mm)
        d: 支管外径 (mm)
        t_main: 主管壁厚 (mm)
        t_branch: 支管壁厚 (mm)
        theta: 主支管轴线夹角 (度)
        
    返回：
        Dict: 包含节点刚度的字典
    """
    # 计算参数
    beta = d / D
    gamma = D / (2 * t_main)
    tau = t_branch / t_main
    theta_rad = math.radians(theta)
    
    # 验证参数范围
    if not (30 <= theta <= 90):
        raise ValueError(f"夹角theta={theta}度不在有效范围[30, 90]内")
    if not (0.2 <= beta <= 1.0):
        raise ValueError(f"外径比beta={beta}不在有效范围[0.2, 1.0]内")
    if not (5 <= gamma <= 50):
        raise ValueError(f"半径壁厚比gamma={gamma}不在有效范围[5, 50]内")
    if not (0.2 <= tau <= 1.0):
        raise ValueError(f"壁厚比tau={tau}不在有效范围[0.2, 1.0]内")
    
    # 支管轴力作用下的节点刚度 K_ijT (N/mm)
    K_ijT = 0.105 * E * D * (math.sin(theta_rad)) ** (-2.36) * gamma ** (-1.90) * tau ** (-0.12) * math.exp(2.44 * beta)
    
    # 支管平面内弯矩作用下的节点刚度 K_imT (N·mm²/mm)
    K_imT = 0.362 * E * D ** 3 * (math.sin(theta_rad)) ** (-1.47) * gamma ** (-1.79) * tau ** (-0.08) * beta ** 2.29
    
    return {
        'K_ijT': K_ijT,      # 轴向刚度 (N/mm)
        'K_imT': K_imT,      # 平面内弯曲刚度 (N·mm²/mm)
        'beta': beta,        # 外径比
        'gamma': gamma,      # 半径壁厚比
        'tau': tau,          # 壁厚比
        'theta': theta       # 夹角 (度)
    }


def calculate_circular_x_joint_stiffness(
    D: float,        # 主管外径 (mm)
    d: float,        # 支管外径 (mm)
    t_main: float,   # 主管壁厚 (mm)
    t_branch: float, # 支管壁厚 (mm)
    theta: float,    # 主支管轴线夹角 (度)
    phi_prime: Optional[float] = 0.0  # 支管平面外抬起角 (度)
) -> Dict[str, float]:
    """
    计算平面X形圆钢管节点的刚度
    
    参数：
        D: 主管外径 (mm)
        d: 支管外径 (mm)
        t_main: 主管壁厚 (mm)
        t_branch: 支管壁厚 (mm)
        theta: 主支管轴线夹角 (度)
        phi_prime: 支管平面外抬起角 (度)，默认为0
        
    返回：
        Dict: 包含节点刚度的字典
    """
    # 计算参数
    beta = d / D
    gamma = D / (2 * t_main)
    tau = t_branch / t_main
    theta_rad = math.radians(theta)
    phi_prime_rad = math.radians(phi_prime)
    
    # 验证参数范围（轴力和平面内弯矩）
    if not (60 <= theta <= 90):
        raise ValueError(f"夹角theta={theta}度不在有效范围[60, 90]内")
    if not (0.5 <= beta <= 0.9):
        raise ValueError(f"外径比beta={beta}不在有效范围[0.5, 0.9]内")
    if not (5 <= gamma <= 25):
        raise ValueError(f"半径壁厚比gamma={gamma}不在有效范围[5, 25]内")
    if not (0.5 <= tau <= 1.0):
        raise ValueError(f"壁厚比tau={tau}不在有效范围[0.5, 1.0]内")
    
    # 支管轴力作用下的节点刚度 K_ix (N/mm)
    K_ix = 0.952 * E * D * (math.sin(theta_rad)) ** (-1.74) * gamma ** 0.97 * beta ** 2.58 * math.exp(1.16 * beta)
    
    # 支管平面内弯矩作用下的节点刚度 K_mx (N·mm²/mm)
    K_mx = 0.303 * E * D ** 3 * beta ** 2.35 * gamma ** 0.36 * beta ** 2.62 * math.sin(theta_rad) ** (-1.75)
    
    # 验证平面外弯矩参数范围
    if not (30 <= theta <= 90):
        raise ValueError(f"平面外弯矩夹角theta={theta}度不在有效范围[30, 90]内")
    if not (0 <= phi_prime <= 30):
        raise ValueError(f"平面外抬起角phi_prime={phi_prime}度不在有效范围[0, 30]内")
    if not (0.2 <= beta <= 0.9):
        raise ValueError(f"平面外弯矩外径比beta={beta}不在有效范围[0.2, 0.9]内")
    if not (5 <= gamma <= 50):
        raise ValueError(f"平面外弯矩半径壁厚比gamma={gamma}不在有效范围[5, 50]内")
    if not (0.2 <= tau <= 0.8):
        raise ValueError(f"平面外弯矩壁厚比tau={tau}不在有效范围[0.2, 0.8]内")
    
    # 支管平面外弯矩作用下的节点刚度 K_mox (N·mm²/mm)
    K_mox = 2.083 * E * D ** 3 * (math.sin(theta_rad)) ** (-1.23) * (math.cos(phi_prime_rad)) ** 6.85 * gamma ** (-2.44) * beta ** 2.27
    
    return {
        'K_ix': K_ix,        # 轴向刚度 (N/mm)
        'K_mx': K_mx,        # 平面内弯曲刚度 (N·mm²/mm)
        'K_mox': K_mox,      # 平面外弯曲刚度 (N·mm²/mm)
        'beta': beta,        # 外径比
        'gamma': gamma,      # 半径壁厚比
        'tau': tau,          # 壁厚比
        'theta': theta,      # 夹角 (度)
        'phi_prime': phi_prime  # 平面外抬起角 (度)
    }


def calculate_rectangular_t_joint_stiffness(
    b: float,        # 主管宽度 (mm)
    h: float,        # 主管高度 (mm)
    b_branch: float, # 支管宽度 (mm)
    h_branch: float, # 支管高度 (mm)
    t_main: float,   # 主管壁厚 (mm)
    t_branch: float  # 支管壁厚 (mm)
) -> Dict[str, float]:
    """
    计算T形方管节点的刚度（当β≤0.85时）
    
    参数：
        b: 主管宽度 (mm)
        h: 主管高度 (mm)
        b_branch: 支管宽度 (mm)
        h_branch: 支管高度 (mm)
        t_main: 主管壁厚 (mm)
        t_branch: 支管壁厚 (mm)
        
    返回：
        Dict: 包含节点刚度的字典
    """
    # 计算参数
    beta = b_branch / b
    eta = h_branch / b
    
    # 验证参数范围
    if beta > 0.85:
        raise ValueError(f"宽度比beta={beta}超过有效范围上限0.85")
    
    # 计算轴向刚度 K_n (N/mm)
    mu1 = (2.06 - 1.75 * beta) * (1.09 * eta ** 2 - 1.37 * eta + 1.43)
    K_n = (5 * E * t_branch ** 2.2) / (b ** 2 * (1 - beta) ** 3) * ((1 + beta) * (1 - beta) ** (3/2) + 2 * eta + math.sqrt(1 - beta)) * mu1
    
    # 计算弯曲刚度 K_m (N·mm²/mm)
    K_m = 5.49e8 * (beta ** 3 - 1.298 * beta ** 2 + 0.59 * beta - 0.073) * (eta ** 2 + 0.066 * eta + 0.1) * (t_branch ** 2 - 1.659 * t_branch + 0.711)
    
    return {
        'K_n': K_n,        # 轴向刚度 (N/mm)
        'K_m': K_m,        # 弯曲刚度 (N·mm²/mm)
        'beta': beta,      # 宽度比
        'eta': eta         # 高度比
    }


def judge_joint_stiffness(
    K_joint: float,    # 节点刚度 (N·mm²/mm)
    K_member: float,   # 支管线刚度 (N·mm²/mm)
    G: float,          # 支管线刚度与主管线刚度的比值
    span_count: int,   # 桁架跨数
    is_span_center: bool = False  # 是否为跨中相邻节点
) -> str:
    """
    判断节点刚度类型（刚接或半刚接）
    
    参数：
        K_joint: 节点弯曲刚度 (N·mm²/mm)
        K_member: 支管线刚度 (N·mm²/mm)
        G: 支管线刚度与主管线刚度的比值
        span_count: 桁架跨数
        is_span_center: 是否为跨中相邻节点，默认为False
        
    返回：
        str: 节点类型，"刚接"或"半刚接"
    """
    # 计算节点刚度与支管线刚度的比值
    ratio = K_joint / K_member
    
    if span_count % 2 == 0:
        # 偶数跨
        threshold = 60 / (1 + G)
    else:
        # 奇数跨
        if is_span_center:
            threshold = 1080 * G / ((3 * G + 1) * (3 * G + 4))
        else:
            threshold = 60 / (1 + G)
    
    return "刚接" if ratio >= threshold else "半刚接"


def calculate_member_stiffness(
    E: float,      # 弹性模量 (N/mm²)
    I: float,      # 截面惯性矩 (mm⁴)
    L: float       # 杆件长度 (mm)
) -> float:
    """
    计算杆件线刚度
    
    参数：
        E: 弹性模量 (N/mm²)
        I: 截面惯性矩 (mm⁴)
        L: 杆件长度 (mm)
        
    返回：
        float: 线刚度 (N·mm²/mm)
    """
    return E * I / L


def main():
    """
    节点刚度验算程序主函数
    """
    print("=" * 80)
    print("钢结构节点刚度验算程序")
    print("基于《钢结构设计标准》附录H")
    print("=" * 80)
    
    # 选择节点类型
    print("\n请选择节点类型：")
    print("1. 圆钢管T形（或Y形）节点")
    print("2. 圆钢管X形节点")
    print("3. 方钢管T形节点")
    choice = int(input("请输入选项（1/2/3）："))
    
    if choice == 1:
        # 圆钢管T形节点
        print("\n--- 圆钢管T形（或Y形）节点刚度计算 ---")
        D = float(input("请输入主管外径 D (mm)："))
        d = float(input("请输入支管外径 d (mm)："))
        t_main = float(input("请输入主管壁厚 t_main (mm)："))
        t_branch = float(input("请输入支管壁厚 t_branch (mm)："))
        theta = float(input("请输入主支管轴线夹角 theta (度)："))
        
        try:
            result = calculate_circular_t_joint_stiffness(D, d, t_main, t_branch, theta)
            print("\n计算结果：")
            print(f"外径比 beta = {result['beta']:.4f}")
            print(f"半径壁厚比 gamma = {result['gamma']:.4f}")
            print(f"壁厚比 tau = {result['tau']:.4f}")
            print(f"轴向刚度 K_ijT = {result['K_ijT']:.2e} N/mm")
            print(f"平面内弯曲刚度 K_imT = {result['K_imT']:.2e} N·mm²/mm")
            
            # 刚度判别
            print("\n--- 节点刚度判别 ---")
            L_branch = float(input("请输入支管长度 L_branch (mm)："))
            L_main = float(input("请输入主管长度 L_main (mm)："))
            span_count = int(input("请输入桁架跨数："))
            is_center = input("是否为跨中相邻节点？(y/n)：").lower() == 'y'
            
            # 自动计算截面惯性矩
            I_branch = calculate_circular_section_inertia(d, t_branch)
            I_main = calculate_circular_section_inertia(D, t_main)
            
            print(f"\n自动计算截面惯性矩：")
            print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
            print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
            
            K_member = calculate_member_stiffness(E, I_branch, L_branch)
            K_main = calculate_member_stiffness(E, I_main, L_main)
            G = K_member / K_main
            
            joint_type = judge_joint_stiffness(result['K_imT'], K_member, G, span_count, is_center)
            print(f"\n支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
            print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
            print(f"刚度比值 G = {G:.4f}")
            print(f"节点弯曲刚度与支管线刚度比值 = {result['K_imT'] / K_member:.2f}")
            print(f"判别结果：该节点为 {joint_type}")
            
        except ValueError as e:
            print(f"\n输入错误：{e}")
            
    elif choice == 2:
        # 圆钢管X形节点
        print("\n--- 圆钢管X形节点刚度计算 ---")
        D = float(input("请输入主管外径 D (mm)："))
        d = float(input("请输入支管外径 d (mm)："))
        t_main = float(input("请输入主管壁厚 t_main (mm)："))
        t_branch = float(input("请输入支管壁厚 t_branch (mm)："))
        theta = float(input("请输入主支管轴线夹角 theta (度)："))
        phi_prime = float(input("请输入支管平面外抬起角 phi_prime (度)，默认0：") or 0)
        
        try:
            result = calculate_circular_x_joint_stiffness(D, d, t_main, t_branch, theta, phi_prime)
            print("\n计算结果：")
            print(f"外径比 beta = {result['beta']:.4f}")
            print(f"半径壁厚比 gamma = {result['gamma']:.4f}")
            print(f"壁厚比 tau = {result['tau']:.4f}")
            print(f"轴向刚度 K_ix = {result['K_ix']:.2e} N/mm")
            print(f"平面内弯曲刚度 K_mx = {result['K_mx']:.2e} N·mm²/mm")
            print(f"平面外弯曲刚度 K_mox = {result['K_mox']:.2e} N·mm²/mm")
            
            # 刚度判别
            print("\n--- 节点刚度判别 ---")
            L_branch = float(input("请输入支管长度 L_branch (mm)："))
            L_main = float(input("请输入主管长度 L_main (mm)："))
            span_count = int(input("请输入桁架跨数："))
            is_center = input("是否为跨中相邻节点？(y/n)：").lower() == 'y'
            
            # 自动计算截面惯性矩
            I_branch = calculate_circular_section_inertia(d, t_branch)
            I_main = calculate_circular_section_inertia(D, t_main)
            
            print(f"\n自动计算截面惯性矩：")
            print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
            print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
            
            K_member = calculate_member_stiffness(E, I_branch, L_branch)
            K_main = calculate_member_stiffness(E, I_main, L_main)
            G = K_member / K_main
            
            # 使用平面内弯曲刚度进行判别
            joint_type = judge_joint_stiffness(result['K_mx'], K_member, G, span_count, is_center)
            print(f"\n支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
            print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
            print(f"刚度比值 G = {G:.4f}")
            print(f"节点弯曲刚度与支管线刚度比值 = {result['K_mx'] / K_member:.2f}")
            print(f"判别结果：该节点为 {joint_type}")
            
        except ValueError as e:
            print(f"\n输入错误：{e}")
            
    elif choice == 3:
        # 方钢管T形节点
        print("\n--- 方钢管T形节点刚度计算 ---")
        b = float(input("请输入主管宽度 b (mm)："))
        h = float(input("请输入主管高度 h (mm)："))
        b_branch = float(input("请输入支管宽度 b_branch (mm)："))
        h_branch = float(input("请输入支管高度 h_branch (mm)："))
        t_main = float(input("请输入主管壁厚 t_main (mm)："))
        t_branch = float(input("请输入支管壁厚 t_branch (mm)："))
        
        try:
            result = calculate_rectangular_t_joint_stiffness(b, h, b_branch, h_branch, t_main, t_branch)
            print("\n计算结果：")
            print(f"宽度比 beta = {result['beta']:.4f}")
            print(f"高度比 eta = {result['eta']:.4f}")
            print(f"轴向刚度 K_n = {result['K_n']:.2e} N/mm")
            print(f"弯曲刚度 K_m = {result['K_m']:.2e} N·mm²/mm")
            
            # 刚度判别
            print("\n--- 节点刚度判别 ---")
            L_branch = float(input("请输入支管长度 L_branch (mm)："))
            L_main = float(input("请输入主管长度 L_main (mm)："))
            span_count = int(input("请输入桁架跨数："))
            is_center = input("是否为跨中相邻节点？(y/n)：").lower() == 'y'
            
            # 自动计算截面惯性矩
            I_branch = calculate_rectangular_section_inertia(b_branch, h_branch, t_branch)
            I_main = calculate_rectangular_section_inertia(b, h, t_main)
            
            print(f"\n自动计算截面惯性矩：")
            print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
            print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
            
            K_member = calculate_member_stiffness(E, I_branch, L_branch)
            K_main = calculate_member_stiffness(E, I_main, L_main)
            G = K_member / K_main
            
            joint_type = judge_joint_stiffness(result['K_m'], K_member, G, span_count, is_center)
            print(f"\n支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
            print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
            print(f"刚度比值 G = {G:.4f}")
            print(f"节点弯曲刚度与支管线刚度比值 = {result['K_m'] / K_member:.2f}")
            print(f"判别结果：该节点为 {joint_type}")
            
        except ValueError as e:
            print(f"\n输入错误：{e}")
            
    else:
        print("无效选项，请重新运行程序并输入1、2或3")
        
    print("\n" + "=" * 80)
    print("验算完成")


if __name__ == "__main__":
    main()
