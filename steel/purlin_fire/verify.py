# -*- coding: utf-8 -*-
"""
檩条耐火验算内核：承载力法 + 临界温度法，标准火灾 / 高大空间火灾双曲线对比。

依据：
  GB 51249-2017《建筑钢结构防火技术规范》
      5.1.2 高温强度折减、6.1.1 标准升温、6.2 构件升温、7.2.1 临界温度
  CECS 200:2006 6.2 及附录D 高大空间火灾空气升温
  GB 50017-2017 钢材强度设计值
"""
from appendix_d import lookup, POWER_CN, GROWTH_CN
from table_723 import critical_temperature_723
import math

import steel_bridge as sb


def _n1(v, nd=2):
    """安全数值格式化，None 显示为 '—'。"""
    if v is None:
        return '—'
    return ('%.' + str(int(nd)) + 'f') % float(v)


# 形状系数 F/V 各口径的计算式（仅用于计算书注明本次采用的那一种）
FV_FORMULA = {
    'code4': '(2h+4b+4a-2t)/A',
    'code4_plain': '(2h+4b-2t)/A',
    'code3': '(2h+3b+4a-2t)/A',
    'box': '2(h+b)/A',
    'double': '2(h+2b+2a)/A',
    'single': '(h+2b+2a)/A',
    'lib': '2(h+b+a)/A',
    'override': '人工指定',
}


def _first_crossing(t_list, values, limit, mode='ge'):
    """返回序列首次越过 limit 的时间 (min)；始终不越过则返回 None"""
    for t, v in zip(t_list, values):
        if mode == 'ge' and v >= limit:
            return t
        if mode == 'le' and v <= limit:
            return t
    return None


def _safe_eta(Ts, steel_type='structural'):
    """超过 1000℃ 规范已不适用，视同强度丧失"""
    try:
        return sb.eta_sT(Ts, steel_type)
    except ValueError:
        return 0.0


