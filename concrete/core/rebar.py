# rebar.py 钢筋设计指标模块
from typing import Dict

# 钢筋基础参数（根据GB 50010-2010规范）
REBAR_PARAMS: Dict[str, Dict[str, float]] = {
    # 普通钢筋（表4.2.3-1）
    "HPB300": {"fy": 270, "fyc": 270, "Es": 2.1e5, "fyk": 300, "fstk": 420},
    "HRB335": {"fy": 300, "fyc": 300, "Es": 2.0e5, "fyk": 335, "fstk": 455},
    "HRB400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "HRBF400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "RRB400": {"fy": 360, "fyc": 360, "Es": 2.0e5, "fyk": 400, "fstk": 540},
    "HRB500": {"fy": 435, "fyc": 435, "Es": 2.0e5, "fyk": 500, "fstk": 630},
    "HRBF500": {"fy": 435, "fyc": 435, "Es": 2.0e5, "fyk": 500, "fstk": 630},
    
    # 预应力钢筋（表4.2.3-2）- 简化版，仅包含常用类型
    "PSB785": {"fy": 650, "fyc": 400, "Es": 2.0e5, "fyk": 785, "fstk": 980},  # 预应力螺纹钢筋
    "PSB930": {"fy": 770, "fyc": 400, "Es": 2.0e5, "fyk": 930, "fstk": 1080},  # 预应力螺纹钢筋
    "PSB1080": {"fy": 900, "fyc": 400, "Es": 2.0e5, "fyk": 1080, "fstk": 1230},  # 预应力螺纹钢筋
    "STRAND1570": {"fy": 1110, "fyc": 390, "Es": 1.95e5, "fyk": 1570, "fstk": 1570},  # 钢绞线
    "STRAND1860": {"fy": 1320, "fyc": 390, "Es": 1.95e5, "fyk": 1860, "fstk": 1860}   # 钢绞线
}


def get_params(grade) -> Dict[str, float]:
    """
    获取钢筋的指标字典
    :param grade: 钢筋牌号（如"HRB400"，兼容小写）
    :return: 指标字典（fy/fyc/Es/fyk/fstk）
    :raises ValueError: 牌号错误时抛出异常
    """
    # 如果不是字符串类型，抛出异常，要求必须使用钢筋牌号
    if not isinstance(grade, str):
        raise ValueError(f"必须使用钢筋牌号，不支持直接输入设计值！输入：{grade}，请使用如'HRB400'等牌号")
    
    # 统一转大写，兼容小写输入
    grade_str = grade.strip().upper()
    
    # 尝试将字符串转换为数字，如果成功则抛出异常
    try:
        fy = float(grade_str)
        raise ValueError(f"必须使用钢筋牌号，不支持直接输入设计值！输入：{grade}，请使用如'HRB400'等牌号")
    except ValueError as e:
        # 如果转换失败，视为牌号，继续处理
        if "必须使用钢筋牌号" in str(e):
            raise
        pass

    # 校验牌号合法性
    if grade_str not in REBAR_PARAMS:
        valid_grades = list(REBAR_PARAMS.keys())
        raise ValueError(f"钢筋牌号错误！仅支持：{valid_grades}，输入：{grade}")

    # 直接返回基础参数字典的副本
    return REBAR_PARAMS[grade_str].copy()


if __name__ == "__main__":
    # 示例1：获取HRB400参数
    hrb400_params = get_params("HRB400")
    print("HRB400指标：", hrb400_params)
    
    # 示例2：获取HRBF500参数
    hrbf500_params = get_params("HRBF500")
    print("HRBF500指标：", hrbf500_params)
    
    # 示例3：获取预应力螺纹钢筋参数
    psb930_params = get_params("PSB930")
    print("PSB930指标：", psb930_params)
    
    # 示例4：获取钢绞线参数
    strand_params = get_params("STRAND1860")
    print("STRAND1860指标：", strand_params)
    
    # 示例5：错误示例 - 直接输入设计值会抛出异常
    try:
        custom_params = get_params(360)
    except ValueError as e:
        print("错误：", e)