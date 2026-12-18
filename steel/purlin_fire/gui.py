# -*- coding: utf-8 -*-
"""
檩条耐火验算 —— 本地网页界面（零第三方 Web 依赖）

启动（绿色包：双击 start_ui.bat，无需安装任何软件）：
    python gui.py                             自动打开浏览器
    python gui.py --port 8765 --no-browser    不弹浏览器，供外部预览

运行环境：随包 runtime/python.exe（Python 3.7，含 numpy / scipy /
    matplotlib / sectionproperties），或任意装齐依赖的 Python 3.7/3.8。
    整个文件夹拷到别的电脑即可运行，路径无关。

接口：
    GET  /                  界面页面
    GET  /api/meta          附录D可用档位、下拉选项、默认参数
    POST /api/calc          验算，返回结论/指标/曲线图/计算书
    POST /api/pkpm          上传 PKPM 檩条计算书（原始字节），解析并回填参数
    POST /api/export        把计算书、曲线图、结果JSON、参数文件写入 output/
    GET  /output/<file>     读取已导出的文件

后端直接调用 verify.verify_purlin 与 verify.format_report，
与命令行 main.py 使用同一套计算内核，数值完全一致。
"""
from __future__ import print_function

import argparse
import base64
import copy
import io
import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import unquote, urlparse

# 注意：matplotlib / verify / main 一律延迟到真正用到时再导入。
# 它们合计导入约 1.4 s（matplotlib 后端 0.26 s + sectionproperties 链 1.1 s），
# 若在此处顶层导入，界面要等 1.5 s 才监听端口。改为懒加载后
# 服务约 0.2 s 起来、页面秒开，代价是首次点「验算」多约 0.2 s。

import appendix_d as ad                       # 纯数据表，导入仅数毫秒
HERE = os.path.dirname(os.path.abspath(__file__))
UI_DIR = os.path.join(HERE, 'ui')
OUT_DIR = os.path.join(HERE, 'output')

_PLT = None


def _get_plt():
    """首次绘图时才加载 matplotlib（Agg 后端，不弹窗），并设置中文字体。"""
    global _PLT
    if _PLT is None:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        _PLT = plt
    return _PLT


PLOT_LOCK = threading.Lock()               # pyplot 非线程安全，绘图串行化

# 最近一次导入的 PKPM 计算书成果（R 折算明细 + 截面特性）。
# 前端只回填若干个标量，若它没把这两项带回来，这里按工况一致性补上，
# 保证计算书里始终能写出完整的折算过程，而不是"外部给定"。
_LAST_IMPORT = {}
_IMPORT_KEY = ('h', 'b', 'a', 't', 'span_m', 'slope_deg', 'brace_count', 'q_kN_m')


def _import_matches(case):
    """当前算例是否仍对应最近导入的那份 PKPM 计算书。"""
    key = _LAST_IMPORT.get('key')
    if not key:
        return False
    for k in _IMPORT_KEY:
        if abs(float(case.get(k) or 0.0) - float(key.get(k) or 0.0)) > 1e-9:
            return False
    return True


def _default_case():
    """默认算例（延迟导入，避免为了一个 dict 拖入整个计算内核）。"""
    if __package__:
        from .main import DEFAULT_CASE
    else:  # 直接执行 gui.py
        from main import DEFAULT_CASE
    return DEFAULT_CASE


def _warmup():
    """
    后台预热计算内核。

    界面本身不依赖 verify / sectionproperties（懒加载），所以服务能在
    0.2 s 内起来、页面秒开；代价是首次点「验算」要现场加载约 1.2 s。
    这里在启动后立刻于后台线程把这条链走一遍（加载 + 算一个默认截面），
    等用户看完页面点按钮时已经就绪，体感为"点开即算"。
    预热失败不抛出：真正的错误留给请求处理，那里会给出可读的原因。
    """
    try:
        from steel_bridge import purlin_section
        purlin_section(200, 70, 20, 2.5)     # 触发 sectionproperties 加载，约 0.2 s
        from verify import verify_purlin     # noqa: F401
    except Exception:
        pass

