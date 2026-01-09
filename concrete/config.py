# -*- coding: utf-8 -*-
"""
混凝土梁抗弯承载力计算程序配置文件
"""
import os

# 项目根目录
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 数据文件路径
EXCEL_INPUT_PATH = os.path.join(PROJECT_ROOT, 'input', '梁抗弯承载力数据文件.xlsx')

# 结果输出配置
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
EXCEL_OUTPUT_NAME = "梁抗弯承载力计算结果.xlsx"
EXCEL_OUTPUT_PATH = os.path.join(OUTPUT_DIR, EXCEL_OUTPUT_NAME)

# 抗震承载力调整系数
GAMMA_RE = 0.75

# Excel列定义（输出文件包含23列：18列输入数据+2列计算钢筋面积+3列计算结果）
OUTPUT_COLS = {
    "sec_num_col": "截面编号",
    "gamma0_col": "结构重要性系数γ0",
    "M_col": "弯矩设计值M",
    "is_seismic_col": "是否地震作用组合",
    "seismic_level_col": "抗震等级",
    "is_frame_col": "是否框架梁端",
    "sec_type_col": "截面类型",
    "b_col": "截面宽度b",
    "h_col": "梁高h",
    "bf_col": "受压翼缘宽度bf",
    "hf_col": "受压翼缘厚度hf",
    "concrete_col": "混凝土强度等级C",
    "fy_grade_col": "受拉钢筋强度设计值",
    "fyc_grade_col": "受压钢筋强度设计值",
    "Ast_col": "受拉钢筋面积As（原始）",
    "Ast_calc_col": "受拉钢筋面积As（计算）",
    "ast_col": "受拉钢筋as",
    "Asc_col": "受压钢筋面积As'（原始）",
    "Asc_calc_col": "受压钢筋面积As'（计算）",
    "asc_col": "受压钢筋as'",
    "rebar_pos_col": "受拉钢筋位置",
    "x_col": "受压区高度x",  # Q列
    "mu_col": "抗弯承载力Mu",  # R列
    "mue_col": "抗震承载力MuE",  # S列
    "rs_col": "抗力效应比R/S"  # T列
}

# 列索引映射（Excel列号从1开始）
COL_MAPPING = {
    "sec_num_col": 1,
    "gamma0_col": 2,
    "M_col": 3,
    "is_seismic_col": 4,
    "seismic_level_col": 5,
    "is_frame_col": 6,
    "sec_type_col": 7,
    "b_col": 8,
    "h_col": 9,
    "bf_col": 10,
    "hf_col": 11,
    "concrete_col": 12,
    "fy_grade_col": 13,
    "fyc_grade_col": 14,
    "Ast_col": 15,
    "Ast_calc_col": 16,
    "ast_col": 17,
    "Asc_col": 18,
    "Asc_calc_col": 19,
    "asc_col": 20,
    "rebar_pos_col": 21,
    "x_col": 22,  # Q列
    "mu_col": 23,  # R列
    "mue_col": 24,  # S列
    "rs_col": 25  # T列
}
