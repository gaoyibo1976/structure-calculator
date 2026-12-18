# -*- coding: utf-8 -*-
"""
钢梁（焊接 H 型钢）耐火验算程序 —— 本地网页界面后端

运行：
    python gui_beam.py                默认端口 8766，自动打开浏览器
    python gui_beam.py --port 9000    指定端口
    python gui_beam.py --no-browser   不自动打开浏览器

接口：
    GET  /api/meta      选项、默认参数
    POST /api/calc      验算，返回指标/曲线图/温度时程/计算书
    POST /api/export    把计算书、曲线图、结果JSON、参数文件写入 output/

依赖：上级目录 runtime/python.exe（含 numpy/matplotlib）或装齐的 Python 3.7+；
      计算内核在 steel.core.fire.beam，同目录 beam_report 负责报告与绘图。
"""
import argparse
import base64
import copy
import io
import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
# 直接作为脚本运行时，把项目根目录和本目录加入导入路径；核心位于 steel.core。
_ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (_ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

UI_DIR = os.path.join(HERE, 'ui')
OUT_DIR = os.path.join(HERE, 'output')
PLOT_LOCK = threading.Lock()

import steel.core.fire.beam as bc              # noqa: E402
from beam_report import format_report         # noqa: E402



def _get_plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    return plt


# ==================== 元数据 ====================
def build_meta():
    from steel.core.fire import appendix_d as ad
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
        'grades': [{'value': g + suffix, 'label': g + suffix}
                   for g in bc.GRADES for suffix in ('', 'B')][:12],
        'fire_types': [
            {'value': 'fiber', 'label': '纤维类火灾（GB51249 6.1.1，标准升温曲线）'},
            {'value': 'hydrocarbon', 'label': '烃类火灾（GB51249 6.1.1-2）'},
        ],
        'steel_types': [
            {'value': 'structural', 'label': '结构钢（表7.2.1）'},
            {'value': 'fire_resistant', 'label': '耐火钢（表7.2.1）'},
        ],
        'exposures': [
            {'value': 'three', 'label': '三面受火（上翼缘与屋面围护接触，不参与受火）'},
            {'value': 'four', 'label': '四面受火（全截面暴露）'},
        ],
        'contour_formulas': bc.CONTOUR_FORMULAS,
        'box_formulas': bc.BOX_FORMULAS,
        'fv_modes': [
            {'value': 'three', 'label': '三面受火 ' + bc.CONTOUR_FORMULAS['three']},
            {'value': 'four', 'label': '四面受火 ' + bc.CONTOUR_FORMULAS['four']},
            {'value': 'exact', 'label': '按受火面的截面轮廓（兼容旧算例）'},
            {'value': 'box', 'label': '盒式包覆（按受火面）'},
            {'value': 'override', 'label': '自定义 F/V 数值'},
        ],
        'lateral_modes': [
            {'value': 'restrained', 'label': '有可靠侧向支承（φb=1.0，可不验算整体稳定）'},
            {'value': 'braced', 'label': '按侧向支承点间距 l1 计算 φb（GB50017 附录C）'},
            {'value': 'manual', 'label': '人工指定 φb'},
        ],
        'load_positions': [
            {'value': 'uniform_top', 'label': '均布荷载作用于上翼缘'},
            {'value': 'uniform_bottom', 'label': '均布荷载作用于下翼缘'},
            {'value': 'point_top', 'label': '集中荷载作用于上翼缘'},
            {'value': 'point_bottom', 'label': '集中荷载作用于下翼缘'},
        ],
        'protection_kinds': [
            {'value': 'none', 'label': '无防火保护（裸钢）'},
            {'value': 'expanding', 'label': '膨胀型涂料（给定 Ri，α=1/Ri）'},
            {'value': 'non_expanding', 'label': '非膨胀型涂料/防火板（给定 di、λi）'},
            {'value': 'non_light', 'label': '非轻质保护层（考虑蓄热修正）'},
            {'value': 'alpha', 'label': '直接给定综合传热系数 α'},
            {'value': 'design_expanding', 'label': '设计膨胀型涂料（按耐火极限反算 Ri）'},
            {'value': 'design_non_expanding', 'label': '设计非膨胀型保护层（反算厚度 di）'},
        ],
        'default': copy.deepcopy(bc.DEFAULT_CASE),
        'notes': {
            'fv': '截面形状系数 F/V 按 GB51249 条文说明表9/表11 取值；三面受火用于上翼缘被屋面板遮挡的屋面梁。',
            'exposure': '上翼缘不参与受火以围护在火灾中保持完好为前提；屋面板变形脱落后应按四面受火复核。',
            'load': '火灾下按 3.2.2 偶然组合：qf = γ0T·[γG·(gk+自重)+ψf·qk]；恒载不含自重时请勾选"另计自重"。',
            'protection': '保护层设计先用式7.2.8 求初值，再按 6.2.2 增量法试算校核，以增量法为准。',
            'large_space': '高大空间曲线用于高度≥6m、面积≥500m² 的空间，作为标准曲线的对比参考。',
        },
    }


