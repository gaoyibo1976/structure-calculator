# -*- coding: utf-8 -*-
"""
兼容入口：无加劲钢管节点刚度旧模块。

唯一规范实现已迁至 structure_calc.modules.steel.joints，旧交互式 main 不再保留。
旧函数名全部指向共享库函数；新代码直接导入 structure_calc。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from structure_calc.modules.steel.joints import (
    E,
    circular_tube_inertia as calculate_circular_section_inertia,
    rectangular_tube_inertia as calculate_rectangular_section_inertia,
    circular_t_joint_stiffness as calculate_circular_t_joint_stiffness,
    circular_x_joint_stiffness as calculate_circular_x_joint_stiffness,
    rectangular_t_joint_stiffness as calculate_rectangular_t_joint_stiffness,
    judge_joint_stiffness,
    member_line_stiffness,
)


def calculate_member_stiffness(E_value, I, L):
    """旧签名兼容：杆件线刚度 EI/L。"""
    return member_line_stiffness(E_value, I, L)


__all__ = [
    'E', 'calculate_circular_section_inertia', 'calculate_rectangular_section_inertia',
    'calculate_circular_t_joint_stiffness', 'calculate_circular_x_joint_stiffness',
    'calculate_rectangular_t_joint_stiffness', 'judge_joint_stiffness',
    'calculate_member_stiffness',
]
