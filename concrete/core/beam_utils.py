# -*- coding: utf-8 -*-
"""
混凝土梁抗弯承载力计算工具函数模块
"""
import sys
import os
import pandas as pd
from openpyxl.styles import Alignment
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


def validate_file_exists(file_path):
    """
    验证文件是否存在
    :param file_path: 文件路径
    :raises FileNotFoundError: 当文件不存在时抛出异常
    """
    if not os.path.exists(file_path):
        print(f"❌ 未找到Excel文件！请确认文件路径：{file_path}")
        sys.exit()


def read_excel_data(file_path):
    """
    读取Excel A-P列数据
    :param file_path: Excel文件路径
    :return: pandas.DataFrame - 读取的数据
    :raises Exception: 当读取文件失败时抛出异常
    """
    try:
        df_input = pd.read_excel(
            file_path,
            sheet_name="Sheet1",
            usecols=["截面编号", "截面类型", "b", "h", "bf", "hf",
                     "混凝土强度等级C", "受拉钢筋强度设计值", "受压钢筋强度设计值",
                     "受拉钢筋面积As", "受拉钢筋as", "受压钢筋面积As", "受压钢筋as",
                     "弯矩设计值M", "是否地震作用组合", "结构重要性系数γ0", "是否支座截面", "抗震等级"],
            engine="openpyxl",
            dtype={"截面编号": str}
        )
        return df_input
    except Exception as e:
        print(f"❌ 读取Excel文件时出错: {e}")
        sys.exit()