# ==================== 参数整理 ====================
def _f(v, default=0.0):
    if v is None or v == '':
        return default
    return float(v)


def build_case(payload):
    """由表单 payload 构造 verify_beam 所需的 case dict。"""
    p = payload or {}
    c = copy.deepcopy(bc.DEFAULT_CASE)

    if p.get('name'):
        c['name'] = str(p['name'])

    sec = p.get('section') or {}
    c['section'] = {
        'h': _f(sec.get('h'), 400.0), 'b': _f(sec.get('b'), 200.0),
        'tw': _f(sec.get('tw'), 8.0), 'tf': _f(sec.get('tf'), 8.0),
    }
    if p.get('grade'):
        c['grade'] = str(p['grade'])
    c['span_m'] = _f(p.get('span_m'), 11.4)
    c['exposure'] = p.get('exposure') or 'three'
    c['fv_mode'] = p.get('fv_mode') or c['exposure']
    if p.get('fv_override') not in (None, ''):
        c['fv_override'] = _f(p['fv_override'])
    c['epsilon'] = p.get('epsilon') or 'auto'
    c['steel_type'] = p.get('steel_type') or 'structural'
    c['fire_type'] = p.get('fire_type') or 'fiber'
    c['fire_rating_min'] = _f(p.get('fire_rating_min'), 90.0)
    c['dt'] = _f(p.get('dt'), 5.0) or 5.0
    c['gamma_x'] = p.get('gamma_x') or 'auto'
    c['net_factor'] = _f(p.get('net_factor'), 1.0) or 1.0

    lat = p.get('lateral') or {}
    mode = lat.get('mode') or 'restrained'
    c['lateral'] = {'mode': mode}
    if mode == 'braced':
        c['lateral']['l1_m'] = _f(lat.get('l1_m'), c['span_m'])
        c['lateral']['load'] = lat.get('load') or 'uniform_top'
        if lat.get('beta_b') not in (None, ''):
            c['lateral']['beta_b'] = _f(lat['beta_b'])
    elif mode == 'manual':
        c['lateral']['phi_b'] = _f(lat.get('phi_b'), 1.0)

    ld = p.get('loads') or {}
    c['loads'] = {
        'dead': _f(ld.get('dead')), 'live': _f(ld.get('live')),
        'wind': _f(ld.get('wind')),
        'self_weight': bool(ld.get('self_weight', True)),
        'gamma_0T': _f(ld.get('gamma_0T'), 1.0) or 1.0,
        'gamma_G_fire': _f(ld.get('gamma_G_fire'), 1.0) or 1.0,
        'psi_f': _f(ld.get('psi_f'), 0.5),
        'psi_w': _f(ld.get('psi_w'), 0.4),
        'gamma_G': _f(ld.get('gamma_G'), 1.3) or 1.3,
        'gamma_Q': _f(ld.get('gamma_Q'), 1.5) or 1.5,
    }

    pr = p.get('protection')
    if not pr or pr.get('kind') in (None, '', 'none'):
        c['protection'] = None
    else:
        kind = pr['kind']
        if kind == 'expanding':
            c['protection'] = {'kind': 'expanding', 'Ri': _f(pr.get('Ri'), 0.1) or 0.1}
        elif kind == 'non_expanding':
            c['protection'] = {'kind': 'non_expanding',
                               'di': _f(pr.get('di_mm'), 20.0) / 1000.0,
                               'lam_i': _f(pr.get('lam_i'), 0.1) or 0.1}
        elif kind == 'non_light':
            c['protection'] = {'kind': 'non_light',
                               'di': _f(pr.get('di_mm'), 20.0) / 1000.0,
                               'lam_i': _f(pr.get('lam_i'), 0.1) or 0.1,
                               'rho_i': _f(pr.get('rho_i'), 400.0) or 400.0,
                               'c_i': _f(pr.get('c_i'), 1000.0) or 1000.0}
        elif kind == 'alpha':
            c['protection'] = {'kind': 'alpha', 'alpha': _f(pr.get('alpha'), 5.0) or 5.0}
        elif kind == 'design_expanding':
            c['protection'] = {'kind': 'design_expanding'}
        elif kind == 'design_non_expanding':
            c['protection'] = {'kind': 'design_non_expanding',
                               'lambda_i': _f(pr.get('lambda_i'), 0.1) or 0.1,
                               'round_mm': _f(pr.get('round_mm'), 1.0) or 1.0}
        else:
            raise ValueError('未知防火保护类型：%r' % kind)

    ls = p.get('large_space')
    if ls and ls.get('enabled'):
        area = _f(ls.get('area'), 3000.0) or 3000.0
        height = _f(ls.get('space_height'), 12.0) or 12.0
        z = _f(ls.get('z'), 9.0)
        c['large_space'] = {
            'area': area, 'space_height': height, 'z': z,
            'power_type': ls.get('power_type') or 'medium',
            'growth_rate': ls.get('growth_rate') or 'fast',
            'x': _f(ls.get('x'), 0.0), 'b': _f(ls.get('b'), 0.0),
        }
    else:
        c['large_space'] = None
    return c


