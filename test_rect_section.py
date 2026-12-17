
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.pre.library import rectangular_section
    print('rectangular_section imported successfully')
    
    # 测试 rectangular_section，参数通常是 d, b, t 或者类似的
    rect = rectangular_section(d=20, b=10)
    print('rectangular_section created:', rect)
    print('type:', type(rect))
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
