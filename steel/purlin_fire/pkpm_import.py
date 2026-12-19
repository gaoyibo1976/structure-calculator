# -*- coding: utf-8 -*-
"""
PKPM 简支檩条计算书（*.OUT）解析器  ——  防火验算接力接口

用途：把 PKPM "简支檩条设计" 输出的 LT.OUT 解析成结构化数据，
      自动填充本程序的防火验算输入，并交叉校核截面特性。

用法：
    python pkpm_import.py <LT.OUT>            # 打印解析结果 + 截面特性对比
    python pkpm_import.py <LT.OUT> --json out.json
    python pkpm_import.py <LT.OUT> --fire     # 直接接力跑防火验算

约定：
    PKPM 的 b = 翼缘宽（本文 b）、h = 腹板高（本文 h）、
    c = 卷边宽（本文 a）、t = 板厚。
"""
import sys, os, re, json, io
import math

# 统一 stdout 为 UTF-8（Windows cmd 下 GBK 无法输出 ² ⁻¹ ℃）
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- 基础工具
def decode_bytes(raw):
    """PKPM OUT 为 GBK 编码；逐级回退。界面直接上传的字节流走这里。"""
    for enc in ('gbk', 'gb18030', 'utf-8'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('gbk', errors='replace')


def _read_text(path):
    return decode_bytes(open(path, 'rb').read())


def _num(s):
    if s is None:
        return None
    s = s.strip().replace(' ', '')
    try:
        return float(s)
    except ValueError:
        return None


def _f(pattern, text, default=None, cast=_num, group=1):
    m = re.search(pattern, text)
    if not m:
        return default
    if cast is None:
        return m.group(group).strip()
    v = cast(m.group(group))
    return default if v is None else v


# ---------------------------------------------------------------- 主解析
COMBO_HDR = re.compile(r'\|\s*([0-9][^|]*?组合)\s*\|')


def parse_pkpm_out(path):
    return parse_text(_read_text(path), os.path.abspath(path))


def parse_text(txt, source=''):
    d = {'source': source}

    # ---- 设计依据 / 规范
    d['codes'] = re.findall(r'^\s{4,}(\S.*?\(GB[^)]*\))', txt, re.M)
    d['design_code'] = _f(r'(?m)设计规范[:：][ \t]*(.+?)[ \t]*$', txt, '', cast=None)

    # ---- 几何与布置
    d['slope_deg'] = _f(r'屋面坡度\(度\):\s*([-\d.]+)', txt)
    d['span_m'] = _f(r'檩条跨度\s*\(m\):\s*([\d.]+)', txt)
    d['spacing_m'] = _f(r'檩条间距\s*\(m\):\s*([\d.]+)', txt)
    # 净截面系数：GB51249 7.2.4/7.2.5-1 用净截面模量 Wn；PKPM 给 1.000 时 Wn = W
    d['net_section_factor'] = _f(r'净截面系数:\s*([\d.]+)', txt, 1.0)
    # 缺项不等于明确给出零轴力。
    d['max_axial_kN'] = _f(r'最大轴力设计值为\s*\([Kk][Nn]\)\s*[:：]\s*N\s*=\s*([-+\d.]+)', txt)

    # ---- 截面
    d['section_name'] = _f(r'檩条形式[:：]\s*(.+?)\s{2,}', txt, '', cast=None)
    if not d['section_name']:
        d['section_name'] = _f(r'檩条形式[:：]\s*(.+?)\s*$', txt, '', cast=None)
    m = re.search(r'檩条形式[:：]\s*(.+?)\s*$', txt, re.M)
    d['section_full'] = m.group(1) if m else d['section_name']
    d['section_type'] = (d['section_full'].split(d.get('section_name') or '')[-1]
                         if d.get('section_name') and d['section_full'].startswith(d['section_name'])
                         else '')
    d['b'] = _f(r'b\s*=\s*([\d.]+)', txt)
    d['h'] = _f(r'h\s*=\s*([\d.]+)', txt)
    d['c'] = _f(r'c\s*=\s*([\d.]+)', txt)   # 卷边，对应本文 a
    d['t'] = _f(r't\s*=\s*([\d.]+)', txt)

    # ---- 截面特性（PKPM 毛截面）
    d['sec_pkpm'] = {
        'A':  _f(r'A\s*=\s*([\d.Ee+-]+)', txt),
        'Ix': _f(r'Ix\s*=\s*([\d.Ee+-]+)', txt),
        'Iy': _f(r'Iy\s*=\s*([\d.Ee+-]+)', txt),
        'It': _f(r'It\s*=\s*([\d.Ee+-]+)', txt),
        'Iw': _f(r'Iw\s*=\s*([\d.Ee+-]+)', txt),
        'Wx1': _f(r'Wx1\s*=\s*([\d.Ee+-]+)', txt),
        'Wx2': _f(r'Wx2\s*=\s*([\d.Ee+-]+)', txt),
        'Wy1': _f(r'Wy1\s*=\s*([\d.Ee+-]+)', txt),
        'Wy2': _f(r'Wy2\s*=\s*([\d.Ee+-]+)', txt),
    }
    # PKPM 单位：A(m2) I(m4) W(m3) -> 转 mm
    sp = d['sec_pkpm']
    for k in ('A',):
        if sp[k]:
            sp[k] *= 1e6
    for k in ('Ix', 'Iy', 'It', 'Iw'):
        if sp[k]:
            sp[k] *= 1e12
    for k in ('Wx1', 'Wx2', 'Wy1', 'Wy2'):
        if sp[k]:
            sp[k] *= 1e9

    # ---- 构造要求提示
    d['warnings'] = re.findall(r'([^\n]{4,60}?(?:不满足要求!|不满足!)\s*\*+)', txt)

    # ---- 材料
    d['grade'] = _f(r'钢材钢号[：:]\s*(\S+)', txt, '', cast=None)
    d['fy'] = _f(r'屈服强度\s*fy=\s*([\d.]+)', txt)
    d['f'] = _f(r'强度设计值 f=\s*([\d.]+)', txt)
    d['f_cold'] = _f(r"考虑冷弯效应强度 f'=\s*([\d.]+)", txt)

    # ---- 拉条
    d['brace_text'] = _f(r'拉条设置:\s*(\S+)', txt, '', cast=None)
    # PKPM 原文形如「设置一道拉条」「设置两道拉条」「不设拉条」，
    # 注意「设(.)道」匹配不到「设置一道」（中间隔了"置一"两字），须按中文数字取。
    _CN_NUM = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5}
    _mb = re.search(r'设(?:置)?\s*([一二两三四五0-9]+)\s*道', d['brace_text'] or '')
    if _mb:
        _v = _mb.group(1)
        d['brace_count'] = _CN_NUM.get(_v) if _v in _CN_NUM else int(_v)
    else:
        d['brace_count'] = 0          # 「不设拉条」或未出现该行
    d['brace_effect'] = _f(r'拉条作用:\s*(\S+)', txt, '', cast=None)

    # ---- 荷载标准值 (kN/m2)
    d['loads'] = {
        'dead':  _f(r'屋面自重标准值\(kN/m2\):\s*([-\d.]+)', txt),
        'live':  _f(r'活\s*荷载标准值\(kN/m2\):\s*([-\d.]+)', txt),
        'snow':  _f(r'雪\s*荷载标准值\(kN/m2\):\s*([-\d.]+)', txt),
        'dust':  _f(r'积灰荷载标准值\(kN/m2\):\s*([-\d.]+)', txt),
        'maint': _f(r'检修荷载标准值\s*\(kN\):\s*([-\d.]+)', txt),
    }

    # ---- 风
    d['wind'] = {
        'w0':      _f(r'基本风压:\s*([\d.]+)', txt),
        'adjust':  _f(r'风压调整系数:\s*([\d.]+)', txt),
        'muz':     _f(r'风荷载高度变化系数:\s*([\d.]+)', txt),
        'mu_s_neg': _f(r'风荷载系数\(风吸力\):\s*([-\d.]+)', txt),
        'mu_s_pos': _f(r'风荷载系数\(风压力\):\s*([-\d.]+)', txt),
        'wk_neg':  _f(r'风荷载标准值\(风吸力\)\(kN/m2\):\s*([-\d.]+)', txt),
        'wk_pos':  _f(r'风荷载标准值\(风压力\)\(kN/m2\):\s*([-\d.]+)', txt),
    }

    # ---- 组合块
    d['combos'] = _parse_combos(txt)
    return d


