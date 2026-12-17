"""
钢结构计算核心模块
"""

from .steel_section_properties import (
    circular_hollow_section,
    print_circular_hollow_section,
    inward_lipped_channel_section,
    print_inward_lipped_channel_section,
    welded_i_section,
    print_welded_i_section,
)

# 轴压构件常温稳定系数统一由 structure_calc 提供；旧模块名保留兼容。
from structure_calc.modules.steel.stability import (
    get_alpha_coefficients,
    axial_compression_stability_coefficient as get_stability_coefficient,
)

