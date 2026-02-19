#!/usr/bin/env python3
"""
对比四种方法计算200mm高壁厚2.5mm向内卷边槽钢的截面特性：
1. 精确计算法（考虑转角圆弧）
2. 2025版标准近似法
3. JGT 380-2012标准数据
4. GBT 50018-2025标准数据
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'core'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'data'))

from steel_section_properties import (
    inward_lipped_channel_section_precise,
    inward_lipped_channel_section
)
from inward_lipped_channel_data import (
    JGT380_INWARD_LIPPED_CHANNEL_DATA,
    GBT50018_INWARD_LIPPED_CHANNEL_DATA
)


def compare_section(h, b, a, t, r, jgt380_key, gbt50018_key, section_name):
    """对比四种方法计算单个截面的截面特性"""
    
    print("=" * 80)
    print(f"【{section_name}】")
    print("-" * 80)
    print(f"截面参数: h={h}mm, b={b}mm, a={a}mm, t={t}mm, r={r}mm")
    print("-" * 80)
    
    # 1. 精确计算法（考虑转角圆弧）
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
    
    # 2. 2025版标准近似法
    props_approx = inward_lipped_channel_section(h, b, a, t)
    A_approx = props_approx['A']
    z0_approx = props_approx['z0']
    Ix_approx = props_approx['Ix']
    Iy_approx = props_approx['Iy']
    ix_approx = props_approx['ix']
    iy_approx = props_approx['iy']
    Wx_approx = props_approx['Wx']
    Wymax_approx = props_approx['Wymax']
    Wymin_approx = props_approx['Wymin']
    q_approx = props_approx['q']
    
    # 3. JGT 380-2012标准数据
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
    
    # 4. GBT 50018-2025标准数据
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
    
    print("\n【截面面积 A】")
    print("-" * 80)
    print("1. 精确计算法    : A = %.3f mm2 (%.3f cm2)" % (A_precise, A_precise/100))
    print("2. 2025版近似法   : A = %.3f mm2 (%.3f cm2), 差异: %+.2f%%" % (A_approx, A_approx/100, (A_approx - A_precise)/A_precise*100))
    print("3. JGT 380-2012  : A = %.3f mm2 (%.3f cm2), 差异: %+.2f%%" % (A_jgt380, props_jgt380['A'], (A_jgt380 - A_precise)/A_precise*100))
    print("4. GBT 50018-2025: A = %.3f mm2 (%.3f cm2), 差异: %+.2f%%" % (A_gbt50018, props_gbt50018['A'], (A_gbt50018 - A_precise)/A_precise*100))
    
    print("\n【线密度 q】")
    print("-" * 80)
    print("1. 精确计算法    : q = %.3f kg/m" % q_precise)
    print("2. 2025版近似法   : q = %.3f kg/m, 差异: %+.2f%%" % (q_approx, (q_approx - q_precise)/q_precise*100))
    if q_jgt380 is not None:
        print("3. JGT 380-2012  : q = %.3f kg/m, 差异: %+.2f%%" % (q_jgt380, (q_jgt380 - q_precise)/q_precise*100))
    if q_gbt50018 is not None:
        print("4. GBT 50018-2025: q = %.3f kg/m, 差异: %+.2f%%" % (q_gbt50018, (q_gbt50018 - q_precise)/q_precise*100))
    
    print("\n【形心至腹板外边缘距离 z0】")
    print("-" * 80)
    print("1. 精确计算法    : z0 = %.3f mm (%.3f cm)" % (z0_precise, z0_precise/10))
    print("2. 2025版近似法   : z0 = %.3f mm (%.3f cm), 差异: %+.2f%%" % (z0_approx, z0_approx/10, (z0_approx - z0_precise)/z0_precise*100))
    print("3. JGT 380-2012  : z0 = %.3f mm (%.3f cm), 差异: %+.2f%%" % (z0_jgt380, props_jgt380['x0'], (z0_jgt380 - z0_precise)/z0_precise*100))
    print("4. GBT 50018-2025: z0 = %.3f mm (%.3f cm), 差异: %+.2f%%" % (z0_gbt50018, props_gbt50018['x0'], (z0_gbt50018 - z0_precise)/z0_precise*100))
    
    print("\n【对x轴惯性矩 Ix】")
    print("-" * 80)
    print("1. 精确计算法    : Ix = %.1f mm4 (%.2f cm4)" % (Ix_precise, Ix_precise/10000))
    print("2. 2025版近似法   : Ix = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Ix_approx, Ix_approx/10000, (Ix_approx - Ix_precise)/Ix_precise*100))
    print("3. JGT 380-2012  : Ix = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Ix_jgt380, props_jgt380['Ix'], (Ix_jgt380 - Ix_precise)/Ix_precise*100))
    print("4. GBT 50018-2025: Ix = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Ix_gbt50018, props_gbt50018['Ix'], (Ix_gbt50018 - Ix_precise)/Ix_precise*100))
    
    print("\n【对x轴回转半径 ix】")
    print("-" * 80)
    print("1. 精确计算法    : ix = %.3f mm (%.3f cm)" % (ix_precise, ix_precise/10))
    print("2. 2025版近似法   : ix = %.3f mm (%.3f cm), 差异: %+.2f%%" % (ix_approx, ix_approx/10, (ix_approx - ix_precise)/ix_precise*100))
    if ix_jgt380 is not None:
        print("3. JGT 380-2012  : ix = %.3f mm (%.3f cm), 差异: %+.2f%%" % (ix_jgt380, props_jgt380['ix'], (ix_jgt380 - ix_precise)/ix_precise*100))
    if ix_gbt50018 is not None:
        print("4. GBT 50018-2025: ix = %.3f mm (%.3f cm), 差异: %+.2f%%" % (ix_gbt50018, props_gbt50018['ix'], (ix_gbt50018 - ix_precise)/ix_precise*100))
    
    print("\n【对x轴截面模量 Wx】")
    print("-" * 80)
    print("1. 精确计算法    : Wx = %.1f mm3 (%.2f cm3)" % (Wx_precise, Wx_precise/1000))
    print("2. 2025版近似法   : Wx = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wx_approx, Wx_approx/1000, (Wx_approx - Wx_precise)/Wx_precise*100))
    if Wx_jgt380 is not None:
        print("3. JGT 380-2012  : Wx = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wx_jgt380, props_jgt380['Wx'], (Wx_jgt380 - Wx_precise)/Wx_precise*100))
    if Wx_gbt50018 is not None:
        print("4. GBT 50018-2025: Wx = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wx_gbt50018, props_gbt50018['Wx'], (Wx_gbt50018 - Wx_precise)/Wx_precise*100))
    
    print("\n【对y轴惯性矩 Iy】")
    print("-" * 80)
    print("1. 精确计算法    : Iy = %.1f mm4 (%.2f cm4)" % (Iy_precise, Iy_precise/10000))
    print("2. 2025版近似法   : Iy = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Iy_approx, Iy_approx/10000, (Iy_approx - Iy_precise)/Iy_precise*100))
    if Iy_jgt380 is not None:
        print("3. JGT 380-2012  : Iy = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Iy_jgt380, props_jgt380['Iy'], (Iy_jgt380 - Iy_precise)/Iy_precise*100))
    if Iy_gbt50018 is not None:
        print("4. GBT 50018-2025: Iy = %.1f mm4 (%.2f cm4), 差异: %+.2f%%" % (Iy_gbt50018, props_gbt50018['Iy'], (Iy_gbt50018 - Iy_precise)/Iy_precise*100))
    
    print("\n【对y轴回转半径 iy】")
    print("-" * 80)
    print("1. 精确计算法    : iy = %.3f mm (%.3f cm)" % (iy_precise, iy_precise/10))
    print("2. 2025版近似法   : iy = %.3f mm (%.3f cm), 差异: %+.2f%%" % (iy_approx, iy_approx/10, (iy_approx - iy_precise)/iy_precise*100))
    if iy_jgt380 is not None:
        print("3. JGT 380-2012  : iy = %.3f mm (%.3f cm), 差异: %+.2f%%" % (iy_jgt380, props_jgt380['iy'], (iy_jgt380 - iy_precise)/iy_precise*100))
    if iy_gbt50018 is not None:
        print("4. GBT 50018-2025: iy = %.3f mm (%.3f cm), 差异: %+.2f%%" % (iy_gbt50018, props_gbt50018['iy'], (iy_gbt50018 - iy_precise)/iy_precise*100))
    
    print("\n【对y轴最大截面模量 Wymax】")
    print("-" * 80)
    print("1. 精确计算法    : Wymax = %.1f mm3 (%.2f cm3)" % (Wymax_precise, Wymax_precise/1000))
    print("2. 2025版近似法   : Wymax = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymax_approx, Wymax_approx/1000, (Wymax_approx - Wymax_precise)/Wymax_precise*100))
    if Wymax_jgt380 is not None:
        print("3. JGT 380-2012  : Wymax = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymax_jgt380, props_jgt380['Wymax'], (Wymax_jgt380 - Wymax_precise)/Wymax_precise*100))
    if Wymax_gbt50018 is not None:
        print("4. GBT 50018-2025: Wymax = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymax_gbt50018, props_gbt50018['Wymax'], (Wymax_gbt50018 - Wymax_precise)/Wymax_precise*100))
    
    print("\n【对y轴最小截面模量 Wymin】")
    print("-" * 80)
    print("1. 精确计算法    : Wymin = %.1f mm3 (%.2f cm3)" % (Wymin_precise, Wymin_precise/1000))
    print("2. 2025版近似法   : Wymin = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymin_approx, Wymin_approx/1000, (Wymin_approx - Wymin_precise)/Wymin_precise*100))
    if Wymin_jgt380 is not None:
        print("3. JGT 380-2012  : Wymin = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymin_jgt380, props_jgt380['Wymin'], (Wymin_jgt380 - Wymin_precise)/Wymin_precise*100))
    if Wymin_gbt50018 is not None:
        print("4. GBT 50018-2025: Wymin = %.1f mm3 (%.2f cm3), 差异: %+.2f%%" % (Wymin_gbt50018, props_gbt50018['Wymin'], (Wymin_gbt50018 - Wymin_precise)/Wymin_precise*100))
    
    print("\n" + "=" * 80)


def compare_all_methods():
    """对比四种方法计算多个截面的截面特性"""
    
    # 第一个截面：C200×70×20×2.5
    h1 = 200
    b1 = 70
    a1 = 20
    t1 = 2.5
    r1 = 2 * t1
    jgt380_key1 = "C200×70×20×2.5"
    gbt50018_key1 = "C200×70×20×2.5"
    compare_section(h1, b1, a1, t1, r1, jgt380_key1, gbt50018_key1, "截面1: C200×70×20×2.5")
    
    # 第二个截面：C160×60×20×2.5
    h2 = 160
    b2 = 60
    a2 = 20
    t2 = 2.5
    r2 = 2 * t2
    jgt380_key2 = "C160×60×20×2.5"
    gbt50018_key2 = "C160×60×20×2.5"
    compare_section(h2, b2, a2, t2, r2, jgt380_key2, gbt50018_key2, "截面2: C160×60×20×2.5")


if __name__ == "__main__":
    compare_all_methods()
