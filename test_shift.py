
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.pre.library import rectangular_section
    from sectionproperties.pre.geometry import Geometry, box
    print('All imports successful')
    
    # 测试1: 创建矩形，然后用 shift_section 移动它
    print('\n=== Test 1: shift_section ===')
    rect = rectangular_section(d=40, b=2)
    print('Original rect created')
    
    shifted = rect.shift_section(dx=0, dy=20)  # 沿着y轴移动20
    print('Rect shifted successfully!')
    
    # 测试2: 用 box 创建 shapely Polygon，然后看有没有办法变成 Geometry
    print('\n=== Test 2: Using box ===')
    shapely_rect = box(0, 20, 2, 60)
    print('Shapely box:', shapely_rect)
    
    # 看看 Geometry 有没有 from_shapely 或者类似方法
    print('Looking for from_* methods on Geometry:')
    for m in dir(Geometry):
        if m.startswith('from_'):
            print('  -', m)
    
    # 或者直接看看能不能把 shapely 传给 Geometry 构造函数？
    try:
        geom_from_shapely = Geometry(geom=shapely_rect)
        print('Successfully created Geometry from shapely!')
    except Exception as e2:
        print('Failed to create Geometry directly from shapely:', e2)
    
    # 测试3: 或者我们可以用 rectangular_section + shift_section
    print('\n=== Test 3: rectangular_section + shift_section ===')
    # 创建一个矩形，大小是我们需要的 (width=2, height=40)
    hole_rect = rectangular_section(d=40, b=2)
    # 然后移动它到 (x=0, y=20)
    hole_shifted = hole_rect.shift_section(dx=0, dy=20)
    print('Success! hole created with rectangular_section + shift_section')
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
