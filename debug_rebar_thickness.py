#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
独立调试脚本：调试rebar_thickness模块
避免加载PySide6和openpyxl等外部依赖
"""

import sys
import os
import pdb

# 添加项目根目录到sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(PROJECT_ROOT)

# 只导入rebar_thickness模块，不导入其他任何模块
from concrete.core.rebar_thickness import calc_core, parse_flat

def debug_calc_core():
    """调试calc_core函数"""
    print("=== 调试 calc_core 函数 ===")
    
    # 测试参数
    r_str = "2d20/4d22"
    c = 20    # 保护层厚度（mm）
    dv = 10   # 箍筋直径（mm）
    sn = 25   # 排间净距（mm）
    isbottom = True
    
    print(f"测试参数:")
    print(f"  r_str: {r_str}")
    print(f"  c: {c} mm")
    print(f"  dv: {dv} mm")
    print(f"  sn: {sn} mm")
    print(f"  isbottom: {isbottom}")
    print()
    
    # 调用parse_flat函数
    print("1. 调用 parse_flat 函数...")
    r, errors = parse_flat(r_str)
    print(f"   解析结果: {r}")
    print(f"   错误信息: {errors if errors else '无'}")
    print()
    
    # 设置断点，查看calc_core函数内部变量
    print("2. 调用 calc_core 函数（带断点）...")
    pdb.set_trace()  # 设置断点
    
    # 调用calc_core函数
    result = calc_core(r_str, c=c, dv=dv, sn=sn, isbottom=isbottom)
    print(f"   计算结果: {result}")
    print()
    
    print("=== 调试完成 ===")

def debug_parse_flat():
    """调试parse_flat函数"""
    print("=== 调试 parse_flat 函数 ===")
    
    test_cases = [
        "2d20/4d22",
        "4d22",
        "6d25 2/4",
        "3d18/2d20/2d22"
    ]
    
    for test_case in test_cases:
        print(f"\n测试标注: {test_case}")
        r, errors = parse_flat(test_case)
        print(f"  解析结果: {r}")
        print(f"  错误信息: {errors if errors else '无'}")
    
    print("\n=== 调试完成 ===")

if __name__ == "__main__":
    print("🚀 独立调试脚本启动...")
    print("📌 只调试rebar_thickness模块，避免加载其他依赖\n")
    
    try:
        # 先测试parse_flat函数
        debug_parse_flat()
        
        # 然后测试calc_core函数（带断点）
        debug_calc_core()
        
        print("\n🎉 调试完成，无错误！")
    except Exception as e:
        print(f"\n❌ 调试过程中出现错误:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()