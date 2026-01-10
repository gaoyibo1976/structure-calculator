"""材料参数模块"""
import numpy as np

# 规范等级fc/ft/Ec字典
CONC_PARAMS = {
    15: {"fc": 7.2, "ft": 0.91, "Ec": 22000},
    20: {"fc": 9.6, "ft": 1.10, "Ec": 25500},
    25: {"fc": 11.9, "ft": 1.27, "Ec": 28000},
    30: {"fc": 14.3, "ft": 1.43, "Ec": 30000},
    35: {"fc": 16.7, "ft": 1.57, "Ec": 31500},
    40: {"fc": 19.1, "ft": 1.71, "Ec": 32500},
    45: {"fc": 21.1, "ft": 1.80, "Ec": 33500},
    50: {"fc": 23.1, "ft": 1.89, "Ec": 34500},
    55: {"fc": 25.3, "ft": 1.96, "Ec": 35500},
    60: {"fc": 27.5, "ft": 2.04, "Ec": 36000},
    65: {"fc": 29.7, "ft": 2.09, "Ec": 36500},
    70: {"fc": 31.8, "ft": 2.14, "Ec": 37000},
    75: {"fc": 33.8, "ft": 2.18, "Ec": 37500},
    80: {"fc": 35.9, "ft": 2.22, "Ec": 38000},
}

# 规范等级变异系数δ字典
CONC_DELTA = {
    15: 0.21, 20: 0.18, 25: 0.16, 30: 0.14, 35: 0.13, 40: 0.12,
    45: 0.11, 50: 0.10, 55: 0.09, 60: 0.08, 65: 0.07, 70: 0.07,
    75: 0.07, 80: 0.07
}

# 混凝土分项系数
γc = 1.4

# 钢筋基础参数（根据GB 50010-2010规范）
REBAR_PARAMS = {
    "HPB300": {"fy": 270, "fyc": 270, "Es": 2.1e5, "fyk": 300, "fstk": 420},
    "HRB335": {"fy": 300, "fyc": 300, "Es": 2.0e5, "fyk": 335, "fstk": 455},
    "HRB400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "HRBF400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "RRB400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "HRB500": {"fy": 435, "fyc": 435, "Es": 2.0e5, "fyk": 500, "fstk": 630},
    "HRBF500": {"fy": 435, "fyc": 435, "Es": 2.0e5, "fyk": 500, "fstk": 630},
}


def get_conc_params(grade):
    """
    获取混凝土设计参数
    
    Args:
        grade: 混凝土强度等级（如30/37/52），支持整数和浮点数
        
    Returns:
        dict: 包含混凝土设计参数的字典
            - fc: 混凝土轴心抗压强度设计值 (N/mm²)
            - ft: 混凝土轴心抗拉强度设计值 (N/mm²)
            - Ec: 混凝土弹性模量 (N/mm²)
            - α1: 等效矩形应力图形系数
            - β1: 等效矩形受压区高度系数
            
    Raises:
        TypeError: 当输入类型不是数字时抛出异常
        ValueError: 当输入值不在15~80范围内时抛出异常
    """
    # 类型校验
    if not isinstance(grade, (int, float)):
        raise TypeError("仅支持数字输入（如30/37.5）")
    
    # 范围校验
    if not (15 <= grade <= 80):
        raise ValueError(f"等级需为15~80，当前值：{grade}")
    
    # 计算矩形截面α1、β1（统一使用插值）
    α1 = float(np.interp(grade, [50, 80], [1.0, 0.94]))
    β1 = float(np.interp(grade, [50, 80], [0.8, 0.74]))
    
    # 规范等级：查字典
    if grade in CONC_PARAMS:
        params = CONC_PARAMS[int(grade)].copy()
        params["α1"] = α1
        params["β1"] = β1
        # 计算混凝土极限压应变εcu和εc0
        ε0 = min(0.002, 0.0002 + 0.5 * (grade - 50) * 1e-5)
        εcu = min(0.0033, 0.0033 - (grade - 50) * 1e-5)
        params["εcu"] = εcu
        params["ε0"] = ε0
        return params
    
    # 非标等级：全公式算
    # 计算变异系数δ
    δ = float(np.interp(grade, sorted(CONC_DELTA.keys()), [CONC_DELTA[g] for g in sorted(CONC_DELTA.keys())]))
    
    # 计算棱柱体系数αc1（使用插值）
    αc1 = float(np.interp(grade, [50, 80], [0.76, 0.70]))
    
    # 计算脆性折减系数α2（使用插值）
    a2 = float(np.interp(grade, [40, 80], [1.0, 0.87]))
    
    # 计算抗压强度
    fck = 0.88 * αc1 * a2 * grade
    fc = round(fck / γc, 2)
    
    # 计算抗拉强度
    ftk = 0.395 * (grade ** 0.55) * ((1 - 1.645 * δ) ** 0.45)
    ft = round(ftk / γc, 3)
    
    # 计算弹性模量
    Ec = round(10 ** 5 / (2.2 + 34.7 / grade), 0)

    # 计算混凝土极限压应变εcu（根据GB 50010-2010表6.2.1）
    # εcu = 0.0033 - (fcuk - 50) × 0.0001
    # 其中 fcuk 为混凝土立方体抗压强度标准值（如C30为30）
    ε0 = min(0.002, 0.0002 + 0.5 * (grade - 50) * 1e-5)
    εcu = min(0.0033, 0.0033 - (grade - 50) * 1e-5)
    return {"fc": fc, "ft": ft, "Ec": Ec, "α1": α1, "β1": β1, "εcu": εcu, "ε0": ε0}



