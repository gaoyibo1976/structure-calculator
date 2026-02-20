
#!/usr/bin/env python3
"""
对比精确解方法计算向内卷边槽钢截面特性
1. 精确解 (inward_lipped_channel_section_precise)
2. JGT 380-2012 标准数据
3. GBT 50018-2025 标准数据
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'core'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'data'))

from steel_section_properties import inward_lipped_channel_section_precise
from inward_lipped_channel_data import (
    JGT380_INWARD_LIPPED_CHANNEL_DATA,
    GBT50018_INWARD_LIPPED_CHANNEL_DATA
)


def compare_section(h, b, a, t, r, jgt380_key, gbt50018_key, section_name):
    """对比精确解方法与两个标准数据的对比"""
    
    print("=" * 80)
    print(f"【{section_name}】")
    print("-" * 80)
    print(f"截面参数: h={h}mm, b={b}mm, a={a}mm, t={t}mm, r={r}mm")
    print("-" * 80)
    
    # 精确解方法
    props_precise = inward_lipped_channel_section_precise(h, b, a, t, r)
    A_precise = props_precise['A']
    z0_precise = props_precise['z0']
    Ix_precise = props_precise['Ix']
    Iy_precise = props_precise['Iy']
    ix_precise = props_precise['ix']
    iy_precise = props_precise['iy']
    Wx_precise = props_precise['Wx']
    Wymax_precise = props_precise['Wymax']
    Wymin_precise = props_precise['Wymin']
    q_precise = props_precise['q']
    It_precise = props_precise['It']
    Iw_precise = props_precise['Iw']
    Iy1_precise = props_precise['Iy1']
    k_precise = props_precise['k']
    Ww1_precise = props_precise['Ww1']
    Ww2_precise = props_precise['Ww2']
    
    # JGT 380-2012 标准数据
    props_jgt380 = JGT380_INWARD_LIPPED_CHANNEL_DATA.get(jgt380_key)
    A_jgt380 = props_jgt380['A'] * 100
    z0_jgt380 = props_jgt380['x0'] * 10
    Ix_jgt380 = props_jgt380['Ix'] * 10000
    Iy_jgt380 = props_jgt380['Iy'] * 10000 if 'Iy' in props_jgt380 else None
    ix_jgt380 = props_jgt380['ix'] * 10 if 'ix' in props_jgt380 else None
    iy_jgt380 = props_jgt380['iy'] * 10 if 'iy' in props_jgt380 else None
    Wx_jgt380 = props_jgt380['Wx'] * 1000 if 'Wx' in props_jgt380 else None
    Wymax_jgt380 = props_jgt380['Wymax'] * 1000 if 'Wymax' in props_jgt380 else None
    Wymin_jgt380 = props_jgt380['Wymin'] * 1000 if 'Wymin' in props_jgt380 else None
    q_jgt380 = props_jgt380['q'] if 'q' in props_jgt380 else None
    It_jgt380 = props_jgt380['It'] * 10000 if 'It' in props_jgt380 else None
    Iw_jgt380 = props_jgt380['Iw'] * 1000000 if 'Iw' in props_jgt380 else None
    Iy1_jgt380 = props_jgt380['Iy1'] * 10000 if 'Iy1' in props_jgt380 else None
    k_jgt380 = props_jgt380['k'] if 'k' in props_jgt380 else None
    Ww1_jgt380 = props_jgt380['Ww1'] * 10000 if 'Ww1' in props_jgt380 else None
    Ww2_jgt380 = props_jgt380['Ww2'] * 10000 if 'Ww2' in props_jgt380 else None
    
    # GBT 50018-2025 标准数据
    props_gbt50018 = GBT50018_INWARD_LIPPED_CHANNEL_DATA.get(gbt50018_key)
    A_gbt50018 = props_gbt50018['A'] * 100
    z0_gbt50018 = props_gbt50018['x0'] * 10
    Ix_gbt50018 = props_gbt50018['Ix'] * 10000
    Iy_gbt50018 = props_gbt50018['Iy'] * 10000 if 'Iy' in props_gbt50018 else None
    ix_gbt50018 = props_gbt50018['ix'] * 10 if 'ix' in props_gbt50018 else None
    iy_gbt50018 = props_gbt50018['iy'] * 10 if 'iy' in props_gbt50018 else None
    Wx_gbt50018 = props_gbt50018['Wx'] * 1000 if 'Wx' in props_gbt50018 else None
    Wymax_gbt50018 = props_gbt50018['Wymax'] * 1000 if 'Wymax' in props_gbt50018 else None
    Wymin_gbt50018 = props_gbt50018['Wymin'] * 1000 if 'Wymin' in props_gbt50018 else None
    q_gbt50018 = props_gbt50018['q'] if 'q' in props_gbt50018 else None
    It_gbt50018 = props_gbt50018['It'] * 10000 if 'It' in props_gbt50018 else None
    Iw_gbt50018 = props_gbt50018['Iw'] * 1000000 if 'Iw' in props_gbt50018 else None
    Iy1_gbt50018 = props_gbt50018['Iy1'] * 10000 if 'Iy1' in props_gbt50018 else None
    k_gbt50018 = props_gbt50018['k'] if 'k' in props_gbt50018 else None
    Ww1_gbt50018 = props_gbt50018['Ww1'] * 10000 if 'Ww1' in props_gbt50018 else None
    Ww2_gbt50018 = props_gbt50018['Ww2'] * 10000 if 'Ww2' in props_gbt50018 else None
    
    print("\n【截面面积 A】")
    print("-" * 80)
    print("1. 精确解      : A = %.3f mm2 (%.3f cm2)" % (A_precise, A_precise/100))
    print("2. JGT 380    : A = %.3f mm2 (%.3f cm2), 差异: %+.4f%%" % (A_jgt380, props_jgt380['A'], (A_precise - A_jgt380)/A_jgt380*100))
    print("3. GBT 50018   : A = %.3f mm2 (%.3f cm2), 差异: %+.4f%%" % (A_gbt50018, props_gbt50018['A'], (A_precise - A_gbt50018)/A_gbt50018*100))
    
    print("\n【线密度 q】")
    print("-" * 80)
    print("1. 精确解      : q = %.3f kg/m" % q_precise)
    if q_jgt380 is not None:
        print("2. JGT 380    : q = %.3f kg/m, 差异: %+.4f%%" % (q_jgt380, (q_precise - q_jgt380)/q_jgt380*100))
    if q_gbt50018 is not None:
        print("3. GBT 50018   : q = %.3f kg/m, 差异: %+.4f%%" % (q_gbt50018, (q_precise - q_gbt50018)/q_gbt50018*100))
    
    print("\n【形心至腹板外边缘距离 z0】")
    print("-" * 80)
    print("1. 精确解      : z0 = %.3f mm (%.3f cm)" % (z0_precise, z0_precise/10))
    print("2. JGT 380    : z0 = %.3f mm (%.3f cm), 差异: %+.4f%%" % (z0_jgt380, props_jgt380['x0'], (z0_precise - z0_jgt380)/z0_jgt380*100))
    print("3. GBT 50018   : z0 = %.3f mm (%.3f cm), 差异: %+.4f%%" % (z0_gbt50018, props_gbt50018['x0'], (z0_precise - z0_gbt50018)/z0_gbt50018*100))
    
    print("\n【对x轴惯性矩 Ix】")
    print("-" * 80)
    print("1. 精确解      : Ix = %.1f mm4 (%.2f cm4)" % (Ix_precise, Ix_precise/10000))
    print("2. JGT 380    : Ix = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Ix_jgt380, props_jgt380['Ix'], (Ix_precise - Ix_jgt380)/Ix_jgt380*100))
    print("3. GBT 50018   : Ix = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Ix_gbt50018, props_gbt50018['Ix'], (Ix_precise - Ix_gbt50018)/Ix_gbt50018*100))
    
    print("\n【对x轴回转半径 ix】")
    print("-" * 80)
    print("1. 精确解      : ix = %.3f mm (%.3f cm)" % (ix_precise, ix_precise/10))
    if ix_jgt380 is not None:
        print("2. JGT 380    : ix = %.3f mm (%.3f cm), 差异: %+.4f%%" % (ix_jgt380, props_jgt380['ix'], (ix_precise - ix_jgt380)/ix_jgt380*100))
    if ix_gbt50018 is not None:
        print("3. GBT 50018   : ix = %.3f mm (%.3f cm), 差异: %+.4f%%" % (ix_gbt50018, props_gbt50018['ix'], (ix_precise - ix_gbt50018)/ix_gbt50018*100))
    
    print("\n【对x轴截面模量 Wx】")
    print("-" * 80)
    print("1. 精确解      : Wx = %.1f mm3 (%.2f cm3)" % (Wx_precise, Wx_precise/1000))
    if Wx_jgt380 is not None:
        print("2. JGT 380    : Wx = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wx_jgt380, props_jgt380['Wx'], (Wx_precise - Wx_jgt380)/Wx_jgt380*100))
    if Wx_gbt50018 is not None:
        print("3. GBT 50018   : Wx = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wx_gbt50018, props_gbt50018['Wx'], (Wx_precise - Wx_gbt50018)/Wx_gbt50018*100))
    
    print("\n【对y轴惯性矩 Iy】")
    print("-" * 80)
    print("1. 精确解      : Iy = %.1f mm4 (%.2f cm4)" % (Iy_precise, Iy_precise/10000))
    if Iy_jgt380 is not None:
        print("2. JGT 380    : Iy = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Iy_jgt380, props_jgt380['Iy'], (Iy_precise - Iy_jgt380)/Iy_jgt380*100))
    if Iy_gbt50018 is not None:
        print("3. GBT 50018   : Iy = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Iy_gbt50018, props_gbt50018['Iy'], (Iy_precise - Iy_gbt50018)/Iy_gbt50018*100))
    
    print("\n【对y轴回转半径 iy】")
    print("-" * 80)
    print("1. 精确解      : iy = %.3f mm (%.3f cm)" % (iy_precise, iy_precise/10))
    if iy_jgt380 is not None:
        print("2. JGT 380    : iy = %.3f mm (%.3f cm), 差异: %+.4f%%" % (iy_jgt380, props_jgt380['iy'], (iy_precise - iy_jgt380)/iy_jgt380*100))
    if iy_gbt50018 is not None:
        print("3. GBT 50018   : iy = %.3f mm (%.3f cm), 差异: %+.4f%%" % (iy_gbt50018, props_gbt50018['iy'], (iy_precise - iy_gbt50018)/iy_gbt50018*100))
    
    print("\n【对y轴最大截面模量 Wymax】")
    print("-" * 80)
    print("1. 精确解      : Wymax = %.1f mm3 (%.2f cm3)" % (Wymax_precise, Wymax_precise/1000))
    if Wymax_jgt380 is not None:
        print("2. JGT 380    : Wymax = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wymax_jgt380, props_jgt380['Wymax'], (Wymax_precise - Wymax_jgt380)/Wymax_jgt380*100))
    if Wymax_gbt50018 is not None:
        print("3. GBT 50018   : Wymax = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wymax_gbt50018, props_gbt50018['Wymax'], (Wymax_precise - Wymax_gbt50018)/Wymax_gbt50018*100))
    
    print("\n【对y轴最小截面模量 Wymin】")
    print("-" * 80)
    print("1. 精确解      : Wymin = %.1f mm3 (%.2f cm3)" % (Wymin_precise, Wymin_precise/1000))
    if Wymin_jgt380 is not None:
        print("2. JGT 380    : Wymin = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wymin_jgt380, props_jgt380['Wymin'], (Wymin_precise - Wymin_jgt380)/Wymin_jgt380*100))
    if Wymin_gbt50018 is not None:
        print("3. GBT 50018   : Wymin = %.1f mm3 (%.2f cm3), 差异: %+.4f%%" % (Wymin_gbt50018, props_gbt50018['Wymin'], (Wymin_precise - Wymin_gbt50018)/Wymin_gbt50018*100))
    
    print("\n【抗扭惯性矩 It】")
    print("-" * 80)
    print("1. 精确解      : It = %.4f mm4 (%.6f cm4)" % (It_precise, It_precise/10000))
    if It_jgt380 is not None:
        print("2. JGT 380    : It = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (It_jgt380, props_jgt380['It'], (It_precise - It_jgt380)/It_jgt380*100))
    if It_gbt50018 is not None:
        print("3. GBT 50018   : It = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (It_gbt50018, props_gbt50018['It'], (It_precise - It_gbt50018)/It_gbt50018*100))
    
    print("\n【扇性惯性矩 Iw】")
    print("-" * 80)
    print("1. 精确解      : Iw = %.4f mm6 (%.10f cm6)" % (Iw_precise, Iw_precise/1000000))
    if Iw_jgt380 is not None:
        print("2. JGT 380    : Iw = %.4f mm6 (%.10f cm6), 差异: %+.4f%%" % (Iw_jgt380, props_jgt380['Iw'], (Iw_precise - Iw_jgt380)/Iw_jgt380*100))
    if Iw_gbt50018 is not None:
        print("3. GBT 50018   : Iw = %.4f mm6 (%.10f cm6), 差异: %+.4f%%" % (Iw_gbt50018, props_gbt50018['Iw'], (Iw_precise - Iw_gbt50018)/Iw_gbt50018*100))
    
    print("\n【对y1轴惯性矩 Iy1】")
    print("-" * 80)
    print("1. 精确解      : Iy1 = %.1f mm4 (%.2f cm4)" % (Iy1_precise, Iy1_precise/10000))
    if Iy1_jgt380 is not None:
        print("2. JGT 380    : Iy1 = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Iy1_jgt380, props_jgt380['Iy1'], (Iy1_precise - Iy1_jgt380)/Iy1_jgt380*100))
    if Iy1_gbt50018 is not None:
        print("3. GBT 50018   : Iy1 = %.1f mm4 (%.2f cm4), 差异: %+.4f%%" % (Iy1_gbt50018, props_gbt50018['Iy1'], (Iy1_precise - Iy1_gbt50018)/Iy1_gbt50018*100))
    
    print("\n【翘曲刚度系数 k】")
    print("-" * 80)
    print("1. 精确解      : k = %.6f" % k_precise)
    if k_jgt380 is not None:
        print("2. JGT 380    : k = %.6f, 差异: %+.6f" % (k_jgt380, k_precise - k_jgt380))
    if k_gbt50018 is not None:
        print("3. GBT 50018   : k = %.6f, 差异: %+.6f" % (k_gbt50018, k_precise - k_gbt50018))
    
    print("\n【扇性截面模量 Ww1】")
    print("-" * 80)
    print("1. 精确解      : Ww1 = %.4f mm4 (%.6f cm4)" % (Ww1_precise, Ww1_precise/10000))
    if Ww1_jgt380 is not None:
        print("2. JGT 380    : Ww1 = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (Ww1_jgt380, props_jgt380['Ww1'], (Ww1_precise - Ww1_jgt380)/Ww1_jgt380*100))
    if Ww1_gbt50018 is not None:
        print("3. GBT 50018   : Ww1 = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (Ww1_gbt50018, props_gbt50018['Ww1'], (Ww1_precise - Ww1_gbt50018)/Ww1_gbt50018*100))
    
    print("\n【扇性截面模量 Ww2】")
    print("-" * 80)
    print("1. 精确解      : Ww2 = %.4f mm4 (%.6f cm4)" % (Ww2_precise, Ww2_precise/10000))
    if Ww2_jgt380 is not None:
        print("2. JGT 380    : Ww2 = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (Ww2_jgt380, props_jgt380['Ww2'], (Ww2_precise - Ww2_jgt380)/Ww2_jgt380*100))
    if Ww2_gbt50018 is not None:
        print("3. GBT 50018   : Ww2 = %.4f mm4 (%.6f cm4), 差异: %+.4f%%" % (Ww2_gbt50018, props_gbt50018['Ww2'], (Ww2_precise - Ww2_gbt50018)/Ww2_gbt50018*100))
    
    print("\n" + "=" * 80)


def compare_all():
    """对比多个截面的精确解方法与两个标准数据的对比"""
    
    # 第一个截面：C200×70×20×2.5
    h1 = 200
    b1 = 70
    a1 = 20
    t1 = 2.5
    r1 = 1.5 * t1
    jgt380_key1 = "C200×70×20×2.5"
    gbt50018_key1 = "C200×70×20×2.5"
    compare_section(h1, b1, a1, t1, r1, jgt380_key1, gbt50018_key1, "截面1: C200×70×20×2.5")
    
    # 第二个截面：C160×60×20×2.5
    h2 = 160
    b2 = 60
    a2 = 20
    t2 = 2.5
    r2 = 1.5 * t2
    jgt380_key2 = "C160×60×20×2.5"
    gbt50018_key2 = "C160×60×20×2.5"
    compare_section(h2, b2, a2, t2, r2, jgt380_key2, gbt50018_key2, "截面2: C160×60×20×2.5")


if __name__ == "__main__":
    compare_all()
