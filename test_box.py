
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.pre.geometry import box
    print('box imported successfully')
    
    # 创建一个矩形，参数是 xmin, ymin, xmax, ymax
    rect = box(0, 0, 10, 20)
    print('box created:', rect)
    print('type:', type(rect))
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