ALLOWED_KEYS = (
    'h', 'b', 'a', 't', 'grade', 'fv_mode', 'fv_override',
    'r_ratio', 'r_out', 'R_override', 'R_source', 'R_detail', 'sec_pkpm',
    'span_m', 'q_kN_m', 'slope_deg', 'brace_count', 'N_axial',
    'fire_rating_min', 'steel_type', 'fire_type', 'epsilon',
    'protection', 'dt', 'large_space',
)

# 参数中文名，用于报错信息
LABEL = {
    'h': '截面高度 h', 'b': '翼缘宽度 b', 'a': '卷边宽度 a', 't': '壁厚 t',
    'span_m': '跨度', 'q_kN_m': '线荷载 q', 'slope_deg': '屋面坡度',
    'brace_count': '拉条数量', 'N_axial': '轴力 N',
    'fire_rating_min': '耐火极限', 'epsilon': '综合辐射率 ε', 'dt': '时间步长 Δt',
    'r_ratio': '圆角半径比 r/t', 'r_out': '圆角半径 r', 'R_override': '荷载比 R',
}

R_SOURCES = ('self', 'pkpm', 'manual')
MAX_OUT_BYTES = 8 * 1024 * 1024        # 单个计算书上限 8 MB


# ==================== 元数据 ====================
def build_meta():
    z_map = {}
    for area, d in ad.APPENDIX_D.items():
        z_map[str(area)] = {}
        for height, block in d.items():
            z_map[str(area)][str(height)] = sorted(block['height'].keys())

    return {
        'areas': list(ad.AREAS),
        'heights': list(ad.SPACE_HEIGHTS),
        'z_by_area_height': z_map,
        'powers': [{'value': k, 'label': ad.POWER_CN[k]} for k in ad.POWER_TYPES],
        'growths': [{'value': k, 'label': ad.GROWTH_CN[k]} for k in ad.GROWTH_RATES],
        'grades': ['Q235', 'Q345', 'Q355', 'Q390', 'Q420', 'Q460'],
        'fire_types': [
            {'value': 'fiber', 'label': '纤维类火灾（GB51249 6.1.1，ISO 834）'},
            {'value': 'hydrocarbon', 'label': '烃类火灾（GB51249 6.1.1-2）'},
        ],
        'steel_types': [
            {'value': 'structural', 'label': '结构钢（表7.2.1）'},
            {'value': 'fire_resistant', 'label': '耐火钢（表7.2.1）'},
        ],
        'fv_modes': [
            {'value': 'code4', 'label': 'code4 表9 四面受火+卷边（默认，规范口径）'},
            {'value': 'code4_plain', 'label': 'code4_plain 表9/附录E 原式 (2h+4b-2t)/A'},
            {'value': 'code3', 'label': 'code3 表9 三面受火（上翼缘有屋面板遮挡）'},
            {'value': 'box', 'label': 'box 盒式防火板包覆的 Fi/V = 2(h+b)/A'},
            {'value': 'double', 'label': 'double 全展开两面 ≈ 2/t（欧标简化式）'},
            {'value': 'single', 'label': 'single 仅单面 ≈ 1/t（不适用于裸钢）'},
            {'value': 'lib', 'label': 'lib 用户既有库旧口径（无规范依据，偏不安全）'},
            {'value': 'override', 'label': '自定义数值 F/V'},
        ],
        'r_ratios': [
            {'value': 3.0, 'label': '3.0t（默认，GB/T 50018-2025 表D.1.4 / PKPM 口径）'},
            {'value': 2.5, 'label': '2.5t（JG/T 380-2012 表A5 产品口径）'},
            {'value': 2.0, 'label': '2.0t（小规格冷弯型材下限）'},
            {'value': 1.5, 'label': '1.5t（产品下限，仅供比对）'},
        ],
        'protection_kinds': [
            {'value': 'none', 'label': '无保护（裸钢）'},
            {'value': 'expanding', 'label': '膨胀型涂料（式6.2.2-3，α=1/Ri）'},
            {'value': 'non_expanding', 'label': '非膨胀型涂料/板（式6.2.2-4，α=λi/di）'},
            {'value': 'non_light', 'label': '非轻质保护层（式6.2.2-2）'},
            {'value': 'alpha', 'label': '直接给定综合传热系数 α'},
        ],
        'default': copy.deepcopy(_default_case()),
        'notes': {
            'appendix_d': '附录D 适用于高度 ≥6m、面积 ≥500m² 的高大空间；'
                          '第三列为测点距地面高度 z(m)，非水平距离 x。',
            'time_unit': '标准火灾曲线 t 用 min；高大空间曲线 t 用 s（β 为 1/s）。',
            'fv': 'GB51249 6.2.1 条文说明表9 / CECS200 附录E：C 型卷边槽钢属开口薄壁截面，'
                  '钢板两面均受火，四面受火 F/V=(2h+4b-2t)/A，三面受火 (2h+3b-2t)/A；'
                  '欧标等壁厚开口截面各面受火 Am/V=2/t。默认 code4 已按此核定。'
                  '上翼缘被屋面板可靠遮挡可选 code3；防火板盒式包覆应选 box（Fi/V=2(h+b)/A）。'
                  '旧 lib 口径无规范依据、偏不安全，仅供复现旧结果。',
            'radius': '转角外圆弧半径 r=r_ratio·t，默认 3.0t：GB/T 50018-2025 表 D.1.4 '
                      '（C80×40×15×2.0、C200×70×20×2.5 均吻合 0.15% 内）与 PKPM 檩条库'
                      '同此口径。JG/T 380-2012 表 A5 产品表列值按 2.5t，如需复现选 2.5t。'
                      '对 F/V 影响约 0.6%，升温约 1~2 ℃。',
        },
    }


