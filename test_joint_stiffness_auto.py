#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
节点刚度验算程序测试脚本 - 自动计算惯性矩
"""

import sys
sys.path.append('.')

from steel.core.joint_stiffness import (
    calculate_circular_t_joint_stiffness,
    calculate_circular_x_joint_stiffness,
    calculate_rectangular_t_joint_stiffness,
    judge_joint_stiffness,
    calculate_member_stiffness,
    calculate_circular_section_inertia,
    calculate_rectangular_section_inertia,
    E
)

def test_circular_inertia():
    """测试圆钢管截面惯性矩计算"""
    print("=" * 80)
    print("测试：圆钢管截面惯性矩计算")
    print("=" * 80)
    
    # 测试参数
    D_main = 200.0    # 主管外径 (mm)
    t_main = 8.0      # 主管壁厚 (mm)
    D_branch = 150.0  # 支管外径 (mm)
    t_branch = 6.0    # 支管壁厚 (mm)
    
    print(f"主管：外径 D = {D_main} mm, 壁厚 t = {t_main} mm")
    print(f"支管：外径 D = {D_branch} mm, 壁厚 t = {t_branch} mm")
    
    I_main = calculate_circular_section_inertia(D_main, t_main)
    I_branch = calculate_circular_section_inertia(D_branch, t_branch)
    
    print(f"\n计算结果：")
    print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
    print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
    
    print("=" * 80)

def test_rectangular_inertia():
    """测试方钢管截面惯性矩计算"""
    print("\n" + "=" * 80)
    print("测试：方钢管截面惯性矩计算")
    print("=" * 80)
    
    # 测试参数
    B_main = 200.0    # 主管宽度 (mm)
    H_main = 200.0    # 主管高度 (mm)
    t_main = 8.0      # 主管壁厚 (mm)
    B_branch = 150.0  # 支管宽度 (mm)
    H_branch = 150.0  # 支管高度 (mm)
    t_branch = 6.0    # 支管壁厚 (mm)
    
    print(f"主管：宽度 B = {B_main} mm, 高度 H = {H_main} mm, 壁厚 t = {t_main} mm")
    print(f"支管：宽度 B = {B_branch} mm, 高度 H = {H_branch} mm, 壁厚 t = {t_branch} mm")
    
    I_main = calculate_rectangular_section_inertia(B_main, H_main, t_main)
    I_branch = calculate_rectangular_section_inertia(B_branch, H_branch, t_branch)
    
    print(f"\n计算结果：")
    print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
    print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
    
    print("=" * 80)

def test_circular_t_joint_with_auto_inertia():
    """测试圆钢管T形节点刚度计算（自动计算惯性矩）"""
    print("\n" + "=" * 80)
    print("测试：圆钢管T形节点刚度计算（自动计算惯性矩）")
    print("=" * 80)
    
    # 测试参数
    D = 200.0        # 主管外径 (mm)
    d = 150.0        # 支管外径 (mm)
    t_main = 8.0     # 主管壁厚 (mm)
    t_branch = 6.0   # 支管壁厚 (mm)
    theta = 60.0     # 夹角 (度)
    L_branch = 3000.0  # 支管长度 (mm)
    L_main = 6000.0   # 主管长度 (mm)
    span_count = 4    # 偶数跨
    
    print(f"输入参数：")
    print(f"主管外径 D = {D} mm")
    print(f"支管外径 d = {d} mm")
    print(f"主管壁厚 t_main = {t_main} mm")
    print(f"支管壁厚 t_branch = {t_branch} mm")
    print(f"夹角 theta = {theta} 度")
    print(f"支管长度 L_branch = {L_branch} mm")
    print(f"主管长度 L_main = {L_main} mm")
    print(f"桁架跨数 = {span_count}")
    
    try:
        result = calculate_circular_t_joint_stiffness(D, d, t_main, t_branch, theta)
        
        # 自动计算截面惯性矩
        I_branch = calculate_circular_section_inertia(d, t_branch)
        I_main = calculate_circular_section_inertia(D, t_main)
        
        # 计算线刚度
        K_member = calculate_member_stiffness(E, I_branch, L_branch)
        K_main = calculate_member_stiffness(E, I_main, L_main)
        G = K_member / K_main
        
        # 刚度判别
        joint_type = judge_joint_stiffness(result['K_imT'], K_member, G, span_count)
        
        print("\n计算结果：")
        print(f"外径比 beta = {result['beta']:.4f}")
        print(f"半径壁厚比 gamma = {result['gamma']:.4f}")
        print(f"壁厚比 tau = {result['tau']:.4f}")
        print(f"轴向刚度 K_ijT = {result['K_ijT']:.2e} N/mm")
        print(f"平面内弯曲刚度 K_imT = {result['K_imT']:.2e} N·mm²/mm")
        
        print("\n自动计算截面惯性矩：")
        print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
        print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
        
        print("\n刚度判别结果：")
        print(f"支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
        print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
        print(f"刚度比值 G = {G:.4f}")
        print(f"节点弯曲刚度与支管线刚度比值 = {result['K_imT'] / K_member:.2f}")
        print(f"判别结果：该节点为 {joint_type}")
        
    except ValueError as e:
        print(f"\n错误：{e}")
    
    print("=" * 80)

def test_rectangular_t_joint_with_auto_inertia():
    """测试方钢管T形节点刚度计算（自动计算惯性矩）"""
    print("\n" + "=" * 80)
    print("测试：方钢管T形节点刚度计算（自动计算惯性矩）")
    print("=" * 80)
    
    # 测试参数
    b = 200.0        # 主管宽度 (mm)
    h = 200.0        # 主管高度 (mm)
    b_branch = 150.0 # 支管宽度 (mm)
    h_branch = 150.0 # 支管高度 (mm)
    t_main = 8.0     # 主管壁厚 (mm)
    t_branch = 6.0   # 支管壁厚 (mm)
    L_branch = 3000.0  # 支管长度 (mm)
    L_main = 6000.0   # 主管长度 (mm)
    span_count = 4    # 偶数跨
    
    print(f"输入参数：")
    print(f"主管宽度 b = {b} mm")
    print(f"主管高度 h = {h} mm")
    print(f"支管宽度 b_branch = {b_branch} mm")
    print(f"支管高度 h_branch = {h_branch} mm")
    print(f"主管壁厚 t_main = {t_main} mm")
    print(f"支管壁厚 t_branch = {t_branch} mm")
    print(f"支管长度 L_branch = {L_branch} mm")
    print(f"主管长度 L_main = {L_main} mm")
    print(f"桁架跨数 = {span_count}")
    
    try:
        result = calculate_rectangular_t_joint_stiffness(b, h, b_branch, h_branch, t_main, t_branch)
        
        # 自动计算截面惯性矩
        I_branch = calculate_rectangular_section_inertia(b_branch, h_branch, t_branch)
        I_main = calculate_rectangular_section_inertia(b, h, t_main)
        
        # 计算线刚度
        K_member = calculate_member_stiffness(E, I_branch, L_branch)
        K_main = calculate_member_stiffness(E, I_main, L_main)
        G = K_member / K_main
        
        # 刚度判别
        joint_type = judge_joint_stiffness(result['K_m'], K_member, G, span_count)
        
        print("\n计算结果：")
        print(f"宽度比 beta = {result['beta']:.4f}")
        print(f"高度比 eta = {result['eta']:.4f}")
        print(f"轴向刚度 K_n = {result['K_n']:.2e} N/mm")
        print(f"弯曲刚度 K_m = {result['K_m']:.2e} N·mm²/mm")
        
        print("\n自动计算截面惯性矩：")
        print(f"支管截面惯性矩 I_branch = {I_branch:.2e} mm⁴")
        print(f"主管截面惯性矩 I_main = {I_main:.2e} mm⁴")
        
        print("\n刚度判别结果：")
        print(f"支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
        print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
        print(f"刚度比值 G = {G:.4f}")
        print(f"节点弯曲刚度与支管线刚度比值 = {result['K_m'] / K_member:.2f}")
        print(f"判别结果：该节点为 {joint_type}")
        
    except ValueError as e:
        print(f"\n错误：{e}")
    
    print("=" * 80)

if __name__ == "__main__":
    test_circular_inertia()
    test_rectangular_inertia()
    test_circular_t_joint_with_auto_inertia()
    test_rectangular_t_joint_with_auto_inertia()
    
    print("\n" + "=" * 80)
    print("所有测试完成！")
    print("=" * 80)
