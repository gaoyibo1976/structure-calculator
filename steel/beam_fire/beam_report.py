# -*- coding: utf-8 -*-
"""钢梁耐火验算计算书（文本）与升温曲线图。"""
import math

from steel.core.fire.beam import BOX_FORMULAS, CONTOUR_FORMULAS, GAMMA_STEEL, alpha_b
from steel.core.fire.appendix_d import POWER_CN, GROWTH_CN

LINE = '=' * 78
THIN = '-' * 74

EXPOSURE_CN = {'three': '三面受火（上翼缘与楼板/屋面围护接触，不参与受火）',
               'four': '四面受火'}
FIRE_TYPE_CN = {'fiber': '纤维类火灾（ISO 834，式6.1.1-1）',
                'hydrocarbon': '烃类火灾（式6.1.1-2）'}
CURVE_CN = {'standard': '标准火灾', 'large_space': '高大空间火灾'}
LATERAL_CN = {'restrained': '受压翼缘有可靠侧向支承', 'braced': '按侧向支承点间距计算',
              'manual': '人工给定'}
LOAD_CN = {'uniform_top': '均布荷载作用于上翼缘', 'uniform_bottom': '均布荷载作用于下翼缘',
           'point_top': '跨中集中荷载作用于上翼缘', 'point_bottom': '跨中集中荷载作用于下翼缘'}


def _n(v, nd=2):
    if v is None:
        return '—'
    return ('%.' + str(int(nd)) + 'f') % float(v)


def _yn(ok):
    return '满足' if ok else '不满足'


def _prot_text(prot, design):
    if prot is None:
        return '无（裸钢）'
    k = prot['kind']
    if k == 'expanding':
        return '膨胀型防火涂料（轻质），Ri=%.4f m²·℃/W，α=1/Ri=%.3f W/(m²·℃)' % (prot['Ri'], 1.0 / prot['Ri'])
    if k == 'non_expanding':
        return ('非膨胀型防火涂料/防火板（轻质），di=%.0f mm，λi=%.3f W/(m·℃)，α=λi/di=%.3f W/(m²·℃)'
                % (prot['di'] * 1000.0, prot['lam_i'], prot['lam_i'] / prot['di']))
    if k == 'non_light':
        return ('非轻质防火保护层，di=%.0f mm，λi=%.3f W/(m·℃)，ρi=%.0f kg/m³，ci=%.0f J/(kg·℃)'
                % (prot['di'] * 1000.0, prot['lam_i'], prot['rho_i'], prot['c_i']))
    return str(prot)