# ==================== 参数整理与校验 ====================
def _num(case, key, default=None):
    v = case.get(key, default)
    if v is None or v == '':
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        raise ValueError('%s 必须是数值，当前为 %r' % (LABEL.get(key, key), v))


def build_case(payload):
    """前端参数 -> verify_purlin 关键字字典；做完整校验，避免把脏数据送进内核。"""
    if not isinstance(payload, dict):
        raise ValueError('请求参数必须是 JSON 对象')

    case = copy.deepcopy(_default_case())
    for k in ALLOWED_KEYS:
        if k in payload:
            case[k] = payload[k]

    for k in ('h', 'b', 'a', 't', 'span_m', 'q_kN_m', 'slope_deg',
              'N_axial', 'fire_rating_min', 'epsilon', 'dt'):
        case[k] = _num(case, k)

    # 正值约束
    for k in ('h', 'b', 't', 'span_m', 'fire_rating_min', 'dt'):
        if case[k] <= 0:
            raise ValueError('%s 必须大于 0（当前 %g）' % (LABEL[k], case[k]))
    for k in ('a', 'q_kN_m', 'slope_deg', 'N_axial', 'epsilon'):
        if case[k] < 0:
            raise ValueError('%s 不能为负（当前 %g）' % (LABEL[k], case[k]))
    if case['dt'] > 5.0:
        raise ValueError('时间步长 Δt 必须 ≤ 5 s（GB51249 6.2.1），当前 %g s' % case['dt'])
    if not 0.0 < case['epsilon'] <= 1.0:
        raise ValueError('综合辐射率 ε 应在 (0, 1] 区间，当前 %g' % case['epsilon'])
    if not 0.0 <= case['slope_deg'] < 90.0:
        raise ValueError('屋面坡度应在 [0°, 90°) 区间，当前 %g°' % case['slope_deg'])

    try:
        case['brace_count'] = int(case['brace_count'])
    except (TypeError, ValueError):
        raise ValueError('拉条数量必须是整数')
    if case['brace_count'] not in (0, 1, 2, 3, 4):
        raise ValueError('拉条数量仅支持 0~4 道（PKPM 檩条计算上限为 4 道）')

    # 荷载比 R 取值方式：self（毛截面自算）/ pkpm（借有效截面）/ manual
    src = case.get('R_source') or 'self'
    if src not in R_SOURCES:
        raise ValueError('荷载比 R 取值方式无效：%r' % src)
    case['R_source'] = src
    if src == 'self':
        case['R_override'] = None
    else:
        r = _num(case, 'R_override')
        if r is None:
            raise ValueError('荷载比 R 取值方式为「借用 PKPM」或「手工指定」时，'
                             '必须给出 R 数值（请先导入 PKPM 计算书）')
        if not 0.0 < r <= 5.0:
            raise ValueError('荷载比 R 应在 (0, 5] 区间（当前 %g）' % r)
        case['R_override'] = r

    if case['grade'] not in build_meta()['grades']:
        raise ValueError('钢材牌号无效：%r' % case['grade'])
    if case['fire_type'] not in ('fiber', 'hydrocarbon'):
        raise ValueError('标准火灾类型无效：%r' % case['fire_type'])
    if case['steel_type'] not in ('structural', 'fire_resistant'):
        raise ValueError('钢材类型无效：%r' % case['steel_type'])

    # F/V 口径
    if case['fv_mode'] == 'override':
        if isinstance(case.get('fv_override'), bool):
            raise ValueError('自定义 F/V 必须给出大于 0 的数值 (m⁻¹)')
        case['fv_override'] = _num(case, 'fv_override')
        if case['fv_override'] is None or not 0 < case['fv_override'] < float('inf'):
            raise ValueError('自定义 F/V 必须给出大于 0 的数值 (m⁻¹)')
    else:
        if case['fv_mode'] not in ('code4', 'code4_plain', 'code3', 'box',
                                   'double', 'single', 'lib'):
            raise ValueError('F/V 口径无效：%r' % case['fv_mode'])
        case['fv_override'] = None

    # 转角外圆弧半径：r_ratio（相对壁厚）默认 3.0；可另给 r_out (mm) 直接指定
    rr = _num(case, 'r_ratio')
    if rr is None:
        rr = 3.0
    if not 0.0 <= rr <= 6.0:
        raise ValueError('圆角半径比 r/t 应在 0~6 之间（当前 %g）' % rr)
    case['r_ratio'] = rr
    ro = _num(case, 'r_out')
    if ro is not None:
        if ro <= 0 or ro >= min(case['b'], case['a']):
            raise ValueError('直接给定的圆角半径 r 必须大于 0 且小于翼缘宽 b、卷边宽 a'
                             '（当前 %g mm）' % ro)
    case['r_out'] = ro

    # 防火保护
    prot = case.get('protection')
    if prot in (None, '', {'kind': 'none'}):
        case['protection'] = None
    else:
        if not isinstance(prot, dict):
            raise ValueError('防火保护参数格式错误')
        need = {
            'expanding': ('Ri',),
            'non_expanding': ('di', 'lam_i'),
            'non_light': ('di', 'lam_i', 'rho_i', 'c_i'),
            'alpha': ('alpha',),
        }
        kind = prot.get('kind')
        if kind not in need:
            raise ValueError('防火保护类型无效：%r' % kind)
        for k in need[kind]:
            v = _num(prot, k)
            if v is None or v <= 0:
                raise ValueError('防火保护参数 %s 必须给出大于 0 的数值' % k)
            prot[k] = v
        case['protection'] = prot

    # 高大空间场景
    ls = case.get('large_space')
    if not isinstance(ls, dict):
        raise ValueError('缺少高大空间场景参数')
    for k in ('area', 'space_height', 'z', 'x', 'b'):
        ls[k] = _num(ls, k)
        if ls[k] is None:
            raise ValueError('高大空间参数 %s 缺失' % k)
    if ls['area'] <= 0 or ls['space_height'] <= 0:
        raise ValueError('地面面积与空间高度必须大于 0')
    if ls['z'] < 0 or ls['x'] < 0 or ls['b'] < 0:
        raise ValueError('测点高度 z、水平距离 x、火源半宽 b 不能为负')
    if ls['power_type'] not in ad.POWER_TYPES:
        raise ValueError('火源功率类型无效：%r' % ls['power_type'])
    if ls['growth_rate'] not in ad.GROWTH_RATES:
        raise ValueError('火灾增长类型无效：%r' % ls['growth_rate'])
    case['large_space'] = ls

    # R 折算明细与 PKPM 截面特性：前端可能只回填标量，这里按工况一致性补齐
    if case.get('R_source') == 'pkpm' and _import_matches(case):
        if not case.get('R_detail'):
            case['R_detail'] = _LAST_IMPORT.get('detail')
        if not case.get('sec_pkpm'):
            case['sec_pkpm'] = _LAST_IMPORT.get('sec_pkpm')

    return case


