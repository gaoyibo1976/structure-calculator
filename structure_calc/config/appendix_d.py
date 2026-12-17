# -*- coding: utf-8 -*-
"""
CECS 200:2006 附录D 高大空间建筑火灾升温计算参数表（完整版）

由旧版 build_appendix_d.py 自动生成，数据部分请勿手工编辑。
本文件是 CECS 200:2006 附录D 规范表的唯一数据源；查表计算供钢结构防火库共用。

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

from structure_calc.utils.interpolation import nearest_option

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
    a = nearest_option(AREAS, area)
    h = nearest_option(SPACE_HEIGHTS, space_height)
    if a != area:
        notes.append('地面面积 %.0f m² 非规范档位，按最接近取 %d m²' % (area, a))
    if h != space_height:
        notes.append('空间高度 %.1f m 非规范档位，按最接近取 %d m' % (space_height, h))

    block = APPENDIX_D[a][h]
    zs = sorted(block['height'].keys())
    z_used = nearest_option(zs, z)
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


APPENDIX_D = {500: {4: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                    'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                    'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
           'height': {2: {'large': {'Ts': 700, 'eta': 0.8, 'mu': 0.5},
                          'medium': {'Ts': 230, 'eta': 0.75, 'mu': 0.5},
                          'small': {'Ts': 140, 'eta': 0.7, 'mu': 0.8}},
                      3: {'large': {'Ts': 830, 'eta': 0.8, 'mu': 0.5},
                          'medium': {'Ts': 280, 'eta': 0.75, 'mu': 0.5},
                          'small': {'Ts': 145, 'eta': 0.85, 'mu': 0.5}},
                      4: {'large': {'Ts': 880, 'eta': 0.6, 'mu': 6.0},
                          'medium': {'Ts': 330, 'eta': 0.75, 'mu': 4.0},
                          'small': {'Ts': 180, 'eta': 0.6, 'mu': 6.0}}}},
       6: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                    'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                    'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
           'height': {3: {'large': {'Ts': 500, 'eta': 1.0, 'mu': 0.5},
                          'medium': {'Ts': 240, 'eta': 0.7, 'mu': 1.0},
                          'small': {'Ts': 130, 'eta': 0.8, 'mu': 1.0}},
                      4: {'large': {'Ts': 680, 'eta': 0.8, 'mu': 2.0},
                          'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                          'small': {'Ts': 130, 'eta': 0.8, 'mu': 1.0}},
                      5: {'large': {'Ts': 750, 'eta': 0.85, 'mu': 3.0},
                          'medium': {'Ts': 280, 'eta': 0.7, 'mu': 1.0},
                          'small': {'Ts': 140, 'eta': 0.8, 'mu': 1.0}},
                      6: {'large': {'Ts': 790, 'eta': 0.8, 'mu': 6.0},
                          'medium': {'Ts': 300, 'eta': 0.6, 'mu': 4.0},
                          'small': {'Ts': 170, 'eta': 0.6, 'mu': 5.0}}}},
       9: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                    'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                    'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
           'height': {6: {'large': {'Ts': 580, 'eta': 0.8, 'mu': 1.0},
                          'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                          'small': {'Ts': 120, 'eta': 0.85, 'mu': 1.0}},
                      7: {'large': {'Ts': 620, 'eta': 0.75, 'mu': 1.0},
                          'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                          'small': {'Ts': 120, 'eta': 0.85, 'mu': 1.0}},
                      8: {'large': {'Ts': 720, 'eta': 0.7, 'mu': 1.0},
                          'medium': {'Ts': 260, 'eta': 0.75, 'mu': 1.0},
                          'small': {'Ts': 130, 'eta': 0.8, 'mu': 1.0}},
                      9: {'large': {'Ts': 780, 'eta': 0.55, 'mu': 6.0},
                          'medium': {'Ts': 300, 'eta': 0.75, 'mu': 2.0},
                          'small': {'Ts': 160, 'eta': 0.65, 'mu': 5.0}}}},
       12: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {9: {'large': {'Ts': 660, 'eta': 0.8, 'mu': 0.5},
                           'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                           'small': {'Ts': 120, 'eta': 0.8, 'mu': 1.0}},
                       10: {'large': {'Ts': 680, 'eta': 0.8, 'mu': 1.0},
                            'medium': {'Ts': 240, 'eta': 0.75, 'mu': 1.0},
                            'small': {'Ts': 120, 'eta': 0.8, 'mu': 2.0}},
                       11: {'large': {'Ts': 730, 'eta': 0.8, 'mu': 1.0},
                            'medium': {'Ts': 260, 'eta': 0.75, 'mu': 1.0},
                            'small': {'Ts': 120, 'eta': 0.8, 'mu': 2.0}},
                       12: {'large': {'Ts': 780, 'eta': 0.6, 'mu': 6.0},
                            'medium': {'Ts': 300, 'eta': 0.75, 'mu': 2.0},
                            'small': {'Ts': 140, 'eta': 0.7, 'mu': 3.0}}}},
       15: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
            'height': {12: {'large': {'Ts': 680, 'eta': 0.75, 'mu': 1.0},
                            'medium': {'Ts': 230, 'eta': 0.7, 'mu': 1.0},
                            'small': {'Ts': 110, 'eta': 0.8, 'mu': 2.0}},
                       13: {'large': {'Ts': 700, 'eta': 0.75, 'mu': 1.0},
                            'medium': {'Ts': 230, 'eta': 0.7, 'mu': 1.0},
                            'small': {'Ts': 110, 'eta': 0.8, 'mu': 2.0}},
                       14: {'large': {'Ts': 740, 'eta': 0.75, 'mu': 0.5},
                            'medium': {'Ts': 230, 'eta': 0.75, 'mu': 1.0},
                            'small': {'Ts': 110, 'eta': 0.8, 'mu': 2.0}},
                       15: {'large': {'Ts': 780, 'eta': 0.7, 'mu': 6.0},
                            'medium': {'Ts': 280, 'eta': 0.7, 'mu': 1.0},
                            'small': {'Ts': 120, 'eta': 0.8, 'mu': 2.0}}}},
       20: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                     'small': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003}},
            'height': {17: {'large': {'Ts': 500, 'eta': 0.85, 'mu': 2.0},
                            'medium': {'Ts': 170, 'eta': 0.8, 'mu': 1.0},
                            'small': {'Ts': 90, 'eta': 0.85, 'mu': 8.0}},
                       18: {'large': {'Ts': 510, 'eta': 0.85, 'mu': 2.0},
                            'medium': {'Ts': 170, 'eta': 0.8, 'mu': 1.0},
                            'small': {'Ts': 90, 'eta': 0.85, 'mu': 8.0}},
                       19: {'large': {'Ts': 550, 'eta': 0.8, 'mu': 2.0},
                            'medium': {'Ts': 170, 'eta': 0.85, 'mu': 1.0},
                            'small': {'Ts': 90, 'eta': 0.85, 'mu': 8.0}},
                       20: {'large': {'Ts': 640, 'eta': 0.7, 'mu': 6.0},
                            'medium': {'Ts': 190, 'eta': 0.75, 'mu': 2.0},
                            'small': {'Ts': 90, 'eta': 0.85, 'mu': 8.0}}}}},
 1000: {4: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {2: {'large': {'Ts': 580, 'eta': 0.6, 'mu': 2.0},
                           'medium': {'Ts': 150, 'eta': 0.8, 'mu': 1.0},
                           'small': {'Ts': 110, 'eta': 0.55, 'mu': 1.0}},
                       3: {'large': {'Ts': 730, 'eta': 0.6, 'mu': 1.0},
                           'medium': {'Ts': 190, 'eta': 0.8, 'mu': 2.0},
                           'small': {'Ts': 130, 'eta': 0.6, 'mu': 1.0}},
                       4: {'large': {'Ts': 830, 'eta': 0.4, 'mu': 8.0},
                           'medium': {'Ts': 230, 'eta': 0.6, 'mu': 10.0},
                           'small': {'Ts': 180, 'eta': 0.4, 'mu': 5.0}}}},
        6: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {3: {'large': {'Ts': 400, 'eta': 0.85, 'mu': 2.0},
                           'medium': {'Ts': 110, 'eta': 1.0, 'mu': None},
                           'small': {'Ts': 100, 'eta': 0.6, 'mu': 0.8}},
                       4: {'large': {'Ts': 500, 'eta': 0.8, 'mu': 1.0},
                           'medium': {'Ts': 140, 'eta': 0.95, 'mu': 1.0},
                           'small': {'Ts': 100, 'eta': 0.6, 'mu': 0.8}},
                       5: {'large': {'Ts': 620, 'eta': 0.7, 'mu': 2.0},
                           'medium': {'Ts': 200, 'eta': 0.75, 'mu': 5.0},
                           'small': {'Ts': 100, 'eta': 0.65, 'mu': 1.0}},
                       6: {'large': {'Ts': 700, 'eta': 0.5, 'mu': 7.0},
                           'medium': {'Ts': 230, 'eta': 0.7, 'mu': 8.0},
                           'small': {'Ts': 130, 'eta': 0.5, 'mu': 0.35}}}},
        9: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {6: {'large': {'Ts': 440, 'eta': 0.85, 'mu': 2.0},
                           'medium': {'Ts': 140, 'eta': 0.9, 'mu': 2.0},
                           'small': {'Ts': 90, 'eta': 0.7, 'mu': 1.0}},
                       7: {'large': {'Ts': 500, 'eta': 0.8, 'mu': 2.0},
                           'medium': {'Ts': 160, 'eta': 0.85, 'mu': 2.0},
                           'small': {'Ts': 90, 'eta': 0.7, 'mu': 1.0}},
                       8: {'large': {'Ts': 580, 'eta': 0.7, 'mu': 4.0},
                           'medium': {'Ts': 190, 'eta': 0.8, 'mu': 2.0},
                           'small': {'Ts': 90, 'eta': 0.7, 'mu': 1.0}},
                       9: {'large': {'Ts': 680, 'eta': 0.6, 'mu': 8.0},
                           'medium': {'Ts': 230, 'eta': 0.6, 'mu': 8.0},
                           'small': {'Ts': 110, 'eta': 0.55, 'mu': 4.5}}}},
        12: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                      'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
             'height': {9: {'large': {'Ts': 460, 'eta': 0.8, 'mu': 1.0},
                            'medium': {'Ts': 170, 'eta': 0.8, 'mu': 1.0},
                            'small': {'Ts': 80, 'eta': 0.65, 'mu': 1.0}},
                        10: {'large': {'Ts': 480, 'eta': 0.8, 'mu': 1.0},
                             'medium': {'Ts': 170, 'eta': 0.8, 'mu': 1.0},
                             'small': {'Ts': 80, 'eta': 0.7, 'mu': 1.0}},
                        11: {'large': {'Ts': 550, 'eta': 0.7, 'mu': 2.0},
                             'medium': {'Ts': 180, 'eta': 0.8, 'mu': 1.0},
                             'small': {'Ts': 85, 'eta': 0.7, 'mu': 1.0}},
                        12: {'large': {'Ts': 630, 'eta': 0.6, 'mu': 8.0},
                             'medium': {'Ts': 210, 'eta': 0.65, 'mu': 7.0},
                             'small': {'Ts': 100, 'eta': 0.6, 'mu': 5.0}}}},
        15: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                      'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
             'height': {12: {'large': {'Ts': 480, 'eta': 0.8, 'mu': 1.0},
                             'medium': {'Ts': 140, 'eta': 0.8, 'mu': 2.0},
                             'small': {'Ts': 80, 'eta': 0.75, 'mu': 1.0}},
                        13: {'large': {'Ts': 480, 'eta': 0.8, 'mu': 1.0},
                             'medium': {'Ts': 150, 'eta': 0.8, 'mu': 0.5},
                             'small': {'Ts': 80, 'eta': 0.75, 'mu': 1.0}},
                        14: {'large': {'Ts': 550, 'eta': 0.7, 'mu': 2.0},
                             'medium': {'Ts': 160, 'eta': 0.75, 'mu': 1.0},
                             'small': {'Ts': 80, 'eta': 0.75, 'mu': 2.0}},
                        15: {'large': {'Ts': 610, 'eta': 0.6, 'mu': 6.0},
                             'medium': {'Ts': 170, 'eta': 0.75, 'mu': 3.0},
                             'small': {'Ts': 90, 'eta': 0.7, 'mu': 5.0}}}},
        20: {'beta': {'large': {'fast': 0.0015, 'moderate': 0.0006, 'slow': 0.0003, 'ultra_fast': 0.0018},
                      'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                      'small': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003}},
             'height': {17: {'large': {'Ts': 480, 'eta': 0.75, 'mu': 1.0},
                             'medium': {'Ts': 130, 'eta': 0.8, 'mu': 1.0},
                             'small': {'Ts': 70, 'eta': 0.8, 'mu': 1.0}},
                        18: {'large': {'Ts': 480, 'eta': 0.75, 'mu': 1.0},
                             'medium': {'Ts': 130, 'eta': 0.8, 'mu': 1.0},
                             'small': {'Ts': 70, 'eta': 0.8, 'mu': 1.0}},
                        19: {'large': {'Ts': 510, 'eta': 0.7, 'mu': 2.0},
                             'medium': {'Ts': 140, 'eta': 0.8, 'mu': 1.0},
                             'small': {'Ts': 70, 'eta': 0.8, 'mu': 1.0}},
                        20: {'large': {'Ts': 580, 'eta': 0.6, 'mu': 6.0},
                             'medium': {'Ts': 150, 'eta': 0.7, 'mu': 3.0},
                             'small': {'Ts': 80, 'eta': 0.7, 'mu': 4.0}}}}},
 3000: {4: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {2: {'large': {'Ts': 430, 'eta': 0.4, 'mu': 2.0},
                           'medium': {'Ts': 110, 'eta': 0.4, 'mu': 1.0},
                           'small': {'Ts': 90, 'eta': 0.35, 'mu': 1.0}},
                       3: {'large': {'Ts': 510, 'eta': 0.4, 'mu': 6.0},
                           'medium': {'Ts': 140, 'eta': 0.5, 'mu': 2.5},
                           'small': {'Ts': 110, 'eta': 0.4, 'mu': 2.0}},
                       4: {'large': {'Ts': 660, 'eta': 0.3, 'mu': 8.0},
                           'medium': {'Ts': 230, 'eta': 0.3, 'mu': 7.0},
                           'small': {'Ts': 150, 'eta': 0.3, 'mu': 6.0}}}},
        6: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {3: {'large': {'Ts': 300, 'eta': 0.55, 'mu': 2.0},
                           'medium': {'Ts': 100, 'eta': 0.55, 'mu': 1.0},
                           'small': {'Ts': 100, 'eta': 0.35, 'mu': 1.0}},
                       4: {'large': {'Ts': 400, 'eta': 0.5, 'mu': 1.0},
                           'medium': {'Ts': 110, 'eta': 0.6, 'mu': 0.8},
                           'small': {'Ts': 100, 'eta': 0.35, 'mu': 1.0}},
                       5: {'large': {'Ts': 580, 'eta': 0.4, 'mu': 2.5},
                           'medium': {'Ts': 140, 'eta': 0.55, 'mu': 3.0},
                           'small': {'Ts': 100, 'eta': 0.4, 'mu': 1.0}},
                       6: {'large': {'Ts': 630, 'eta': 0.35, 'mu': 6.0},
                           'medium': {'Ts': 180, 'eta': 0.45, 'mu': 5.0},
                           'small': {'Ts': 110, 'eta': 0.4, 'mu': 3.0}}}},
        9: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
            'height': {6: {'large': {'Ts': 330, 'eta': 0.65, 'mu': 2.0},
                           'medium': {'Ts': 110, 'eta': 0.7, 'mu': 1.0},
                           'small': {'Ts': 80, 'eta': 0.45, 'mu': 1.0}},
                       7: {'large': {'Ts': 380, 'eta': 0.6, 'mu': 1.5},
                           'medium': {'Ts': 110, 'eta': 0.7, 'mu': 1.0},
                           'small': {'Ts': 80, 'eta': 0.45, 'mu': 1.0}},
                       8: {'large': {'Ts': 450, 'eta': 0.55, 'mu': 3.0},
                           'medium': {'Ts': 130, 'eta': 0.6, 'mu': 3.0},
                           'small': {'Ts': 80, 'eta': 0.45, 'mu': 1.0}},
                       9: {'large': {'Ts': 530, 'eta': 0.5, 'mu': 4.0},
                           'medium': {'Ts': 140, 'eta': 0.6, 'mu': 6.0},
                           'small': {'Ts': 90, 'eta': 0.45, 'mu': 4.0}}}},
        12: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                      'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
             'height': {9: {'large': {'Ts': 390, 'eta': 0.6, 'mu': 1.5},
                            'medium': {'Ts': 110, 'eta': 0.65, 'mu': 1.0},
                            'small': {'Ts': 60, 'eta': 0.55, 'mu': 2.0}},
                        10: {'large': {'Ts': 380, 'eta': 0.6, 'mu': 1.5},
                             'medium': {'Ts': 110, 'eta': 0.65, 'mu': 1.0},
                             'small': {'Ts': 60, 'eta': 0.55, 'mu': 2.0}},
                        11: {'large': {'Ts': 460, 'eta': 0.55, 'mu': 2.0},
                             'medium': {'Ts': 130, 'eta': 0.6, 'mu': 3.0},
                             'small': {'Ts': 70, 'eta': 0.55, 'mu': 2.0}},
                        12: {'large': {'Ts': 480, 'eta': 0.5, 'mu': 6.0},
                             'medium': {'Ts': 140, 'eta': 0.6, 'mu': 4.0},
                             'small': {'Ts': 80, 'eta': 0.45, 'mu': 3.0}}}},
        15: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                      'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
             'height': {12: {'large': {'Ts': 360, 'eta': 0.6, 'mu': 2.0},
                             'medium': {'Ts': 100, 'eta': 0.65, 'mu': 1.0},
                             'small': {'Ts': 60, 'eta': 0.55, 'mu': 2.0}},
                        13: {'large': {'Ts': 360, 'eta': 0.6, 'mu': 2.0},
                             'medium': {'Ts': 100, 'eta': 0.65, 'mu': 1.0},
                             'small': {'Ts': 60, 'eta': 0.55, 'mu': 2.0}},
                        14: {'large': {'Ts': 400, 'eta': 0.6, 'mu': 2.5},
                             'medium': {'Ts': 110, 'eta': 0.65, 'mu': 1.0},
                             'small': {'Ts': 65, 'eta': 0.55, 'mu': 2.0}},
                        15: {'large': {'Ts': 450, 'eta': 0.55, 'mu': 4.0},
                             'medium': {'Ts': 130, 'eta': 0.55, 'mu': 3.0},
                             'small': {'Ts': 70, 'eta': 0.55, 'mu': 2.0}}}},
        20: {'beta': {'large': {'fast': 0.0015, 'moderate': 0.0006, 'slow': 0.0003, 'ultra_fast': 0.0018},
                      'medium': {'fast': 0.001, 'moderate': 0.0005, 'slow': 0.0002, 'ultra_fast': 0.002},
                      'small': {'fast': 0.001, 'moderate': 0.0006, 'slow': 0.0003, 'ultra_fast': 0.002}},
             'height': {17: {'large': {'Ts': 280, 'eta': 0.75, 'mu': 2.0},
                             'medium': {'Ts': 110, 'eta': 0.65, 'mu': 2.0},
                             'small': {'Ts': 55, 'eta': 0.55, 'mu': 1.0}},
                        18: {'large': {'Ts': 280, 'eta': 0.75, 'mu': 2.0},
                             'medium': {'Ts': 110, 'eta': 0.65, 'mu': 2.0},
                             'small': {'Ts': 55, 'eta': 0.55, 'mu': 1.0}},
                        19: {'large': {'Ts': 320, 'eta': 0.7, 'mu': 2.0},
                             'medium': {'Ts': 110, 'eta': 0.6, 'mu': 3.0},
                             'small': {'Ts': 55, 'eta': 0.55, 'mu': 1.0}},
                        20: {'large': {'Ts': 350, 'eta': 0.65, 'mu': 6.0},
                             'medium': {'Ts': 120, 'eta': 0.6, 'mu': 4.0},
                             'small': {'Ts': 60, 'eta': 0.6, 'mu': 3.0}}}}},
 6000: {4: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {2: {'large': {'Ts': 400, 'eta': 0.3, 'mu': 2.0},
                           'medium': {'Ts': 100, 'eta': 0.35, 'mu': 1.5},
                           'small': {'Ts': 100, 'eta': 0.25, 'mu': 2.0}},
                       3: {'large': {'Ts': 490, 'eta': 0.25, 'mu': 6.0},
                           'medium': {'Ts': 120, 'eta': 0.45, 'mu': 7.0},
                           'small': {'Ts': 100, 'eta': 0.25, 'mu': 2.0}},
                       4: {'large': {'Ts': 560, 'eta': 0.2, 'mu': 10.0},
                           'medium': {'Ts': 160, 'eta': 0.2, 'mu': 14.0},
                           'small': {'Ts': 140, 'eta': 0.15, 'mu': 7.0}}}},
        6: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {3: {'large': {'Ts': 260, 'eta': 0.4, 'mu': 2.0},
                           'medium': {'Ts': 70, 'eta': 0.5, 'mu': 1.0},
                           'small': {'Ts': 90, 'eta': 0.2, 'mu': 0.9}},
                       4: {'large': {'Ts': 360, 'eta': 0.35, 'mu': 1.0},
                           'medium': {'Ts': 90, 'eta': 0.4, 'mu': 1.0},
                           'small': {'Ts': 90, 'eta': 0.2, 'mu': 0.9}},
                       5: {'large': {'Ts': 490, 'eta': 0.28, 'mu': 4.0},
                           'medium': {'Ts': 110, 'eta': 0.4, 'mu': 5.0},
                           'small': {'Ts': 90, 'eta': 0.25, 'mu': 6.0}},
                       6: {'large': {'Ts': 540, 'eta': 0.26, 'mu': 7.0},
                           'medium': {'Ts': 140, 'eta': 0.3, 'mu': 8.0},
                           'small': {'Ts': 100, 'eta': 0.2, 'mu': 6.0}}}},
        9: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                     'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                     'small': {'fast': 0.004, 'moderate': 0.003, 'slow': 0.002, 'ultra_fast': 0.005}},
            'height': {6: {'large': {'Ts': 280, 'eta': 0.5, 'mu': 0.8},
                           'medium': {'Ts': 80, 'eta': 0.5, 'mu': 1.0},
                           'small': {'Ts': 70, 'eta': 0.3, 'mu': 3.0}},
                       7: {'large': {'Ts': 310, 'eta': 0.45, 'mu': 1.0},
                           'medium': {'Ts': 90, 'eta': 0.5, 'mu': 1.0},
                           'small': {'Ts': 70, 'eta': 0.3, 'mu': 3.0}},
                       8: {'large': {'Ts': 400, 'eta': 0.36, 'mu': 6.0},
                           'medium': {'Ts': 100, 'eta': 0.5, 'mu': 3.0},
                           'small': {'Ts': 70, 'eta': 0.3, 'mu': 3.0}},
                       9: {'large': {'Ts': 480, 'eta': 0.3, 'mu': 7.0},
                           'medium': {'Ts': 120, 'eta': 0.4, 'mu': 6.0},
                           'small': {'Ts': 80, 'eta': 0.4, 'mu': 7.0}}}},
        12: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                      'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
             'height': {9: {'large': {'Ts': 280, 'eta': 0.55, 'mu': 2.0},
                            'medium': {'Ts': 90, 'eta': 0.5, 'mu': 1.0},
                            'small': {'Ts': 60, 'eta': 0.35, 'mu': 4.0}},
                        10: {'large': {'Ts': 310, 'eta': 0.5, 'mu': 1.0},
                             'medium': {'Ts': 90, 'eta': 0.5, 'mu': 1.0},
                             'small': {'Ts': 60, 'eta': 0.35, 'mu': 4.0}},
                        11: {'large': {'Ts': 350, 'eta': 0.45, 'mu': 5.0},
                             'medium': {'Ts': 100, 'eta': 0.5, 'mu': 3.0},
                             'small': {'Ts': 60, 'eta': 0.35, 'mu': 4.0}},
                        12: {'large': {'Ts': 410, 'eta': 0.4, 'mu': 7.8},
                             'medium': {'Ts': 110, 'eta': 0.4, 'mu': 8.0},
                             'small': {'Ts': 70, 'eta': 0.3, 'mu': 5.0}}}},
        15: {'beta': {'large': {'fast': 0.0018, 'moderate': 0.0008, 'slow': 0.0004, 'ultra_fast': 0.002},
                      'medium': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004},
                      'small': {'fast': 0.003, 'moderate': 0.002, 'slow': 0.001, 'ultra_fast': 0.004}},
             'height': {12: {'large': {'Ts': 280, 'eta': 0.55, 'mu': 1.0},
                             'medium': {'Ts': 80, 'eta': 0.55, 'mu': 1.5},
                             'small': {'Ts': 50, 'eta': 0.45, 'mu': 1.5}},
                        13: {'large': {'Ts': 280, 'eta': 0.55, 'mu': 1.0},
                             'medium': {'Ts': 80, 'eta': 0.55, 'mu': 1.5},
                             'small': {'Ts': 50, 'eta': 0.45, 'mu': 1.5}},
                        14: {'large': {'Ts': 330, 'eta': 0.5, 'mu': 2.0},
                             'medium': {'Ts': 90, 'eta': 0.5, 'mu': 4.0},
                             'small': {'Ts': 50, 'eta': 0.45, 'mu': 1.5}},
                        15: {'large': {'Ts': 380, 'eta': 0.4, 'mu': 7.0},
                             'medium': {'Ts': 100, 'eta': 0.45, 'mu': 8.0},
                             'small': {'Ts': 60, 'eta': 0.4, 'mu': 3.0}}}},
        20: {'beta': {'large': {'fast': 0.0015, 'moderate': 0.0005, 'slow': 0.0003, 'ultra_fast': 0.0018},
                      'medium': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003},
                      'small': {'fast': 0.002, 'moderate': 0.001, 'slow': 0.0005, 'ultra_fast': 0.003}},
             'height': {17: {'large': {'Ts': 280, 'eta': 0.5, 'mu': 2.0},
                             'medium': {'Ts': 70, 'eta': 0.55, 'mu': 2.0},
                             'small': {'Ts': 40, 'eta': 0.4, 'mu': 4.0}},
                        18: {'large': {'Ts': 280, 'eta': 0.5, 'mu': 2.0},
                             'medium': {'Ts': 70, 'eta': 0.55, 'mu': 2.0},
                             'small': {'Ts': 40, 'eta': 0.4, 'mu': 4.0}},
                        19: {'large': {'Ts': 310, 'eta': 0.45, 'mu': 3.0},
                             'medium': {'Ts': 70, 'eta': 0.6, 'mu': 4.0},
                             'small': {'Ts': 45, 'eta': 0.4, 'mu': 4.0}},
                        20: {'large': {'Ts': 340, 'eta': 0.45, 'mu': 6.0},
                             'medium': {'Ts': 80, 'eta': 0.55, 'mu': 6.0},
                             'small': {'Ts': 50, 'eta': 0.4, 'mu': 6.0}}}}}}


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