def _parse_combos(txt):
    """按 '| 1.3恒载+…组合 |' 分块，抽取每块的 Mx/My/σ/τ/稳定/挠度。"""
    hits = list(COMBO_HDR.finditer(txt))
    stages = [(m.start(), m.group(1)) for m in re.finditer(r'(使用阶段|施工阶段)', txt)]
    out = []
    for n, m in enumerate(hits):
        end = hits[n + 1].start() if n + 1 < len(hits) else len(txt)
        blk = txt[m.start():end]
        head = m.group(1).strip()
        stage = '使用阶段'
        for pos, name in stages:      # 标题之前最后一个阶段标记决定归属
            if pos < m.start():
                stage = name
        item = {'name': head, 'text': blk, 'stage': stage}
        item['Mx'] = _f(r'Mx\s*=\s*([-\d.]+)', blk)
        item['My'] = _f(r'My\s*=\s*([-\d.]+)', blk)
        item['Mx_par'] = _f(r"Mx'\s*=\s*([-\d.]+)", blk)
        item['Vy'] = _f(r"Vy[yw]?'?\s*=\s*([-\d.]+)", blk)
        item['sigma'] = _f(r'σ[a-z]*\s*=\s*([-\d.]+)', blk)
        item['tau'] = _f(r'τ[a-z]*\s*=\s*([-\d.]+)', blk)
        item['phi_b'] = _f(r'φb\s*=\s*([-\d.]+)', blk)
        item['fstab'] = _f(r'fstab\w*\s*=\s*([-\d.]+)', blk)
        item['deflection'] = _f(r'v\s*=\s*([-\d.]+)', blk)
        item['def_limit'] = _f(r'v\s*=\s*[-\d.]+\s*>\s*([\d.]+)', blk)
        # PKPM 在板件未发生局部屈曲时输出「全截面有效。」——这是判定
        # 火灾工况能否沿用毛截面（而非常温有效截面 Wex）的关键锚点。
        item['full_effective'] = bool(re.search(r'(?:^|[\s。；，:：])全截面有效(?=[。；，、\s.!！]|$)', blk))
        item['Wex1'] = _f(r'Wex1\s*=\s*([\d.Ee+-]+)', blk)
        if item['Wex1']:
            item['Wex1'] *= 1e9           # m³ -> mm³
        item['ok'] = ('不满足' not in blk)
        out.append(item)
    return out


