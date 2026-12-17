#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
节点刚度验算程序测试脚本
"""

import sys
sys.path.append('.')

from steel.core.joint_stiffness import (
    calculate_circular_t_joint_stiffness,
    calculate_circular_x_joint_stiffness,
    calculate_rectangular_t_joint_stiffness,
    judge_joint_stiffness,
    calculate_member_stiffness,
    E
)

def test_circular_t_joint():
    """测试圆钢管T形节点刚度计算"""
    print("=" * 80)
    print("测试：圆钢管T形节点刚度计算")
    print("=" * 80)
    
    # 测试参数
    D = 200.0        # 主管外径 (mm)
    d = 150.0        # 支管外径 (mm)
    t_main = 8.0     # 主管壁厚 (mm)
    t_branch = 6.0   # 支管壁厚 (mm)
    theta = 60.0     # 夹角 (度)
    
    print(f"输入参数：")
    print(f"主管外径 D = {D} mm")
    print(f"支管外径 d = {d} mm")
    print(f"主管壁厚 t_main = {t_main} mm")
    print(f"支管壁厚 t_branch = {t_branch} mm")
    print(f"夹角 theta = {theta} 度")
    
    try:
        result = calculate_circular_t_joint_stiffness(D, d, t_main, t_branch, theta)
        print("\n计算结果：")
        print(f"外径比 beta = {result['beta']:.4f}")
        print(f"半径壁厚比 gamma = {result['gamma']:.4f}")
        print(f"壁厚比 tau = {result['tau']:.4f}")
        print(f"轴向刚度 K_ijT = {result['K_ijT']:.2e} N/mm")
        print(f"平面内弯曲刚度 K_imT = {result['K_imT']:.2e} N·mm²/mm")
        
        # 刚度判别测试
        print("\n--- 刚度判别 ---")
        I_branch = 1.5e7  # 支管惯性矩 (mm⁴)
        L_branch = 3000.0  # 支管长度 (mm)
        I_main = 3.0e7    # 主管惯性矩 (mm⁴)
        L_main = 6000.0   # 主管长度 (mm)
        span_count = 4    # 偶数跨
        
        K_member = calculate_member_stiffness(E, I_branch, L_branch)
        K_main = calculate_member_stiffness(E, I_main, L_main)
        G = K_member / K_main
        
        joint_type = judge_joint_stiffness(result['K_imT'], K_member, G, span_count)
        print(f"支管线刚度 K_member = {K_member:.2e} N·mm²/mm")
        print(f"主管线刚度 K_main = {K_main:.2e} N·mm²/mm")
        print(f"刚度比值 G = {G:.4f}")
        print(f"节点弯曲刚度与支管线刚度比值 = {result['K_imT'] / K_member:.2f}")
        print(f"判别结果：该节点为 {joint_type}")
        
    except ValueError as e:
        print(f"\n错误：{e}")
    
    print("=" * 80)

def test_circular_x_joint():
    """测试圆钢管X形节点刚度计算"""
    print("\n" + "=" * 80)
    print("测试：圆钢管X形节点刚度计算")
    print("=" * 80)
    
    # 测试参数
    D = 200.0        # 主管外径 (mm)
    d = 160.0        # 支管外径 (mm)
    t_main = 10.0    # 主管壁厚 (mm)
    t_branch = 8.0   # 支管壁厚 (mm)
    theta = 75.0     # 夹角 (度)
    phi_prime = 15.0  # 平面外抬起角 (度)
    
    print(f"输入参数：")
    print(f"主管外径 D = {D} mm")
    print(f"支管外径 d = {d} mm")
    print(f"主管壁厚 t_main = {t_main} mm")
    print(f"支管壁厚 t_branch = {t_branch} mm")
    print(f"夹角 theta = {theta} 度")
    print(f"平面外抬起角 phi_prime = {phi_prime} 度")
    
    try:
        result = calculate_circular_x_joint_stiffness(D, d, t_main, t_branch, theta, phi_prime)
        print("\n计算结果：")
        print(f"外径比 beta = {result['beta']:.4f}")
        print(f"半径壁厚比 gamma = {result['gamma']:.4f}")
        print(f"壁厚比 tau = {result['tau']:.4f}")
        print(f"轴向刚度 K_ix = {result['K_ix']:.2e} N/mm")
        print(f"平面内弯曲刚度 K_mx = {result['K_mx']:.2e} N·mm²/mm")
        print(f"平面外弯曲刚度 K_mox = {result['K_mox']:.2e} N·mm²/mm")
        
    except ValueError as e:
        print(f"\n错误：{e}")
    
    print("=" * 80)

def test_rectangular_t_joint():
    """测试方钢管T形节点刚度计算"""
    print("\n" + "=" * 80)
    print("测试：方钢管T形节点刚度计算")
    print("=" * 80)
    
    # 测试参数
    b = 200.0        # 主管宽度 (mm)
    h = 200.0        # 主管高度 (mm)
    b_branch = 150.0 # 支管宽度 (mm)
    h_branch = 150.0 # 支管高度 (mm)
    t_main = 8.0     # 主管壁厚 (mm)
    t_branch = 6.0   # 支管壁厚 (mm)
    
    print(f"输入参数：")
    print(f"主管宽度 b = {b} mm")
    print(f"主管高度 h = {h} mm")
    print(f"支管宽度 b_branch = {b_branch} mm")
    print(f"支管高度 h_branch = {h_branch} mm")
    print(f"主管壁厚 t_main = {t_main} mm")
    print(f"支管壁厚 t_branch = {t_branch} mm")
    
    try:
        result = calculate_rectangular_t_joint_stiffness(b, h, b_branch, h_branch, t_main, t_branch)
        print("\n计算结果：")
        print(f"宽度比 beta = {result['beta']:.4f}")
        print(f"高度比 eta = {result['eta']:.4f}")
        print(f"轴向刚度 K_n = {result['K_n']:.2e} N/mm")
        print(f"弯曲刚度 K_m = {result['K_m']:.2e} N·mm²/mm")
        
    except ValueError as e:
        print(f"\n错误：{e}")
    
    print("=" * 80)

def test_stiffness_judgment():
    """测试节点刚度判别"""
    print("\n" + "=" * 80)
    print("测试：节点刚度判别")
    print("=" * 80)
    
    # 测试案例1：偶数跨
    print("\n案例1：偶数跨（4跨）")
    K_joint = 5e10
    K_member = 1e9
    G = 0.5
    span_count = 4
    
    joint_type = judge_joint_stiffness(K_joint, K_member, G, span_count)
    print(f"节点刚度 K_joint = {K_joint:.2e}")
    print(f"支管线刚度 K_member = {K_member:.2e}")
    print(f"刚度比值 G = {G}")
    print(f"桁架跨数 = {span_count}")
    print(f"判别结果：{joint_type}")
    
    # 测试案例2：奇数跨，跨中节点
    print("\n案例2：奇数跨（5跨），跨中相邻节点")
    K_joint = 8e10
    K_member = 2e9
    G = 0.8
    span_count = 5
    is_center = True
    
    joint_type = judge_joint_stiffness(K_joint, K_member, G, span_count, is_center)
    print(f"节点刚度 K_joint = {K_joint:.2e}")
    print(f"支管线刚度 K_member = {K_member:.2e}")
    print(f"刚度比值 G = {G}")
    print(f"桁架跨数 = {span_count}")
    print(f"跨中相邻节点 = {is_center}")
    print(f"判别结果：{joint_type}")
    
    # 测试案例3：奇数跨，非跨中节点
    print("\n案例3：奇数跨（5跨），非跨中节点")
    K_joint = 3e10
    K_member = 1e9
    G = 0.6
    span_count = 5
    is_center = False
    
    joint_type = judge_joint_stiffness(K_joint, K_member, G, span_count, is_center)
    print(f"节点刚度 K_joint = {K_joint:.2e}")
    print(f"支管线刚度 K_member = {K_member:.2e}")
    print(f"刚度比值 G = {G}")
    print(f"桁架跨数 = {span_count}")
    print(f"跨中相邻节点 = {is_center}")
    print(f"判别结果：{joint_type}")
    
    print("=" * 80)

if __name__ == "__main__":
    test_circular_t_joint()
    test_circular_x_joint()
    test_rectangular_t_joint()
    test_stiffness_judgment()
    
    print("\n" + "=" * 80)
    print("所有测试完成！")
    print("=" * 80)
