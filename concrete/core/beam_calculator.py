# -*- coding: utf-8 -*-
"""
梁抗弯承载力计算核心模块
包含单个截面的计算函数
"""

import pandas as pd

# 导入核心计算/报告模块
from concrete.core.beam_rect_fc import calc_rect_fc1
from concrete.core.beam_t_fc import beam_t_fc
from concrete.core.report_beam import report_beam_rect_fc, report_beam_t_fc

# 导入配置
# 抗震承载力调整系数
GAMMA_RE = 0.75


def check_seismic_requirements(item, ξ, Ast, Asc, rebar_pos):
    """
    检查支座截面的抗震要求
    
    :param item: 计算参数项
    :param ξ: 相对受压区高度
    :param Ast: 受拉钢筋面积
    :param Asc: 受压钢筋面积
    :param rebar_pos: 受拉钢筋位置（'top'或'bottom'）
    :return: 验算结果列表，每个元素为(是否满足, 提示信息)
    """
    results = []
    
    # 获取是否支座截面和抗震等级
    is_support = item.get("is_support", 0)
    seismic_level = item.get("seismic_level", 5)
    
    # 只有当是支座截面且不是一般位置时才进行验算
    if is_support == 1 and seismic_level != 5:
        # 1. 检查相对受压区高度比ξ
        if seismic_level == 1:
            # 一级：ξ不应大于0.25
            ξ_limit = 0.25
            if ξ > ξ_limit:
                results.append((False, f"【抗震验算不满足】一级框架梁支座截面相对受压区高度ξ={ξ:.4f} > 限值{ξ_limit}"))
            else:
                results.append((True, f"【抗震验算满足】一级框架梁支座截面相对受压区高度ξ={ξ:.4f} ≤ 限值{ξ_limit}"))
        elif seismic_level in [2, 3]:
            # 二、三级：ξ不应大于0.35
            ξ_limit = 0.35
            if ξ > ξ_limit:
                results.append((False, f"【抗震验算不满足】{seismic_level}级框架梁支座截面相对受压区高度ξ={ξ:.4f} > 限值{ξ_limit}"))
            else:
                results.append((True, f"【抗震验算满足】{seismic_level}级框架梁支座截面相对受压区高度ξ={ξ:.4f} ≤ 限值{ξ_limit}"))
        
        # 2. 检查梁端截面的底面和顶面纵向钢筋配筋量的比值
        # 根据受拉钢筋位置确定底面和顶面钢筋
        if rebar_pos == "bottom":
            # 受拉钢筋在梁底，受压钢筋在梁顶
            As_bottom = Ast
            As_top = Asc
        else:
            # 受拉钢筋在梁顶，受压钢筋在梁底
            As_bottom = Asc
            As_top = Ast
        
        # 计算比值
        if As_top > 0:
            ratio = As_bottom / As_top
        else:
            ratio = 0
        
        if seismic_level == 1:
            # 一级：比值不应小于0.5
            ratio_limit = 0.5
            if ratio < ratio_limit:
                results.append((False, f"【抗震验算不满足】一级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} < 限值{ratio_limit}"))
            else:
                results.append((True, f"【抗震验算满足】一级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} ≥ 限值{ratio_limit}"))
        elif seismic_level in [2, 3]:
            # 二、三级：比值不应小于0.3
            ratio_limit = 0.3
            if ratio < ratio_limit:
                results.append((False, f"【抗震验算不满足】{seismic_level}级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} < 限值{ratio_limit}"))
            else:
                results.append((True, f"【抗震验算满足】{seismic_level}级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} ≥ 限值{ratio_limit}"))
    
    return results


