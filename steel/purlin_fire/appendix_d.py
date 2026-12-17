# -*- coding: utf-8 -*-
"""
兼容入口：CECS 200:2006 附录D 规范表。

唯一数据源与查表实现已迁至 structure_calc.config.appendix_d，
本文件只转发名称，不再保存第二份数据或算法。
"""
import os
import sys

# 兼容旧启动方式（python gui.py / python main.py，脚本目录而非项目根为 cwd）。
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from structure_calc.config.appendix_d import (
    AREAS,
    SPACE_HEIGHTS,
    POWER_TYPES,
    GROWTH_RATES,
    POWER_CN,
    GROWTH_CN,
    APPENDIX_D,
    lookup,
)

__all__ = [
    'AREAS', 'SPACE_HEIGHTS', 'POWER_TYPES', 'GROWTH_RATES',
    'POWER_CN', 'GROWTH_CN', 'APPENDIX_D', 'lookup',
]
