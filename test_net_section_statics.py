#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from steel.core.inward_lipped_channel import inward_lipped_channel_section

# 测试参数
h = 100  # 截面高度
b = 50   # 翼缘宽度
a = 15   # 卷边长度
t = 2.0  # 壁厚

# 测试1：无孔洞的截面，验证毛截面静距
print("测试1：无孔洞的截面")
try:
    result1 = inward_lipped_channel_section(
        h=h, b=b, a=a, t=t
    )
    print("测试成功!")
    print(f"毛截面面积: {result1['A']:.2f} mm²")
    print(f"毛截面静矩 Sx: {result1['Sx']:.2f} mm³")
    print(f"毛截面静矩 Sy: {result1['Sy']:.2f} mm³")
except Exception as e:
    print(f"测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试2：带孔洞的截面，验证净截面静距
print("\n测试2：带孔洞的截面")
try:
    # 定义腹板孔洞
    web_hole = [
        {"start": 15, "length": 20},
        {"start": 45, "length": 20},
        {"start": 75, "length": 20}
    ]
    
    result2 = inward_lipped_channel_section(
        h=h, b=b, a=a, t=t,
        web_hole=web_hole
    )
    print("测试成功!")
    print(f"毛截面面积: {result2['A']:.2f} mm²")
    print(f"毛截面静矩 Sx: {result2['Sx']:.2f} mm³")
    print(f"毛截面静矩 Sy: {result2['Sy']:.2f} mm³")
    
    if 'Aen' in result2:
        print(f"\n有效净截面面积: {result2['Aen']:.2f} mm²")
        print(f"有效净截面静矩 Snx: {result2['Snx']:.2f} mm³")
        print(f"有效净截面静矩 Sny: {result2['Sny']:.2f} mm³")
except Exception as e:
    print(f"测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n所有测试完成!")
