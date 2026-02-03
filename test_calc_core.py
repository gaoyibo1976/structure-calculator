from concrete.core.rebar_thickness import calc_core

# 测试梁顶位置（isbottom=False）
area_top, as_top = calc_core('6d25 2/4', 20, 10, 25, False)
print(f"梁顶位置 - 面积: {area_top}, as值: {as_top}")

# 测试梁底位置（isbottom=True）
area_bottom, as_bottom = calc_core('6d25 2/4', 20, 10, 25, True)
print(f"梁底位置 - 面积: {area_bottom}, as值: {as_bottom}")