# ==================== 绘图 ====================
def plot_b64(res):
    plt = _get_plt()
    s = res['curves']['standard']
    g = res['curves']['large_space']
    Td = res['Td']
    rating = res['input']['fire_rating_min']

    with PLOT_LOCK:
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), facecolor='white')
        ax = axes[0]
        ax.plot(s['t_min'], s['Tg'], color='#c0392b', lw=2, label='标准火灾 (ISO 834)')
        ax.plot(g['t_min'], g['Tg'], color='#2980b9', lw=2, label='高大空间火灾 (CECS 200)')
        ax.set_title('火灾空气升温曲线', fontsize=13)
        ax.set_xlabel('时间 (min)')
        ax.set_ylabel('空气温度 (℃)')
        ax.grid(alpha=0.35)
        ax.legend(fontsize=10)
        ax.set_xlim(0, rating)
        ax.set_ylim(0, max(1000, s['Tg_max'] * 1.1))

        ax = axes[1]
        ax.plot(s['t_min'], s['Ts'], color='#c0392b', lw=2, label='构件温度·标准火灾')
        ax.plot(g['t_min'], g['Ts'], color='#2980b9', lw=2, label='构件温度·高大空间')
        ax.axhline(Td, color='#27ae60', ls='--', lw=1.8, label='临界温度 Td = %.1f ℃' % Td)
        ax.axvline(rating, color='#7f8c8d', ls=':', lw=1.5,
                   label='耐火极限 %.0f min' % rating)
        ax.set_title('钢构件温度与临界温度', fontsize=13)
        ax.set_xlabel('时间 (min)')
        ax.set_ylabel('构件温度 (℃)')
        ax.grid(alpha=0.35)
        ax.legend(fontsize=9, loc='lower right')
        ax.set_xlim(0, rating)
        ax.set_ylim(0, max(Td * 1.35, s['Tm'] * 1.08))

        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=150, facecolor='white')
        plt.close(fig)

    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


