#!/usr/bin/env python3
"""
测试脚本 - 验证荷载为0时的分组输出功能
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common.load_combination import LoadCombination
from common.generate_report import print_combinations

print("=" * 60)
print("测试荷载组合计算书 - 验证荷载为0时的功能")
print("=" * 60)
print("\n测试场景：设置检修荷载和人防荷载为0")

lc = LoadCombination(
    D=0.4,      # 恒载效应
    L=0.5,       # 活载效应
    S=0.4,       # 雪载效应
    Wp=0.473,    # 正风压效应
    Wn=-1.345,   # 负风压效应
    Du=0,        # 屋面积灰荷载效应
    Mtn=0,       # 检修荷载（设为0）
    Fl=0.6,      # 水浮力荷载效应
    Rf=0,        # 人防荷载（设为0）
)

print_combinations(lc, "荷载组合计算书_测试.txt")
