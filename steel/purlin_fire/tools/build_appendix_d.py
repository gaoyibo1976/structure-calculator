# -*- coding: utf-8 -*-
"""
生成 appendix_d.py —— CECS 200:2006 附录D「高大空间建筑火灾升温计算参数」

数据来源（可追溯）：
  1. 500 / 1000 / 3000 m² 全部，以及 6000 m² 的 4m 档：
     直接提取自用户既有代码
     D:/My Python/结构计算程序/steel/core/high_space_fire_parameters.py
     中的 param_data 字典（用 ast.literal_eval 原样读出，不作人工转录）
  2. 6000 m² 的 6 / 9 / 12 / 15 / 20m 五档（用户代码中缺失）：
     从 CECS200-2006.pdf 附录D 续表扫描页（p93）逐行读取补录，
     并经 2x3 分块放大图 table_zoom/p93_r*_c*.png 复核 β 小数值。

注意：原表第三列为 z(m)（测点距地面高度），不是 x。
      每个 (面积, 空间高度) 组合只给出靠近顶棚的 3~4 个 z 档。
      表中 'Ts' 即规范公式里的 Tz（火源中心 z 高度处的最高空气升温）。
"""
import ast
import os
import pprint

HERE = os.path.dirname(os.path.abspath(__file__))
# 优先用随包携带的 vendor/ 副本，保证绿色包在别的电脑上也能重新生成
_CANDIDATES = [
    os.path.join(HERE, 'vendor', 'steel', 'core', 'high_space_fire_parameters.py'),
    'D:/My Python/结构计算程序/steel/core/high_space_fire_parameters.py',
]
SRC = next((p for p in _CANDIDATES if os.path.isfile(p)), _CANDIDATES[-1])
OUT = os.path.join(HERE, 'appendix_d.py')

# ---------- 1. 原样提取用户已录入的数据 ----------
src = open(SRC, encoding='utf-8').read()
s = src.index('param_data = {')
e = src.index('    # 查找对应的参数', s)
lit = src[s:e].strip()[len('param_data = '):].strip()
data = ast.literal_eval(lit)

# ---------- 2. 补录 6000 m² 缺失的五个空间高度档 ----------
BETA_STD = {
    'small':  {'slow': 0.002,   'moderate': 0.003,   'fast': 0.004,   'ultra_fast': 0.005},
    'medium': {'slow': 0.001,   'moderate': 0.002,   'fast': 0.003,   'ultra_fast': 0.004},
    'large':  {'slow': 0.0004,  'moderate': 0.0008,  'fast': 0.0018,  'ultra_fast': 0.002},
}
BETA_SLOW = {
    'small':  {'slow': 0.001,   'moderate': 0.002,   'fast': 0.003,   'ultra_fast': 0.004},
    'medium': {'slow': 0.001,   'moderate': 0.002,   'fast': 0.003,   'ultra_fast': 0.004},
    'large':  {'slow': 0.0004,  'moderate': 0.0008,  'fast': 0.0018,  'ultra_fast': 0.002},
}
BETA_20 = {
    'small':  {'slow': 0.0005,  'moderate': 0.0010,  'fast': 0.0020,  'ultra_fast': 0.003},
    'medium': {'slow': 0.0005,  'moderate': 0.0010,  'fast': 0.0020,  'ultra_fast': 0.003},
    'large':  {'slow': 0.0003,  'moderate': 0.0005,  'fast': 0.0015,  'ultra_fast': 0.0018},
}


def H(z_small, z_medium, z_large, beta):
    """把按 z 列出的三组数值组装成与用户代码一致的结构"""
    keys = sorted(set(list(z_small) + list(z_medium) + list(z_large)), reverse=True)
    height = {}
    for z in keys:
        height[z] = {
            'small':  z_small.get(z),
            'medium': z_medium.get(z),
            'large':  z_large.get(z),
        }
    return {'height': height, 'beta': beta}