def calculate_single_item(item, index, total_count):
    """
    计算单个数据项的抗弯承载力
    
    该函数是梁抗弯承载力计算的核心函数，支持矩形截面和T形截面的计算，
    能够处理不同形式的截面类型输入，并生成详细的计算报告。
    
    :param item: 计算参数项，包含截面信息、材料参数、几何参数等
    :type item: dict
    :param index: 当前计算项的索引，用于显示序号
    :type index: int
    :param total_count: 总计算项数量，用于进度显示
    :type total_count: int
    :return: 计算结果元组，包含以下元素：
        - x: 受压区高度 (mm)
        - xb: 界限受压区高度 (mm)
        - ξ: 相对受压区高度
        - ξb: 界限相对受压区高度
        - Mu: 抗弯承载力设计值 (kN·m)
        - M: 弯矩设计值 (kN·m)
        - rs_ratio: 抗力效应比 (R/S)
        - report: 计算报告文本
        - error_msg: 错误信息，无错误时为None
    :rtype: tuple
    """
    # 获取截面编号
    sec_num = item["sec_num"]
    # 处理sec_num，避免对非字符串类型调用strip方法
    if pd.isna(sec_num):
        sec_num = ""
    elif not isinstance(sec_num, str):
        sec_num = str(sec_num)
    
    # 获取结构重要性系数
    gamma_0 = item["γ0"]
    # 获取弯矩设计值
    M = item["M"]
    # 获取受拉钢筋位置，默认为"梁底"
    rebar_pos = item.get('rebar_pos', '梁底')
    
    # 构建截面信息显示文本
    sec_num_display = f"序号：{index + 1}  编号：{sec_num}  截面类型：{item['sec_type']}  受拉钢筋位置：{rebar_pos}"
    
    # 获取计算参数列表
    calc_p = item["calc_params"]

    try:
        # 处理截面类型：支持数字和文本两种形式
        sec_type = item["sec_type"]
        is_rect = False  # 是否为矩形截面
        is_t = False      # 是否为T形截面
        
        # 判断截面类型
        if sec_type in [1, "1", "矩形"]:
            is_rect = True
        elif sec_type in [2, "2", "T形"]:
            is_t = True
        
        # 矩形截面计算
        if is_rect:
            # 矩形截面不需要受压翼缘参数，跳过bf和hf
            rect_calc_p = calc_p[0:2] + calc_p[4:]  # 跳过bf和hf
            
            # 调用矩形截面计算函数
            result = calc_rect_fc1(*rect_calc_p)
            
            # 解析计算结果
            x = result[0]       # 受压区高度
            xb = result[1]      # 界限受压区高度
            ξ = result[2]       # 相对受压区高度
            ξb = result[3]      # 界限相对受压区高度
            Mu = result[4]      # 抗弯承载力设计值
            σs = result[5]      # 受拉钢筋应力
            σsc = result[6]     # 受压钢筋应力
            
            # 获取钢筋面积
            Ast = rect_calc_p[5]     # 受拉钢筋面积
            Asc = rect_calc_p[7]     # 受压钢筋面积
            
            # 计算抗力效应比R/S
            is_seismic = item["is_seismic"]  # 是否考虑地震作用
            MuE = Mu / GAMMA_RE  # 抗震承载力设计值
            # 地震作用组合时使用MuE/M，否则使用Mu/M
            rs_ratio = (MuE / M if is_seismic == 1 else Mu / M) if M > 0 else 0
            
            # 创建包含M和rs_ratio的扩展结果
            extended_result = result + (M, rs_ratio)
            
            # 获取平法错误信息
            flat_errors = item.get("flat_errors", [])
            flat_error_msg = "\n".join(flat_errors) if flat_errors else None
            
            # 进行抗震验算
            seismic_check_results = check_seismic_requirements(item, ξ, Ast, Asc, rebar_pos)
            
            # 生成矩形截面计算报告
            report = report_beam_rect_fc(sec_num_display, rect_calc_p, extended_result, is_seismic, rebar_pos=rebar_pos, flat_error_msg=flat_error_msg, seismic_check_results=seismic_check_results)
            
            # 返回计算结果
            return x, xb, ξ, ξb, Mu, M, rs_ratio, report, None

        # T形截面计算
        elif is_t:
            # 调用T形截面计算函数
            result = beam_t_fc(*calc_p)
            
            # 解析计算结果
            flag = result[0]     # T形截面类型判别
            x = result[1]       # 受压区高度
            xb = result[2]      # 界限受压区高度
            ξ = result[3]       # 相对受压区高度
            ξb = result[4]      # 界限相对受压区高度
            Mu = result[5]      # 抗弯承载力设计值
            σs = result[6]      # 受拉钢筋应力
            σsc = result[7]     # 受压钢筋应力
            
            # 获取钢筋面积
            Ast = calc_p[7]     # 受拉钢筋面积
            Asc = calc_p[9]     # 受压钢筋面积
            
            # 计算抗力效应比R/S
            is_seismic = item["is_seismic"]  # 是否考虑地震作用
            MuE = Mu / GAMMA_RE  # 抗震承载力设计值
            # 地震作用组合时使用MuE/M，否则使用Mu/M
            rs_ratio = (MuE / M if is_seismic == 1 else Mu / M) if M > 0 else 0
            
            # 创建包含M和rs_ratio的扩展结果
            extended_result = result + (M, rs_ratio)
            
            # 获取平法错误信息
            flat_errors = item.get("flat_errors", [])
            flat_error_msg = "\n".join(flat_errors) if flat_errors else None
            
            # 进行抗震验算
            seismic_check_results = check_seismic_requirements(item, ξ, Ast, Asc, rebar_pos)
            
            # 生成T形截面计算报告
            report = report_beam_t_fc(sec_num_display, calc_p, extended_result, is_seismic, rebar_pos=rebar_pos, flat_error_msg=flat_error_msg, seismic_check_results=seismic_check_results)
            
            # 返回计算结果
            return x, xb, ξ, ξb, Mu, M, rs_ratio, report, None

        # 不支持的截面类型
        else:
            error_msg = f"第{index + 1}行：截面类型'{sec_type}'不支持"
            report = f"【错误】{error_msg}"
            # 返回错误结果
            return 0, 0, 0, 0, 0, 0, 0, report, error_msg

    # 捕获计算过程中的异常
    except Exception as e:
        error_msg = f"第{index + 1}行：{str(e)}"
        report = f"【错误】{error_msg}"
        # 返回错误结果
        return 0, 0, 0, 0, 0, 0, 0, report, error_msg