
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.pre.library import rectangular_section
    from sectionproperties.pre.geometry import Geometry
    print('All imports successful')
    
    # 创建一个矩形
    rect = rectangular_section(d=40, b=2)  # d是高度，b是宽度
    print('rect created')
    
    # 查看 Geometry 的所有方法
    print('\nGeometry methods:')
    methods = [m for m in dir(rect) if not m.startswith('_')]
    for m in methods:
        print('  -', m)
    
    # 特别检查 translate, shift, affine 等
    print('\nLooking for translation methods:')
    for m in ['translate', 'shift', 'affine', 'move']:
        if hasattr(rect, m):
            print(f'  Found: {m}')
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
