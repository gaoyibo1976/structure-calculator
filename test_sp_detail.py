
import sys
import os

print('=== Debug info ===')
print('Python executable:', sys.executable)
print('Python version:', sys.version)
print()

# 尝试导入 sectionproperties
print('=== Testing sectionproperties import ===')
try:
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import cee_section
    from sectionproperties.pre.geometry import Geometry
    from sectionproperties.pre.geometry import Rectangle
    print('✓ All sectionproperties imports succeeded!')
    _SP = True
except ImportError as e:
    print('✗ sectionproperties import failed!')
    print('  Error type:', type(e))
    print('  Error message:', str(e))
    import traceback
    print('  Traceback:')
    traceback.print_exc()
    _SP = False

print()
print('_SP =', _SP)
