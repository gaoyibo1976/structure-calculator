"""
火灾温度计算调试模块

本模块调试火灾温度计算，确保非膨胀型防火涂料厚度计算的正确性。
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_standard_fire_temperature

def debug_fire_temperature():
    """
    调试火灾温度计算
    """
    print("=== 调试火灾温度计算 ===")
    
    # 测试不同时间的火灾温度
    times = [15, 30, 45, 60, 90, 120]  # 分钟
    
    for t in times:
        Tg = get_standard_fire_temperature(t, 'fiber', 20)
        print(f"时间: {t}min, 火灾温度: {Tg}℃")

if __name__ == "__main__":
    debug_fire_temperature()