# ==================== 绘图 ====================
def plot_b64(res):
    plt = _get_plt()
    curves = res['curves']
    names = [n for n in ('standard', 'large_space') if n in curves]
    rating = float(res['input']['fire_rating_min'])
    colors = {'standard': '#c0392b', 'large_space': '#2980b9'}
    cn = {'standard': '标准火灾', 'large_space': '高大空间火灾'}

    with PLOT_LOCK:
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), facecolor='white')
        ax = axes[0]
        for n in names:
            ax.plot(curves[n]['t_min'], curves[n]['Tg'], color=colors[n], lw=2, label=cn[n])
        ax.set_title('火灾空气升温曲线')
        ax.set_xlabel('时间 (min)')
        ax.set_ylabel('空气温度 (℃)')
        ax.grid(alpha=0.35)
        ax.legend(fontsize=10)
        ax.set_xlim(0, rating)

        ax = axes[1]
        for n in names:
            ax.plot(curves[n]['t_min'], curves[n]['Ts'], color=colors[n], lw=2,
                    label='构件温度·' + cn[n])
        ax.axhline(res['Td'], color='#27ae60', ls='--', lw=1.8,
                   label='临界温度 Td = %.1f ℃' % res['Td'])
        ax.axvline(rating, color='#7f8c8d', ls=':', lw=1.5,
                   label='耐火极限 %.0f min' % rating)
        ax.set_title('钢梁温度与临界温度')
        ax.set_xlabel('时间 (min)')
        ax.set_ylabel('构件温度 (℃)')
        ax.grid(alpha=0.35)
        ax.legend(fontsize=9, loc='lower right')
        ax.set_xlim(0, rating)
        ymax = max([res['Td'] * 1.2] + [curves[n]['Tm'] * 1.08 for n in names] + [100])
        ax.set_ylim(0, ymax)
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
        if not c:
            return None
        return {
            'Tg_max': c['Tg_max'], 'Tm': c['Tm'],
            'eta_at_Tm': c['eta_at_Tm'], 'fT_at_Tm': c['fT_at_Tm'],
            't_strength': c.get('t_strength'), 't_stability': c.get('t_stability'),
            't_capacity': c.get('t_capacity'), 't_critical': c.get('t_critical'),
            'pass_capacity': c.get('pass_capacity'), 'pass_critical': c.get('pass_critical'),
            'pass_strength': c.get('pass_strength'), 'pass_stability': c.get('pass_stability'),
            'stability_applicable': c.get('stability_applicable', True),
            'phi_bT_at_Tm': c.get('phi_bT_at_Tm'),
            'approx_Tm_623': c.get('approx_Tm_623'), 'pass': c['pass'],
        }

    return {
        'name': i.get('name'),
        'section_label': sec.get('label'),
        'grade': mat['grade'], 'f': mat['f'], 'fy': mat['fy'], 'fv': mat['fv'],
        'A': sec['A'], 'Ix': sec['Ix'], 'Iy': sec['Iy'], 'Wx': sec['Wx'],
        'F_V': res['F_V'], 'F_V_mode': res['F_V_mode'],
        'F_V_options': res['F_V_options'],
        'epsilon': res['epsilon'], 'epsilon_source': res['epsilon_source'],
        'gamma_x': res['gamma_x'], 'gamma_x_note': res['gamma_x_note'],
        'phi_b': res['phi_b'], 'phi_b_raw': res.get('phi_b_raw'), 'phi_b_info': res['phi_b_info'],
        'M_fire': res['M_fire'], 'V_fire': res['V_fire'],
        'R': res['R'], 'R_prime': res['R_prime'],
        'Td': res['Td'], 'Td_strength': res['Td_strength'],
        'Td_stability': res['Td_stability'], 'Td_note': res['Td_note'],
        'normal': res['normal'],
        'protection': res['protection'], 'design': res['design'], 'alpha': res['alpha'],
        'fire_type': res['fire_type'], 'dt': res['dt'],
        'fire_rating_min': i['fire_rating_min'],
        'overall_pass': res['overall_pass'], 'overall_Tm': res['overall_Tm'],
        'appendix_d': ap,
        'standard': one(res['curves'].get('standard')),
        'large_space': one(res['curves'].get('large_space')),
    }


