# -*- coding: utf-8 -*-
"""
测试Section类的功能
"""

import sys
import os

# 添加项目根目录到sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from concrete.models.section import Section

# 测试1: 创建Section对象
print("测试1: 创建Section对象")
section = Section(0)
section.sec_num = "L-1"
section.b = 300
section.h = 600
section.fcuk = 30
section.fy = 360
section.fyc = 360
section.ast = 1500
section.as_t = 42.5
section.M = 100
section.is_seismic = 0
section.rebar_pos = "梁底"

print(f"  截面编号: {section.sec_num}")
print(f"  截面类型: {section.get_sec_type_text()}")
print(f"  钢筋位置: {section.rebar_pos}")
print(f"  钢筋位置显示: {section.get_rebar_pos_display()}")
print(f"  Mu标签: {section.get_mu_label()}")
print(f"  列表文本: {section.get_list_text()}")
print()

# 测试2: 从字典创建Section对象
print("测试2: 从字典创建Section对象")
data_dict = {
    "截面编号": "L-2",
    "截面类型": 1,
    "结构重要性系数γ0": 1.0,
    "弯矩设计值M": 150.0,
    "是否地震作用组合": 0,
    "截面位置": 2,
    "是否支座截面": 0,
    "截面宽度b": 300.0,
    "梁高h": 600.0,
    "受压翼缘宽度bf": 0.0,
    "受压翼缘厚度hf": 0.0,
    "混凝土强度等级C": 30.0,
    "受拉钢筋设计值fy": 360.0,
    "受压钢筋设计值fyc": 360.0,
    "受拉钢筋面积As": 1800.0,
    "受拉钢筋as": 42.5,
    "受拉钢筋位置": "梁底",
    "受压钢筋面积As": 0.0,
    "受压钢筋as": 42.5,
    "保护层厚度c": 20.0,
    "箍筋直径dv": 10.0
}

section2 = Section.from_dict(data_dict, 1)
print(f"  截面编号: {section2.sec_num}")
print(f"  截面类型: {section2.get_sec_type_text()}")
print(f"  列表文本: {section2.get_list_text()}")
print()

# 测试3: 转换为字典
print("测试3: 转换为字典")
dict_data = section.to_dict()
print(f"  字典键数量: {len(dict_data)}")
print(f"  截面编号: {dict_data['截面编号']}")
print(f"  弯矩设计值: {dict_data['弯矩设计值M']}")
print()

# 测试4: 状态文本
print("测试4: 状态文本")
section.x = 50.0
section.xb = 200.0
section.xi = 0.25
section.xib = 0.55
section.Mu = 120.0
section.rs_ratio = 1.2
section.is_calculated = True

print(f"  状态文本: {section.get_status_text()}")
print()

# 测试5: 地震作用
print("测试5: 地震作用")
section3 = Section(2)
section3.sec_num = "L-3"
section3.M = 100.0
section3.Mu = 120.0
section3.is_seismic = 1
section3.xi = 0.25
section3.xib = 0.55
section3.rs_ratio = 1.6
section3.is_calculated = True

print(f"  Mu标签: {section3.get_mu_label()}")
print(f"  Mu值: {section3.get_mu_value()}")
print(f"  列表文本: {section3.get_list_text()}")
print(f"  状态文本: {section3.get_status_text()}")
print()

print("所有测试完成！")
