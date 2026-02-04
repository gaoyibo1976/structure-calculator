import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_material_properties import (
    get_thickness_range,
    get_steel_material_properties,
    print_steel_material_properties
)

print("测试钢材材料特性模块")
print("=" * 60)

print("\n" + "=" * 60)
print("测试1: Q235钢材材料特性 (厚度16mm)")
print("=" * 60)
print_steel_material_properties('Q235', 16)

print("\n" + "=" * 60)
print("测试2: Q345钢材材料特性 (厚度20mm)")
print("=" * 60)
print_steel_material_properties('Q345', 20)

print("\n" + "=" * 60)
print("测试3: Q345钢材材料特性 (厚度40mm)")
print("=" * 60)
print_steel_material_properties('Q345', 40)

print("\n" + "=" * 60)
print("测试4: Q355钢材材料特性 (厚度16mm)")
print("=" * 60)
print_steel_material_properties('Q355', 16)

print("\n" + "=" * 60)
print("测试5: Q390钢材材料特性 (厚度50mm)")
print("=" * 60)
print_steel_material_properties('Q390', 50)

print("\n" + "=" * 60)
print("测试6: Q420钢材材料特性 (厚度70mm)")
print("=" * 60)
print_steel_material_properties('Q420', 70)

print("\n" + "=" * 60)
print("测试7: Q460钢材材料特性 (厚度90mm)")
print("=" * 60)
print_steel_material_properties('Q460', 90)

print("\n" + "=" * 60)
print("测试8: 测试get_thickness_range函数")
print("=" * 60)
test_cases = [
    ('Q235', 10, '≤16mm'),
    ('Q235', 30, '>16~40mm'),
    ('Q235', 80, '>40~100mm'),
    ('Q345', 10, '≤16mm'),
    ('Q345', 30, '>16~40mm'),
    ('Q345', 50, '>40~63mm'),
    ('Q345', 70, '>63~80mm'),
    ('Q345', 90, '>80~100mm'),
    ('Q355', 10, '≤16mm'),
    ('Q355', 30, '>16~40mm'),
    ('Q355', 50, '>40~63mm'),
    ('Q355', 70, '>63~80mm'),
    ('Q355', 90, '>80~100mm'),
    ('Q390', 50, '>40~63mm'),
    ('Q420', 70, '>63~100mm'),
    ('Q460', 90, '>63~100mm')
]

for steel_grade, thickness, expected in test_cases:
    result = get_thickness_range(thickness, steel_grade)
    status = "✓" if result == expected else "✗"
    print(f"{status} {steel_grade}, 厚度={thickness}mm: {result} (期望: {expected})")

print("\n" + "=" * 60)
print("测试9: 测试get_steel_material_properties函数返回值")
print("=" * 60)
props = get_steel_material_properties('Q355', 30)
print(f"钢材牌号: {props['grade']}")
print(f"板件厚度: 30 mm")
print(f"屈服强度 fy: {props['fy']} N/mm²")
print(f"抗拉强度 fu: {props['fu']} N/mm²")
print(f"抗拉、抗压、抗弯强度设计值 f: {props['f']} N/mm²")
print(f"抗剪强度设计值 fv: {props['fv']} N/mm²")
print(f"端面承压(刨平顶紧)强度设计值 fce: {props['fce']} N/mm²")
print(f"弹性模量 E: {props['E']} N/mm²")
print(f"剪切模量 G: {props['G']} N/mm²")
print(f"泊松比 ν: {props['nu']}")
print(f"线膨胀系数 α: {props['alpha']:.2e} /°C")
print(f"密度 ρ: {props['rho']} kg/m³")
print(f"厚度范围: {props['thickness_range']}")
