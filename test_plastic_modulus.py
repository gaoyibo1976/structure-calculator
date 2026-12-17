#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from steel.core.inward_lipped_channel import inward_lipped_channel_section

# 测试参数
h = 100  # 截面高度
b = 50   # 翼缘宽度
a = 15   # 卷边长度
t = 2.0  # 壁厚

# 测试：带孔洞的截面，验证塑性模量计算
print("测试带孔洞的截面塑性模量计算")
try:
    # 定义腹板孔洞
    web_hole = [
        {"start": 15, "length": 20},
        {"start": 45, "length": 20},
        {"start": 75, "length": 20}
    ]
    
    # 计算截面特性
    result = inward_lipped_channel_section(
        h=h, b=b, a=a, t=t,
        web_hole=web_hole
    )
    
    print("测试成功!")
    print("毛截面特性:")
    print(f"  毛截面面积: {result['A']:.2f} mm²")
    print(f"  绕x轴塑性截面模量 Wpx1: {result['Wpx1']:.2f} mm³")
    print(f"  绕x轴塑性截面模量 Wpx2: {result['Wpx2']:.2f} mm³")
    print(f"  绕y轴塑性截面模量 Wpy1: {result['Wpy1']:.2f} mm³")
    print(f"  绕y轴塑性截面模量 Wpy2: {result['Wpy2']:.2f} mm³")
    
    if 'Aen' in result:
        print("\n有效净截面特性:")
        print(f"  净截面面积: {result['Aen']:.2f} mm²")
        print(f"  绕x轴弹性截面模量 Wenx1: {result['Wenx1']:.2f} mm³")
        print(f"  绕x轴弹性截面模量 Wenx2: {result['Wenx2']:.2f} mm³")
        print(f"  绕x轴塑性截面模量 Wpenx1: {result['Wpenx1']:.2f} mm³")
        print(f"  绕x轴塑性截面模量 Wpenx2: {result['Wpenx2']:.2f} mm³")
        print(f"  绕y轴塑性截面模量 Wpeny1: {result['Wpeny1']:.2f} mm³")
        print(f"  绕y轴塑性截面模量 Wpeny2: {result['Wpeny2']:.2f} mm³")
        print(f"  绕x轴最小塑性截面模量 Wpenxmin: {result['Wpenxmin']:.2f} mm³")
        print(f"  绕x轴最大塑性截面模量 Wpenxmax: {result['Wpenxmax']:.2f} mm³")
        print(f"  绕y轴最小塑性截面模量 Wpenymin: {result['Wpenymin']:.2f} mm³")
        print(f"  绕y轴最大塑性截面模量 Wpenymax: {result['Wpenymax']:.2f} mm³")
        
except Exception as e:
    print(f"测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n测试完成!")