def verify_purlin(
    # --- 构件 ---
    h=200.0, b=70.0, a=20.0, t=2.5, grade='Q235',
    fv_mode='code4', fv_override=None,
    r_ratio=3.0, r_out=None,
    R_override=None, R_source='self', R_detail=None, sec_pkpm=None,
    # --- 荷载与几何 ---
    span_m=6.0, q_kN_m=1.59, slope_deg=5.71, brace_count=1, N_axial=0.0,
    # --- 耐火要求 ---
    fire_rating_min=60.0, steel_type='structural',
    # --- 升温与保护 ---
    fire_type='fiber', epsilon=0.7, protection=None, dt=5.0,
    # --- 高大空间场景 ---
    large_space=None,
):
    """
    完整验算。large_space 为 None 时用内置示例场景：
        {'area':3000, 'space_height':12, 'z':9, 'power_type':'medium',
         'growth_rate':'fast', 'x':0.0, 'b':0.0}
    其中 z 为檩条距地面高度 (m)，x 为檩条与火源中心水平距离 (m)，
    b 为火源中心至最外边缘距离 (m)。

    q_kN_m 应为【火灾下荷载效应设计值】对应的线荷载
    （按 GB 51249-2017 6.3 偶然组合确定）。

    r_ratio 为转角外圆弧半径与壁厚之比，默认 3.0（GB/T 50018-2025 表 D.1.4
    与 PKPM 檩条库口径）；r_out 直接给定时（mm）优先于 r_ratio。

    R_override 为外部给定的荷载比（0~5）。常温验算已由 PKPM 等软件用【有效截面】
    完成时，直接沿用其成果，以 σ_check = R·f 作为判定应力，使承载力法与
    临界温度法共用同一 R，两法仍互相校核；此时本程序不再自算并展示截面应力。
    未给 R_override 时按毛截面自算 σmax / f 得 R（手工填写模式）。
    R_source 仅用于计算书注明来源（'self' / 'pkpm' / 'manual'）。
    R_detail 为 R 的折算明细（常温控制组合、σ0、q0、q_fire、k 等），仅用于
    计算书第四节把折算链条与内力反算过程逐项写清；不影响计算。
    """
    if large_space is None:
        large_space = dict(area=3000, space_height=12, z=9,
                           power_type='medium', growth_rate='fast', x=0.0, b=0.0)

    # 1. 材料与截面
    mat = sb.steel_material(grade, t)
    f = mat['f']
    sec = sb.purlin_section(h, b, a, t, fv_mode=fv_mode, fv_override=fv_override,
                            r_ratio=r_ratio, r_out=r_out)

    # 2. 内力与应力（双向受弯）
    Mx, My = sb.purlin_moments(q_kN_m, slope_deg, span_m, brace_count)
    stress = sb.section_corner_stress(N_axial, Mx * 1e6, My * 1e6, sec)
    sigma_max = max(abs(v) for v in stress.values())

    # 3. 荷载比与临界温度
    #    R_override 在接力模式下已是 R_used = max(R_direct, R_legacy)，
    #    由 pkpm_import.load_ratio 给出；完整折算明细在 R_detail 中。
    #    临界温度按 7.2.3 条取 Td = min(表7.2.1 的 T'd, 表7.2.3 的 T''d)。
    rd = R_detail or {}
    sigma_local = sigma_max                      # 毛截面自算值，始终记录
    R = sigma_max / f
    sigma_check = sigma_max
    if R_override is not None:
        try:
            R = float(R_override)
        except (TypeError, ValueError):
            raise ValueError('R_override 必须是数值，当前为 %r' % (R_override,))
        if not 0.0 < R <= 5.0:
            raise ValueError('R_override 应在 (0, 5] 区间，当前 %g' % R)
        sigma_check = R * f

    R_prime = rd.get('R_prime')
    phi_b = rd.get('phi_b')
    Td_strength = sb.critical_temperature(R, steel_type)          # 表7.2.1: T'd
    Td_stability = (critical_temperature_723(R_prime, phi_b, steel_type)
                    if (R_prime is not None and phi_b is not None) else None)
    Td = min([v for v in (Td_strength, Td_stability) if v is not None])

    R_note = ''
    if R_override is None:
        if R < 0.30:
            R_note = 'R=%.3f < 0.30，表7.2.1 下限，按 0.30 取 Td=%.1f℃（偏保守）' % (R, Td_strength)
        elif R > 0.90:
            R_note = 'R=%.3f > 0.90，表7.2.1 上限，按 0.90 取 Td=%.1f℃' % (R, Td_strength)
    else:
        notes = []
        if R > 0.90:
            notes.append('R > 0.90 超出表7.2.1 上限，Td 按 0.90 取值，'
                         '该构件常温即已超限')
        elif R < 0.30:
            notes.append('R < 0.30 低于表7.2.1 下限，Td 按 0.30 取值（偏保守）')
        if Td_stability is not None:
            notes.append('稳定荷载比按表7.2.3 控制；R 取大、Td 取小的推导'
                         '见计算书第四节第 4、5 条')
        R_note = '；'.join(notes)

    breakdown = {
        'R_direct': rd.get('R_direct'),
        'R_legacy': rd.get('R_legacy'),
        'R_used': R if R_override is not None else None,
        'R_prime': R_prime, 'phi_b': phi_b,
        'Td_strength': Td_strength, 'Td_stability': Td_stability, 'Td': Td,
        'sigma_R': rd.get('sigma_R'), 'sigma_prime': rd.get('sigma_prime'),
        'full_effective': rd.get('full_effective'),
        'sigma1_fire': rd.get('sigma1_fire'), 'sigma_anchor': rd.get('sigma_anchor'),
    }

    # 4. 附录D 查表（高大空间）
    ap = lookup(large_space['area'], large_space['space_height'], large_space['z'],
                large_space['power_type'], large_space['growth_rate'])
    ls_params = dict(Tz=ap['Tz'], eta=ap['eta'], mu=ap['mu'], beta=ap['beta'],
                     x=large_space['x'], b=large_space.get('b', 0.0))

    # 5. 两种曲线逐时刻验算
    result = {
        'input': dict(h=h, b=b, a=a, t=t, grade=grade,
                      fv_mode=fv_mode, fv_override=fv_override, span_m=span_m,
                      r_ratio=sec['r_ratio'], r_out=sec['r_out'],
                      q_kN_m=q_kN_m, slope_deg=slope_deg, brace_count=brace_count,
                      N_axial=N_axial, fire_rating_min=fire_rating_min,
                      steel_type=steel_type, fire_type=fire_type, epsilon=epsilon,
                      dt=dt, protection=protection,
                      R_override=R_override, R_source=R_source,
                      R_detail=R_detail, sec_pkpm=sec_pkpm,
                      large_space=large_space.copy()),
        'material': mat, 'section': sec,
        'moments': {'Mx_kNm': Mx, 'My_kNm': My},
        'stress': stress, 'sigma_max': sigma_local, 'sigma_check': sigma_check,
        'R': R, 'Td': Td, 'R_note': R_note,
        'Td_strength': Td_strength, 'Td_stability': Td_stability,
        'R_breakdown': breakdown,
        'appendix_d': ap, 'large_space_params': ls_params,
        'curves': {},
    }

    for curve in ('standard', 'large_space'):
        kw = dict(protection=protection, epsilon=epsilon, dt=dt, fire_type=fire_type)
        if curve == 'large_space':
            kw['large_space'] = ls_params
        t_list, Ts_list, Tg_list = sb.temperature_history(
            curve, sec['F_V'], fire_rating_min, **kw
        )

        Tm = max(Ts_list)
        Tg_max = max(Tg_list)
        # 承载力法：逐时刻 fT = ηsT·f，找判定应力首次超过 fT 的时刻
        fT_list = [_safe_eta(Ts, steel_type) * f for Ts in Ts_list]
        t_cap = _first_crossing(t_list, fT_list, sigma_check, mode='le')
        # 临界温度法：Tm 与 Td 比较，同时给出到达 Td 的时刻
        t_crit = _first_crossing(t_list, Ts_list, Td, mode='ge')

        pass_cap = t_cap is None
        pass_crit = t_crit is None
        result['curves'][curve] = {
            't_min': t_list, 'Ts': Ts_list, 'Tg': Tg_list,
            'Tm': Tm, 'Tg_max': Tg_max,
            'eta_at_Tm': _safe_eta(Tm, steel_type), 'fT_at_Tm': _safe_eta(Tm, steel_type) * f,
            't_capacity': t_cap, 't_critical': t_crit,
            'pass_capacity': pass_cap, 'pass_critical': pass_crit,
            'pass': pass_cap and pass_crit,
        }

    result['overall'] = {
        'standard': result['curves']['standard']['pass'],
        'large_space': result['curves']['large_space']['pass'],
    }
    return result