# ---------------------------------------------------------------- 截面特性对比
def compare_section(d):
    """用本地算法复核 PKPM 毛截面特性。"""
    try:
        import steel_bridge as sb
    except Exception as e:
        return {'error': 'import steel_bridge failed: %s' % e}
    if not all(d.get(k) for k in ('h', 'b', 'c', 't')):
        return {'error': '截面尺寸不全'}
    # 默认口径 r=3.0t（GB/T 50018-2025 表D.1.4，与 PKPM 一致）；对照行标 r=2.5t
    sec = sb.purlin_section(d['h'], d['b'], d['c'], d['t'], r_ratio=3.0)
    sec25 = sb.purlin_section(d['h'], d['b'], d['c'], d['t'], r_ratio=2.5)
    pk = d['sec_pkpm']
    rows = []
    for k, label, unit in (('A', 'A', 'mm²'), ('Ix', 'Ix', 'mm⁴'),
                           ('Iy', 'Iy', 'mm⁴'), ('Wx1', 'Wx1', 'mm³')):
        a, b, c25 = pk.get(k), sec.get(k), sec25.get(k)
        if a and b:
            rows.append({'item': label, 'unit': unit, 'pkpm': a, 'ours': b,
                         'diff_pct': (b - a) / a * 100.0,
                         'ours_25t': c25, 'diff_25t': (c25 - a) / a * 100.0, 'note': ''})
    # Wy1/Wy2 标号常与 PKPM 相反（C 型两侧抵抗矩不同），取偏差小的配对
    if all(pk.get(x) for x in ('Wy1', 'Wy2')):
        best = None
        for swap in (False, True):
            b1, b2 = ((sec['Wy2'], sec['Wy1']) if swap else (sec['Wy1'], sec['Wy2']))
            dev = abs(b1 - pk['Wy1']) / pk['Wy1'] + abs(b2 - pk['Wy2']) / pk['Wy2']
            if best is None or dev < best[0]:
                best = (dev, swap, b1, b2)
        _, swap, b1, b2 = best
        c1, c2 = ((sec25['Wy2'], sec25['Wy1']) if swap else (sec25['Wy1'], sec25['Wy2']))
        note = 'PKPM 编号对调' if swap else ''
        rows.append({'item': 'Wy1', 'unit': 'mm³', 'pkpm': pk['Wy1'], 'ours': b1,
                     'diff_pct': (b1 - pk['Wy1']) / pk['Wy1'] * 100.0,
                     'ours_25t': c1, 'diff_25t': (c1 - pk['Wy1']) / pk['Wy1'] * 100.0,
                     'note': note})
        rows.append({'item': 'Wy2', 'unit': 'mm³', 'pkpm': pk['Wy2'], 'ours': b2,
                     'diff_pct': (b2 - pk['Wy2']) / pk['Wy2'] * 100.0,
                     'ours_25t': c2, 'diff_25t': (c2 - pk['Wy2']) / pk['Wy2'] * 100.0,
                     'note': note})
    return {'rows': rows, 'fv': sec.get('F_V'), 'fv_25t': sec25.get('F_V'), 'sec': sec}


# ---------------------------------------------------------------- 火灾工况荷载
def fire_load_line(d, gamma_g=1.0, psi_q=0.5):
    """
    按 GB 51249-2017 第 6.3 节（偶然组合）组火灾下线荷载，kN/m。

    取 恒载标准值 + 可变荷载频遇值（ψf=0.5），不含风（火灾时不与大风组合），
    积雪/积灰按同时出现的较高者计入可变荷载。
    返回 dict，含中间量，便于计算书写明。
    """
    L = d['loads']
    s = d.get('spacing_m') or 1.5
    cos = max(0.5, __import__('math').cos(__import__('math').radians(d.get('slope_deg') or 0)))
    gk = (L['dead'] or 0.0) * s
    qk_var = max(L['live'] or 0.0, L['snow'] or 0.0)
    qk = qk_var * s
    dust = (L['dust'] or 0.0) * s
    q = gamma_g * gk + psi_q * qk + psi_q * dust
    return {'gk': gk, 'qk': qk, 'dust': dust, 'q_line': q,
            'psi_q': psi_q, 'gamma_g': gamma_g, 'cos': cos, 'spacing': s,
            'note': 'GB51249-2017 6.3 偶然组合：γG·Gk + ψf·Qk（风不参与）'}