# ==================== 结果整理 ====================
def summarize(res):
    i, sec, mat = res['input'], res['section'], res['material']
    ap = res['appendix_d']

    def one(c):
        return {
            'Tg_max': c['Tg_max'], 'Tm': c['Tm'],
            'eta_at_Tm': c['eta_at_Tm'], 'fT_at_Tm': c['fT_at_Tm'],
            't_capacity': c['t_capacity'], 't_critical': c['t_critical'],
            'pass_capacity': c['pass_capacity'], 'pass_critical': c['pass_critical'],
            'pass': c['pass'],
        }

    return {
        'section_label': 'C%.0f×%.0f×%.0f×%.1f' % (i['h'], i['b'], i['a'], i['t']),
        'grade': i['grade'], 'f': mat['f'], 'fy': mat['fy'],
        'A': sec['A'], 'Ix': sec['Ix'], 'Wx': min(sec['Wx1'], sec['Wx2']),
        'r_ratio': sec['r_ratio'], 'r_out': sec['r_out'],
        'F_V': sec['F_V'], 'F_V_mode': sec['F_V_mode'],
        'F_V_options': sec['F_V_options'],
        'Mx_kNm': res['moments']['Mx_kNm'], 'My_kNm': res['moments']['My_kNm'],
        'sigma_max': (None if i.get('R_override') is not None else res['sigma_max']),
        'sigma_check': res['sigma_check'],
        'R': res['R'],
        'R_self': (None if i.get('R_override') is not None
                   else res['sigma_max'] / mat['f']),
        'R_source': i.get('R_source') or 'self',
        'Td': res['Td'],
        'Td_strength': res.get('Td_strength'),
        'Td_stability': res.get('Td_stability'),
        'R_breakdown': res.get('R_breakdown') or {},
        'R_note': res['R_note'], 'fire_rating_min': i['fire_rating_min'],
        'appendix_d': {
            'Tz': ap['Tz'], 'eta': ap['eta'], 'mu': ap['mu'], 'beta': ap['beta'],
            'area_used': ap['area_used'], 'height_used': ap['height_used'],
            'z_used': ap['z_used'], 'power_used': ap['power_used'],
            'growth_used': ap['growth_used'],
        },
        'notes': ap['notes'],
        'standard': one(res['curves']['standard']),
        'large_space': one(res['curves']['large_space']),
    }


