# -*- coding: utf-8 -*-
"""扫描外圆弧半径 r_out 对 C 型檩条截面特性的影响，反推各家的取值。"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass
import steel_bridge as sb

h, b, a, t = 80.0, 40.0, 15.0, 2.0
print('C%.0fX%.0fX%.0fX%.1f  h=%.1f b=%.1f a=%.1f t=%.1f' % (h, b, a, t, h, b, a, t))
print('-' * 88)
print('%-10s %8s %11s %10s %9s %9s %9s %9s' %
      ('r_out', 'r/t', 'A', 'Ix', 'Iy', 'Wx1', 'Wy1', 'Wy2'))
print('-' * 88)
rows = []
for rt in (0.0, 0.5, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0):
    r = rt * t
    try:
        s = sb.purlin_section(h, b, a, t, r_out=r)
    except Exception as e:
        print('%-10.2f %8.2f  ERROR %s' % (r, rt, e))
        continue
    rows.append((rt, s))
    print('%-10.2f %8.2f %11.2f %11.0f %10.0f %9.0f %9.0f %9.0f' %
          (r, rt, s['A'], s['Ix'], s['Iy'], s['Wx1'], s['Wy1'], s['Wy2']))

print('-' * 88)
print('PKPM 输出:  A=347.0   Ix=341600   Iy=77900   Wx1=8540   Wy1=5360  Wy2=3060')
print('')

# 反推：对每个目标量找最接近的 r/t
targets = {'A': 347.0, 'Ix': 341600.0, 'Iy': 77900.0, 'Wx1': 8540.0}
print('各量单独反推最佳 r/t：')
for k, v in targets.items():
    best = min(rows, key=lambda x: abs(x[1][k] - v) / v)
    print('  %-4s 目标 %10.1f  →  r/t = %.2f（本程序 %10.1f，偏差 %+.2f%%）'
          % (k, v, best[0], best[1][k], (best[1][k] - v) / v * 100))
