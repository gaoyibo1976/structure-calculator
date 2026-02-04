"""
高大空间建筑火灾升温计算参数模块

本模块提供获取高大空间建筑火灾升温计算参数的功能，
based on 高大空间建筑火灾升温计算参数值表
"""

def get_high_space_fire_parameters(area, height, power_type, growth_rate):
    """
    根据地面空间面积、高度、火灾功率类型和增长速度获取高大空间建筑火灾升温计算参数
    
    参数:
        area (float): 地面空间面积 (m²)
        height (float): 空间高度 (m)
        power_type (str): 火灾功率类型，可选值: 'small'（小功率）、'medium'（中功率）、'large'（大功率）
        growth_rate (str): 火灾增长速度，可选值: 'slow'（慢速）、'moderate'（中速）、'fast'（快速）、'ultra_fast'（极速）
    
    返回:
        dict: 包含 Tz、η、μ、β 的字典
    
    数据来源: 高大空间建筑火灾升温计算参数值表
    """
    # 构建参数数据结构 - 横向紧凑格式
    param_data = {
        500: {  # 地面面积500m²
            4: {  # 空间高度4m
                'height': {  # 距地高度
                    4: {'small': {'Ts': 180, 'eta': 0.60, 'mu': 6.0},
                        'medium': {'Ts': 330, 'eta': 0.75, 'mu': 4.0},
                        'large': {'Ts': 880, 'eta': 0.60, 'mu': 6.0}},
                    3: {'small': {'Ts': 145, 'eta': 0.85, 'mu': 0.5},
                        'medium': {'Ts': 280, 'eta': 0.75, 'mu': 0.5},
                        'large': {'Ts': 830, 'eta': 0.80, 'mu': 0.5}},
                    2: {'small': {'Ts': 140, 'eta': 0.70, 'mu': 0.8},
                        'medium': {'Ts': 230, 'eta': 0.75, 'mu': 0.5},
                        'large': {'Ts': 700, 'eta': 0.80, 'mu': 0.5}}
                },
                'beta': {  # 火灾增长速度对应的beta值
                    'small': {'slow': 0.002, 'moderate': 0.003, 'fast': 0.004, 'ultra_fast': 0.005},
                    'medium': {'slow': 0.001, 'moderate': 0.002, 'fast': 0.003, 'ultra_fast': 0.004},
                    'large': {'slow': 0.0004, 'moderate': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}
                }
            },
            6: {  # 空间高度6m
                'height': {
                    6: {'small': {'Ts': 170, 'eta': 0.60, 'mu': 5.0},
                        'medium': {'Ts': 300, 'eta': 0.60, 'mu': 4.0},
                        'large': {'Ts': 790, 'eta': 0.80, 'mu': 6.0}},
                    5: {'small': {'Ts': 140, 'eta': 0.80, 'mu': 1.0},
                        'medium': {'Ts': 280, 'eta': 0.70, 'mu': 1.0},
                        'large': {'Ts': 750, 'eta': 0.85, 'mu': 3.0}},
                    4: {'small': {'Ts': 130, 'eta': 0.80, 'mu': 1.0},
                        'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                        'large': {'Ts': 680, 'eta': 0.80, 'mu': 2.0}},
                    3: {'small': {'Ts': 130, 'eta': 0.80, 'mu': 1.0},
                        'medium': {'Ts': 240, 'eta': 0.70, 'mu': 1.0},
                        'large': {'Ts': 500, 'eta': 1.00, 'mu': 0.5}}
                },
                'beta': {
                    'small': {'slow': 0.002, 'moderate': 0.003, 'fast': 0.004, 'ultra_fast': 0.005},
                    'medium': {'slow': 0.001, 'moderate': 0.002, 'fast': 0.003, 'ultra_fast': 0.004},
                    'large': {'slow': 0.0004, 'moderate': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}
                }
            },
            9: {  # 空间高度9m
                'height': {
                    9: {'small': {'Ts': 160, 'eta': 0.65, 'mu': 5.0},
                        'medium': {'Ts': 300, 'eta': 0.75, 'mu': 2.0},
                        'large': {'Ts': 780, 'eta': 0.55, 'mu': 6.0}},
                    8: {'small': {'Ts': 130, 'eta': 0.80, 'mu': 1.0},
                        'medium': {'Ts': 260, 'eta': 0.75, 'mu': 1.0},
                        'large': {'Ts': 720, 'eta': 0.70, 'mu': 1.0}},
                    7: {'small': {'Ts': 120, 'eta': 0.85, 'mu': 1.0},
                        'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                        'large': {'Ts': 620, 'eta': 0.75, 'mu': 1.0}},
                    6: {'small': {'Ts': 120, 'eta': 0.85, 'mu': 1.0},
                        'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                        'large': {'Ts': 580, 'eta': 0.80, 'mu': 1.0}}
                },
                'beta': {
                    'small': {'slow': 0.002, 'moderate': 0.003, 'fast': 0.004, 'ultra_fast': 0.005},
                    'medium': {'slow': 0.001, 'moderate': 0.002, 'fast': 0.003, 'ultra_fast': 0.004},
                    'large': {'slow': 0.0004, 'moderate': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}
                }
            },
            12: {  # 空间高度12m
                'height': {
                    12: {'small': {'Ts': 140, 'eta': 0.70, 'mu': 3.0},
                         'medium': {'Ts': 300, 'eta': 0.75, 'mu': 2.0},
                         'large': {'Ts': 780, 'eta': 0.60, 'mu': 6.0}},
                    11: {'small': {'Ts': 120, 'eta': 0.80, 'mu': 2.0},
                         'medium': {'Ts': 260, 'eta': 0.75, 'mu': 1.0},
                         'large': {'Ts': 730, 'eta': 0.80, 'mu': 1.0}},
                    10: {'small': {'Ts': 120, 'eta': 0.80, 'mu': 2.0},
                         'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                         'large': {'Ts': 680, 'eta': 0.80, 'mu': 1.0}},
                    9: {'small': {'Ts': 120, 'eta': 0.80, 'mu': 1.0},
                        'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                        'large': {'Ts': 660, 'eta': 0.80, 'mu': 0.5}}
                },
                'beta': {
                    'small': {'slow': 0.002, 'moderate': 0.003, 'fast': 0.004, 'ultra_fast': 0.005},
                    'medium': {'slow': 0.001, 'moderate': 0.002, 'fast': 0.003, 'ultra_fast': 0.004},
                    'large': {'slow': 0.0004, 'moderate': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}
                }
            }
        }
    }
    
    # 查找对应的参数
    # 1. 检查地面面积是否存在
    if area in param_data:
        area_data = param_data[area]
        
        # 2. 遍历所有空间高度
        for space_height, space_data in area_data.items():
            # 3. 检查是否包含距地高度数据
            if 'height' in space_data:
                height_data = space_data['height']
                # 4. 检查指定距地高度是否存在
                if height in height_data:
                    height_level_data = height_data[height]
                    # 5. 检查火灾功率类型是否存在
                    if power_type in height_level_data:
                        power_data = height_level_data[power_type]
                        # 6. 从beta层级获取对应的beta值
                        if 'beta' in space_data and power_type in space_data['beta']:
                            beta_value = space_data['beta'][power_type].get(growth_rate, None)
                        else:
                            beta_value = None
                        # 7. 构建返回结果
                        return {
                            'Tz': power_data.get('Ts', None),  # 使用Ts作为Tz
                            'eta': power_data.get('eta', None),
                            'mu': power_data.get('mu', None),
                            'beta': beta_value
                        }
    
    # 如果没有找到对应参数，返回None
    return None
