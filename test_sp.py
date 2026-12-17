
import sys
try:
    import sectionproperties
    print('sectionproperties available')
    print('Python path:', sys.path)
except ImportError as e:
    print('sectionproperties NOT available')
    print('Error:', e)
    print('Python path:', sys.path)
