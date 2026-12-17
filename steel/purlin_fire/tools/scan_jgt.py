# -*- coding: utf-8 -*-
"""用 JG/T 380-2012 表A5（第21~22页）官方截面特性反推其转角外圆弧半径。

只采用列位明确、可可靠读出的两个量：截面面积 A、强轴惯性矩 Ix。
（表中 Wx/Wy 多列易误读，不参与反推。）
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass
import steel_bridge as sb

# (名称, h, b, a, t, A[mm2], Ix[mm4])  —— 数值读自表 A5 扫描页
CASES = [
    ('C200X70X20X2.5', 200.0, 70.0, 20.0, 2.5, 904.0, 5436200.0),
    ('C160X60X20X2.0', 160.0, 60.0, 20.0, 2.0, 610.0, 2388000.0),
    ('C140X50X20X2.0', 140.0, 50.0, 20.0, 2.0, 530.0, 1559300.0),
]

for name, h, b, a, t, A0, Ix0 in CASES:
    print('')
    print('=' * 76)
    print('%s   JG/T380 表A5: A=%.0f mm²  Ix=%.0f mm⁴' % (name, A0, Ix0))
    print('-' * 76)
    print('%-6s %6s %11s %13s' % ('r/t', 'r(mm)', 'A', 'Ix'))
    for rt in (1.5, 2.0, 2.5, 3.0):
        s = sb.purlin_section(h, b, a, t, r_out=rt * t)
        print('%-6.2f %6.2f %11.1f %13.0f   A%+.2f%%  Ix%+.2f%%'
              % (rt, rt * t, s['A'], s['Ix'],
                 (s['A'] - A0) / A0 * 100, (s['Ix'] - Ix0) / Ix0 * 100))
