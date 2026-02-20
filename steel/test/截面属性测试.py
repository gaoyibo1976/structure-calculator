import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_section_properties import print_circular_hollow_section, print_welded_i_section


print("\n焊接工字钢截面特性 (单位为 cm):")
print_welded_i_section(400, 200, 10, 16, unit='cm')

print("圆管截面特性 (单位为 cm):")
print_circular_hollow_section(400, 10, unit='cm')
print_circular_hollow_section(121, 8, unit='cm')