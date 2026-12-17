
import sectionproperties
print('sectionproperties version:', getattr(sectionproperties, '__version__', 'unknown'))
print()

from sectionproperties import pre
print('=== sectionproperties.pre contents ===')
print(dir(pre))
print()

try:
    from sectionproperties.pre import geometry
    print('=== sectionproperties.pre.geometry contents ===')
    print(dir(geometry))
    print()
except ImportError as e:
    print('Error importing pre.geometry:', e)

try:
    from sectionproperties.pre import library
    print('=== sectionproperties.pre.library contents ===')
    print(dir(library))
except ImportError as e:
    print('Error importing pre.library:', e)
