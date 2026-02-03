#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试平法标注计算：2d20/4d22
"""

# 添加项目根目录到sys.path
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 导入计算模块
from concrete.core.rebar_thickness import calc_core

def test_2d20_4d22():
    """测试平法标注2d20/4d22的计算"""
    print("=== 测试平法标注：2d20/4d22 ===")
    
    # 测试参数
    r_str = "2d20/4d22"
    c = 20    # 保护层厚度（mm）
    dv = 10   # 箍筋直径（mm）
    sn = 25   # 排间净距（mm）
    
    # 测试梁底情况
    print("\n1. 梁底情况（isbottom=True）:")
    area_bottom, as_bottom, errors_bottom = calc_core(r_str, c=c, dv=dv, sn=sn, isbottom=True)
    print(f"   钢筋总面积: {area_bottom} mm²")
    print(f"   合力中心高度: {as_bottom} mm")
    print(f"   错误信息: {errors_bottom if errors_bottom else '无'}")
    
    # 测试梁顶情况
    print("\n2. 梁顶情况（isbottom=False）:")
    area_top, as_top, errors_top = calc_core(r_str, c=c, dv=dv, sn=sn, isbottom=False)
    print(f"   钢筋总面积: {area_top} mm²")
    print(f"   合力中心高度: {as_top} mm")
    print(f"   错误信息: {errors_top if errors_top else '无'}")
    
    # 验证计算结果
    print("\n=== 计算验证 ===")
    print(f"平法标注: {r_str}")
    print(f"保护层厚度: {c} mm")
    print(f"箍筋直径: {dv} mm")
    print(f"排间净距: {sn} mm")
    print(f"\n梁底合力中心: {as_bottom} mm")
    print(f"梁顶合力中心: {as_top} mm")

if __name__ == "__main__":
    test_2d20_4d22()