def format_report(res):
    c, sec, mat, lc = res['input'], res['section'], res['material'], res['loads']
    L = []
    add = L.append
    rating = float(c.get('fire_rating_min'))
    span = float(c.get('span_m'))
    curves = res['curves']
    names = [n for n in ('standard', 'large_space') if n in curves]
    phi_info = res['phi_b_info']
    # 可靠侧向支承时 GB50017 不要求计算整体稳定，承载力法也不执行7.1.4分支。
    stability_applicable = phi_info.get('stability_applicable', res['phi_b'] < 1.0)

    add(LINE)
    add('钢梁耐火验算计算书')
    add(LINE)
    add('工程/构件名称：%s' % (c.get('name') or '—'))
    add('')
    add('一、计算依据')
    add('  GB 51249-2017《建筑钢结构防火技术规范》3.2.2、3.2.5、5.1.2、6.1.1、6.2.1、6.2.2、')
    add('      7.1.3、7.1.4、7.2.1、7.2.3、7.2.8')
    add('  GB 50017-2017《钢结构设计标准》表4.4.1、表8.1.1、6.2.1、附录C')
    add('  GB 50009-2012《建筑结构荷载规范》荷载分项系数、频遇值系数')
    if 'large_space' in curves:
        add('  CECS 200:2006《建筑钢结构防火技术规范》6.2 及附录D（高大空间火灾升温）')
    add('')
    add('二、构件与荷载参数')
    add('  构件形式    : 简支钢梁，计算跨度 L = %.2f m' % span)
    add('  截面规格    : 焊接H型钢 %s（腹板 tw=%.0f，翼缘 tf=%.0f）'
        % (sec['label'], sec['tw'], sec['tf']))
    add('  钢材        : %s（板件厚度 %.0f mm，%s），fy=%.0f N/mm²，f=%.0f N/mm²，fv=%.0f N/mm²，'
        'E=%.0f N/mm²' % (c.get('grade'), sec['tf'], mat['thickness_range'], mat['fy'],
                          mat['f'], mat['fv'], mat['E']))
    add('  设计耐火极限: %.0f min' % rating)
    add('  受火工况    : %s' % EXPOSURE_CN[c.get('exposure', 'three')])
    gk = lc['g_k'] - (sec['q_self'] if (c.get('loads') or {}).get('self_weight', True) else 0.0)
    add('  荷载        : 恒载 gk=%.3f kN/m%s，活载 qk=%.3f kN/m' %
        (gk, (' + 自重 %.3f kN/m' % sec['q_self']) if (c.get('loads') or {}).get('self_weight', True) else '',
         lc['q_k']))
    if lc['w_k']:
        add('                风荷载 wk=%.3f kN/m' % lc['w_k'])
    add('  防火保护    : %s' % _prot_text(res['protection'], res['design']))
    add('  综合辐射率ε : %.2f（%s）' % (res['epsilon'], res['epsilon_source']))
    add('  迭代步长Δt  : %.1f s（GB51249 6.2.1，不宜大于 5s）' % res['dt'])
    add('')
    add('三、截面特性与截面形状系数')
    add('  A  = %.1f mm²      Ix = %.4g mm⁴     Iy = %.4g mm⁴' % (sec['A'], sec['Ix'], sec['Iy']))
    add('  Wx = %.0f mm³      Wy = %.0f mm³     Sx = %.0f mm³' % (sec['Wx'], sec['Wy'], sec['Sx']))
    add('  ix = %.1f mm       iy = %.1f mm      自重 = %.3f kN/m（钢材 %.1f kN/m³）'
        % (sec['ix'], sec['iy'], sec['q_self'], GAMMA_STEEL))
    o = res['F_V_options']
    exposure = c.get('exposure', 'three')
    mode = res['F_V_mode']
    symbol = 'Fi/V' if res['protection'] else 'F/V'
    add('  截面形状系数 %s = %.3f m⁻¹' % (symbol, res['F_V']))
    if mode == 'override':
        add('    采用人工指定值')
    else:
        formula = BOX_FORMULAS[exposure] if mode == 'box' else CONTOUR_FORMULAS[exposure]
        add('    %s %s（GB51249 条文说明表%s，尺寸按 mm，结果乘 1000 换算为 m⁻¹）'
            % ('盒式包覆' if mode == 'box' else '截面轮廓', formula, '11' if res['protection'] else '9'))
    add('    轮廓对照：三面受火 %.3f / 四面受火 %.3f m⁻¹（tw 为腹板厚度）'
        % (o['three'], o['four']))
    add('')
    add('四、常温下承载能力复核（基本组合，仅供参考）')
    add('  线荷载 q = %.2f×%.4f + %.2f×%.3f = %.3f kN/m，M = qL²/8 = %.2f kN·m，V = qL/2 = %.2f kN'
        % (lc['gamma_G'], lc['g_k'], lc['gamma_Q'], lc['q_k'], lc['q_norm'], res['normal']['M'],
           res['normal']['V']))
    add('  翼缘 b1/t = %.1f，13εk=%.2f，15εk=%.2f → γx = %.2f（%s）'
        % (sec['b1_tf'], 13 * res['eps_k'], 15 * res['eps_k'], res['gamma_x'], res['gamma_x_note']))
    add('  宽厚比      : 翼缘 %.1f ≤ 15εk=%.2f，腹板 %.1f ≤ 80εk=%.2f            → %s'
        % (sec['b1_tf'], 15 * res['eps_k'], sec['h0_tw'], 80 * res['eps_k'],
           _yn(res['normal']['flange_ok'] and res['normal']['web_ok'])))
    add('  抗弯强度    : σ = M/(γx·Wn) = %.1f ≤ f = %.0f N/mm²                   → %s'
        % (res['normal']['sigma'], res['normal']['f'], _yn(res['normal']['strength_ok'])))
    if stability_applicable:
        add('  整体稳定    : σ = M/(φb·Wx) = %.1f ≤ f = %.0f N/mm²                  → %s'
            % (res['normal']['sigma_st'], res['normal']['f'], _yn(res['normal']['stability_ok'])))
    else:
        add('  整体稳定    : 受压翼缘有可靠侧向支承，按 GB50017 6.2.1 可不计算')
    add('  抗剪强度    : τ = VSx/(Ix·tw) = %.1f ≤ fv = %.0f N/mm²                  → %s'
        % (res['normal']['tau'], res['normal']['fv'], _yn(res['normal']['shear_ok'])))
    add('  常温复核结论: %s' % _yn(res['normal']['ok']))
    add('')
    add('五、火灾下荷载效应（GB51249 3.2.2 偶然组合）')
    add('  受弯构件按 3.2.5-1 不考虑热膨胀效应，STk = 0；采用常温边界条件。')
    add('  qf = γ0T·[γG·(gk+自重) + ψf·qk]')
    add('     = %.2f×[%.2f×%.4f + %.2f×%.3f] = %.4f kN/m' %
        (lc['gamma_0T'], lc['gamma_G_fire'], lc['g_k'], lc['psi_f'], lc['q_k'], lc['q_fire']))
    add('  跨中弯矩 M = qf·L²/8 = %.4f×%.2f²/8 = %.3f kN·m' % (lc['q_fire'], span, res['M_fire']))
    add('  支座剪力 V = qf·L/2 = %.3f kN' % res['V_fire'])
    add('')
    add('六、荷载比与临界温度')
    add('  1 强度荷载比 R（式7.2.3-1）')
    add('    R = M/(γx·Wn·f) = %.3f×10⁶/(%.2f×%.0f×%.0f) = %.4f  （σ = %.2f N/mm²）'
        % (res['M_fire'], res['gamma_x'], res['Wn'], mat['f'], res['R'], res['sigma_strength']))
    add('    T\'d = %.1f ℃（表7.2.1，%s，线性插值）'
        % (res['Td_strength'], '结构钢' if res['steel_type'] == 'structural' else '耐火钢'))
    add('  2 稳定荷载比 R\'（式7.2.3-2）与常温整体稳定系数 φb')
    pi = phi_info
    add('    φb = %.4f（%s）' % (res['phi_b'], LATERAL_CN.get(pi.get('mode'), '')))
    if pi.get('mode') == 'braced':
        add('      侧向支承点间距 l1 = %.2f m，%s' % (pi['l1_m'], LOAD_CN.get(pi['load'], pi['load'])))
        add('      λy = l1/iy = %.1f，ξ = l1·tf/(b·h) = %.3f，βb = %.4f（%s）'
            % (pi['lambda_y'], pi['xi'], pi['beta_b'], pi['beta_source']))
        add('      φb = βb·4320/λy²·Ah/Wx·√[1+(λy·tf/4.4h)²]·εk² = %.4f（%s）'
            % (pi['phi_raw'], pi['correction']))
    add('    R\' = M/(φb·Wx·f) = %.3f×10⁶/(%.4f×%.0f×%.0f) = %.4f  （σ\' = %.2f N/mm²）'
        % (res['M_fire'], res['phi_b'], sec['Wx'], mat['f'], res['R_prime'], res['sigma_stability']))
    add('    T\'\'d = %.1f ℃（表7.2.3，R\' 与 φb 双线性插值）' % res['Td_stability'])
    add('  3 临界温度 Td = min(T\'d, T\'\'d) = min(%.1f, %.1f) = %.1f ℃（%s）'
        % (res['Td_strength'], res['Td_stability'], res['Td'],
           '稳定控制' if res['Td_stability'] < res['Td_strength'] else '强度控制'))
    if res['Td_note']:
        add('    注：' + res['Td_note'])
    add('')
    if res['design']:
        d = res['design']
        add('七、防火保护层设计（GB51249 7.2.8 + 6.2.2 试算）')
        add('  保护类型    : %s' % ('膨胀型防火涂料（轻质）' if d['kind'] == 'design_expanding'
                                   else '非膨胀型涂料/防火板（轻质）'))
        add('  式7.2.8     : Ri = 5×10⁻⁵/{[(Td−T0)/tm+0.2]²−0.044}·Fi/V')
        add('                = 5×10⁻⁵/{[(%.1f−%.0f)/%.0f+0.2]²−0.044}×%.1f = %.4f m²·℃/W'
            % (res['Td'], 20.0, rating * 60.0, res['F_V'], d['Ri_formula']))
        if d.get('note'):
            add('    注：%s' % d['note'])
        add('  设计结果    : %s' % d['text'])
        add('')
        sec_no = '八'
    else:
        sec_no = '七'
    add('%s、构件温度与验算结果' % sec_no)
    add('  火灾曲线    : %s' % '；'.join(
        (FIRE_TYPE_CN[c.get('fire_type', 'fiber')] if n == 'standard' else 'CECS 200 附录D') for n in names))
    if 'large_space' in curves:
        ls, ap = c['large_space'], res['appendix_d']
        mu = '—' if ap['mu'] is None else '%.2f m' % ap['mu']
        add('  高大空间场景: 面积 %.0f m²，空间高度 %.1f m，梁标高 z=%.1f m，火源 %s/%s，x=%.1f m，b=%.1f m'
            % (ls.get('area', 0), ls.get('space_height', 0), ls.get('z', 0),
               POWER_CN[ap['power_used']], GROWTH_CN[ap['growth_used']],
               ls.get('x', 0), ls.get('b', 0)))
        add('                查表 Tz=%.0f ℃，η=%.2f，μ=%s，β=%.4f s⁻¹（取档 %d m²/%d m/z=%d m）'
            % (ap['Tz'], ap['eta'], mu, ap['beta'], ap['area_used'], ap['height_used'], ap['z_used']))
        for nt in ap['notes']:
            add('                ※ ' + nt)
    add('  ' + THIN)
    add('  %-16s' % '项目' + ''.join('%16s' % CURVE_CN[n] for n in names))
    add('  ' + THIN)

    def row(label, key, fmt='%.1f'):
        vals = [fmt % curves[n][key] if curves[n][key] is not None else '—' for n in names]
        add('  %-16s %16s %16s' % (label, vals[0], vals[1] if len(vals) > 1 else ''))

    def trow(label, key):
        def f(n):
            v = curves[n][key]
            return '>%.0f min' % rating if v is None else '%.2f min' % v
        add('  %-16s %16s %16s' % (label, f(names[0]), f(names[1]) if len(names) > 1 else ''))

    def crow(label, key):
        def f(n):
            return _yn(curves[n][key])
        add('  %-16s %16s %16s' % (label, f(names[0]), f(names[1]) if len(names) > 1 else ''))

    row('最高气温 Tg (℃)', 'Tg_max')
    row('构件最高温度 Tm (℃)', 'Tm')
    row('Tm 处 ηsT', 'eta_at_Tm', '%.3f')
    row('Tm 处 fT (N/mm²)', 'fT_at_Tm')
    add('  %-16s' % '临界温度 Td (℃)' + ''.join('%16.1f' % res['Td'] for n in names))
    trow('强度失效时刻', 't_strength')
    show_stability_row = any(
        curves[n].get('stability_applicable', stability_applicable) for n in names
    )
    if show_stability_row:
        trow('整体失稳时刻', 't_stability')
    trow('达临界温度时刻', 't_critical')
    crow('承载力法·强度', 'pass_strength')
    if show_stability_row:
        crow('承载力法·整体稳定', 'pass_stability')
    crow('临界温度法 Tm≤Td', 'pass_critical')
    crow('结论', 'pass')
    add('  ' + THIN)
    add('')
    add('  温度时程（每 10 min）')
    add('  %-7s' % 't (min)' + ''.join('%11s' % (CURVE_CN[n][:4] + 'Tg') for n in names)
        + ''.join('%11s' % (CURVE_CN[n][:4] + 'Ts') for n in names))
    target = 0.0
    while target <= rating + 1e-6:
        cells = []
        idx = []
        for n in names:
            tl = curves[n]['t_min']
            k = min(range(len(tl)), key=lambda j: abs(tl[j] - target))
            idx.append(k)
        cells += ['%11.1f' % curves[n]['Tg'][k] for n, k in zip(names, idx)]
        cells += ['%11.1f' % curves[n]['Ts'][k] for n, k in zip(names, idx)]
        add('  %-7.0f' % curves[names[0]]['t_min'][idx[0]] + ''.join(cells))
        target += 10.0
    add('')
    NUMS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
    nxt = NUMS[NUMS.index(sec_no) + 1]
    add('%s、结论' % nxt)
    for n in names:
        cv = curves[n]
        txt = '%s：' % CURVE_CN[n]
        if cv['pass']:
            txt += '满足 %.0f min 耐火极限要求（Tm=%.1f℃ ≤ Td=%.1f℃，承载力法通过）' % (rating, cv['Tm'], res['Td'])
        else:
            why = []
            if cv['t_critical'] is not None:
                why.append('Tm=%.1f℃ > Td=%.1f℃（%.2f min 即达临界温度）'
                           % (cv['Tm'], res['Td'], cv['t_critical']))
            if not cv['pass_capacity']:
                cand = [x for x in (cv['t_strength'], cv['t_stability']) if x is not None]
                which = '强度' if (cv['t_strength'] is not None and
                                   (cv['t_stability'] is None or cv['t_strength'] <= cv['t_stability'])) \
                    else '整体稳定'
                if not cand:
                    cand = [cv['t_capacity']]
                why.append('承载力法 %s于 %.2f min 失效' % (which, min(cand)))
            txt += '不满足 %.0f min 耐火极限要求（%s）' % (rating, '；'.join(why))
        add('  ' + txt)
    if res['design']:
        add('  防火保护设计值：%s' % res['design']['text'])
    if not res['normal']['ok']:
        add('  ※ 常温承载能力复核不满足，应先调整截面或支承条件，防火验算结论不成立。')
    add('')
    add('%s、说明与局限' % NUMS[NUMS.index(nxt) + 1])
    add('  1. 构件温度按 GB51249 6.2.1/6.2.2 增量法逐步迭代（Δt=%.0f s）；裸钢综合传热系数' % res['dt'])
    add('     α = αc + εσ(Tg⁴−Ts⁴)/(Tg−Ts)，αc=25 W/(m²·℃)，每步重算。')
    add('  2. 综合辐射率按表6.2.1 取用；表列类型以混凝土楼板为对象，屋面为轻质围护时')
    add('     宜偏安全取 ε=0.7 复核（仅影响裸钢升温，有保护层时 α 与 ε 无关）。')
    if exposure == 'three':
        add('  3. 三面受火以上翼缘顶面持续被遮挡为前提，遮挡可能失效时应复核四面受火工况。')
    else:
        add('  3. 四面受火时计入上翼缘顶面受火。')
    add('  4. 受压翼缘与屋面板/檩条牢固相连时按 GB50017 6.2.1 不计算整体稳定，')
    add('     火灾下也不执行 GB51249 7.1.4 的稳定分支；否则按附录C的侧向支承间距计算 φb，')
    add('     并注意火灾中屋面板约束作用可能减弱。')
    add('  5. 火灾下整体稳定按式7.1.4-2：αb·φb≤0.6 时 φbT=αb·φb；αb·φb>0.6 时')
    add('     φbT=min(1.07−0.282/(αb·φb),1.0)。式中 φb 是 GB50017 算得的未修正值，')
    add('     即使 φb>0.6 也不先用 φb′ 替换；常温验算仍按 GB50017 取修正后的 φb′。')
    add('  6. 表7.2.1/7.2.3 的 R 范围为 0.30~0.90，越界按边界取值并在第六节注明；')
    add('     两表为离散值线性插值，与按 ηsT(Td)=R 反算的结果可能相差数摄氏度。')
    add('  7. 保护层设计先用式7.2.8 求初值，再按 6.2.2 增量法试算校核，以增量法为准。')
    add('  8. 高温下板件局部屈曲（E(T) 折减）未单独验算；宽厚比满足常温限值的')
    add('     截面可认为不控制。')
    add(LINE)
    return '\n'.join(L)