extra_6000 = {
    # 空间高度 6m
    6: H(
        {6: {'Ts': 100, 'eta': 0.20, 'mu': 6.0},
         5: {'Ts': 90,  'eta': 0.25, 'mu': 6.0},
         4: {'Ts': 90,  'eta': 0.20, 'mu': 0.9},
         3: {'Ts': 90,  'eta': 0.20, 'mu': 0.9}},
        {6: {'Ts': 140, 'eta': 0.30, 'mu': 8.0},
         5: {'Ts': 110, 'eta': 0.40, 'mu': 5.0},
         4: {'Ts': 90,  'eta': 0.40, 'mu': 1.0},
         3: {'Ts': 70,  'eta': 0.50, 'mu': 1.0}},
        {6: {'Ts': 540, 'eta': 0.26, 'mu': 7.0},
         5: {'Ts': 490, 'eta': 0.28, 'mu': 4.0},
         4: {'Ts': 360, 'eta': 0.35, 'mu': 1.0},
         3: {'Ts': 260, 'eta': 0.40, 'mu': 2.0}},
        BETA_STD),
    # 空间高度 9m
    9: H(
        {9: {'Ts': 80, 'eta': 0.40, 'mu': 7.0},
         8: {'Ts': 70, 'eta': 0.30, 'mu': 3.0},
         7: {'Ts': 70, 'eta': 0.30, 'mu': 3.0},
         6: {'Ts': 70, 'eta': 0.30, 'mu': 3.0}},
        {9: {'Ts': 120, 'eta': 0.40, 'mu': 6.0},
         8: {'Ts': 100, 'eta': 0.50, 'mu': 3.0},
         7: {'Ts': 90,  'eta': 0.50, 'mu': 1.0},
         6: {'Ts': 80,  'eta': 0.50, 'mu': 1.0}},
        {9: {'Ts': 480, 'eta': 0.30, 'mu': 7.0},
         8: {'Ts': 400, 'eta': 0.36, 'mu': 6.0},
         7: {'Ts': 310, 'eta': 0.45, 'mu': 1.0},
         6: {'Ts': 280, 'eta': 0.50, 'mu': 0.8}},
        BETA_STD),
    # 空间高度 12m
    12: H(
        {12: {'Ts': 70, 'eta': 0.30, 'mu': 5.0},
         11: {'Ts': 60, 'eta': 0.35, 'mu': 4.0},
         10: {'Ts': 60, 'eta': 0.35, 'mu': 4.0},
         9:  {'Ts': 60, 'eta': 0.35, 'mu': 4.0}},
        {12: {'Ts': 110, 'eta': 0.40, 'mu': 8.0},
         11: {'Ts': 100, 'eta': 0.50, 'mu': 3.0},
         10: {'Ts': 90,  'eta': 0.50, 'mu': 1.0},
         9:  {'Ts': 90,  'eta': 0.50, 'mu': 1.0}},
        {12: {'Ts': 410, 'eta': 0.40, 'mu': 7.8},
         11: {'Ts': 350, 'eta': 0.45, 'mu': 5.0},
         10: {'Ts': 310, 'eta': 0.50, 'mu': 1.0},
         9:  {'Ts': 280, 'eta': 0.55, 'mu': 2.0}},
        BETA_SLOW),
    # 空间高度 15m
    15: H(
        {15: {'Ts': 60, 'eta': 0.40, 'mu': 3.0},
         14: {'Ts': 50, 'eta': 0.45, 'mu': 1.5},
         13: {'Ts': 50, 'eta': 0.45, 'mu': 1.5},
         12: {'Ts': 50, 'eta': 0.45, 'mu': 1.5}},
        {15: {'Ts': 100, 'eta': 0.45, 'mu': 8.0},
         14: {'Ts': 90,  'eta': 0.50, 'mu': 4.0},
         13: {'Ts': 80,  'eta': 0.55, 'mu': 1.5},
         12: {'Ts': 80,  'eta': 0.55, 'mu': 1.5}},
        {15: {'Ts': 380, 'eta': 0.40, 'mu': 7.0},
         14: {'Ts': 330, 'eta': 0.50, 'mu': 2.0},
         13: {'Ts': 280, 'eta': 0.55, 'mu': 1.0},
         12: {'Ts': 280, 'eta': 0.55, 'mu': 1.0}},
        BETA_SLOW),
    # 空间高度 20m
    20: H(
        {20: {'Ts': 50, 'eta': 0.40, 'mu': 6.0},
         19: {'Ts': 45, 'eta': 0.40, 'mu': 4.0},
         18: {'Ts': 40, 'eta': 0.40, 'mu': 4.0},
         17: {'Ts': 40, 'eta': 0.40, 'mu': 4.0}},
        {20: {'Ts': 80, 'eta': 0.55, 'mu': 6.0},
         19: {'Ts': 70, 'eta': 0.60, 'mu': 4.0},
         18: {'Ts': 70, 'eta': 0.55, 'mu': 2.0},
         17: {'Ts': 70, 'eta': 0.55, 'mu': 2.0}},
        {20: {'Ts': 340, 'eta': 0.45, 'mu': 6.0},
         19: {'Ts': 310, 'eta': 0.45, 'mu': 3.0},
         18: {'Ts': 280, 'eta': 0.50, 'mu': 2.0},
         17: {'Ts': 280, 'eta': 0.50, 'mu': 2.0}},
        BETA_20),
}

