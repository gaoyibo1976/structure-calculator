# -*- coding: utf-8 -*-
"""
兼容入口：钢梁耐火验算内核已迁至 steel.core.beam_fire。

本文件只转发旧名称，不再保存计算方法。新代码请从 steel.core 导入。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from steel.core.beam_fire import (
    AMBIENT_TEMPERATURE, GAMMA_STEEL, GRADES, POWER_CN, GROWTH_CN, T_G0,
    DEFAULT_CASE,
    normalize_grade, welded_h_section, section_factor, emissivity, plastic_factor,
    overall_stability_coefficient, load_combination, design_protection,
    refine_design, verify_beam,
    _beta_b, _design_text, _safe_eta, _first_crossing,
    alpha_b, bending_stability_coefficient_at_high_temp,
    light_protection_thermal_resistance, temperature_history, eta_sT,
    temperature_approx_623, critical_temperature, critical_temperature_723,
    steel_material, protection_alpha, ls_lookup,
)

__all__ = [
    'GAMMA_STEEL', 'T_G0', 'GRADES', 'DEFAULT_CASE',
    'normalize_grade', 'welded_h_section', 'section_factor', 'emissivity',
    'plastic_factor', 'overall_stability_coefficient', 'load_combination',
    'design_protection', 'refine_design', 'verify_beam',
    'alpha_b', 'bending_stability_coefficient_at_high_temp',
    'critical_temperature_723', 'ls_lookup', 'temperature_history', 'eta_sT',
]