def time_table(res):
    s = res['curves']['standard']
    g = res['curves']['large_space']
    rating = res['input']['fire_rating_min']
    rows, target = [], 0.0
    while target <= rating + 1e-6:
        k = min(range(len(s['t_min'])), key=lambda j: abs(s['t_min'][j] - target))
        rows.append([s['t_min'][k], s['Tg'][k], s['Ts'][k], g['Tg'][k], g['Ts'][k]])
        target += 10.0
    return rows


def do_calc(payload):
    from verify import verify_purlin, format_report
    case = build_case(payload)
    res = verify_purlin(**case)
    return {
        'ok': True,
        'case': case,
        'summary': summarize(res),
        'time_table': time_table(res),
        'chart': plot_b64(res),
        'report': format_report(res),
    }


def do_export(payload):
    """重新计算一次并写入 output/，保证导出内容与当前参数一致。"""
    from verify import verify_purlin, format_report
    case = build_case(payload.get('case') or payload)
    res = verify_purlin(**case)
    report = format_report(res)
    os.makedirs(OUT_DIR, exist_ok=True)

    p1 = os.path.join(OUT_DIR, '计算书.txt')
    with open(p1, 'w', encoding='utf-8') as f:
        f.write(report)

    png = plot_b64(res).split(',', 1)[1]
    p2 = os.path.join(OUT_DIR, '升温曲线.png')
    with open(p2, 'wb') as f:
        f.write(base64.b64decode(png))

    p3 = os.path.join(OUT_DIR, 'case.json')
    with open(p3, 'w', encoding='utf-8') as f:
        json.dump(case, f, ensure_ascii=False, indent=2)

    p4 = os.path.join(OUT_DIR, 'result.json')
    with open(p4, 'w', encoding='utf-8') as f:
        json.dump({'case': case, 'summary': summarize(res),
                   'time_table': time_table(res)},
                  f, ensure_ascii=False, indent=2)

    return {'ok': True, 'files': [os.path.basename(p) for p in (p1, p2, p3, p4)],
            'dir': OUT_DIR}