for h, block in extra_6000.items():
    if h in data[6000]:
        raise RuntimeError('6000 m² 的 %dm 档已存在，请检查是否重复补录' % h)
    data[6000][h] = block

# ---------- 3. 生成模块 ----------
header = '''# -*- coding: utf-8 -*-
"""
CECS 200:2006 附录D 高大空间建筑火灾升温计算参数表（完整版）

由 build_appendix_d.py 自动生成，请勿手工编辑数据部分。

数据结构：
    APPENDIX_D[地面面积 m²][空间高度 m]['height'][测点高度 z m][功率类型]
        -> {'Ts': Tz(℃), 'eta': η, 'mu': μ}
    APPENDIX_D[地面面积 m²][空间高度 m]['beta'][功率类型][增长类型] -> β

关键说明：
  * 表头第三列是 z(m)，即测点距地面高度；不是水平距离 x。
  * 'Ts' 即规范式(6.2.2)中的 Tz：火源中心、高度 z 处的最高空气升温。
  * 规范式(6.2.2) 中 t 的单位是 s，β 的量级为 1/s；
    标准火灾曲线式(6.1.1) 中 t 的单位是 min。两者不可混用。
  * 每个 (面积, 空间高度) 只列出靠近顶棚的 3~4 个 z 档。
"""

AREAS = (500, 1000, 3000, 6000)
SPACE_HEIGHTS = (4, 6, 9, 12, 15, 20)
POWER_TYPES = ('small', 'medium', 'large')
GROWTH_RATES = ('slow', 'moderate', 'fast', 'ultra_fast')

POWER_CN = {'small': '小功率', 'medium': '中功率', 'large': '大功率'}
GROWTH_CN = {'slow': '慢速', 'moderate': '中速', 'fast': '快速', 'ultra_fast': '极快速'}

_ALIAS_POWER = {
    'small': 'small', '小功率': 'small', '小': 'small', 'S': 'small',
    'medium': 'medium', '中功率': 'medium', '中': 'medium', 'M': 'medium',
    'large': 'large', '大功率': 'large', '大': 'large', 'L': 'large',
}
_ALIAS_GROWTH = {
    'slow': 'slow', '慢速': 'slow', '慢': 'slow',
    'moderate': 'moderate', '中速': 'moderate', '中': 'moderate',
    'fast': 'fast', '快速': 'fast', '快': 'fast',
    'ultra_fast': 'ultra_fast', '极快速': 'ultra_fast', '极快': 'ultra_fast', '极速': 'ultra_fast',
}


def _nearest(options, value):
    return min(options, key=lambda o: abs(o - value))


def lookup(area, space_height, z, power_type='medium', growth_rate='fast'):
    """
    按 (地面面积, 空间高度, 测点高度 z, 火源功率, 火灾增长类型) 查附录D。

    参数:
        area: 地面面积 (m²)
        space_height: 空间高度 (m)
        z: 檩条（测点）距地面高度 (m)
        power_type: 'small'/'medium'/'large' 或中文
        growth_rate: 'slow'/'moderate'/'fast'/'ultra_fast' 或中文

    返回 dict:
        Tz, eta, mu, beta      —— 计算用参数
        area_used, height_used, z_used —— 实际取用的规范档位
        notes                 —— 取档说明与越界警告（应写入计算书）
    """
    pt = _ALIAS_POWER.get(power_type)
    gr = _ALIAS_GROWTH.get(growth_rate)
    if pt is None:
        raise ValueError('火源功率类型无效: %r，可选 %s' % (power_type, list(POWER_TYPES)))
    if gr is None:
        raise ValueError('火灾增长类型无效: %r，可选 %s' % (growth_rate, list(GROWTH_RATES)))

    notes = []
    a = _nearest(AREAS, area)
    h = _nearest(SPACE_HEIGHTS, space_height)
    if a != area:
        notes.append('地面面积 %.0f m² 非规范档位，按最接近取 %d m²' % (area, a))
    if h != space_height:
        notes.append('空间高度 %.1f m 非规范档位，按最接近取 %d m' % (space_height, h))

    block = APPENDIX_D[a][h]
    zs = sorted(block['height'].keys())
    z_used = _nearest(zs, z)
    if z < zs[0]:
        notes.append('测点高度 z=%.1f m 低于该档表格下限 %d m，按 %d m 取值（该处升温最高，偏保守）'
                     % (z, zs[0], z_used))
    elif z > zs[-1]:
        notes.append('测点高度 z=%.1f m 高于该档表格上限 %d m，按 %d m 取值'
                     % (z, zs[-1], z_used))
    elif z_used != z:
        notes.append('测点高度 z=%.1f m 非规范档位，按最接近取 %d m' % (z, z_used))

    rec = block['height'][z_used][pt]
    mu = rec.get('mu')
    if mu is None:
        notes.append('该档 η=1.00，水平衰减项恒为 1，μ 不参与计算（表中为 "—"）')

    return {
        'Tz': rec.get('Ts'),
        'eta': rec.get('eta'),
        'mu': mu,
        'beta': block['beta'][pt][gr],
        'area_used': a,
        'height_used': h,
        'z_used': z_used,
        'power_used': pt,
        'growth_used': gr,
        'notes': notes,
    }


APPENDIX_D = '''

body = pprint.pformat(data, width=116)

footer = '''


if __name__ == '__main__':
    # 完整性自检
    for a in AREAS:
        hs = sorted(APPENDIX_D[a].keys())
        assert hs == list(SPACE_HEIGHTS), '%d m² 档位不全: %s' % (a, hs)
        for h in hs:
            for pt in POWER_TYPES:
                for gr in GROWTH_RATES:
                    assert APPENDIX_D[a][h]['beta'][pt][gr] > 0
    print('附录D 完整性自检通过：4 档面积 x 6 档高度 x 3 种功率 x 4 种增长类型')
    r = lookup(6000, 12, 9, 'large', 'fast')
    print('示例 lookup(6000,12,9,large,fast) =', r)
'''

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(header + body + footer)

print('已生成 %s' % OUT)
print('面积档:', sorted(data.keys()))
for a in sorted(data):
    print('  %5d m² -> 空间高度 %s' % (a, sorted(data[a].keys())))
