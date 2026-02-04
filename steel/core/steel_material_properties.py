"""
钢结构材料特性计算模块

本模块根据GB 50017-2017《钢结构设计标准》，
提供常用钢材的材料特性参数。

钢材材料特性数据字典结构说明:
    steel_material_properties_data = {
        '钢材牌号': {
            'grade': 钢材牌号
            'fu': 抗拉强度 (N/mm²)，与厚度无关
            'fce': 端面承压(刨平顶紧)强度设计值 (N/mm²)，与厚度无关
            'strength': {
                '厚度范围': {
                    'fy': 屈服强度 (N/mm²)
                    'f': 抗拉、抗压、抗弯强度设计值 (N/mm²)
                    'fv': 抗剪强度设计值 (N/mm²)
                }
            }
        }
    }

常数参数（所有钢材通用）:
    E: 弹性模量 = 206000 N/mm²
    G: 剪变模量 = 79000 N/mm²
    nu: 泊松比 = 0.3
    alpha: 线膨胀系数 = 1.2e-5 /°C
    rho: 质量密度 = 7850 kg/m³
"""

import math

steel_material_properties_data = {
    'Q235': {
        'grade': 'Q235',
        'fu': 370,
        'fce': 320,
        'strength': {
            '≤16mm': {'fy': 235, 'f': 215, 'fv': 125},
            '>16~40mm': {'fy': 225, 'f': 205, 'fv': 120},
            '>40~100mm': {'fy': 215, 'f': 200, 'fv': 115}
        }
    },
    'Q345': {
        'grade': 'Q345',
        'fu': 470,
        'fce': 400,
        'strength': {
            '≤16mm': {'fy': 345, 'f': 305, 'fv': 175},
            '>16~40mm': {'fy': 335, 'f': 295, 'fv': 170},
            '>40~63mm': {'fy': 325, 'f': 290, 'fv': 165},
            '>63~80mm': {'fy': 315, 'f': 280, 'fv': 160},
            '>80~100mm': {'fy': 305, 'f': 270, 'fv': 155}
        }
    },
    'Q355': {
        'grade': 'Q355',
        'fu': 470,
        'fce': 400,
        'strength': {
            '≤16mm': {'fy': 355, 'f': 305, 'fv': 175},
            '>16~40mm': {'fy': 345, 'f': 295, 'fv': 170},
            '>40~63mm': {'fy': 335, 'f': 290, 'fv': 165},
            '>63~80mm': {'fy': 325, 'f': 280, 'fv': 160},
            '>80~100mm': {'fy': 315, 'f': 270, 'fv': 155}
        }
    },
    'Q390': {
        'grade': 'Q390',
        'fu': 490,
        'fce': 415,
        'strength': {
            '≤16mm': {'fy': 390, 'f': 345, 'fv': 200},
            '>16~40mm': {'fy': 370, 'f': 330, 'fv': 190},
            '>40~63mm': {'fy': 350, 'f': 310, 'fv': 180},
            '>63~100mm': {'fy': 330, 'f': 295, 'fv': 170}
        }
    },
    'Q420': {
        'grade': 'Q420',
        'fu': 520,
        'fce': 440,
        'strength': {
            '≤16mm': {'fy': 420, 'f': 375, 'fv': 215},
            '>16~40mm': {'fy': 400, 'f': 355, 'fv': 205},
            '>40~63mm': {'fy': 380, 'f': 320, 'fv': 185},
            '>63~100mm': {'fy': 400, 'f': 305, 'fv': 175}
        }
    },
    'Q460': {
        'grade': 'Q460',
        'fu': 550,
        'fce': 470,
        'strength': {
            '≤16mm': {'fy': 460, 'f': 410, 'fv': 235},
            '>16~40mm': {'fy': 440, 'f': 390, 'fv': 225},
            '>40~63mm': {'fy': 420, 'f': 355, 'fv': 205},
            '>63~100mm': {'fy': 400, 'f': 340, 'fv': 195}
        }
    }
}


