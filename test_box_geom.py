
import sys
import os

current_dir = os.path.dirname(__file__)
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

try:
    from sectionproperties.pre.geometry import Geometry, box
    print('All imports successful')
    
    shapely_rect = box(0, 20, 2, 60)
    print('Shapely box:', shapely_rect)
    
    try:
        geom = Geometry(geom=shapely_rect)
        print('SUCCESS: Created Geometry from shapely!')
        print('Type:', type(geom))
    except Exception as e:
        print('Error creating Geometry:', e)
        import traceback
        traceback.print_exc()
    
except Exception as e:
    print('Error:', e)
    import traceback
    traceback.print_exc()
