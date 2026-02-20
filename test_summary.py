#!/usr/bin/env python3
"""测试总结部分"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common.load_combination import LoadCombination


def test_summary():
    lc = LoadCombination(
        D=100.0,
        L=50.0,
        S=20.0,
        Wp=30.0,
        Wn=-25.0,
        Con=10.0
    )
    
    basic = lc.basic_2018()
    print("基本组合 max:", basic['max']['expr'], "=", basic['max']['val'])
    print("基本组合 min:", basic['min']['expr'], "=", basic['min']['val'])
    
    std = lc.standard_2018()
    print("\n标准组合 max:", std['max']['expr'], "=", std['max']['val'])
    print("标准组合 min:", std['min']['expr'], "=", std['min']['val'])
    
    fire = lc.fire_combination()
    print("\n抗火组合:", fire['max']['expr'], "=", fire['max']['val'])


if __name__ == "__main__":
    test_summary()