# ==================== PKPM 计算书导入 ====================
def do_pkpm(raw, filename=''):
    """
    接收 PKPM 简支檩条计算书（原始字节，GBK），解析后返回：
      parsed —— 供界面展示的解析摘要（含截面对照、常温校验、R 折算）
      case   —— 可直接回填表单的参数表（键名同 ALLOWED_KEYS）
    前端只做展示与回填，不做二次解析，保证与命令行完全一致。
    """
    import pkpm_import as pk

    if not raw:
        raise ValueError('未收到文件内容')
    if len(raw) > MAX_OUT_BYTES:
        raise ValueError('文件过大（%.1f MB），上限 %.0f MB'
                         % (len(raw) / 1048576.0, MAX_OUT_BYTES / 1048576.0))

    txt = pk.decode_bytes(raw)
    if '檩条' not in txt:
        raise ValueError('这不像是 PKPM 檩条计算书（未找到"檩条"字样）。'
                         '请确认是「简支檩条设计」输出的 .OUT 文件。')

    d = pk.parse_text(txt, filename or '（上传文件）')
    if not all(d.get(k) for k in ('h', 'b', 'c', 't')):
        raise ValueError('未能识别截面尺寸 h / b / c / t。'
                         '目前仅支持 PKPM「简支檩条」的卷边槽形（C 型）计算书。')
    if not d.get('span_m'):
        raise ValueError('未能识别檩条跨度，请确认计算书完整。')

    cmp_ = pk.compare_section(d)
    ratio = pk.load_ratio(d)
    sm = pk.summary_dict(d, cmp_, ratio)
    case = pk.gui_payload(d, ratio=ratio)

    # 牌号不在界面下拉表内时回退，并在警告中说明
    warnings = []
    grades = build_meta()['grades']
    if case.get('grade') not in grades:
        warnings.append('钢材牌号 %r 不在本程序内置表中，已按 Q235 取用，请人工核对。'
                        % case.get('grade'))
        case['grade'] = 'Q235'
        sm['grade'] = 'Q235'

    if not sm['normal']['pass']:
        warnings.append('常温验算不通过（见下方逐条）。常温都不合格的构件，'
                        '防火结论不成立，应先解决常温选型。')
    if sm['load_ratio']['R_A'] is None:
        warnings.append('计算书未给出可用于折算的常温应力，R 由规范式主算给出，'
                        '旧折算链缺失，结果请人工核对。')
    if sm['load_ratio'].get('R_prime') is None:
        warnings.append('计算书未给出整体稳定系数 φb，无法计算稳定荷载比 R′；'
                        '临界温度仅按表7.2.1 取用，整体稳定未纳入判定。')
    if sm.get('section_error'):
        warnings.append('截面特性复核未完成：%s' % sm['section_error'])

    # 记住本次导入成果，供后续 /api/calc 补全 R 折算明细与 PKPM 截面
    _LAST_IMPORT.clear()
    _LAST_IMPORT.update({
        'detail': ratio.get('detail'),
        'sec_pkpm': d.get('sec_pkpm'),
        'key': dict((k, case.get(k)) for k in _IMPORT_KEY),
    })

    return {'ok': True, 'file': os.path.basename(filename or ''),
            'parsed': sm, 'case': case, 'warnings': warnings}


