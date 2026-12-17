# -*- coding: utf-8 -*-
"""
钢结构防火计算的唯一公共实现。

规范依据：GB 51249-2017、CECS 200:2006。
本包只做纯计算，不读写文件、不绘图、不依赖界面。
"""

from .temperature import (
    standard_fire_temperature,
    large_space_fire_temperature,
    steel_temperature_history,
)
from .heat_transfer import (
    bare_heat_transfer_coefficient,
    comprehensive_emissivity,
    protection_heat_transfer_coefficient,
    non_lightweight_protection_alpha,
    steel_temperature_rate,
    light_protection_temperature_approx,
)
from .material import (
    strength_reduction_factor,
    high_temperature_design_strength,
    stability_parameter_alpha_b,
    bending_stability_coefficient_at_high_temp,
    axial_compression_stability_parameter,
    high_temperature_axial_stability_coefficient,
    steel_material_properties,
)
from .critical_temperature import (
    critical_temperature_by_strength_ratio,
    axial_compression_critical_temperature,
    bending_critical_temperature_by_stability_ratio,
)
from .protection import (
    light_protection_thermal_resistance,
    non_expanding_protection_thermal_resistance,
)
from structure_calc.config.appendix_d import (
    lookup as lookup_high_space_fire_parameters,
)

__all__ = [
    'standard_fire_temperature',
    'large_space_fire_temperature',
    'steel_temperature_history',
    'bare_heat_transfer_coefficient',
    'comprehensive_emissivity',
    'protection_heat_transfer_coefficient',
    'non_lightweight_protection_alpha',
    'steel_temperature_rate',
    'light_protection_temperature_approx',
    'strength_reduction_factor',
    'high_temperature_design_strength',
    'stability_parameter_alpha_b',
    'bending_stability_coefficient_at_high_temp',
    'axial_compression_stability_parameter',
    'high_temperature_axial_stability_coefficient',
    'steel_material_properties',
    'critical_temperature_by_strength_ratio',
    'axial_compression_critical_temperature',
    'bending_critical_temperature_by_stability_ratio',
    'light_protection_thermal_resistance',
    'non_expanding_protection_thermal_resistance',
    'lookup_high_space_fire_parameters',
]
