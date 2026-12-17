# -*- coding: utf-8 -*-
"""
兼容入口：轴心受压构件常温稳定系数旧模块名（含空格文件名）。

唯一实现已迁至 structure_calc.modules.steel.stability。
本文件只转发旧名称，供按文件路径加载的历史脚本继续使用；新代码直接导入新模块。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from structure_calc.config.steel_stability import STEEL_ELASTIC_MODULUS as E
from structure_calc.modules.steel.stability import (
    get_alpha_coefficients,
    axial_compression_stability_coefficient as get_stability_coefficient,
)

__all__ = ['E', 'get_alpha_coefficients', 'get_stability_coefficient']
