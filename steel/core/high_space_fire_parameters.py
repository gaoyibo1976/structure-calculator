# -*- coding: utf-8 -*-
"""
兼容入口：高大空间火灾升温参数旧接口（已弃用）。

唯一规范数据与查表实现：structure_calc.config.appendix_d.lookup。
旧签名的第二个参数把“空间高度”和“测点高度”混在一起，无法正确表达一般工况；
本包装仅按旧调用最常见的含义（测点高度取同一数值）转发。新代码必须调用
lookup_high_space_fire_parameters(area, space_height, z, power_type, growth_rate)。
"""
from structure_calc.config.appendix_d import lookup


def get_high_space_fire_parameters(area, height, power_type, growth_rate):
    """旧接口：仅保留 Tz/eta/mu/beta 四键；height 同时作为空间高度和测点高度。"""
    result = lookup(area, height, height, power_type, growth_rate)
    return {key: result[key] for key in ('Tz', 'eta', 'mu', 'beta')}


__all__ = ['get_high_space_fire_parameters']
