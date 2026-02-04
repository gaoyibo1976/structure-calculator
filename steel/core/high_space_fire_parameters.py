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
        growth_rate (str): 火灾增长速度，可选值: 'slow'（慢速）、'medium'（中速）、'fast'（快速）、'ultra_fast'（极速）
    
    返回:
        dict: 包含 Tz、η、μ、β 的字典
    
    数据来源: 高大空间建筑火灾升温计算参数值表
    """
    # 构建参数数据结构
    # 数据格式: {(面积, 高度): {'small': {'Tz': value, 'eta': value, 'mu': value, 'beta': {'slow': value, 'medium': value, 'fast': value, 'ultra_fast': value}}}}
    param_data = {
        # 高度4m
        (500, 4): {
            'small': {'Tz': 180, 'eta': 0.60, 'mu': 6.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 330, 'eta': 0.75, 'mu': 4.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 880, 'eta': 0.60, 'mu': 6.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度3m（地面空间高度4m对应的高度3m）
        (500, 3): {
            'small': {'Tz': 145, 'eta': 0.85, 'mu': 0.5, 'beta': {'slow': 0.002, 'medium': 0.003, 'fast': 0.004, 'ultra_fast': 0.005}},
            'medium': {'Tz': 280, 'eta': 0.75, 'mu': 0.5, 'beta': {'slow': 0.001, 'medium': 0.002, 'fast': 0.003, 'ultra_fast': 0.004}},
            'large': {'Tz': 830, 'eta': 0.80, 'mu': 0.5, 'beta': {'slow': 0.0004, 'medium': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}}
        },
        # 高度2m
        (500, 2): {
            'small': {'Tz': 140, 'eta': 0.70, 'mu': 0.8, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 230, 'eta': 0.75, 'mu': 0.5, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 700, 'eta': 0.80, 'mu': 0.5, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度6m
        (500, 6): {
            'small': {'Tz': 170, 'eta': 0.60, 'mu': 5.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 300, 'eta': 0.60, 'mu': 4.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 790, 'eta': 0.80, 'mu': 6.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度5m
        (500, 5): {
            'small': {'Tz': 140, 'eta': 0.80, 'mu': 1.0, 'beta': {'slow': 0.002, 'medium': 0.003, 'fast': 0.004, 'ultra_fast': 0.005}},
            'medium': {'Tz': 280, 'eta': 0.70, 'mu': 1.0, 'beta': {'slow': 0.001, 'medium': 0.002, 'fast': 0.003, 'ultra_fast': 0.004}},
            'large': {'Tz': 750, 'eta': 0.85, 'mu': 3.0, 'beta': {'slow': 0.0004, 'medium': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}}
        },
        # 高度9m
        (500, 9): {
            'small': {'Tz': 160, 'eta': 0.65, 'mu': 5.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 300, 'eta': 0.75, 'mu': 2.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 780, 'eta': 0.55, 'mu': 6.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度8m
        (500, 8): {
            'small': {'Tz': 130, 'eta': 0.80, 'mu': 1.0, 'beta': {'slow': 0.002, 'medium': 0.003, 'fast': 0.004, 'ultra_fast': 0.005}},
            'medium': {'Tz': 260, 'eta': 0.75, 'mu': 1.0, 'beta': {'slow': 0.001, 'medium': 0.002, 'fast': 0.003, 'ultra_fast': 0.004}},
            'large': {'Tz': 720, 'eta': 0.70, 'mu': 1.0, 'beta': {'slow': 0.0004, 'medium': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}}
        },
        # 高度7m
        (500, 7): {
            'small': {'Tz': 120, 'eta': 0.85, 'mu': 1.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 240, 'eta': 0.75, 'mu': 1.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 620, 'eta': 0.75, 'mu': 1.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度12m
        (500, 12): {
            'small': {'Tz': 140, 'eta': 0.70, 'mu': 3.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 300, 'eta': 0.75, 'mu': 2.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 780, 'eta': 0.60, 'mu': 6.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        },
        # 高度11m
        (500, 11): {
            'small': {'Tz': 120, 'eta': 0.80, 'mu': 2.0, 'beta': {'slow': 0.002, 'medium': 0.003, 'fast': 0.004, 'ultra_fast': 0.005}},
            'medium': {'Tz': 260, 'eta': 0.75, 'mu': 1.0, 'beta': {'slow': 0.001, 'medium': 0.002, 'fast': 0.003, 'ultra_fast': 0.004}},
            'large': {'Tz': 730, 'eta': 0.80, 'mu': 1.0, 'beta': {'slow': 0.0004, 'medium': 0.0008, 'fast': 0.0018, 'ultra_fast': 0.002}}
        },
        # 高度10m
        (500, 10): {
            'small': {'Tz': 120, 'eta': 0.80, 'mu': 2.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'medium': {'Tz': 240, 'eta': 0.75, 'mu': 1.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}},
            'large': {'Tz': 680, 'eta': 0.80, 'mu': 1.0, 'beta': {'slow': None, 'medium': None, 'fast': None, 'ultra_fast': None}}
        }
    }
    
    # 转换面积为整数，方便查找
    area_key = 500  # 表格中只有500m²的数据
    
    # 查找对应的参数
    if (area_key, height) in param_data:
        height_data = param_data[(area_key, height)]
        
        if power_type in height_data:
            power_data = height_data[power_type]
            
            # 获取beta值
            beta_value = power_data['beta'].get(growth_rate, None)
            
            # 构建返回结果
            return {
                'Tz': power_data['Tz'],
                'eta': power_data['eta'],
                'mu': power_data['mu'],
                'beta': beta_value
            }
    
    # 如果没有找到对应参数，返回None
    return None