def prepare_calculation_data(df_input):
    """
    准备计算数据
    :param df_input: 输入数据DataFrame 或 Section对象列表
    :return: tuple - (计算参数列表, 结果数据列表)
    """
    param = []
    result_data = []

    # 判断输入类型
    is_section_list = False
    if hasattr(df_input, '__iter__') and len(df_input) > 0:
        # 检查是否为Section对象列表
        first_item = df_input[0]
        if hasattr(first_item, 'to_dict'):
            is_section_list = True

    # 处理Section对象列表
    if is_section_list:
        for section in df_input:
            # 初始化结果数据，包含所有输入数据的列（使用col_key作为键名）
            result_item = {}
            
            # 添加所有输入数据列（使用col_key作为键名）
            result_item["sec_num_col"] = section.sec_num
            result_item["gamma0_col"] = section.gamma0
            result_item["M_col"] = section.M
            result_item["is_seismic_col"] = section.is_seismic
            result_item["seismic_level_col"] = section.seismic_level
            result_item["is_frame_col"] = section.is_support
            result_item["sec_type_col"] = section.sec_type
            result_item["b_col"] = section.b
            result_item["h_col"] = section.h
            result_item["bf_col"] = section.bf
            result_item["hf_col"] = section.hf
            result_item["concrete_col"] = section.fcuk
            result_item["fy_grade_col"] = section.fy
            result_item["fyc_grade_col"] = section.fyc
            result_item["ast_col"] = section.as_t
            result_item["asc_col"] = section.as_c
            result_item["c_col"] = section.c
            result_item["dv_col"] = section.dv
            result_item["rebar_pos_col"] = section.rebar_pos
            
            # 初始化计算结果列为None
            result_item["x_col"] = None
            result_item["mu_col"] = None
            result_item["mue_col"] = None
            result_item["rs_col"] = None
            
            # 优先使用原始的平法标注字符串，如果不存在则使用计算后的钢筋面积
            if section.ast_original:
                result_item["Ast_col"] = section.ast_original
            else:
                result_item["Ast_col"] = section.ast
            # 添加受拉钢筋面积计算结果列
            result_item["Ast_calc_col"] = section.ast
            
            # 优先使用原始的平法标注字符串，如果不存在则使用计算后的钢筋面积
            if section.asc_original:
                result_item["Asc_col"] = section.asc_original
            else:
                result_item["Asc_col"] = section.asc
            # 添加受压钢筋面积计算结果列
            result_item["Asc_calc_col"] = section.asc
            
            # 构造计算参数
            # 如果fyc是"自动"，使用fy的值
            fyc_value = section.fyc
            if isinstance(fyc_value, str) and fyc_value.strip() == "自动":
                fyc_value = section.fy
            
            param_item = {
                "sec_num": section.sec_num,
                "sec_type": section.get_sec_type_text(),
                "M": section.M,
                "is_seismic": section.is_seismic,
                "γ0": section.gamma0,
                "rebar_pos": section.rebar_pos,
                "is_support": section.is_support,
                "seismic_level": section.seismic_level,
                "flat_errors": [],
                "calc_params": [
                    section.b, section.h, section.bf, section.hf,
                    section.fcuk, section.fy, fyc_value,
                    section.ast, section.as_t,
                    section.asc, section.as_c, section.gamma0
                ]
            }
            param.append(param_item)
            result_data.append(result_item)
    else:
        # 处理DataFrame（原有逻辑）
        for _, row in df_input.iterrows():
            # 初始化结果数据，包含所有输入数据的列（使用col_key作为键名）
            result_item = {}
            
            # 添加所有输入数据列（使用col_key作为键名）
            result_item["sec_num_col"] = row["截面编号"]
            result_item["gamma0_col"] = row["结构重要性系数γ0"]
            result_item["M_col"] = row["弯矩设计值M"]
            result_item["is_seismic_col"] = row["是否地震作用组合"]
            result_item["seismic_level_col"] = row.get("抗震等级", 2)
            result_item["is_frame_col"] = row.get("是否框架梁端", 0)
            result_item["sec_type_col"] = row["截面类型"]
            result_item["b_col"] = row.get("b", row.get("截面宽度b", 0))
            result_item["h_col"] = row.get("h", row.get("梁高h", 0))
            result_item["bf_col"] = row.get("bf", row.get("受压翼缘宽度bf", 0))
            result_item["hf_col"] = row.get("hf", row.get("受压翼缘厚度hf", 0))
            result_item["concrete_col"] = row["混凝土强度等级C"]
            result_item["fy_grade_col"] = row.get("受拉钢筋强度设计值", row.get("受拉钢筋设计值fy", ""))
            result_item["fyc_grade_col"] = row.get("受压钢筋强度设计值", row.get("受压钢筋设计值fyc", ""))
            result_item["ast_col"] = row["受拉钢筋as"]
            result_item["asc_col"] = row["受压钢筋as"]
            result_item["c_col"] = row.get("保护层厚度c", 20)
            result_item["dv_col"] = row.get("箍筋直径dv", 10)
            
            # 初始化计算结果列为None
            result_item["x_col"] = None
            result_item["mu_col"] = None
            result_item["mue_col"] = None
            result_item["rs_col"] = None
            
            # 获取钢筋强度等级或设计值
            # 优先使用"受拉钢筋强度设计值"字段，如不存在则使用"受拉钢筋设计值fy"
            fy_value = row.get("受拉钢筋强度设计值", row.get("受拉钢筋设计值fy", 360))
            fyc_value = row.get("受压钢筋强度设计值", row.get("受压钢筋设计值fyc", fy_value))
            
            # 如果fyc是"自动"，使用fy的值
            if isinstance(fyc_value, str) and fyc_value.strip() == "自动":
                fyc_value = fy_value
            
            # 如果是字符串形式的数值，转换为数值类型
            if isinstance(fy_value, str) and fy_value.strip() != "自动":
                try:
                    fy_value = float(fy_value)
                except ValueError:
                    pass
            if isinstance(fyc_value, str) and fyc_value.strip() != "自动":
                try:
                    fyc_value = float(fyc_value)
                except ValueError:
                    pass
            
            # 获取混凝土强度等级
            fcuk = row["混凝土强度等级C"]
            
            # 获取受拉钢筋位置
            rebar_t_pos = row.get("受拉钢筋位置", "梁底")
            rebar_t_pos_param = "top" if rebar_t_pos == "梁顶" else "bottom"
            # 在结果数据中添加受拉钢筋位置
            result_item["rebar_pos_col"] = rebar_t_pos
            
            # 处理受拉钢筋面积，支持平法标注
            ast_value = row["受拉钢筋面积As"]
            
            # 初始化ast_calc，确保始终有值
            ast_calc = ast_value
            
            # 判断是否为平法标注 - 支持任意英文字母作为分隔符
            import re
            g = re.findall(r"(\d+)[a-zA-Z](\d+)", str(ast_value))
            ast_is_flat = False
            if g and "/" not in str(ast_value) and " " not in str(ast_value):
                ast_is_flat = True
            elif "/" in str(ast_value) and " " not in str(ast_value):
                ast_is_flat = True
            elif " " in str(ast_value):
                ast_is_flat = True
            
            if ast_is_flat:
                # 是平法标注，需要计算面积
                try:
                    from concrete.core.rebar_thickness import calc_core
                    c_value = row.get("保护层厚度c", 20)
                    dv_value = row.get("箍筋直径dv", 10)
                    ast_calc, ast_as, ast_errors = calc_core(str(ast_value), c=c_value, dv=dv_value, sn=25, isbottom=(rebar_t_pos_param == "bottom"))
                except Exception:
                    # 如果平法标注解析失败，使用原始值
                    ast_calc = ast_value
                    ast_errors = []
            else:
                ast_errors = []
            
            # 处理受压钢筋面积，支持平法标注（受压钢筋通常在梁顶）
            asc_value = row["受压钢筋面积As"]
            
            # 初始化asc_calc，确保始终有值
            asc_calc = asc_value
            asc_errors = []
            
            # 判断受压钢筋是否为平法标注 - 支持任意英文字母作为分隔符
            g = re.findall(r"(\d+)[a-zA-Z](\d+)", str(asc_value))
            asc_is_flat = False
            if g and "/" not in str(asc_value) and " " not in str(asc_value):
                asc_is_flat = True
            elif "/" in str(asc_value) and " " not in str(asc_value):
                asc_is_flat = True
            elif " " in str(asc_value):
                asc_is_flat = True
            
            if asc_is_flat:
                # 是平法标注，需要计算面积
                try:
                    from concrete.core.rebar_thickness import calc_core
                    c_value = row.get("保护层厚度c", 20)
                    dv_value = row.get("箍筋直径dv", 10)
                    asc_calc, asc_as, asc_errors = calc_core(str(asc_value), c=c_value, dv=dv_value, sn=25, isbottom=False)
                except Exception:
                    # 如果平法标注解析失败，使用原始值
                    asc_calc = asc_value
                    asc_errors = []
            
            # 优先使用原始的平法标注字符串，如果不存在则使用计算后的钢筋面积
            ast_original = row.get("受拉钢筋面积As_原始")
            if ast_original:
                result_item["Ast_col"] = ast_original
            else:
                result_item["Ast_col"] = row["受拉钢筋面积As"]
            # 添加受拉钢筋面积计算结果列
            result_item["Ast_calc_col"] = ast_calc
            
            # 优先使用原始的平法标注字符串，如果不存在则使用计算后的钢筋面积
            asc_original = row.get("受压钢筋面积As_原始")
            if asc_original:
                result_item["Asc_col"] = asc_original
            else:
                result_item["Asc_col"] = row["受压钢筋面积As"]
            # 添加受压钢筋面积计算结果列
            result_item["Asc_calc_col"] = asc_calc
            
            # 构造计算参数
            param_item = {
                "sec_num": row["截面编号"],
                "sec_type": row["截面类型"],
                "M": row["弯矩设计值M"],
                "is_seismic": row["是否地震作用组合"],
                "γ0": row["结构重要性系数γ0"],
                "rebar_pos": rebar_t_pos,
                "is_support": row.get("是否支座截面", 0),
                "seismic_level": row.get("抗震等级", 5),
                "flat_errors": ast_errors + asc_errors,
                "calc_params": [
                    row.get("b", row.get("截面宽度b", 0)), row.get("h", row.get("梁高h", 0)), 
                    row.get("bf", row.get("受压翼缘宽度bf", 0)), row.get("hf", row.get("受压翼缘厚度hf", 0)),
                    fcuk, fy_value, fyc_value,
                    ast_calc, row["受拉钢筋as"], asc_calc, row["受压钢筋as"], row["结构重要性系数γ0"]
                ]
            }
            param.append(param_item)
            result_data.append(result_item)

    return param, result_data


