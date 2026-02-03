#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# 测试脚本：验证受压钢筋as值是否会根据受拉钢筋位置变化而更新

import sys
import os

# 添加项目根目录到sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# 导入计算模块
from concrete.core.rebar_thickness import calc_core

def test_rebar_position_logic():
    """测试钢筋位置逻辑"""
    # 测试数据：6d25 2/4钢筋
    rebar_str = "6d25 2/4"
    
    print("测试钢筋位置逻辑：")
    print("钢筋配置:", rebar_str)
    print("-" * 60)
    
    # 情况1：受拉钢筋在梁底，受压钢筋在梁顶
    print("情况1：受拉钢筋在梁底，受压钢筋在梁顶")
    # 受拉钢筋as值（梁底）
    ast_area, ast_as = calc_core(rebar_str, c=20, dv=10, sn=25, isbottom=True)
    print(f"受拉钢筋as值: {ast_as}")
    # 受压钢筋as值（梁顶）
    asc_area, asc_as = calc_core(rebar_str, c=20, dv=10, sn=25, isbottom=False)
    print(f"受压钢筋as值: {asc_as}")
    print("-" * 60)
    
    # 情况2：受拉钢筋在梁顶，受压钢筋在梁底
    print("情况2：受拉钢筋在梁顶，受压钢筋在梁底")
    # 受拉钢筋as值（梁顶）
    ast_area, ast_as = calc_core(rebar_str, c=20, dv=10, sn=25, isbottom=False)
    print(f"受拉钢筋as值: {ast_as}")
    # 受压钢筋as值（梁底）
    asc_area, asc_as = calc_core(rebar_str, c=20, dv=10, sn=25, isbottom=True)
    print(f"受压钢筋as值: {asc_as}")
    print("-" * 60)

if __name__ == "__main__":
    test_rebar_position_logic()