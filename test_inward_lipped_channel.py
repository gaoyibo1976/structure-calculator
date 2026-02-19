import sys
sys.path.insert(0, r'd:\My Python\结构计算程序')
from steel.core.steel_section_properties import inward_lipped_channel_section_precise

# 测试参数
h = 200  # 截面高度
b = 60   # 翼缘宽度
a = 20   # 卷边高度
t = 2.5  # 壁厚
r = 5    # 内圆角半径

try:
    props = inward_lipped_channel_section_precise(h, b, a, t, r)
    print('测试成功！')
    print('截面面积 A = {:.2f} mm²'.format(props['A']))
    print('惯性矩 Ix = {:.2f} mm⁴'.format(props['Ix']))
    print('惯性矩 Iy = {:.2f} mm⁴'.format(props['Iy']))
    print('形心坐标 z0 = {:.3f} mm'.format(props['z0']))
    print('形心坐标 yc = {:.3f} mm'.format(props['yc']))
    print('回转半径 ix = {:.3f} mm'.format(props['ix']))
    print('回转半径 iy = {:.3f} mm'.format(props['iy']))
    print('截面模量 Wx = {:.2f} mm³'.format(props['Wx']))
    print('截面模量 Wymin = {:.2f} mm³'.format(props['Wymin']))
    print('截面模量 Wymax = {:.2f} mm³'.format(props['Wymax']))
    print('每延米重量 q = {:.3f} kg/m'.format(props['q']))
except Exception as e:
    print('测试失败:', e)
    import traceback
    traceback.print_exc()