def save_excel_result_with_style(result_list, save_path, source_path):
    """
    保存Excel结果，统一设置样式：数字类型、居中对齐
    :param result_list: 结果数据列表（包含输入数据和计算结果）
    :param save_path: 保存路径
    :param source_path: 源文件路径（用于获取数据，但不直接加载）
    """
    from openpyxl import Workbook
    
    # 1. 创建新的Excel工作簿
    wb = Workbook()
    ws = wb.active
    
    # 2. 定义统一的样式
    alignment = Alignment(horizontal='center', vertical='center')  # 水平居中、垂直居中
    
    # 3. 写入标题行（第1行）
    for col_key, col_num in COL_MAPPING.items():
        cell = ws.cell(row=1, column=col_num)
        cell.value = OUTPUT_COLS[col_key]
        cell.alignment = alignment
    
    # 4. 设置列宽（按照input文件夹下的格式）
    column_widths = {
        1: 12.5,    # 截面编号
        2: 10.74,   # 结构重要性系数γ0
        3: 8.84,    # 弯矩设计值M
        4: 13.0,    # 是否地震作用组合
        5: 13.0,    # 抗震等级
        6: 13.0,    # 是否框架梁端
        7: 13.0,    # 截面类型
        8: 9.4,     # 截面宽度b
        9: 13.0,    # 梁高h
        10: 13.0,   # 受压翼缘宽度bf
        11: 13.0,   # 受压翼缘厚度hf
        12: 9.4,    # 混凝土强度等级C
        13: 13.0,   # 受拉钢筋强度等级
        14: 13.0,   # 受压钢筋强度等级
        15: 9.4,    # 受拉钢筋面积As（原始）
        16: 13.0,   # 受拉钢筋面积As（计算）
        17: 8.84,   # 受拉钢筋as
        18: 13.0,   # 受压钢筋面积As'（原始）
        19: 13.0,   # 受压钢筋面积As'（计算）
        20: 13.0,   # 受压钢筋as'
        21: 13.0,   # 受压区高度x
        22: 13.0,   # 抗弯承载力Mu
        23: 13.0,   # 抗震承载力MuE
        24: 13.0    # 抗力效应比R/S
    }
    
    for col_num, width in column_widths.items():
        ws.column_dimensions[chr(64 + col_num)].width = width
    
    # 5. 写入数据（从第2行开始）
    for idx, result_item in enumerate(result_list):
        row_num = idx + 2  # Excel行号从1开始，第1行是标题

        # 写入每个单元格并设置统一的样式
        for col_key, col_num in COL_MAPPING.items():
            cell = ws.cell(row=row_num, column=col_num)
            value = result_item.get(col_key)

            # 写入值：简化处理，直接赋值
            if pd.isna(value):
                cell.value = ""
            else:
                cell.value = value

            # 应用统一样式：数字格式+居中对齐
            cell.alignment = alignment

            # 根据列设置不同的数字格式
            if col_key == "rs_col":  # T列：抗力效应比R/S，保留2位小数
                cell.number_format = "0.00"
            elif col_key in ["x_col", "mu_col", "mue_col"]:  # Q、R、S列：保留1位小数
                cell.number_format = "0.0"
            elif col_key == "concrete_col":  # 混凝土强度等级：整数格式
                cell.number_format = "0"
            elif col_key in ["b_col", "h_col", "bf_col", "hf_col"]:  # 截面尺寸：整数格式
                cell.number_format = "0"
            elif col_key in ["Ast_col", "Ast_calc_col", "Asc_col", "Asc_calc_col"]:  # 钢筋面积：整数格式
                cell.number_format = "0"
            elif col_key in ["ast_col", "asc_col"]:  # 钢筋as：保留1位小数
                cell.number_format = "0.0"
            elif col_key == "M_col":  # 弯矩设计值：整数格式
                cell.number_format = "0"
            elif col_key == "gamma0_col":  # 结构重要性系数：保留1位小数
                cell.number_format = "0.0"
            elif col_key in ["is_seismic_col", "is_frame_col", "sec_type_col"]:  # 是否地震作用组合、是否框架梁端、截面类型：整数格式
                cell.number_format = "0"
            elif col_key == "seismic_level_col":  # 抗震等级：整数格式
                cell.number_format = "0"
            elif col_key in ["fy_grade_col", "fyc_grade_col"]:  # 钢筋强度等级：字符串格式
                cell.number_format = "@"

    # 6. 确保输出目录存在
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    # 7. 保存到新文件
    wb.save(save_path)