def get_rebar_params(grade):
    """
    获取钢筋的指标字典（根据钢筋牌号）
    :param grade: 钢筋牌号（如"HRB400"，兼容小写）
    :return: 指标字典（fy/fyc/Es/fyk/fstk）
    :raises ValueError: 牌号错误时抛出异常
    """
    # 统一转大写，兼容小写输入
    grade_str = grade.strip().upper()
    
    # 校验牌号合法性
    if grade_str not in REBAR_PARAMS:
        valid_grades = list(REBAR_PARAMS.keys())
        raise ValueError(f"钢筋牌号错误！仅支持：{valid_grades}，输入：{grade}")
    
    # 直接返回基础参数字典的副本
    return REBAR_PARAMS[grade_str].copy()


def get_rebar_params_by_fy(fy):
    """
    根据强度设计值获取钢筋参数
    :param fy: 钢筋强度设计值
    :return: 指标字典（fy/fyc/Es/fyk/fstk）
    :raises ValueError: 设计值不在规范中时抛出异常
    """
    for grade_name, params in REBAR_PARAMS.items():
        if params["fy"] == fy:
            return params.copy()
    
    valid_fy_values = sorted(set(params["fy"] for params in REBAR_PARAMS.values()))
    raise ValueError(f"钢筋强度设计值{fy}不在规范中！规范支持的设计值：{valid_fy_values}")


def get_material_params(conc_grade, rebar_grade):
    """
    获取材料参数（混凝土和钢筋）并计算相对界限受压区高度ξb
    
    Args:
        conc_grade: 混凝土强度等级（如30/37/52），支持整数和浮点数
        rebar_grade: 钢筋牌号（如"HRB400"）或强度设计值（如360）
        
    Returns:
        dict: 包含所有材料参数的字典
            - 混凝土参数：fc, ft, Ec, α1, β1
            - 钢筋参数：fy, fyc, Es, fyk, fstk
            - 相对界限受压区高度：ξb
            - 混凝土极限压应变：εcu
            
    Raises:
        TypeError: 当输入类型不正确时抛出异常
        ValueError: 当输入值不在规范范围内时抛出异常
    """
    # 获取混凝土参数
    conc_params = get_conc_params(conc_grade)
    β1 = conc_params["β1"]
    εcu = conc_params["εcu"]
    ε0 = conc_params["ε0"]
   
       
    # 获取钢筋参数（支持牌号和设计值）
    if isinstance(rebar_grade, str):
        rebar_params = get_rebar_params(rebar_grade)
    elif isinstance(rebar_grade, (int, float)):
        rebar_params = get_rebar_params_by_fy(float(rebar_grade))
    else:
        raise TypeError("钢筋等级应为字符串牌号（如'HRB400'）或数值设计值（如360）")
    
    fy = rebar_params["fy"]
    Es = rebar_params["Es"]
    
    
    # 计算相对界限受压区高度ξb（根据GB 50010-2010式6.2.7-1）
    # ξb = β1 / (1 + fy / (Es * εcu))
    # 其中：
    #   β1：等效矩形受压区高度系数
    #   fy：钢筋抗拉强度设计值（N/mm²）
    #   Es：钢筋弹性模量（N/mm²）
    #   εcu：混凝土极限压应变
    ξb = β1 / (1 + fy / (Es * εcu))
    
    # 合并所有参数
    all_params = {}
    all_params.update(conc_params)
    all_params.update(rebar_params)
    all_params["ξb"] = ξb
    all_params["εcu"] = εcu
    all_params["ε0"] = ε0
    
    return all_params


if __name__ == "__main__":

    # 测试示例
    print("=== 材料参数测试 ===")
    
    # 混凝土等级30，钢筋HRB400
    params = get_material_params(30, "HRB400")
    print("C30 + HRB400:")
    print("  混凝土参数:")
    print("    fc = {} N/mm2".format(params['fc']))
    print("    ft = {} N/mm2".format(params['ft']))
    print("    Ec = {} N/mm2".format(params['Ec']))
    print("    α1 = {}".format(params['α1']))
    print("    β1 = {}".format(params['β1']))
    print("    εcu = {}".format(params['εcu']))
    print("    ε0 = {}".format(params['ε0']))
    print("  钢筋参数:")
    print("    fy = {} N/mm2".format(params['fy']))
    print("    fyc = {} N/mm2".format(params['fyc']))
    print("    Es = {} N/mm2".format(params['Es']))
    print("    fyk = {} N/mm2".format(params['fyk']))
    print("    fstk = {} N/mm2".format(params['fstk']))
    print("  计算参数:")
    print("    ξb = {:.4f}".format(params['ξb']))
