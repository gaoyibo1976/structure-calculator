#!/usr/bin/env python3
"""
荷载组合计算书生成脚本
独立运行，导入 LoadCombination 类并输出所有组合结果。
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.load_combination import LoadCombination

def print_combinations(lc: LoadCombination) -> None:
    """打印所有组合的计算结果"""
    print("=" * 80)
    print("                    荷 载 组 合 计 算 书")
    print("=" * 80)

    # 基本组合
    print("\n【1】基本组合（承载能力极限状态）")
    print("-" * 60)
    basic = lc.basic_2018()
    for item in basic['list']:
        mark = ""
        if item == basic['max']:
            mark = "  ★最大值"
        elif item == basic['min']:
            mark = "  ☆最小值"
        print(f"ID:{item['id']:3d}  {item['expr']:40s} = {item['val']:8.2f}  {item['note']}{mark}")
    print("-" * 60)

    # 标准组合
    print("\n【2】标准组合（正常使用极限状态）")
    print("-" * 60)
    std = lc.standard_2018()
    for item in std['list']:
        mark = ""
        if item == std['max']:
            mark = "  ★最大值"
        elif item == std['min']:
            mark = "  ☆最小值"
        print(f"ID:{item['id']:3d}  {item['expr']:40s} = {item['val']:8.2f}  {item['note']}{mark}")
    print("-" * 60)

    # 准永久组合
    print("\n【3】准永久组合")
    print("-" * 60)
    perm = lc.quasi_permanent_2018()
    for item in perm['list']:
        print(f"ID:{item['id']:>3s}  {item['expr']:40s} = {item['val']:8.2f}  {item['note']}")
    print("-" * 60)

    # 抗火组合
    print("\n【4】抗火组合（偶然组合）")
    print("-" * 60)
    fire = lc.fire_combination()
    for item in fire['list']:
        print(f"ID:{item['id']:3d}  {item['expr']:40s} = {item['val']:8.2f}  {item['note']}")
    print("-" * 60)
    print("=" * 80)


if __name__ == "__main__":
    # 示例荷载数据（可根据实际工程修改）
    lc = LoadCombination(
        D=100.0,      # 恒载效应
        L=50.0,       # 活载效应
        S=20.0,       # 雪载效应
        Wp=30.0,      # 正风压效应
        Wn=-25.0,     # 负风压效应
        Con=10.0,     # 施工荷载
        # 以下为默认系数，可按需调整
        # psi_c_L=0.7,
        # psi_c_S=0.5,
        # psi_c_W=0.6,
        # psi_q_L=0.4,
        # psi_q_S=0.5,
        # combine_LS=False,
        # gamma_G_bad=1.3,
        # gamma_G_good=1.0,
        # gamma_Q=1.5
    )

    print_combinations(lc)