def time_table(res):
    s = res['curves']['standard']
    g = res['curves'].get('large_space')
    rating = float(res['input']['fire_rating_min'])
    rows, target = [], 0.0
    while target <= rating + 1e-6:
        k = min(range(len(s['t_min'])), key=lambda j: abs(s['t_min'][j] - target))
        row = [s['t_min'][k], s['Tg'][k], s['Ts'][k]]
        if g:
            kg = min(range(len(g['t_min'])), key=lambda j: abs(g['t_min'][j] - target))
            row += [g['Tg'][kg], g['Ts'][kg]]
        rows.append(row)
        target += 10.0
    return rows


def do_calc(payload):
    from steel.core.fire.beam import verify_beam
    case = build_case(payload)
    res = verify_beam(case)
    return {
        'ok': True,
        'case': case,
        'summary': summarize(res),
        'time_table': time_table(res),
        'chart': plot_b64(res),
        'report': format_report(res),
    }


def do_export(payload):
    from steel.core.fire.beam import verify_beam
    case = build_case(payload.get('case') or payload)
    res = verify_beam(case)
    report = format_report(res)
    os.makedirs(OUT_DIR, exist_ok=True)

    p1 = os.path.join(OUT_DIR, '计算书.txt')
    with open(p1, 'w', encoding='utf-8') as f:
        f.write(report)

    png = plot_b64(res).split(',', 1)[1]
    p2 = os.path.join(OUT_DIR, '升温曲线.png')
    with open(p2, 'wb') as f:
        f.write(base64.b64decode(png))

    p3 = os.path.join(OUT_DIR, 'case_beam.json')
    with open(p3, 'w', encoding='utf-8') as f:
        json.dump(case, f, ensure_ascii=False, indent=2)

    p4 = os.path.join(OUT_DIR, 'result.json')
    with open(p4, 'w', encoding='utf-8') as f:
        json.dump({'case': case, 'summary': summarize(res),
                   'time_table': time_table(res)}, f, ensure_ascii=False, indent=2)

    return {'ok': True, 'files': [os.path.basename(p) for p in (p1, p2, p3, p4)],
            'dir': OUT_DIR}


# ==================== HTTP 服务 ====================
class ThreadedServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = 'BeamFire/1.0'

    def log_message(self, fmt, *args):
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
        return json.loads(self.rfile.read(n).decode('utf-8'))

    def _static(self, rel, ctype):
        path = os.path.normpath(os.path.join(HERE, rel))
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
                return self._static(os.path.join('ui', 'index.html'), 'text/html; charset=utf-8')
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
        p = unquote(urlparse(self.path).path)
        try:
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
    ap = argparse.ArgumentParser(description='钢梁耐火验算网页界面')
    ap.add_argument('--port', type=int, default=8766)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args()

    if not os.path.isfile(os.path.join(UI_DIR, 'index.html')):
        print('缺少界面文件：%s' % os.path.join(UI_DIR, 'index.html'))
        return 1

    port = pick_port(args.port)
    url = 'http://127.0.0.1:%d/' % port
    httpd = ThreadedServer(('127.0.0.1', port), Handler)
    print('=' * 62)
    print('钢梁耐火验算 · 网页界面已启动')
    print('  地址：%s' % url)
    print('  内核：Python %s + GB51249 / GB50017' % sys.version.split()[0])
    print('  停止：按 Ctrl+C')
    print('=' * 62, flush=True)

    if not args.no_browser:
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