# ==================== HTTP 服务 ====================
class ThreadedServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = 'PurlinFire/1.0'

    def log_message(self, fmt, *args):
        # 只记录非 2xx，避免后台刷屏
        try:
            code = args[1] if len(args) > 1 else ''
        except Exception:
            code = ''
        if not str(code).startswith('2'):
            sys.stderr.write('%s - %s\n' % (self.address_string(), fmt % args))

    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8')

    def _read_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0:
            return {}
        raw = self.rfile.read(n).decode('utf-8')
        return json.loads(raw)

    def _static(self, rel, ctype):
        path = os.path.normpath(os.path.join(HERE, rel))
        # 目录穿越防护
        if not (path == HERE or path.startswith(HERE + os.sep)):
            return self._send(403, 'Forbidden', 'text/plain; charset=utf-8')
        if not os.path.isfile(path):
            return self._send(404, 'Not Found', 'text/plain; charset=utf-8')
        with open(path, 'rb') as f:
            self._send(200, f.read(), ctype)

    def do_OPTIONS(self):
        self._send(204, b'', 'text/plain; charset=utf-8')

    def do_GET(self):
        p = unquote(urlparse(self.path).path)
        try:
            if p in ('/', '/index.html'):
                return self._static(os.path.join('ui', 'index.html'),
                                    'text/html; charset=utf-8')
            if p == '/api/meta':
                return self._json(build_meta())
            if p.startswith('/output/'):
                name = os.path.basename(p)
                if not name or name in ('.', '..'):
                    return self._send(404, 'Not Found', 'text/plain; charset=utf-8')
                ctype = 'image/png' if name.lower().endswith('.png') else 'text/plain; charset=utf-8'
                return self._static(os.path.join('output', name), ctype)
            return self._send(404, 'Not Found: %s' % p, 'text/plain; charset=utf-8')
        except Exception as exc:
            return self._json({'ok': False, 'error': '服务端错误：%s' % exc}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        p = unquote(u.path)
        try:
            if p == '/api/pkpm':
                n = int(self.headers.get('Content-Length') or 0)
                if n <= 0:
                    raise ValueError('未收到文件内容')
                if n > MAX_OUT_BYTES:
                    raise ValueError('文件过大（%.1f MB），上限 %.0f MB'
                                     % (n / 1048576.0, MAX_OUT_BYTES / 1048576.0))
                raw = self.rfile.read(n)
                name = ''
                for seg in (u.query or '').split('&'):
                    if seg.startswith('name='):
                        name = unquote(seg[5:])
                return self._json(do_pkpm(raw, name))
            payload = self._read_json()
            if p == '/api/calc':
                return self._json(do_calc(payload))
            if p == '/api/export':
                return self._json(do_export(payload))
            return self._json({'ok': False, 'error': '未知接口：%s' % p}, 404)
        except ValueError as exc:
            return self._json({'ok': False, 'error': str(exc)}, 400)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            return self._json({'ok': False, 'error': '计算失败：%s: %s' %
                               (type(exc).__name__, exc)}, 500)


def pick_port(start):
    import socket
    port = start
    for _ in range(30):
        s = socket.socket()
        try:
            s.bind(('127.0.0.1', port))
            return port
        except OSError:
            port += 1
        finally:
            s.close()
    raise RuntimeError('端口 %d~%d 均被占用' % (start, start + 29))


def main():
    ap = argparse.ArgumentParser(description='檩条耐火验算网页界面')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args()

    if not os.path.isfile(os.path.join(UI_DIR, 'index.html')):
        print('缺少界面文件：%s' % os.path.join(UI_DIR, 'index.html'))
        return 1

    port = pick_port(args.port)
    url = 'http://127.0.0.1:%d/' % port
    httpd = ThreadedServer(('127.0.0.1', port), Handler)
    print('=' * 62)
    print('檩条耐火验算 · 网页界面已启动')
    print('  地址：%s' % url)
    print('  内核：Python %s  +  vendor/steel（随包携带，无需安装）'
          % sys.version.split()[0])
    print('  停止：按 Ctrl+C')
    print('=' * 62, flush=True)

    # 服务已就绪，立即起后台预热线程（不阻塞、与浏览器打开并行）
    threading.Thread(target=_warmup, daemon=True).start()

    if not args.no_browser:
        # 服务在构造 ThreadedServer 时就已 bind+listen，无需等 serve_forever，
        # 0.3 s 足以让浏览器拿到页面（原来 0.8 s 白等）。
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n已停止。')
    finally:
        httpd.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