def load_ratio(d, psi_q=0.5):
    """
    折算火灾下荷载比 R —— 三条口径并存，判定以规范式主算为准。

    ① 强度荷载比 R_direct【主算，GB51249-2017 式7.2.4 / 7.2.5-1】
        R = (1/f)·[N/An ± Mx/(γx·Wnx) ± My/(γy·Wny)]
       Mx、My 取火灾偶然组合下的双向弯矩，两项按最不利同号叠加；
       γx=γy=1.0（冷弯薄壁型钢不采用塑性发展系数，用户 2026-12-10 确认）；
       Wn 为净截面模量，PKPM 净截面系数 1.000 时 Wn = W（毛截面）。
       ★ 有效截面适用性判定：GB/T 50018-2025 5.6.11-2 规定 σ1 按毛截面
         最大压应力计算，5.6.1 中有效宽度折减系数 ρ ∝ 1/√σ1。PKPM 计算书
         在 σ1=79.382 MPa（风吸组合）、82.883 MPa（施工组合）已判
         「全截面有效」；火灾下 σ1 低于该锚点，故同样全截面有效，
         ★不沿用常温控制组合的有效截面 Wex★（常温 σ1 达 155.114 MPa
         时才出现折减）。按用户要求，暂不引入高温 E(T) 对板件屈曲的影响。

    ② 稳定荷载比 R'【本次补充，GB51249-2017 式7.2.3-2】
        R' = Mx/(φb·W·f)，W 取毛截面模量。
       φb 借用 PKPM 常温控制组合的整体稳定系数；按表 7.2.3 查 T''d，
       与表 7.2.1 的 T'd 取较小者（7.2.3 条）。

    ③ 旧折算 R_legacy【仅作对照，并保留完整折算链供计算书写明】
        R = (σ0/f)·(q_fire/q0)，σ0、q0 取自常温控制组合。
       PKPM 常温用有效截面 Wex，直接沿用会把火灾荷载比算小。

    采用值 R_used = max(R_direct, R_legacy)，安全兜底。
    """
    import steel_bridge as sb
    fl = fire_load_line(d, psi_q=psi_q)
    f = d.get('f') or 215.0
    L = d.get('span_m') or 6.0

    use = [c for c in d['combos'] if c['stage'] == '使用阶段' and c.get('sigma')]
    ctrl = max(use, key=lambda c: c['sigma']) if use else None
    util = (ctrl['sigma'] / f) if ctrl else None
    q_design = (8.0 * ctrl['Mx'] / L ** 2) if (ctrl and ctrl.get('Mx')) else None
    k = (fl['q_line'] / q_design) if q_design else None
    R_legacy = util * k if (util is not None and k is not None) else None

    # ---- ① 规范式强度荷载比（叠加 Mx、My；γ=1.0；全截面有效） ----
    pk = d.get('sec_pkpm') or {}
    nf = float(d.get('net_section_factor') or 1.0)
    N_fire = axial_newtons(d)
    _wx = min(pk.get('Wx1') or 0.0, pk.get('Wx2') or 0.0)
    _wy = min(pk.get('Wy1') or 0.0, pk.get('Wy2') or 0.0)
    Wx = _wx or None
    Wy = _wy or None
    An = (pk.get('A') or 0.0) * nf
    Wnx, Wny = (Wx * nf if Wx else None), (Wy * nf if Wy else None)
    gamma_x = gamma_y = 1.0

    Mx_f = My_f = None
    sigma_Mx = sigma_My = sigma_R = R_direct = None
    if Wnx and Wny and An > 0 and N_fire is not None:
        Mx_f, My_f = sb.purlin_moments(fl['q_line'], d.get('slope_deg') or 0.0,
                                       L, int(d.get('brace_count') or 0))
        sigma_Mx = abs(Mx_f) * 1e6 / (gamma_x * Wnx)
        sigma_My = abs(My_f) * 1e6 / (gamma_y * Wny)
        sigma_R = N_fire / An + sigma_Mx + sigma_My
        R_direct = sigma_R / f

    # ---- ② 稳定荷载比（式7.2.3-2） ----
    phi_b = ctrl.get('phi_b') if ctrl else None
    sigma_prime = R_prime = None
    if phi_b and Wx and Mx_f is not None:
        sigma_prime = abs(Mx_f) * 1e6 / (phi_b * Wx)
        R_prime = sigma_prime / f

    # ---- ③ 有效截面适用性判定（火灾全截面有效的锚点） ----
    eff = [c for c in d['combos'] if c.get('full_effective') and c.get('sigma')]
    anchor = min(eff, key=lambda c: c['sigma']) if eff else None
    sigma_anchor = anchor['sigma'] if anchor else None
    sigma1_fire = sigma_R
    full_effective = (sigma1_fire <= sigma_anchor
                      if sigma_anchor is not None and sigma1_fire is not None else None)

    _vals = [v for v in (R_direct, R_legacy) if v is not None]
    R_used = max(_vals) if _vals else None

    use_all = sorted([c for c in d['combos'] if c['stage'] == '使用阶段' and c.get('sigma')],
                     key=lambda c: c['sigma'], reverse=True)
    detail = {
        'ctrl_name': (ctrl.get('name') if ctrl else None),
        'sigma_pkpm': (ctrl.get('sigma') if ctrl else None),
        'Mx_design': (ctrl.get('Mx') if ctrl else None),
        'util_pkpm': util, 'q_design': q_design,
        'q_fire': fl['q_line'], 'k_comb': k, 'f': f,
        'R': R_legacy, 'R_legacy': R_legacy,
        'R_direct': R_direct, 'R_prime': R_prime, 'R_used': R_used,
        # 规范式主算的全部中间量（计算书第四节逐项写出）
        'phi_b': phi_b, 'phi_b_source': (ctrl.get('name') if ctrl else None),
        'net_section_factor': nf, 'An': An, 'Wnx': Wnx, 'Wny': Wny, 'Wx': Wx,
        'gamma_x': gamma_x, 'gamma_y': gamma_y, 'N_fire': N_fire,
        'Mx_fire': Mx_f, 'My_fire': My_f,
        'sigma_Mx': sigma_Mx, 'sigma_My': sigma_My, 'sigma_R': sigma_R,
        'sigma_prime': sigma_prime,
        'sigma1_fire': sigma1_fire, 'sigma_anchor': sigma_anchor,
        'anchor_name': (anchor.get('name') if anchor else None),
        'full_effective': full_effective,
        'Wex1': (ctrl.get('Wex1') if ctrl else None),
        'section_source': 'pkpm',
        # 火灾工况线荷载构成（计算书写折算过程用）
        'loads': d.get('loads') or {}, 'spacing': fl['spacing'],
        'gk': fl['gk'], 'qk': fl['qk'], 'dust': fl['dust'],
        'gamma_g': fl['gamma_g'], 'psi_q': fl['psi_q'],
        'combos': [{'name': c['name'], 'sigma': c['sigma'], 'Mx': c.get('Mx'),
                    'My': c.get('My')} for c in use_all[:4]],
    }
    return {'fire_load': fl, 'ctrl_combo': ctrl, 'util_pkpm': util,
            'q_design': q_design, 'k_comb': k,
            'R_A': R_legacy, 'R_legacy': R_legacy,
            'R_direct': R_direct, 'R_prime': R_prime, 'R_used': R_used,
            'phi_b': phi_b, 'full_effective': full_effective,
            'detail': detail, 'f': f,
            'note': "R_direct=7.2.4/7.2.5-1 叠加式(主算)；R'=7.2.3-2 稳定荷载比；"
                    'R_legacy=PKPM 有效截面利用率×组合折减(对照)；'
                    'R_used=max(R_direct, R_legacy)'}


