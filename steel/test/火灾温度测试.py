import sys
import os
import math

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_standard_fire_temperature

print("测试火灾升温曲线计算")
print("=" * 60)

# 测试纤维类火灾在不同时间的温度
print("纤维类火灾升温曲线:")
times = [1, 2, 5, 10, 15, 20, 30, 45, 60, 90, 120]
for t in times:
    temp = get_standard_fire_temperature(t, fire_type='fiber')
    print(f"火灾持续时间 {t}min: 温度 = {temp:.1f}℃")

print()

# 测试烃类火灾在不同时间的温度
print("烃类火灾升温曲线:")
times = [1, 2, 5, 10, 15, 20, 30, 45, 60, 90, 120]
for t in times:
    temp = get_standard_fire_temperature(t, fire_type='hydrocarbon')
    print(f"火灾持续时间 {t}min: 温度 = {temp:.1f}℃")
