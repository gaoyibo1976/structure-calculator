# -*- coding: utf-8 -*-
"""
简化的梁抗弯承载力计算书生成模块
"""

from . import material_params

def generate_beam_report(item, calc_result, is_rect=True):
    """
    生成梁抗弯承载力计算书
    
    :param item: 计算参数项
    :param calc_result: 计算结果元组 (x, xb, ξ, ξb, Mu, σs, σsc)
    :param is_rect: 是否为矩形截面
    :return: 计算书字符串
    """
    # 解析参数
    sec_num = item.get("sec_num", "")
    sec_type = item.get("sec_type", "矩形")
    rebar_pos = item.get("rebar_pos", "梁底")
    is_seismic = item.get("is_seismic", 0)
    gamma0 = item.get("γ0", 1.0)
    
    # 解析计算参数
    calc_p = item.get("calc_params", [])
    if len(calc_p) >= 12:
        b = calc_p[0]
        h = calc_p[1]
        bf = calc_p[2] if not is_rect else 0
        hf = calc_p[3] if not is_rect else 0
        fcuk = calc_p[4]
        fy_grade = calc_p[5]
        fyc_grade = calc_p[6]
        Ast = calc_p[7]
        as_t = calc_p[8]
        Asc = calc_p[9]
        as_c = calc_p[10]
    
    # 解析计算结果
    x = calc_result[0]
    xb = calc_result[1]
    ξ = calc_result[2]
    ξb = calc_result[3]
    Mu = calc_result[4]
    σs = calc_result[5]
    σsc = calc_result[6]
    
    # 获取材料参数
    try:
        conc = material_params.get_conc_params(fcuk)
        fc = conc["fc"]
    except:
        fc = 0
    
    try:
        if isinstance(fy_grade, str):
            rt = material_params.get_rebar_params(fy_grade)
        else:
            rt = material_params.get_rebar_params_by_fy(float(fy_grade))
        fy = rt["fy"]
        Es = rt["Es"]
    except:
        fy = 0
        Es = 0
    
    try:
        if isinstance(fyc_grade, str):
            rc = material_params.get_rebar_params(fyc_grade)
        else:
            rc = material_params.get_rebar_params_by_fy(float(fyc_grade))
        fyc = rc["fy"]
    except:
        fyc = 0
    
    # 计算h0
    h0 = h - as_t
    
    # 计算MuE
    GAMMA_RE = 0.75
    MuE = Mu / GAMMA_RE
    
    # 计算R/S
    M = item.get("M", 0)
    rs_ratio = (MuE / M if is_seismic == 1 else Mu / M) if M > 0 else 0
    
    # 生成报告
    report = []
    
    # 标题
    if is_rect:
        report.append("=====矩形截面梁已知配筋计算抗弯承载力=====")
    else:
        report.append("=====T形截面梁已知配筋计算抗弯承载力=====")
    
    # 序号
    sec_type_text = "矩形" if sec_type in [1, "1"] else "T形"
    report.append(f"序号：{item.get('index', 1)}  编号：{sec_num}  截面类型：{sec_type_text}  受拉钢筋位置：{rebar_pos}")
    
    # 警告信息（放在"一.输入参数"上一行，前后各留一个空行）
    if ξ > ξb:
        report.append("")
        report.append(f"【警告】受压区高度超限！ξ={ξ:.4f} > ξb={ξb:.4f}")
        report.append("")
    
    # 一.输入参数
    report.append("一.输入参数")
    report.append(f"  1.1 梁宽b：{b:.1f}mm")
    report.append(f"  1.2 梁高h：{h:.1f}mm")
    if not is_rect:
        report.append(f"  1.3 翼缘宽度bf：{bf:.1f}mm")
        report.append(f"  1.4 翼缘高度hf：{hf:.1f}mm")
        report.append(f"  1.5 混凝土:强度等级C{fcuk:.1f}，抗压强度设计值fc={fc:.1f}N/mm²")
        report.append(f"  1.6 受拉钢筋：强度设计值fy={fy:.1f}N/mm²，弹性模量Es={Es:.1f}N/mm²")
        report.append(f"  1.7 受压钢筋：强度设计值fy'={fyc:.1f}N/mm²")
        report.append(f"  1.8 受拉钢筋面积As：{Ast:.2f}mm²")
        report.append(f"  1.9 受压钢筋面积As'：{Asc:.2f}mm²")
        report.append(f"  1.10 受拉钢筋保护计算厚度as：{as_t:.2f}mm")
        report.append(f"  1.11 受压钢筋保护计算厚度as'：{as_c:.2f}mm")
        report.append(f"  1.12 弯矩设计值M：{M:.1f}kN·m")
        report.append(f"  1.13 是否地震作用组合：{'是' if is_seismic == 1 else '否'}")
        report.append(f"  1.14 结构重要性系数γ0：{gamma0:.1f}")
    else:
        report.append(f"  1.3 混凝土:强度等级C{fcuk:.1f}，抗压强度设计值fc={fc:.1f}N/mm²")
        report.append(f"  1.4 受拉钢筋：强度设计值fy={fy:.1f}N/mm²，弹性模量Es={Es:.1f}N/mm²")
        report.append(f"  1.5 受压钢筋：强度设计值fy'={fyc:.1f}N/mm²")
        report.append(f"  1.6 受拉钢筋面积As：{Ast:.2f}mm²")
        report.append(f"  1.7 受压钢筋面积As'：{Asc:.2f}mm²")
        report.append(f"  1.8 受拉钢筋保护计算厚度as：{as_t:.2f}mm")
        report.append(f"  1.9 受压钢筋保护计算厚度as'：{as_c:.2f}mm")
        report.append(f"  1.10 弯矩设计值M：{M:.1f}kN·m")
        report.append(f"  1.11 是否地震作用组合：{'是' if is_seismic == 1 else '否'}")
        report.append(f"  1.12 结构重要性系数γ0：{gamma0:.1f}")
    
    # 二.计算结果
    report.append("二.计算结果")
    report.append(f"  2.1 混凝土受压区高度x={x:.1f}mm")
    report.append(f"  2.2 界限相对受压区高度ξb·h0={xb:.1f}mm")
    report.append(f"  2.3 相对受压区高度比ξ={ξ:.4f}")
    report.append(f"  2.4 界限相对受压区高度比ξb={ξb:.4f}")
    report.append(f"  2.5 非地震作用抗弯承载力Mu={Mu:.1f}kN·m")
    report.append(f"  2.6 地震作用时抗弯承载力MuE={MuE:.2f}kN·m")
    report.append(f"  2.7 受压钢筋应力σs'={σsc:.1f}N/mm²")
    report.append(f"  2.8 受拉钢筋应力σs ={σs:.1f}N/mm²")
    report.append(f"  2.9 抗力效应比R/S={rs_ratio:.2f}")
    
    # 三.抗震验算
    is_support = item.get("is_support", 0)
    seismic_level = item.get("seismic_level", 5)
    
    if is_support == 1 and seismic_level != 5:
        report.append("三.抗震验算")
        
        # 检查相对受压区高度比ξ
        if seismic_level == 1:
            ξ_limit = 0.25
            if ξ > ξ_limit:
                report.append(f" ⚠️ 【抗震验算不满足】一级框架梁支座截面相对受压区高度ξ={ξ:.4f} > 限值{ξ_limit}")
            else:
                report.append(f" 【抗震验算满足】一级框架梁支座截面相对受压区高度ξ={ξ:.4f} ≤ 限值{ξ_limit}")
        elif seismic_level in [2, 3]:
            ξ_limit = 0.35
            if ξ > ξ_limit:
                report.append(f" ⚠️ 【抗震验算不满足】{seismic_level}级框架梁支座截面相对受压区高度ξ={ξ:.4f} > 限值{ξ_limit}")
            else:
                report.append(f" 【抗震验算满足】{seismic_level}级框架梁支座截面相对受压区高度ξ={ξ:.4f} ≤ 限值{ξ_limit}")
        elif seismic_level == 4:
            ξ_limit = ξb
            if ξ > ξ_limit:
                report.append(f" ⚠️ 【抗震验算不满足】四级框架梁支座截面相对受压区高度ξ={ξ:.4f} > 限值ξb={ξ_limit:.4f}")
            else:
                report.append(f" 【抗震验算满足】四级框架梁支座截面相对受压区高度ξ={ξ:.4f} ≤ 限值ξb={ξ_limit:.4f}")
        
        # 检查梁端截面的底面和顶面纵向钢筋配筋量的比值
        if rebar_pos == "bottom":
            As_bottom = Ast
            As_top = Asc
        else:
            As_bottom = Asc
            As_top = Ast
        
        if As_top > 0:
            ratio = As_bottom / As_top
        else:
            ratio = 0
        
        if seismic_level == 1:
            ratio_limit = 0.5
            if ratio < ratio_limit:
                report.append(f" ⚠️ 【抗震验算不满足】一级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} < 限值{ratio_limit}")
            else:
                report.append(f" 【抗震验算满足】一级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} ≥ 限值{ratio_limit}")
        elif seismic_level in [2, 3]:
            ratio_limit = 0.3
            if ratio < ratio_limit:
                report.append(f" ⚠️ 【抗震验算不满足】{seismic_level}级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} < 限值{ratio_limit}")
            else:
                report.append(f" 【抗震验算满足】{seismic_level}级框架梁支座截面底面/顶面钢筋比值={ratio:.2f} ≥ 限值{ratio_limit}")
    
    return "\n".join(report)
