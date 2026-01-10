"""混凝土设计指标模块
"""
from typing import Dict, Union
import numpy as np

# 规范等级fc/ft/Ec字典
CONC_PARAMS: Dict[int, Dict[str, float]] = {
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
CONC_DELTA: Dict[int, float] = {
    15: 0.21, 20: 0.18, 25: 0.16, 30: 0.14, 35: 0.13, 40: 0.12,
    45: 0.11, 50: 0.10, 55: 0.09, 60: 0.08, 65: 0.07, 70: 0.07,
    75: 0.07, 80: 0.07
}

# 混凝土分项系数
γc: float = 1.4


def get_conc_params(grade: Union[int, float]) -> Dict[str, float]:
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
    
    # 计算正截面α1、β1（统一使用插值）
    α1 = float(np.interp(grade, [50, 80], [1.0, 0.94]))
    β1 = float(np.interp(grade, [50, 80], [0.8, 0.74]))
    
    # 规范等级：查字典
    if grade in CONC_PARAMS:
        params = CONC_PARAMS[int(grade)].copy()
        params["α1"] = α1
        params["β1"] = β1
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
    
    return {"fc": fc, "ft": ft, "Ec": Ec, "α1": α1, "β1": β1}


if __name__ == "__main__":
    # 测试示例
    print("规范等级C30：", get_conc_params(30))
    print("非标等级C37：", get_conc_params(37))
    print("非标等级C52：", get_conc_params(52))
