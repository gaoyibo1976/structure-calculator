#!/usr/bin/env python3
"""
简单的测试脚本，用于验证 generate_report.py 的修改
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common.load_combination import LoadCombination
from common.generate_report import print_combinations

print("=" * 60)
print("测试荷载组合计算书生成")
print("=" * 60)

lc = LoadCombination(
    D=0.4,      # 恒载效应
    L=0.5,       # 活载效应
    S=0.4,       # 雪载效应
    Wp=0.473,      # 正风压效应
    Wn=-1.345,     # 负风压效应
    Du=0,      # 屋面积灰荷载效应
    Mtn=0.1,     # 检修荷载
    Fl=0.6,      # 水浮力荷载效应
    Rf=0.8,     # 人防荷载效应
)

print_combinations(lc)
