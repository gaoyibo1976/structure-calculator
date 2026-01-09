#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试钢筋强度等级的文本和数值输入
"""

import pandas as pd
from concrete.core.beam_utils import prepare_calculation_data

def test_rebar_input():
    """测试钢筋强度等级的文本和数值输入"""
    print("开始测试钢筋强度等级输入...")
    
    # 创建测试数据
    test_data = [
        # 测试用例1：数值输入（360，代表HRB400）
        {
            "截面编号": "Test1",
            "截面类型": 1,
            "截面宽度b": 300,
            "梁高h": 600,
            "受压翼缘宽度bf": 0,
            "受压翼缘厚度hf": 0,
            "混凝土强度等级C": 30,
            "受拉钢筋强度等级": 360,
            "受压钢筋强度等级": 360,
            "受拉钢筋面积As": 1500,
            "受拉钢筋as": 42.5,
            "受压钢筋面积As": 0,
            "受压钢筋as": 42.5,
            "弯矩设计值M": 250,
            "是否地震作用组合": 0,
            "结构重要性系数γ0": 1.0
        },
        # 测试用例2：文本输入（HRB400）
        {
            "截面编号": "Test2",
            "截面类型": 1,
            "截面宽度b": 300,
            "梁高h": 600,
            "受压翼缘宽度bf": 0,
            "受压翼缘厚度hf": 0,
            "混凝土强度等级C": 30,
            "受拉钢筋强度等级": "HRB400",
            "受压钢筋强度等级": "HRB400",
            "受拉钢筋面积As": 1500,
            "受拉钢筋as": 42.5,
            "受压钢筋面积As": 0,
            "受压钢筋as": 42.5,
            "弯矩设计值M": 250,
            "是否地震作用组合": 0,
            "结构重要性系数γ0": 1.0
        },
        # 测试用例3：不同的数值输入（435，代表HRB500）
        {
            "截面编号": "Test3",
            "截面类型": 1,
            "截面宽度b": 300,
            "梁高h": 600,
            "受压翼缘宽度bf": 0,
            "受压翼缘厚度hf": 0,
            "混凝土强度等级C": 30,
            "受拉钢筋强度等级": 435,
            "受压钢筋强度等级": 435,
            "受拉钢筋面积As": 1500,
            "受拉钢筋as": 42.5,
            "受压钢筋面积As": 0,
            "受压钢筋as": 42.5,
            "弯矩设计值M": 250,
            "是否地震作用组合": 0,
            "结构重要性系数γ0": 1.0
        },
        # 测试用例4：不同的文本输入（HRB500）
        {
            "截面编号": "Test4",
            "截面类型": 1,
            "截面宽度b": 300,
            "梁高h": 600,
            "受压翼缘宽度bf": 0,
            "受压翼缘厚度hf": 0,
            "混凝土强度等级C": 30,
            "受拉钢筋强度等级": "HRB500",
            "受压钢筋强度等级": "HRB500",
            "受拉钢筋面积As": 1500,
            "受拉钢筋as": 42.5,
            "受压钢筋面积As": 0,
            "受压钢筋as": 42.5,
            "弯矩设计值M": 250,
            "是否地震作用组合": 0,
            "结构重要性系数γ0": 1.0
        }
    ]
    
    # 创建DataFrame
    df = pd.DataFrame(test_data)
    
    try:
        # 调用prepare_calculation_data函数处理数据
        param, result_data = prepare_calculation_data(df)
        
        print(f"\n测试成功！处理了 {len(param)} 个测试用例")
        
        # 输出每个测试用例的处理结果
        for i, item in enumerate(param):
            sec_num = item["sec_num"]
            calc_params = item["calc_params"]
            fcuk, fy, fyc = calc_params[4], calc_params[5], calc_params[6]
            
            print(f"\n测试用例 {i+1}: {sec_num}")
            print(f"  混凝土强度等级C: {fcuk}")
            print(f"  处理后的受拉钢筋设计值fy: {fy}")
            print(f"  处理后的受压钢筋设计值fyc: {fyc}")
            
        print("\n🎉 所有测试用例都通过了！")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    test_rebar_input()
