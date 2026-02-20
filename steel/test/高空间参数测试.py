"""
高大空间火灾参数测试模块

本模块测试高大空间建筑火灾升温计算参数的获取功能
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from steel.core.high_space_fire_parameters import get_high_space_fire_parameters


def test_get_high_space_fire_parameters():
    """
    测试获取高大空间建筑火灾升温计算参数的功能
    """
    print("=== 高大空间火灾参数测试 ===")
    
    # 测试用例1: 500平米，空间高度4m，距地高度3m，小功率，慢速增长
    print("\n测试用例1: 500平米，空间高度4m，距地高度3m，小功率，慢速增长")
    params1 = get_high_space_fire_parameters(500, 3, 'small', 'slow')
    print(f"参数: {params1}")
    
    # 测试用例2: 500平米，空间高度6m，距地高度5m，中功率，中速增长
    print("\n测试用例2: 500平米，空间高度6m，距地高度5m，中功率，中速增长")
    params2 = get_high_space_fire_parameters(500, 5, 'medium', 'moderate')
    print(f"参数: {params2}")
    
    # 测试用例3: 500平米，空间高度9m，距地高度8m，大功率，快速增长
    print("\n测试用例3: 500平米，空间高度9m，距地高度8m，大功率，快速增长")
    params3 = get_high_space_fire_parameters(500, 8, 'large', 'fast')
    print(f"参数: {params3}")
    
    # 测试用例4: 500平米，空间高度12m，距地高度11m，小功率，极速增长
    print("\n测试用例4: 500平米，空间高度12m，距地高度11m，小功率，极速增长")
    params4 = get_high_space_fire_parameters(500, 11, 'small', 'ultra_fast')
    print(f"参数: {params4}")
    
    # 测试用例5: 1000平米，空间高度12m，距地高度11m，中功率，中速增长
    print("\n测试用例5: 1000平米，空间高度12m，距地高度11m，中功率，中速增长")
    params5 = get_high_space_fire_parameters(1000, 11, 'medium', 'moderate')
    print(f"参数: {params5}")
    
    # 测试用例6: 1000平米，空间高度20m，距地高度19m，小功率，快速增长
    print("\n测试用例6: 1000平米，空间高度20m，距地高度19m，小功率，快速增长")
    params6 = get_high_space_fire_parameters(1000, 19, 'small', 'fast')
    print(f"参数: {params6}")
    
    # 测试用例7: 3000平米，空间高度4m，距地高度3m，大功率，慢速增长
    print("\n测试用例7: 3000平米，空间高度4m，距地高度3m，大功率，慢速增长")
    params7 = get_high_space_fire_parameters(3000, 3, 'large', 'slow')
    print(f"参数: {params7}")
    
    # 测试用例8: 3000平米，空间高度20m，距地高度19m，中功率，中速增长
    print("\n测试用例8: 3000平米，空间高度20m，距地高度19m，中功率，中速增长")
    params8 = get_high_space_fire_parameters(3000, 19, 'medium', 'moderate')
    print(f"参数: {params8}")
    
    # 测试用例9: 6000平米，空间高度4m，距地高度3m，小功率，极速增长
    print("\n测试用例9: 6000平米，空间高度4m，距地高度3m，小功率，极速增长")
    params9 = get_high_space_fire_parameters(6000, 3, 'small', 'ultra_fast')
    print(f"参数: {params9}")
    
    # 测试用例10: 边界情况 - 不存在的距地高度
    print("\n测试用例10: 边界情况 - 不存在的距地高度")
    params10 = get_high_space_fire_parameters(500, 25, 'small', 'slow')
    print(f"参数: {params10}")
    
    # 测试用例11: 边界情况 - 不存在的功率类型
    print("\n测试用例11: 边界情况 - 不存在的功率类型")
    params11 = get_high_space_fire_parameters(500, 3, 'unknown', 'slow')
    print(f"参数: {params11}")
    
    print("\n=== 测试完成 ===")


if __name__ == "__main__":
    test_get_high_space_fire_parameters()
