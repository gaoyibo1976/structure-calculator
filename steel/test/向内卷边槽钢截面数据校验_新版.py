
"""
测试 inward_lipped_channel_section 函数与两个标准数据的对比：
1. JGT 380-2012 建筑结构用冷弯薄壁型钢
2. GBT 50018-2025 冷弯型钢结构技术标准
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from steel.core.steel_section_properties import inward_lipped_channel_section
from steel.data.inward_lipped_channel_data import (
    JGT380_INWARD_LIPPED_CHANNEL_DATA,
    GBT50018_INWARD_LIPPED_CHANNEL_DATA
)


def test_section_properties_for_standard(standard_name, standard_data, output_suffix):
    """测试指定标准的所有截面规格的特性计算"""
    
    # Create output file
    output_dir = os.path.join(os.path.dirname(__file__), 'output')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(output_dir, 'inward_lipped_channel_test_%s_%s.txt' % (output_suffix, timestamp))
    
    lines = []
    
    def log(line):
        lines.append(line)
        print(line)
    
    log("=" * 120)
    log("Inward Lipped Channel Section Properties Comparison (%s)" % standard_name)
    log("=" * 120)
    log("Test time: %s" % datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    log("=" * 120)
    
    all_passed = True
    
    for section_name, std_data in standard_data.items():
        log("\n\nSection: %s" % section_name)
        log("-" * 120)
        
        # Get standard data
        h_std = std_data['h']
        b_std = std_data['b']
        a_std = std_data['a']
        t_std = std_data['t']
        
        # Calculate using our function
        calc_props = inward_lipped_channel_section(h_std, b_std, a_std, t_std)
        
        # Unit conversion: function returns mm units, standard data uses cm units
        calc_A = calc_props['A'] / 100  # mm^2 -&gt; cm^2
        calc_Ix = calc_props['Ix'] / 10000  # mm^4 -&gt; cm^4
        calc_Iy = calc_props['Iy'] / 10000  # mm^4 -&gt; cm^4
        calc_ix = calc_props['ix'] / 10  # mm -&gt; cm
        calc_iy = calc_props['iy'] / 10  # mm -&gt; cm
        calc_Wx = calc_props['Wx'] / 1000  # mm^3 -&gt; cm^3
        calc_Wymin = calc_props['Wymin'] / 1000  # mm^3 -&gt; cm^3
        calc_Wymax = calc_props['Wymax'] / 1000  # mm^3 -&gt; cm^3
        calc_z0 = calc_props['z0'] / 10  # mm -&gt; cm
        calc_q = calc_props['q']  # kg/m
        calc_It = calc_props['It'] / 10000  # mm^4 -&gt; cm^4
        calc_Iw = calc_props['Iw'] / 1000000  # mm^6 -&gt; cm^6
        calc_e0 = calc_props['e0'] / 10  # mm -&gt; cm
        
        # Get standard data
        std_A = std_data['A']
        std_Ix = std_data['Ix']
        std_Iy = std_data['Iy']
        std_ix = std_data['ix']
        std_iy = std_data['iy']
        std_Wx = std_data['Wx']
        std_Wymax = std_data['Wymax']
        std_Wymin = std_data['Wymin']
        std_x0 = std_data['x0']
        std_q = std_data['q']
        std_It = std_data['It']
        std_Iw = std_data['Iw']
        std_e0 = std_data['e0']
        
        # Calculate error
        def calc_error(calc, std):
            if std == 0:
                return 0 if calc == 0 else float('inf')
            return abs(calc - std) / abs(std) * 100
        
        # Comparison results
        results = [
            ("Area A (cm^2)", calc_A, std_A),
            ("Moment Ix (cm^4)", calc_Ix, std_Ix),
            ("Moment Iy (cm^4)", calc_Iy, std_Iy),
            ("Radius ix (cm)", calc_ix, std_ix),
            ("Radius iy (cm)", calc_iy, std_iy),
            ("Modulus Wx (cm^3)", calc_Wx, std_Wx),
            ("Modulus Wymin (cm^3)", calc_Wymin, std_Wymin),
            ("Modulus Wymax (cm^3)", calc_Wymax, std_Wymax),
            ("Centroid x0/z0 (cm)", calc_z0, std_x0),
            ("Weight q (kg/m)", calc_q, std_q),
            ("Torsion It (cm^4)", calc_It, std_It),
            ("Warping Iw (cm^6)", calc_Iw, std_Iw),
            ("Shear e0 (cm)", calc_e0, std_e0),
        ]
        
        log("%-30s %-20s %-20s %-15s" % ("Parameter", "Calculated", "Standard", "Error (%)"))
        log("-" * 120)
        
        section_passed = True
        
        for name, calc, std in results:
            err = calc_error(calc, std)
            passed = err &lt; 5.0  # Allow 5% error
            
            if not passed:
                section_passed = False
                all_passed = False
            
            status = "[OK]" if passed else "[FAIL]"
            log("%s %-28s %-20.4f %-20.4f %-15.2f" % (status, name, calc, std, err))
        
        if section_passed:
            log("\n[PASS] %s" % section_name)
        else:
            log("\n[FAIL] %s" % section_name)
    
    log("\n" + "=" * 120)
    if all_passed:
        log("[PASS] All sections passed!")
    else:
        log("[FAIL] Some sections failed")
    log("=" * 120)
    
    # Write to file
    with open(output_file, 'w', encoding='utf-8') as f:
        for line in lines:
            f.write(line + '\n')
    
    print("\nTest results saved to: %s" % output_file)
    return all_passed


def test_section_properties():
    """测试两个标准的所有截面规格的特性计算"""
    
    print("\n" + "=" * 120)
    print("开始测试两个标准的数据对比")
    print("=" * 120)
    
    # Test JGT 380-2012
    print("\n\n" + "=" * 120)
    print("测试 JGT 380-2012 标准")
    print("=" * 120)
    jgt380_passed = test_section_properties_for_standard(
        "JGT 380-2012",
        JGT380_INWARD_LIPPED_CHANNEL_DATA,
        "JGT380"
    )
    
    # Test GBT 50018-2025
    print("\n\n" + "=" * 120)
    print("测试 GBT 50018-2025 标准")
    print("=" * 120)
    gbt50018_passed = test_section_properties_for_standard(
        "GBT 50018-2025",
        GBT50018_INWARD_LIPPED_CHANNEL_DATA,
        "GBT50018"
    )
    
    # Summary
    print("\n\n" + "=" * 120)
    print("测试总结")
    print("=" * 120)
    print("JGT 380-2012: %s" % ("[PASS]" if jgt380_passed else "[FAIL]"))
    print("GBT 50018-2025: %s" % ("[PASS]" if gbt50018_passed else "[FAIL]"))
    print("=" * 120)


if __name__ == "__main__":
    test_section_properties()
