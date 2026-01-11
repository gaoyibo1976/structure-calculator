# -*- coding: utf-8 -*-
"""
测试 report_beam_simple.py 函数
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from concrete.core.report_beam_simple import generate_beam_report

# 测试数据
item = {
    "sec_num": "f1-KL-1",
    "sec_type": 1,
    "M": 250.0,
    "is_seismic": 1,
    "γ0": 1.0,
    "rebar_pos": "梁顶",
    "is_support": 1,
    "seismic_level": 3,
    "calc_params": [
        300.0,  # b
        700.0,  # h
        0.0,    # bf
        0.0,    # hf
        30.0,   # fcuk
        "HRB400",  # fy_grade
        "HRB400",  # fyc_grade
        4417.86,  # Ast
        75.83,   # as_t
        981.75,  # Asc
        42.5,    # as_c
        1.0      # gamma0
    ]
}

# 计算结果
calc_result = (288.3, 323.3, 0.4619, 0.5180, 799.3, 360.0, 360.0)

# 生成报告
report = generate_beam_report(item, calc_result, is_rect=True)

print("=" * 60)
print("测试1：矩形截面")
print("=" * 60)
print(report)

# 测试2：T形截面
item_t = {
    "sec_num": "f2-KL-2",
    "sec_type": 2,
    "M": 350.0,
    "is_seismic": 1,
    "γ0": 1.0,
    "rebar_pos": "梁底",
    "is_support": 1,
    "seismic_level": 2,
    "calc_params": [
        300.0,  # b
        700.0,  # h
        600.0,  # bf (翼缘宽度)
        150.0,  # hf (翼缘高度)
        30.0,   # fcuk
        "HRB400",  # fy_grade
        "HRB400",  # fyc_grade
        5522.30,  # Ast
        65.00,   # as_t
        1256.64,  # Asc
        45.00,    # as_c
        1.0      # gamma0
    ]
}

# T形截面计算结果
calc_result_t = (198.5, 323.3, 0.3125, 0.5180, 950.5, 360.0, 360.0)

# 生成T形截面报告
report_t = generate_beam_report(item_t, calc_result_t, is_rect=False)

print("\n")
print("=" * 60)
print("测试2：T形截面")
print("=" * 60)
print(report_t)