def axial_newtons(d):
    value = d.get('max_axial_kN')
    return None if value is None else float(value) * 1000.0


def fire_case(d, psi_q=0.5, fire_rating_min=60.0, fv_mode='code4',
              protection=None, epsilon=0.7, fire_type='fiber', dt=5.0,
              large_space=None, steel_type='structural',
              r_ratio=3.0, r_out=None, R_override=None, R_source='self'):
    """组装 verify_purlin 的入参（可直接喂给 GUI / main）。"""
    fl = fire_load_line(d, psi_q=psi_q)
    return dict(h=d['h'], b=d['b'], a=d['c'], t=d['t'],
                grade=d.get('grade'),
                fv_mode=fv_mode, fv_override=None,
                r_ratio=r_ratio, r_out=r_out,
                R_override=R_override, R_source=R_source,
                span_m=d['span_m'], q_kN_m=fl['q_line'],
                slope_deg=d.get('slope_deg') or 0.0,
                brace_count=int(d.get('brace_count') or 0), N_axial=axial_newtons(d),
                fire_rating_min=fire_rating_min, steel_type=steel_type,
                fire_type=fire_type, epsilon=epsilon,
                protection=protection, dt=dt, large_space=large_space)


def normal_check(d):
    """
    PKPM 计算书自带的常温验算结论，作为防火接力的强制前置条件。

    常温就不合格的构件，防火结论没有意义（GB51249 的荷载比 R 上限 0.90
    本身即对应"常温尚有富余"的情形）。
    """
    f = d.get('f')
    missing = []
    combos = d.get('combos') or []
    if not any(c.get('stage') == '使用阶段' and c.get('sigma') is not None
               and math.isfinite(c['sigma']) for c in combos):
        missing.append('未识别使用阶段正应力组合')
    if not f or not math.isfinite(f) or f <= 0:
        missing.append('缺少有效的强度设计值 f')
        f = float('inf')
    issues = []
    for c in combos:
        tag = '%s·%s' % (c['stage'], c['name'])
        for key, label in (('sigma', '正应力'), ('fstab', '整体稳定应力')):
            value = c.get(key)
            if value is not None and abs(value) > f:
                issues.append('%s：%s绝对值 %g MPa > f=%g MPa' % (tag, label, abs(value), f))
        if (c.get('deflection') is not None and c.get('def_limit')
                and c['deflection'] > c['def_limit'] + 0.05):
            issues.append('%s：挠度 v=%.1f mm > 限值 %.1f mm'
                          % (tag, c['deflection'], c['def_limit']))
        if not c['ok'] and not any(tag in s for s in issues):
            issues.append('%s：计算书标注"不满足"' % tag)
    for w in d.get('warnings') or []:
        t = w.strip()
        if not any(t[:12] in s for s in issues):
            issues.append('构造/限值：' + t)
    status = 'failed' if issues else ('incomplete' if missing else 'passed')
    return {'pass': status == 'passed', 'status': status, 'issues': (issues + missing)[:12]}