def get_thickness_range(thickness, steel_grade):
    """
    根据板件厚度和钢材牌号获取厚度范围
    
    参数:
        thickness (float): 板件厚度 (mm)
        steel_grade (str): 钢材牌号
    
    返回:
        str: 厚度范围字符串
    """
    if steel_grade == 'Q235':
        if thickness <= 16:
            return '≤16mm'
        elif thickness <= 40:
            return '>16~40mm'
        elif thickness <= 100:
            return '>40~100mm'
        else:
            return '>100mm'
    elif steel_grade in ['Q345', 'Q355']:
        if thickness <= 16:
            return '≤16mm'
        elif thickness <= 40:
            return '>16~40mm'
        elif thickness <= 63:
            return '>40~63mm'
        elif thickness <= 80:
            return '>63~80mm'
        elif thickness <= 100:
            return '>80~100mm'
        else:
            return '>100mm'
    else:
        if thickness <= 16:
            return '≤16mm'
        elif thickness <= 40:
            return '>16~40mm'
        elif thickness <= 63:
            return '>40~63mm'
        elif thickness <= 100:
            return '>63~100mm'
        else:
            return '>100mm'


def get_steel_material_properties(steel_grade, thickness=16):
    """
    获取钢材材料特性
    
    参数:
        steel_grade (str): 钢材牌号，如 'Q235', 'Q345' 等
        thickness (float): 板厚度 (mm)，默认16mm
    
    返回:
        dict: 包含材料特性的字典
            - grade: 钢材牌号
            - fy: 屈服强度 (N/mm²)
            - fu: 抗拉强度 (N/mm²)
            - f: 抗拉、抗压、抗弯强度设计值 (N/mm²)
            - fv: 抗剪强度设计值 (N/mm²)
            - fce: 端面承压(刨平顶紧)强度设计值 (N/mm²)
            - E: 弹性模量 (N/mm²)
            - G: 剪切模量 (N/mm²)
            - nu: 泊松比
            - alpha: 线膨胀系数 (1/°C)
            - rho: 密度 (kg/m³)
            - thickness_range: 厚度范围
    
    异常:
        ValueError: 钢材牌号无效
    """
    if steel_grade not in steel_material_properties_data:
        raise ValueError(f"钢材牌号无效，可选值为: {list(steel_material_properties_data.keys())}，当前输入: {steel_grade}")
    
    material = steel_material_properties_data[steel_grade]
    thickness_range = get_thickness_range(thickness, steel_grade)
    
    if thickness_range not in material['strength']:
        raise ValueError(f"厚度超出范围，当前输入: {thickness}mm")
    
    strength = material['strength'][thickness_range]
    
    return {
        'grade': material['grade'],
        'fy': strength['fy'],
        'fu': material['fu'],
        'f': strength['f'],
        'fv': strength['fv'],
        'fce': material['fce'],
        'E': 206000,
        'G': 79000,
        'nu': 0.3,
        'alpha': 1.2e-5,
        'rho': 7850,
        'thickness_range': thickness_range
    }


def print_steel_material_properties(steel_grade, thickness=16):
    """
    打印钢材材料特性
    
    参数:
        steel_grade (str): 钢材牌号，如 'Q235', 'Q345' 等
        thickness (float): 板件厚度 (mm)，默认16mm
    """
    props = get_steel_material_properties(steel_grade, thickness)
    
    print("=" * 60)
    print("钢材材料特性")
    print("=" * 60)
    print(f"牌号: {props['grade']}")
    print(f"板件厚度: {thickness} mm")
    print(f"厚度范围: {props['thickness_range']}")
    print("-" * 60)
    print(f"屈服强度 fy = {props['fy']} N/mm²")
    print(f"抗拉强度 fu = {props['fu']} N/mm²")
    print(f"抗拉、抗压、抗弯强度设计值 f = {props['f']} N/mm²")
    print(f"抗剪强度设计值 fv = {props['fv']} N/mm²")
    print(f"端面承压(刨平顶紧)强度设计值 fce = {props['fce']} N/mm²")
    print("-" * 60)
    print(f"弹性模量 E = {props['E']} N/mm²")
    print(f"剪切模量 G = {props['G']} N/mm²")
    print(f"泊松比 ν = {props['nu']}")
    print(f"线膨胀系数 α = {props['alpha']:.2e} /°C")
    print(f"密度 ρ = {props['rho']} kg/m³")
    print("=" * 60)
