
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import cee_section, rectangular_section
    from sectionproperties.pre.geometry import Geometry, box
    from shapely.geometry import Polygon
    print('All imports successful')
    
    # 测试1: 使用 box 和 Geometry 一起工作
    print('\n=== Test 1: box + Geometry')
    try:
        # 用 box 创建 shapely Polygon，然后转换成 Geometry
        shapely_rect = box(0, 0, 10, 20)
        print('Shapely box:', shapely_rect)
        
        # 尝试从 shapely 创建 Geometry？或者 sectionproperties 有转换方法吗？
        # 让我们看看 Geometry 的方法
        print('Geometry class:', dir(Geometry)
        
        # 或者直接用 Geometry 的方法
        # 尝试看能不能用 Geometry 的 __init__ 或者 from shapely
    except Exception as e:
        print('Test 1 error:', e)
    
    # 测试2: 用 rectangular_section 创建，看它的参数
    print('\n=== Test 2: rectangular_section')
    rect = rectangular_section(d=20, b=10)
    print('rect created')
    
    # 测试4: 看 Geometry 的方法
    print('\n=== Test 3: Geometry methods ===')
    print('Geometry has translate method:', hasattr(rect, 'translate'))
    print('Geometry has shift method:', hasattr(rect, 'shift'))
    print('Geometry has __sub__:', hasattr(rect, '__sub__'))
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
