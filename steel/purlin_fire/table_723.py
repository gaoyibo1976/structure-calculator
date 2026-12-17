# -*- coding: utf-8 -*-
"""
兼容入口：GB 51249-2017 表 7.2.3 受弯构件稳定临界温度。

数据与插值算法唯一实现位于 structure_calc；本文件只转发旧名称。
"""
import os
import sys

# 兼容旧启动方式下直接 import table_723。
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from structure_calc.config.steel_fire import (
    STRENGTH_LOAD_RATIOS as R_PRIME_ROWS,
    BENDING_PHI_B_COLUMNS as PHI_B_COLS,
    BENDING_CRITICAL_TEMPERATURE as TABLE_723,
)
from structure_calc.modules.steel.fire.critical_temperature import (
    bending_critical_temperature_by_stability_ratio as critical_temperature_723,
)


def table_row(R_prime, phi_b, steel_type='structural'):
    """旧版调试/校核接口，保留原返回结构；计算调用同一权威函数。"""
    return {
        'R_prime': R_prime, 'phi_b': phi_b, 'steel_type': steel_type,
        'T': critical_temperature_723(R_prime, phi_b, steel_type),
    }


__all__ = ['R_PRIME_ROWS', 'PHI_B_COLS', 'TABLE_723', 'critical_temperature_723', 'table_row']