# ================= 计算书 =================
def format_report(res):
    """生成中文计算书文本"""
    i = res['input']
    mat, sec = res['material'], res['section']
    mo, st = res['moments'], res['stress']
    ap = res['appendix_d']
    ls = i['large_space']
    L = []
    add = L.append

    add('=' * 78)
    add('檩条耐火验算计算书')
    add('=' * 78)
    add('')
    add('一、计算依据')
    add('  GB 51249-2017《建筑钢结构防火技术规范》5.1.2、6.1.1、6.2、6.3、7.2.1、7.2.3、7.2.4、7.2.5')
    add('    （表7.2.1 强度荷载比临界温度、表7.2.3 稳定荷载比临界温度）')
    add('  GB/T 50018-2025《冷弯型钢结构技术标准》5.6.1、5.6.11-2（有效截面判定）')
    add('  GB 50017-2017《钢结构设计标准》：钢材强度设计值、受弯构件整体稳定系数 φb')
    add('  CECS 200:2006《建筑钢结构防火技术规范》6.2 及附录D（高大空间火灾升温）')
    add('')
    add('二、构件与荷载参数')
    add('  截面        : C%.0f×%.0f×%.0f×%.1f (卷边 C 型檩条，冷弯薄壁)' %
        (i['h'], i['b'], i['a'], i['t']))
    add('  钢材        : %s（t=%.1fmm），f=%.0f N/mm²，fy=%.0f N/mm²，E=%.0f N/mm²' %
        (i['grade'], i['t'], mat['f'], mat['fy'], mat['E']))
    add('  跨度 / 坡度 : %.2f m / %.2f°' % (i['span_m'], i['slope_deg']))
    add('  拉条数量    : %d 道（平面外计算长度 = 跨度/(拉条数+1)）' % i['brace_count'])
    add('  线荷载 q    : %.3f kN/m（火灾下荷载效应设计值，按 GB51249 6.3 偶然组合确定）' %
        i['q_kN_m'])
    add('  轴力 N      : %.1f N' % i['N_axial'])
    add('  耐火极限要求: %.0f min' % i['fire_rating_min'])
    prot = i['protection']
    add('  防火保护    : %s' % ('无（裸钢）' if prot is None else str(prot)))
    add('  综合辐射率ε : %.2f（GB51249 表6.2.1，檩条上翼缘有屋面板）' % i['epsilon'])
    add('  迭代步长Δt : %.1f s（GB51249 6.2.1，不宜大于 5s）' % i['dt'])
    add('')
    add('三、截面特性与形状系数')
    sp = res['input'].get('sec_pkpm') or {}
    if sp:
        add('  数据来源：PKPM 简支檩条计算书（冷弯有效截面，r = 3.0t）')
    else:
        add('  转角外圆弧半径 r = %.2ft = %.2f mm（GB/T 50018-2025 表 D.1.4 及'
            ' PKPM 檩条库口径）' % (sec['r_ratio'], sec['r_out']))
    sx = sp if sp else sec
    add('  截面 C%.0f×%.0f×%.0f×%.1f，%s' %
        (i['h'], i['b'], i['a'], i['t'], i['grade']))
    add('    A  = %.2f mm²       Ix = %.0f mm⁴       Iy = %.0f mm⁴' %
        (sx['A'], sx['Ix'], sx['Iy']))
    add('    Wx1= %.1f mm³     Wx2= %.1f mm³' % (sx['Wx1'], sx['Wx2']))
    add('    Wy1= %.1f mm³     Wy2= %.1f mm³' % (sx['Wy1'], sx['Wy2']))
    if sp:
        add('    It = %.0f mm⁴       Iw = %.0f mm⁶' %
            (sp.get('It') or 0.0, sp.get('Iw') or 0.0))
    add('  形状系数 F/V = %.2f m⁻¹' % sec['F_V'])
    add('    口径 %s：%s，A 按 r=3.0t 取 %.2f mm²；'
        % (sec['F_V_mode'], FV_FORMULA.get(sec['F_V_mode'], '—'), sec['A']))
    add('    依据 GB51249 术语 2.1.5，C 型开口薄壁构件钢板两面受火。')
    add('')
    add('四、荷载比与内力反算')
    q = i['q_kN_m']
    alpha = i['slope_deg']
    span = i['span_m']
    n = int(i['brace_count'])
    l0y = span / (n + 1.0)
    qx = q * math.cos(math.radians(alpha))
    qy = q * math.sin(math.radians(alpha))
    rd = res['input'].get('R_detail') or {}
    bd = res.get('R_breakdown') or {}

    if i.get('R_override') is not None:
        src = {'pkpm': 'PKPM 简支檩条计算书（冷弯有效截面 Wex 成果）',
               'manual': '人工指定'}.get(i.get('R_source'), '外部计算书')
        add('  （判定统一用 σ = R·f；R 由规范式主算与旧折算对照取大值）')
        add('')
        add('  ── 1. 有效截面适用性判定（为何不沿用 PKPM 常温 Wex）')
        if rd.get('full_effective') is not None:
            add('   GB/T 50018-2025 5.6.11-2：σ1 按毛截面最大压应力计算；'
                '5.6.1：有效宽度折减系数 ρ ∝ 1/√σ1。')
            add('   PKPM 计算书在 σ1=%s MPa（%s）已判「全截面有效」；'
                % (_n1(rd.get('sigma_anchor')), rd.get('anchor_name') or '—'))
            add('   常温控制组合 σ1=%s MPa 时才折减为 Wex1=%s mm³'
                '（毛 Wx1=%s mm³）。'
                % (_n1(rd.get('sigma_pkpm')), _n1(rd.get('Wex1'), 1),
                   _n1(rd.get('Wnx'), 1)))
            add('   火灾工况 σ1=%s MPa < %s MPa → 全截面有效，W_eff = W（毛截面）。'
                % (_n1(rd.get('sigma1_fire')), _n1(rd.get('sigma_anchor'))))
            add('   按本次要求，暂不计入高温 E(T) 折减引起的板件局部屈曲（见第九节）。')
        else:
            add('   （缺少 PKPM 有效截面判定信息，按毛截面计算，请人工复核）')
        add('')
        add('  ── 2. 强度荷载比 R_direct（GB51249 式7.2.4 / 7.2.5-1，主算）')
        add('   R = (1/f)·[N/An ± Mx/(γx·Wnx) ± My/(γy·Wny)]，Mx、My 同号叠加')
        add('   γx = γy = 1.0（不采用塑性发展系数）；净截面系数 %.3f → Wn = W'
            % (rd.get('net_section_factor') or 1.0))
        add('   N=%s N，An=%s mm²，Wnx=%s mm³，Wny=%s mm³，f=%.0f MPa'
            % (_n1(rd.get('N_fire'), 0), _n1(rd.get('An'), 1),
               _n1(rd.get('Wnx'), 1), _n1(rd.get('Wny'), 1), mat['f']))
        add('   Mx=%s kN·m → %s MPa；My=%s kN·m → %s MPa'
            % (_n1(rd.get('Mx_fire'), 4), _n1(rd.get('sigma_Mx')),
               _n1(rd.get('My_fire'), 4), _n1(rd.get('sigma_My'))))
        add('   σ = %s + %s = %s MPa  →  R_direct = σ/f = %.4f'
            % (_n1(rd.get('sigma_Mx')), _n1(rd.get('sigma_My')),
               _n1(rd.get('sigma_R')), bd.get('R_direct') or 0.0))
        add('')
        add('  ── 3. 旧折算 R_legacy 的完整折算链（对照，不作判定）')
        add('   折算思路：R = 常温强度利用率 × 火灾组合对常温组合的荷载折减')
        add('                = (σ0 / f) × (qf / q0)')
        add('             σ0、q0 均取自常温控制组合，qf 为火灾偶然组合线荷载。')
        if rd:
            s0 = rd.get('sigma_pkpm')
            f0 = rd.get('f') or mat['f']
            util = rd.get('util_pkpm')
            q0 = rd.get('q_design')
            Mx0 = rd.get('Mx_design')
            kk = rd.get('k_comb')
            ld = rd.get('loads') or {}
            sp = rd.get('spacing') or 0.0
            gk = rd.get('gk') or 0.0
            qkv = max(ld.get('live') or 0.0, ld.get('snow') or 0.0)
            qk = rd.get('qk') or 0.0
            dkv = ld.get('dust') or 0.0
            dust = rd.get('dust') or 0.0
            add('')
            add('   ① 火灾工况线荷载 qf')
            add('      依据：GB51249-2017 6.3 偶然组合 γG·Gk + ψf·Qk，风荷载不参与；')
            add('            γG = %.2f，ψf = %.2f' % (rd.get('gamma_g') or 1.0,
                                                rd.get('psi_q') or 0.5))
            add('      屋面恒载  gk = %.2f kN/m² × 檩条间距 %.2f m = %.3f kN/m'
                % (ld.get('dead') or 0.0, sp, gk))
            add('      屋面活载  qk = max(活载 %.2f, 雪载 %.2f) = %.2f kN/m²'
                ' × %.2f m = %.3f kN/m'
                % (ld.get('live') or 0.0, ld.get('snow') or 0.0, qkv, sp, qk))
            add('      积灰荷载  qd = %.2f kN/m² × %.2f m = %.3f kN/m' % (dkv, sp, dust))
            add('      qf = γG·gk + ψf·qk + ψf·qd')
            add('         = %.2f × %.3f + %.2f × %.3f + %.2f × %.3f = %.4f kN/m'
                % (rd.get('gamma_g') or 1.0, gk, rd.get('psi_q') or 0.5, qk,
                   rd.get('psi_q') or 0.5, dust, q))
            add('')
            add('   ② 常温控制组合（PKPM 使用阶段各组合，取正应力最大者）')
            for cc in (rd.get('combos') or []):
                flag = '  ← 控制组合' if abs((cc.get('sigma') or 0.0) -
                                        (s0 or 0.0)) < 1e-9 else ''
                add('      σ = %7.1f MPa   %s%s' % (cc.get('sigma') or 0.0,
                                                  cc.get('name') or '—', flag))
            add('      → σ0 = %.2f MPa（冷弯有效截面），Mx0 = %s kN·m'
                % (s0 or 0.0, _n1(Mx0, 4)))
            add('')
            add('   ③ 常温强度利用率')
            add('      σ0/f = %s / %.0f = %s' % (_n1(s0, 2), f0, _n1(util, 4)))
            add('')
            add('   ④ 常温设计线荷载（由控制组合弯矩按简支梁还原）')
            add('      q0 = 8·Mx0/L² = 8 × %s / %.2f² = %s kN/m'
                % (_n1(Mx0, 4), span, _n1(q0, 4)))
            add('')
            add('   ⑤ 火灾组合折减系数')
            add('      k = qf/q0 = %.4f / %s = %s' % (q, _n1(q0, 4), _n1(kk, 4)))
            add('')
            add('   ⑥ 荷载比（旧折算口径，仅供对照）')
            add('      R_legacy = (σ0/f) · k = %s × %s = %.4f'
                % (_n1(util, 4), _n1(kk, 4), rd.get('R_legacy') or 0.0))
        else:
            add('   取值来源：%s' % src)
            if i.get('R_source') == 'pkpm':
                add('   采用荷载比 R = %.4f（由 PKPM 常温成果折算；'
                    '折算明细缺失，请重新导入计算书）' % res['R'])
            else:
                add('   采用荷载比 R = %.4f（人工指定）' % res['R'])
        add('')
        add('  ── 4. 采用荷载比')
        add('   R = max(R_direct, R_legacy) = max(%.4f, %.4f) = %.4f（安全兜底）'
            % (bd.get('R_direct') or 0.0, bd.get('R_legacy') or 0.0, res['R']))
        add('')
        add('  ── 5. 稳定荷载比 R′ 与临界温度')
        if bd.get('R_prime') is not None:
            add('   GB51249 式7.2.3-2：R′ = Mx/(φb·W·f)，W 取毛截面模量')
            add('   φb = %.3f（借用 PKPM 常温控制组合「%s」的整体稳定系数）'
                % (bd['phi_b'], rd.get('phi_b_source') or '—'))
            add('   σ′ = Mx/(φb·W) = %s MPa  →  R′ = %.4f'
                % (_n1(rd.get('sigma_prime')), bd['R_prime']))
            add('   表7.2.1（强度，R=%.4f）          : Td = %.1f ℃'
                % (res['R'], bd['Td_strength']))
            add('   表7.2.3（稳定，R′=%.4f, φb=%.3f）: Td = %.1f ℃'
                % (bd['R_prime'], bd['phi_b'], bd['Td_stability']))
            add('   7.2.3 条取较小者                : Td = %.1f ℃（%s）'
                % (res['Td'],
                   '稳定控制' if bd['Td_stability'] < bd['Td_strength'] else '强度控制'))
            add('   注：φb 借用 PKPM 按 GB51022-2015 计算的整体稳定系数，'
                '与表7.2.3 要求的 GB50017 φb 口径可能略有差异，见第九节。')
        else:
            add('   （未提供 φb，未计算稳定荷载比；Td 按表7.2.1 取 %.1f ℃）'
                % res['Td'])
        add('')
        add('  ── 6. 判定应力')
        add('   σ = R·f = %.4f × %.0f = %.2f MPa（承载力法逐时刻用此值判定）'
            % (res['R'], mat['f'], res['sigma_check']))
        add('')
        add('  ── 7. 由火灾工况荷载反算内力（双向受弯）')
    else:
        add('  ── 1. 荷载比')
        add('   按毛截面自算：R = σmax / f（无常温设计成果可借，见下）')
        add('   σmax 由四角正应力取绝对值最大，见本节第 3 条')
        add('')
        add('  ── 2. 火灾工况线荷载')
        add('   qf = %.4f kN/m（GB51249 6.3 偶然组合，见第二节）' % q)
        add('')
        add('  ── 3. 内力与应力（双向受弯）')

    add('   屋面荷载垂直分量: qx = qf·cosα = %.4f × cos%.2f° = %.4f kN/m'
        % (q, alpha, qx))
    add('   跨中弯矩        : Mx = qx·L²/8 = %.4f × %.2f² / 8 = %.4f kN·m'
        % (qx, span, qx * span ** 2 / 8.0))
    add('   屋面荷载平行分量: qy = qf·sinα = %.4f × sin%.2f° = %.4f kN/m'
        % (q, alpha, qy))
    add('   平面外计算长度  : l0y = L/(n+1) = %.2f/(%d+1) = %.2f m（拉条 %d 道）'
        % (span, n, l0y, n))
    add('   侧向弯矩        : My = qy·l0y²/8 = %.4f × %.2f² / 8 = %.4f kN·m'
        % (qy, l0y, qy * l0y ** 2 / 8.0))
    if i.get('R_override') is not None:
        add('   注：以上 Mx、My 为火灾工况线荷载的分量，供第四节第 2 条荷载比定义式')
        add('       与本节对照使用；不另作截面强度验算。')
    else:
        add('')
        add('   四角正应力: 左上 %.2f / 右上 %.2f / 左下 %.2f / 右下 %.2f MPa'
            % (st['sigma_LU'], st['sigma_RU'], st['sigma_LD'], st['sigma_RD']))
        add('   最大应力 σmax = %.2f MPa（毛截面，本程序自算）' % res['sigma_max'])
        add('   荷载比 R = σmax / f = %.2f / %.0f = %.4f'
            % (res['sigma_max'], mat['f'], res['R']))
    add('')
    if i.get('R_override') is None:
        add('  ── 4. 临界温度')
        add('   Td = %.1f ℃（GB51249 表7.2.1，%s钢，R=%.4f 线性插值）'
            % (res['Td'], '结构' if i['steel_type'] == 'structural' else '耐火', res['R']))
    if res['R_note']:
        add('   注：' + res['R_note'])
    add('')
    add('五、高大空间火灾场景与附录D 取参')
    add('  地面面积 %.0f m²，空间高度 %.1f m，檩条标高 z=%.1f m' %
        (ls['area'], ls['space_height'], ls['z']))
    add('  火源功率 %s，火灾增长 %s' %
        (POWER_CN[ap['power_used']], GROWTH_CN[ap['growth_used']]))
    add('  檩条与火源中心水平距离 x=%.1f m，火源半宽 b=%.1f m' %
        (ls['x'], ls.get('b', 0.0)))
    mu_txt = '—' if ap['mu'] is None else '%.2f m' % ap['mu']
    add('  查表结果：Tz=%.0f ℃，η=%.2f，μ=%s，β=%.4f (1/s)' %
        (ap['Tz'], ap['eta'], mu_txt, ap['beta']))
    add('  实际取用档位：面积 %d m² / 空间高度 %d m / z %d m' %
        (ap['area_used'], ap['height_used'], ap['z_used']))
    for n in ap['notes']:
        add('  ※ ' + n)
    add('  升温公式：T-Tg0 = Tz·[1-0.8e^(-βt)-0.2e^(-0.1βt)]·[η+(1-η)e^(-(x-b)/μ)]')
    add('            t 单位 s，β 单位 1/s（CECS 200:2006 式6.2.2）')
    add('')

    add('六、验算结果')
    add('  ' + '-' * 74)
    add('  %-14s %16s %16s' % ('项目', '标准火灾', '高大空间火灾'))
    add('  ' + '-' * 74)
    s, g = res['curves']['standard'], res['curves']['large_space']
    add('  %-14s %16.1f %16.1f' % ('最高气温 Tg (℃)', s['Tg_max'], g['Tg_max']))
    add('  %-14s %16.1f %16.1f' % ('构件最高温度 Tm (℃)', s['Tm'], g['Tm']))
    add('  %-14s %16.4f %16.4f' % ('ηsT(Tm)', s['eta_at_Tm'], g['eta_at_Tm']))
    add('  %-14s %16.1f %16.1f' % ('高温强度 fT (MPa)', s['fT_at_Tm'], g['fT_at_Tm']))
    add('  %-14s %16.1f %16.1f' % ('临界温度 Td (℃)', res['Td'], res['Td']))

    def fmt_t(v):
        return '>%.0f min' % i['fire_rating_min'] if v is None else '%.2f min' % v

    add('  %-14s %16s %16s' % ('承载力法失效时刻', fmt_t(s['t_capacity']), fmt_t(g['t_capacity'])))
    add('  %-14s %16s %16s' % ('达临界温度时刻', fmt_t(s['t_critical']), fmt_t(g['t_critical'])))
    add('  %-14s %16s %16s' % ('承载力法', '满足' if s['pass_capacity'] else '不满足',
                                '满足' if g['pass_capacity'] else '不满足'))
    add('  %-14s %16s %16s' % ('临界温度法', '满足' if s['pass_critical'] else '不满足',
                                 '满足' if g['pass_critical'] else '不满足'))
    add('  ' + '-' * 74)
    add('')

    add('七、温度时程关键值（每 10 min）')
    add('  %-8s %12s %12s %12s %12s' % ('t (min)', '标准Tg', '标准Ts', '高大Tg', '高大Ts'))
    target = 0.0
    while target <= i['fire_rating_min'] + 1e-6:
        idx = min(range(len(s['t_min'])), key=lambda k: abs(s['t_min'][k] - target))
        add('  %-8.0f %12.1f %12.1f %12.1f %12.1f' %
            (s['t_min'][idx], s['Tg'][idx], s['Ts'][idx], g['Tg'][idx], g['Ts'][idx]))
        target += 10.0
    add('')

    add('八、结论')
    add('  标准火灾曲线（GB51249 6.1.1，ISO 834）：%s %.0f min 耐火极限要求' %
        ('满足' if s['pass'] else '不满足', i['fire_rating_min']))
    add('  高大空间火灾曲线（CECS 200 附录D）：%s %.0f min 耐火极限要求' %
        ('满足' if g['pass'] else '不满足', i['fire_rating_min']))
    add('')
    add('九、说明与局限')
    add('  1. 有防火保护时：轻质保护层按式6.2.2-3/4 取 α=1/Ri 或 λi/di；')
    add('     非轻质保护层按式6.2.2-2，α 中已含保护层蓄热修正项。')
    add('     标准火灾下轻质保护层可用式6.2.3 近似式独立校核（steel_bridge.temperature_approx_623）。')
    add('  2. F/V 按第三节采用口径计算。无保护裸钢按开口薄壁截面两面受火计；')
    add('     若檩条上翼缘被屋面板可靠遮挡，可改用 code3（三面受火），但需工程判断，')
    add('     且火灾时屋面板可能变形脱落，鉴定宜保守取 code4。')
    add('     【有防火保护时应用 Fi/V】GB51249 6.2.2：外边缘型保护（喷涂涂料）取保护层')
    add('     内表面积，≈裸钢 F/V，程序默认沿用；非外边缘型（防火板盒式包覆）应取')
    add('     外包矩形盒 2(h+b)/A，此时请把 F/V 口径切换为 box。本程序未自动区分两者。')
    add('  3. 整体稳定：本次已按式7.2.3-2 补充稳定荷载比 R′，并按表7.2.3 取')
    add('     Td(稳定) 与表7.2.1 的 Td(强度) 较小者；承载力法仍按强度口径')
    add('     （σ = R·f）判定，整体稳定由临界温度法控制。φb 借用 PKPM 按')
    add('     GB51022-2015 计算的整体稳定系数，与表7.2.3 要求的 GB50017 φb')
    add('     口径可能略有差异，正式鉴定报告宜按 GB50017 复核 φb。')
    add('  4. 有效截面：火灾下判定「全截面有效」是按常温应力水平 σ1 比较')
    add('     得出（第四节第 1 条）。按本次要求，暂未计入高温弹性模量 E(T)')
    add('     折减对板件局部屈曲的不利影响，属偏不安全的简化，需在报告中明示；')
    add('     有可靠侧向支撑（屋面板+拉条）时按规范可仅验算强度。')
    add('  5. 两法关系：强度口径下承载力法与临界温度法理论上等价')
    add('     （Td 由 ηsT(Td)=R 反算）；本次临界温度法已含稳定折减，')
    add('     比仅验强度的承载力法更保守，判定以临界温度法为准。')
    add('     差异另来自表7.2.1/7.2.3 离散插值、ηsT 取整与时间步离散'
        '（不超过 Δt=%.3f min）。' % (i['dt'] / 60.0))
    add('  6. 附录D 仅适用于高度 ≥6m、面积 ≥500m² 的高大空间；')
    add('     表中 z 仅列出靠近顶棚的 3~4 档，越界取档已在第五节注明。')
    add('=' * 78)
    return '\n'.join(L)