def plot_curves(res, path):
    """升温曲线 + 构件温度/临界温度图；返回是否成功。"""
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except Exception:
        return False
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    curves = res['curves']
    names = [n for n in ('standard', 'large_space') if n in curves]
    rating = float(res['input'].get('fire_rating_min'))
    colors = {'standard': '#c0392b', 'large_space': '#2980b9'}
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), facecolor='white')
    ax = axes[0]
    for n in names:
        ax.plot(curves[n]['t_min'], curves[n]['Tg'], color=colors[n], lw=2, label=CURVE_CN[n])
    ax.set_title('火灾空气升温曲线')
    ax.set_xlabel('时间 (min)')
    ax.set_ylabel('空气温度 (℃)')
    ax.grid(alpha=0.35)
    ax.legend(fontsize=10)
    ax.set_xlim(0, rating)
    ax = axes[1]
    for n in names:
        ax.plot(curves[n]['t_min'], curves[n]['Ts'], color=colors[n], lw=2,
                label='构件温度·' + CURVE_CN[n])
    ax.axhline(res['Td'], color='#27ae60', ls='--', lw=1.8, label='临界温度 Td = %.1f ℃' % res['Td'])
    ax.axvline(rating, color='#7f8c8d', ls=':', lw=1.5, label='耐火极限 %.0f min' % rating)
    ax.set_title('钢梁温度与临界温度')
    ax.set_xlabel('时间 (min)')
    ax.set_ylabel('构件温度 (℃)')
    ax.grid(alpha=0.35)
    ax.legend(fontsize=9, loc='lower right')
    ax.set_xlim(0, rating)
    ymax = max([res['Td'] * 1.2] + [curves[n]['Tm'] * 1.08 for n in names] + [100])
    ax.set_ylim(0, ymax)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor='white')
    plt.close(fig)
    return True
