#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试批量计算功能
"""

import os
import sys
import pandas as pd
from concrete.main.梁抗弯承载力计算 import calculate_single_item
from concrete.core.beam_utils import prepare_calculation_data

def test_batch_calculation():
    """测试批量计算功能"""
    print("开始测试批量计算功能...")
    
    # 使用默认数据文件路径
    data_file = "d:\\work\\工程项目1_梁截面数据.dat"
    
    if not os.path.exists(data_file):
        print(f"数据文件不存在: {data_file}")
        return
    
    print(f"使用数据文件: {data_file}")
    
    # 读取并准备数据
    df = pd.read_csv(data_file, comment='#', skip_blank_lines=True, encoding='utf-8')
    param, result_data = prepare_calculation_data(df)
    
    total_count = len(param)
    print(f"共 {total_count} 个截面需要计算")
    
    error_count = 0
    
    for idx, item in enumerate(param):
        print(f"\n计算截面 {idx+1}/{total_count}...")
        
        try:
            # 调用单个计算函数
            x, Mu, M_out, rs_ratio, report, error_msg = calculate_single_item(item, idx, total_count)
            
            if error_msg:
                error_count += 1
                print(f"  ❌ 错误: {error_msg}")
            else:
                print(f"  ✅ 成功")
                print(f"    x = {x:.2f} mm")
                print(f"    Mu = {Mu:.2f} kN·m")
                print(f"    M_out = {M_out:.2f} kN·m")
                print(f"    R/S = {rs_ratio:.4f}")
                
        except Exception as e:
            error_count += 1
            print(f"  ❌ 异常: {str(e)}")
    
    print(f"\n测试完成")
    print(f"总截面数: {total_count}")
    print(f"成功计算: {total_count - error_count}")
    print(f"计算失败: {error_count}")
    
    if error_count == 0:
        print("\n🎉 所有截面计算成功！")
    else:
        print(f"\n⚠️  有 {error_count} 个截面计算失败")

if __name__ == "__main__":
    test_batch_calculation()