def gui_payload(d, ratio=None, psi_q=0.5, fire_rating_min=60.0,
                fv_mode='code4', r_ratio=3.0):
    """
    组装界面「导入 PKPM 计算书」后自动填入的参数表（键名与 gui.ALLOWED_KEYS 一致）。

    荷载比取 R_used = max(规范式叠加主算 R_direct, 旧折算 R_legacy)，
    避免沿用 PKPM 常温有效截面把 R 算小；完整折算明细随 R_detail 回传。
    """
    if ratio is None:
        ratio = load_ratio(d, psi_q=psi_q)
    r_used = ratio.get('R_used')
    if r_used is None:
        r_used = ratio.get('R_A')
    case = fire_case(d, psi_q=psi_q, fire_rating_min=fire_rating_min,
                     fv_mode=fv_mode, r_ratio=r_ratio,
                     R_override=r_used, R_source='pkpm')
    case.pop('large_space', None)     # 高大空间场景沿用界面当前设置
    # 保存可独立复算的解析字段，不依赖服务进程中最近上传的文件。
    source = {k: d.get(k) for k in (
        'h', 'b', 'c', 't', 'grade', 'f', 'spacing_m', 'span_m', 'slope_deg',
        'brace_count', 'max_axial_kN', 'net_section_factor', 'loads', 'sec_pkpm', 'warnings')}
    source['combos'] = [{k: v for k, v in c.items() if k != 'text'} for c in d['combos']]
    case['R_detail'] = dict(ratio['detail'], source_data=source)
    case['sec_pkpm'] = d.get('sec_pkpm')  # 计算书第三节直接引用 PKPM 截面特性
    return case


def relay_issues(d, ratio):
    """导入可预览，但不能将缺失或失败的前置条件当成通过。"""
    normal = normal_check(d)
    issues = ['常温验算：' + s for s in normal['issues']]
    if not d.get('grade'):
        issues.append('未识别钢号')
    axial = axial_newtons(d)
    if axial is None or not math.isfinite(axial) or axial < 0:
        issues.append('缺少最大轴力或轴力超出当前非负输入范围')
    if not d.get('spacing_m') or d.get('slope_deg') is None or d['loads'].get('dead') is None:
        issues.append('缺少檩距、坡度或屋面自重')
    if not 0 < (d.get('net_section_factor') or 0) <= 1:
        issues.append('净截面系数应在 (0, 1] 内')
    sec = d.get('sec_pkpm') or {}
    if not all((sec.get(k) or 0) > 0 for k in ('A', 'Ix', 'Iy', 'Wx1', 'Wx2', 'Wy1', 'Wy2')):
        issues.append('缺少有效的 PKPM 截面特性')
    if ratio['full_effective'] is None:
        issues.append('有效截面判定缺少全截面有效依据或火灾应力')
    elif not ratio['full_effective']:
        issues.append('有效截面判定未通过，不能沿用毛截面')
    return issues


