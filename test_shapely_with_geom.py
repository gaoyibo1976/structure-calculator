
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import cee_section
    from sectionproperties.pre.geometry import Geometry, box
    print('All imports successful')
    
    # 创建主截面
    geom = cee_section(d=100, b=50, l=15, t=2, r_out=5)
    print('Main section created')
    
    # 用 box 创建一个 shapely 矩形
    hole_shapely = box(0, 20, 2, 60)
    print('Hole (shapely) created')
    
    # 试试直接相减
    try:
        new_geom = geom - hole_shapely
        print('Subtraction worked!')
        print('Result type:', type(new_geom))
    except Exception as e:
        print('Direct subtraction failed:', e)
    
    # 看看有没有其他方法
    print('\nLooking at Geometry methods...')
    print([m for m in dir(geom) if not m.startswith('_')])
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
