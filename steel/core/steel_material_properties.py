# -*- coding: utf-8 -*-
"""兼容入口：钢材常温材料属性。唯一实现位于 steel.core。"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from steel.core.config.steel_material import (
    STEEL_MATERIAL_PROPERTIES_DATA as steel_material_properties_data,
)
from steel.core.material_properties import (
    get_thickness_range,
    get_steel_material_properties,
    print_steel_material_properties,
)

__all__ = ['steel_material_properties_data', 'get_thickness_range',
           'get_steel_material_properties', 'print_steel_material_properties']