def checked_detail(detail, case):
    """按本次携带的原始解析字段重算，拒绝错配的输入及派生数据。"""
    source = detail.get('source_data') if isinstance(detail, dict) else None
    if not isinstance(source, dict):
        raise ValueError('缺少 PKPM 接力原始数据，请重新导入计算书')
    try:
        psi = float(detail['psi_q'])
        ratio = load_ratio(source, psi_q=psi)
        issues = relay_issues(source, ratio)
        expected = gui_payload(source, ratio, psi_q=psi)
    except (KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        raise ValueError('PKPM 接力数据不完整，请重新导入计算书') from exc
    if issues:
        raise ValueError('；'.join(issues))
    for key in ('h', 'b', 'a', 't', 'grade', 'span_m', 'slope_deg', 'brace_count',
                'N_axial', 'q_kN_m', 'R_override', 'sec_pkpm'):
        if case[key] != expected[key]:
            raise ValueError('PKPM 接力参数 %s 与导入数据不一致，请重新导入' % key)
    if detail != expected['R_detail']:
        raise ValueError('PKPM 荷载比明细与复算结果不一致，请重新导入')
    return expected['R_detail']


def summary_dict(d, cmp_=None, ratio=None):
    """给界面返回的解析摘要（前端直接渲染，不再二次解析文本）。"""
    if cmp_ is None:
        cmp_ = compare_section(d)
    if ratio is None:
        ratio = load_ratio(d)
    nc = normal_check(d)
    pk = d.get('sec_pkpm') or {}
    return {
        'source': os.path.basename(d.get('source') or ''),
        'design_code': d.get('design_code') or '',
        'codes': d.get('codes') or [],
        'section_label': 'C%.0f×%.0f×%.0f×%.1f' % (d['h'], d['b'], d['c'], d['t']),
        'section_name': d.get('section_name') or '',
        'h': d['h'], 'b': d['b'], 'a': d['c'], 't': d['t'],
        'grade': d.get('grade'),
        'fy': d.get('fy'), 'f': d.get('f'), 'f_cold': d.get('f_cold'),
        'span_m': d.get('span_m'), 'spacing_m': d.get('spacing_m'),
        'slope_deg': d.get('slope_deg'),
        'brace_count': d.get('brace_count'),
        'brace_text': d.get('brace_text'), 'brace_effect': d.get('brace_effect'),
        'loads': d.get('loads'),
        'wind': d.get('wind'),
        'sec_pkpm': pk,
        'section_check': cmp_.get('rows') or [],
        'section_error': cmp_.get('error'),
        'fv': cmp_.get('fv'), 'fv_25t': cmp_.get('fv_25t'),
        'combos': [dict((k, v) for k, v in c.items() if k != 'text')
                   for c in d.get('combos') or []],
        'normal': nc,
        'fire_load': ratio['fire_load'],
        'load_ratio': {
            'R_A': ratio['R_A'], 'R_legacy': ratio.get('R_legacy'),
            'R_direct': ratio.get('R_direct'), 'R_prime': ratio.get('R_prime'),
            'R_used': ratio.get('R_used'),
            'phi_b': ratio.get('phi_b'),
            'full_effective': ratio.get('full_effective'),
            'sigma1_fire': (ratio.get('detail') or {}).get('sigma1_fire'),
            'sigma_anchor': (ratio.get('detail') or {}).get('sigma_anchor'),
            'util_pkpm': ratio['util_pkpm'], 'q_design': ratio['q_design'],
            'k_comb': ratio['k_comb'], 'f': ratio['f'],
            'ctrl_name': (ratio['ctrl_combo'] or {}).get('name', ''),
        },
    }


# ---------------------------------------------------------------- CLI
def _fmt(v, n=2):
    return '-' if v is None else ('%.*f' % (n, v))


def _t(v):
    """失效时刻显示：None=未失效，0=常温即超限。"""
    if v is None:
        return '未失效'
    if v == 0:
        return 't=0（常温即超限）'
    return '%.2f min' % v


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    if not os.path.exists(path):
        print('文件不存在: %s' % path)
        return 2

    d = parse_pkpm_out(path)
    cmp_ = compare_section(d)
    fl = fire_load_line(d)

    print('=' * 72)
    print('PKPM 计算书解析结果')
    print('=' * 72)
    print('文件        : %s' % d['source'])
    print('设计规范    : %s' % d['design_code'])
    for c in d['codes']:
        print('              %s' % c)
    print('-' * 72)
    print('截面        : %s' % d['section_name'])
    print('  b=%.0f  h=%.0f  c=%.0f  t=%.1f  (mm)' % (d['b'], d['h'], d['c'], d['t']))
    print('  钢号      : %s   fy=%.0f  f=%.0f' % (d['grade'], d['fy'] or 0, d['f'] or 0))
    print('跨度/间距   : %.2f m / %.2f m   坡度 %.3f°' % (d['span_m'], d['spacing_m'], d['slope_deg']))
    print('拉条        : %s（%s）' % (d['brace_text'], d['brace_effect']))
    print('-' * 72)
    print('荷载标准值 (kN/m²): 恒 %.2f  活 %.2f  雪 %.2f  积灰 %.2f  检修 %.1f kN'
          % (d['loads']['dead'] or 0, d['loads']['live'] or 0, d['loads']['snow'] or 0,
             d['loads']['dust'] or 0, d['loads']['maint'] or 0))
    w = d['wind']
    print('风 (kN/m²): w0=%.2f 调整=%.3f μz=%.2f μs=%.2f/%.2f  wk=-%.3f / +%.3f'
          % (w['w0'] or 0, w['adjust'] or 0, w['muz'] or 0,
             w['mu_s_neg'] or 0, w['mu_s_pos'] or 0, abs(w['wk_neg'] or 0), w['wk_pos'] or 0))
    print('-' * 72)
    print('截面特性复核（本地算法 vs PKPM）：')
    if 'rows' in cmp_:
        print('  %-5s %12s %12s %8s %12s %8s' % ('项', 'PKPM', 'r=3.0t', '偏差', 'r=2.5t', '偏差'))
        for rr in cmp_['rows']:
            print('  %-5s %12.1f %12.1f %7.2f%% %12.1f %7.2f%%'
                  % (rr['item'], rr['pkpm'], rr['ours'], rr['diff_pct'],
                     rr.get('ours_25t') or 0, rr.get('diff_25t') or 0))
        print('  F/V: r=3.0t %.2f m⁻¹（默认）   r=2.5t %.2f m⁻¹（code4 口径）'
              % (cmp_['fv'] or 0, cmp_.get('fv_25t') or 0))
    else:
        print('  ' + cmp_.get('error', 'n/a'))
    print('-' * 72)
    print('验算组合：')
    for c in d['combos']:
        print('  [%s] %s' % (c['stage'], c['name']))
        print('      Mx=%-8s My=%-7s σ=%-9s τ=%-7s %s'
              % (_fmt(c['Mx'], 3), _fmt(c['My'], 3), _fmt(c['sigma'], 1),
                 _fmt(c['tau'], 1), 'OK' if c['ok'] else '不满足'))
        if c['fstab'] is not None:
            print('      φb=%.3f 稳定应力=%.1f %s' % (c['phi_b'] or 0, c['fstab'],
                                                  'OK' if c['fstab'] <= (d['f'] or 215) else '不满足'))
        if c['deflection'] is not None:
            print('      挠度 v=%.1f mm  限值 %.1f mm %s'
                  % (c['deflection'], c['def_limit'] or 0,
                     'OK' if c['deflection'] <= (c['def_limit'] or 1e9) else '不满足'))
    if d['warnings']:
        print('-' * 72)
        print('计算书中的构造/限值提示：')
        for w_ in d['warnings']:
            print('  ! ' + w_.strip())
    print('-' * 72)
    psi_q = 0.5
    if '--psi' in argv:
        psi_q = float(argv[argv.index('--psi') + 1])
    rating = 60.0
    if '--rating' in argv:
        rating = float(argv[argv.index('--rating') + 1])
    fv_mode = 'code4'
    if '--fv' in argv:
        fv_mode = argv[argv.index('--fv') + 1]

    ratio = load_ratio(d, psi_q=psi_q)
    print('火灾工况线荷载（GB51249 6.3 偶然组合，ψf=%.2f，不计风）：' % psi_q)
    print('  gk=%.3f kN/m  qk=%.3f kN/m  积灰=%.3f kN/m  →  q_fire = %.3f kN/m'
          % (fl['gk'], fl['qk'], fl['dust'], fl['q_line']))
    print('-' * 72)
    print('火灾下荷载比 R 折算：')
    c = ratio['ctrl_combo']
    if c:
        print('  常温控制组合 %s' % c['name'])
        print('    σ = %.1f MPa，f = %.0f MPa  →  常温利用率 %.3f' % (c['sigma'], ratio['f'], ratio['util_pkpm']))
    print('  常温设计线荷载 q = 8Mx/L² = %s kN/m' % _fmt(ratio['q_design'], 3))
    print('  火灾组合折减   k = q_fire/q = %s' % _fmt(ratio['k_comb'], 3))
    print('  R_legacy = 常温利用率 × 组合折减 = %s（对照，PKPM 有效截面口径）'
          % _fmt(ratio['R_A'], 4))
    print('-' * 72)
    print('荷载比三口径（GB51249 7.2.4 / 7.2.5-1 / 7.2.3-2）：')
    rd = ratio['detail']
    print('  ① 强度荷载比 R_direct（按毛截面试算，适用性见下方判定）')
    print('     Wnx=%s  Wny=%s  An=%s mm²，N=%s N，f=%.0f MPa'
          % (_fmt(rd.get('Wnx'), 1), _fmt(rd.get('Wny'), 1),
             _fmt(rd.get('An'), 1), _fmt(rd.get('N_fire'), 0), ratio['f']))
    print('     Mx_fire=%s  My_fire=%s kN·m'
          % (_fmt(rd.get('Mx_fire'), 4), _fmt(rd.get('My_fire'), 4)))
    axial_stress = rd['N_fire'] / rd['An'] if rd['An'] and rd['N_fire'] is not None else None
    print('     σ = N/An + Mx/(γx·Wnx) + My/(γy·Wny) = %s + %s + %s = %s MPa'
          % (_fmt(axial_stress, 2), _fmt(rd.get('sigma_Mx'), 2), _fmt(rd.get('sigma_My'), 2),
             _fmt(rd.get('sigma_R'), 2)))
    print('     R_direct = σ/f = %s' % _fmt(ratio['R_direct'], 4))
    print('  ② 稳定荷载比 R\' = Mx/(φb·W·f)，φb=%s（取自常温控制组合）'
          % _fmt(ratio.get('phi_b'), 3))
    print('     σ\' = %s MPa  →  R\' = %s'
          % (_fmt(rd.get('sigma_prime'), 2), _fmt(ratio['R_prime'], 4)))
    print('  ③ 旧折算 R_legacy = %s' % _fmt(ratio['R_legacy'], 4))
    print('  采用 R_used = max(R_direct, R_legacy) = %s'
          % _fmt(ratio['R_used'], 4))
    print('  有效截面判定：火灾 σ1=%s MPa，常温全截面有效锚点 σ1=%s MPa（%s）→ %s'
          % (_fmt(rd.get('sigma1_fire'), 2), _fmt(rd.get('sigma_anchor'), 2),
             rd.get('anchor_name') or '—',
             '全截面有效' if ratio['full_effective'] else '需人工复核'))
    if ratio['R_used'] and ratio['R_used'] >= 0.9:
        print('  ! R ≥ 0.90，超出 GB51249 表7.2.1 范围：该构件常温即接近/超过承载力，')
        print('    应先解决常温验算，再做防火；防火结论不成立。')
    print('=' * 72)

    if '--json' in argv:
        p = argv[argv.index('--json') + 1]
        out = dict(d)
        for cc in out['combos']:
            cc.pop('text', None)
        out['section_check'] = cmp_.get('rows')
        out['fire_load'] = fl
        out['load_ratio'] = dict((k, v) for k, v in ratio.items() if k not in ('ctrl_combo', 'fire_load'))
        open(p, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=2))
        print('JSON 已写入: %s' % p)

    if '--fire' in argv:
        from verify import verify_purlin, format_report
        r_use = ratio.get('R_used') or ratio['R_A']
        kw = gui_payload(d, ratio=ratio, psi_q=psi_q, fire_rating_min=rating, fv_mode=fv_mode)
        print('')
        print('接力防火验算：耐火极限 %.0f min，F/V 口径 %s' % (rating, fv_mode))
        print('  q_fire = %.4f kN/m，采用荷载比 R = %.4f（规范式叠加主算，max 兜底）'
              % (kw['q_kN_m'], r_use or 0))
        res = verify_purlin(**kw)
        print('  临界温度 Td = %.1f ℃（R=%.4f）' % (res['Td'], res['R']))
        for key, label in (('standard', '标准火灾 GB51249 6.1.1'), ('large_space', '高大空间 CECS200 6.2.2')):
            cv = res['curves'][key]
            tcap, tcrit = cv['t_capacity'], cv['t_critical']
            print('  [%s]' % label)
            print('    构件最高温度 Tm = %.1f ℃' % cv['Tm'])
            print('    承载力法 %s   临界温度法 %s   →  %s'
                  % (_t(tcap), _t(tcrit), '满足' if cv['pass'] else '不满足'))
        outdir = os.path.join(HERE, 'output')
        if not os.path.isdir(outdir):
            os.makedirs(outdir)
        rp = os.path.join(outdir, '计算书_PKPM接力.txt')
        open(rp, 'w', encoding='utf-8').write(format_report(res))
        print('  计算书已写入: %s' % rp)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
