# -*- coding: utf-8 -*-
"""
钢梁（焊接 H 型钢）耐火验算内核：承载力法 + 临界温度法，附防火保护层设计。

计算依据：
  GB 51249-2017《建筑钢结构防火技术规范》
      3.2.2 火灾下荷载（作用）效应组合；3.2.5 基于构件的验算方法
      5.1.2 高温下结构钢强度设计值；6.1.1 标准火灾升温曲线
      6.2.1 / 6.2.2 无保护 / 有保护钢构件升温（增量法，Δt≤5s）
      7.1.3 受弯构件强度；7.1.4 受弯构件整体稳定（αb、φbT）
      7.2.1 表7.2.1 强度荷载比临界温度 T'd
      7.2.3 表7.2.3 稳定荷载比临界温度 T''d，Td = min(T'd, T''d)
      7.2.8 轻质防火保护层设计厚度（式 7.2.8-1、7.2.8-2）
  GB 50017-2017《钢结构设计标准》
      表4.4.1 钢材强度设计值；表8.1.1 截面塑性发展系数 γx；
      附录C 梁的整体稳定系数 φb
  GB 50009-2012《建筑结构荷载规范》  荷载分项系数、频遇值系数
  CECS 200:2006 6.2 及附录D  高大空间火灾空气升温（可选对比曲线）

升温迭代、高温材性、临界温度、附录D和钢材材性直接复用 steel.core 内的共享
实现（与檩条程序同一套内核，数值一致）；本模块只补充钢梁特有的截面特性、
荷载组合、整体稳定系数 φb、表7.1.4 稳定验算参数 αb 与保护层设计。
"""
import math

from steel.core.fire.appendix_d import lookup as ls_lookup, POWER_CN, GROWTH_CN
from steel.core.fire.config import AMBIENT_TEMPERATURE
from steel.core.config.steel_stability import (
    BETA_B_NO_LATERAL_SUPPORT,
    BETA_B_ONE_MIDSPAN_SUPPORT,
    BETA_B_MULTIPLE_SUPPORTS,
)
from steel.core.fire.material import (
    stability_parameter_alpha_b as alpha_b,
    bending_stability_coefficient_at_high_temp,
    strength_reduction_factor as eta_sT,
)
from steel.core.fire.protection import (
    light_protection_thermal_resistance,
)
from steel.core.fire.temperature import steel_temperature_history as temperature_history
from steel.core.fire.heat_transfer import (
    protection_heat_transfer_coefficient as protection_alpha,
    light_protection_temperature_approx as temperature_approx_623,
)
from steel.core.fire.critical_temperature import (
    critical_temperature_by_strength_ratio as critical_temperature,
    bending_critical_temperature_by_stability_ratio as critical_temperature_723,
)
from steel.core.material_properties import get_steel_material_properties as steel_material

GAMMA_STEEL = 78.5          # 钢材容重 kN/m³（GB 50009-2012 附录A）
T_G0 = AMBIENT_TEMPERATURE  # 火灾前环境温度 / 构件初始温度 ℃
GRADES = ('Q235', 'Q345', 'Q355', 'Q390', 'Q420', 'Q460')


def normalize_grade(grade):
    """Q355B / Q355C 等质量等级后缀不影响设计强度，统一映射到 GB 50017 牌号。"""
    g = str(grade).strip().upper().replace('GB', '')
    base = g.rstrip('BCDEF')
    if base not in GRADES:
        raise ValueError('钢材牌号无效：%r，可选 %s' % (grade, '/'.join(GRADES)))
    return base


# ================= 截面 =================
def welded_h_section(h, b, tw, tf):
    """
    焊接 H 型钢（双轴对称，不计焊缝和圆角）毛截面特性，单位 mm。
    精确解析式：A、Ix、Iy、Wx、Wy、ix、iy、Sx（半个截面对形心轴的面积矩）、It。
    """
    h, b, tw, tf = float(h), float(b), float(tw), float(tf)
    if h <= 0 or b <= 0 or tw <= 0 or tf <= 0:
        raise ValueError('截面尺寸必须为正')
    if tw >= b:
        raise ValueError('腹板厚度 tw 必须小于翼缘宽度 b')
    if 2 * tf >= h:
        raise ValueError('翼缘厚度 tf 必须小于 h/2')
    h0 = h - 2 * tf
    A = 2 * b * tf + h0 * tw
    Ix = (b * h ** 3 - (b - tw) * h0 ** 3) / 12.0
    Iy = 2 * (tf * b ** 3 / 12.0) + h0 * tw ** 3 / 12.0
    Sx = b * tf * (h - tf) / 2.0 + h0 ** 2 * tw / 8.0
    It = (2 * b * tf ** 3 + h0 * tw ** 3) / 3.0
    return {
        'h': h, 'b': b, 'tw': tw, 'tf': tf, 'h0': h0,
        'A': A, 'Ix': Ix, 'Iy': Iy,
        'Wx': Ix / (h / 2.0), 'Wy': Iy / (b / 2.0),
        'ix': math.sqrt(Ix / A), 'iy': math.sqrt(Iy / A),
        'Sx': Sx, 'It': It,
        'Av': h0 * tw,                         # 腹板面积（抗剪）
        'q_self': A * 1e-6 * GAMMA_STEEL,      # 自重线荷载 kN/m
        'b1_tf': (b - tw) / 2.0 / tf,          # 受压翼缘自由外伸宽厚比
        'h0_tw': h0 / tw,                      # 腹板高厚比
        'label': 'H%.0f×%.0f×%.0f×%.0f' % (h, b, tw, tf),
    }


def section_factor(sec, exposure='three', fv_mode=None, fv_override=None):
    """
    截面形状系数 F/V (m⁻¹)。GB 51249-2017 术语 2.1.5、条文说明表 9（裸钢）/ 表 11（保护层）。

      three  上翼缘与楼板/屋面围护接触不参与受火，三面受火：
             F/V = (2h+3b-2tf)/A                        —— 表9 / 表11 外边缘型
      four   四面受火：F/V = (2h+4b-2tf)/A              —— 表9 / 表11 外边缘型
      box    非外边缘型保护（防火板盒式包覆）：F/V = 2(h+b)/A —— 表11
      exact  按无焊缝圆角的薄壁H形轮廓实际暴露周长精确计算（供对照）
      override  人工给定数值 fv_override
    """
    if exposure not in ('three', 'four'):
        raise ValueError('受火工况仅支持 three 或 four，当前为 %r' % (exposure,))
    h, b, tw, tf, A = sec['h'], sec['b'], sec['tw'], sec['tf'], sec['A']
    if fv_mode in (None, 'code'):
        fv_mode = 'three' if exposure == 'three' else 'four'
    opts = {
        'three': (2 * h + 3 * b - 2 * tf) / A * 1000.0,
        'four': (2 * h + 4 * b - 2 * tf) / A * 1000.0,
        'box': 2 * (h + b) / A * 1000.0,
        # 无焊缝圆角的H形截面实际暴露周长：
        # 四面 = 2h+4b-2tw，三面（上翼缘顶面被遮挡）=2h+3b-2tw。
        'exact': (2 * h + (3 if exposure == 'three' else 4) * b - 2 * tw) / A * 1000.0,
    }
    if fv_override is not None:
        value = float(fv_override)
        if not math.isfinite(value) or value <= 0:
            raise ValueError('自定义 F/V 必须给出大于 0 的有限数值 (m⁻¹)')
        return value, 'override', opts
    if fv_mode == 'override':
        raise ValueError('F/V 口径为 override 时必须给出大于 0 的 fv_override')
    if fv_mode not in ('three', 'four', 'box', 'exact'):
        raise ValueError('F/V 口径无效：%r' % fv_mode)
    if fv_mode == 'three' and exposure != 'three':
        raise ValueError('受火工况为四面受火时，F/V 口径不能选 three（三面受火）')
    if fv_mode == 'four' and exposure != 'four':
        raise ValueError('受火工况为三面受火时，F/V 口径应选 three；'
                         '如需按四面受火保守取值，请把受火工况也改为 four')
    return opts[fv_mode], fv_mode, opts


def emissivity(sec, exposure='three', eps='auto'):
    """表 6.2.1 综合辐射率 ε。auto 时按受火工况和上翼缘宽高比自动取用。"""
    if eps is None or eps == 'auto':
        if exposure == 'three':
            ratio = sec['b'] / sec['h']
            if ratio >= 0.5:
                return 0.5, '表6.2.1 类型3（楼板/围护在上翼缘，b/h=%.2f≥0.5）' % ratio
            return 0.7, '表6.2.1 类型4（楼板/围护在上翼缘，b/h=%.2f<0.5）' % ratio
        return 0.7, '表6.2.1 类型1（四面受火）'
    e = float(eps)
    if not 0.0 < e <= 1.0:
        raise ValueError('综合辐射率 ε 应在 (0, 1] 区间')
    return e, '人工指定'


def plastic_factor(sec, fy, gamma_x='auto'):
    """
    截面塑性发展系数 γx（GB 50017-2017 表 8.1.1 及其注）。
    工字形截面 γx=1.05；受压翼缘自由外伸宽厚比 b1/t 在 13εk~15εk 之间时取 1.0。
    """
    eps_k = math.sqrt(235.0 / fy)
    ratio = sec['b1_tf']
    if gamma_x in (None, 'auto'):
        if ratio <= 13 * eps_k:
            g, why = 1.05, 'b1/t=%.2f ≤ 13εk=%.2f，取 1.05' % (ratio, 13 * eps_k)
        elif ratio <= 15 * eps_k:
            g, why = 1.0, 'b1/t=%.2f 介于 13εk=%.2f 与 15εk=%.2f 之间，按表8.1.1注取 1.0' % (
                ratio, 13 * eps_k, 15 * eps_k)
        else:
            raise ValueError('受压翼缘自由外伸宽厚比 b1/t=%.2f 超过 15εk=%.2f，'
                             '常温下即不满足 GB50017 表8.1.1 宽厚比限值' % (ratio, 15 * eps_k))
        return g, why, eps_k
    g = float(gamma_x)
    if not 1.0 <= g <= 1.05:
        raise ValueError('γx 应在 [1.0, 1.05] 区间')
    return g, '人工指定', eps_k


# ================= 整体稳定系数 φb =================
def _beta_b(load_pos, xi, interior_support_count=0):
    """
    GB 50017-2017 表 C.0.1 的等效弯矩系数 βb。

    interior_support_count 为跨度内部的等距侧向支承点数量（不含两端支座）：
      0      项次1~4，跨中无侧向支承，按 ξ 与2.0比较；
      1      项次5~7，跨度中点一个侧向支承点；
      >=2    项次8~9，跨中不少于两个等距离侧向支承点。
    """
    if load_pos not in ('uniform_top', 'uniform_bottom', 'point_top', 'point_bottom'):
        raise ValueError('荷载作用位置无效：%r' % (load_pos,))
    count = int(interior_support_count)
    if count < 0:
        raise ValueError('跨内侧向支承点数量不能为负')
    if count == 0:
        (a, b), high = BETA_B_NO_LATERAL_SUPPORT[load_pos]
        return a + b * xi if xi <= 2.0 else high
    if count == 1:
        return BETA_B_ONE_MIDSPAN_SUPPORT[load_pos]
    return BETA_B_MULTIPLE_SUPPORTS[load_pos]


def overall_stability_coefficient(sec, fy, span_m, lateral):
    """
    常温下受弯构件整体稳定系数 φb（GB 50017-2017 附录 C）。

    lateral:
      {'mode': 'restrained'}                      受压翼缘有可靠侧向支承（铺板/檩条+拉条
                                                  牢固相连），按 GB50017 6.2.1 可不计算
                                                  整体稳定，返回 φb = 1.0 供显示与
                                                  R' 口径使用，并标记稳定分支不适用
      {'mode': 'braced', 'l1_m': 2.85,
       'load': 'uniform_top'|'uniform_bottom'|'point_top'|'point_bottom',
       'beta_b': 可选}                           侧向支承点间距 l1（m），按附录C 计算
      {'mode': 'manual', 'phi_b': 0.9}            直接给定；高温式7.1.4-2按未修正φb使用

    braced 时 info['phi_raw'] 为 GB50017 公式算得的未修正稳定系数；
    返回的 phi 为常温验算使用的值（φb>0.6 时取 φb'）。GB51249 式7.1.4-2
    要求传未修正的 φb，不能传这里已修正的返回值。
    """
    mode = (lateral or {}).get('mode', 'restrained')
    if mode == 'restrained':
        return 1.0, {'mode': mode, 'stability_applicable': False, 'phi_raw': 1.0,
                     'note': '受压翼缘有可靠侧向支承，按GB50017 6.2.1不计算整体稳定；'
                             '承载力法不再执行7.1.4稳定分支'}
    if mode == 'manual':
        pb = float(lateral.get('phi_b') or 0)
        if not 0.0 < pb <= 1.0:
            raise ValueError('人工给定的 φb 应在 (0, 1] 区间')
        return pb, {'mode': mode, 'stability_applicable': True, 'phi_raw': pb,
                    'note': '人工指定 φb=%.4f（高温式按未修正φb使用）' % pb}
    if mode != 'braced':
        raise ValueError('整体稳定模式无效：%r' % mode)

    l1 = float(lateral.get('l1_m') or 0)
    if l1 <= 0:
        raise ValueError('侧向支承点间距 l1 必须大于 0')
    if l1 > span_m + 1e-9:
        raise ValueError('侧向支承点间距 l1(%.2f m) 不能大于跨度 %.2f m' % (l1, span_m))
    load = lateral.get('load', 'uniform_top')
    if load not in ('uniform_top', 'uniform_bottom', 'point_top', 'point_bottom'):
        raise ValueError('荷载作用位置无效：%r' % load)
    h, b, tf, A, Wx, iy = sec['h'], sec['b'], sec['tf'], sec['A'], sec['Wx'], sec['iy']
    eps_k = math.sqrt(235.0 / fy)
    lam_y = l1 * 1000.0 / iy
    xi = l1 * 1000.0 * tf / (b * h)
    braced = l1 < span_m - 1e-9          # 跨内有侧向支承点
    interior_support_count = 0
    if lateral.get('beta_b') is not None:
        beta = float(lateral['beta_b'])
        if not math.isfinite(beta) or beta <= 0:
            raise ValueError('人工给定的 βb 必须为大于 0 的有限数值')
        src = '人工指定'
    elif braced:
        segments = span_m / l1
        nearest_segments = int(round(segments))
        if nearest_segments < 2 or abs(segments - nearest_segments) > 1e-6 * max(1, nearest_segments):
            raise ValueError(
                '自动计算 βb 要求 l1 为跨度的整数分之一（等间距侧向支承），'
                '当前 l1=%.3fm、L=%.3fm；请调整 l1 或人工给定 beta_b' % (l1, span_m)
            )
        interior_support_count = nearest_segments - 1
        beta = _beta_b(load, xi, interior_support_count)
        if interior_support_count == 1:
            item = {'uniform_top': 5, 'uniform_bottom': 6,
                    'point_top': 7, 'point_bottom': 7}[load]
            src = '表C.0.1 项次%d（跨度中点一个侧向支承点）' % item
        else:
            item = 8 if load.endswith('top') else 9
            src = '表C.0.1 项次%d（跨中%d个等距侧向支承点）' % (item, interior_support_count)
    else:
        beta, src = _beta_b(load, xi), '表C.0.1（跨中无侧向支承，ξ=%.3f）' % xi
    phi_raw = (beta * 4320.0 / lam_y ** 2 * (A * h / Wx)
               * math.sqrt(1.0 + (lam_y * tf / (4.4 * h)) ** 2) * eps_k ** 2)
    if phi_raw > 0.6:
        phi = min(1.07 - 0.282 / phi_raw, 1.0)
        corr = 'φb>0.6，按式(C.0.1-7)修正'
    else:
        phi, corr = phi_raw, 'φb≤0.6，不修正'
    return phi, {'mode': mode, 'stability_applicable': True, 'l1_m': l1, 'load': load,
                 'lambda_y': lam_y, 'xi': xi, 'beta_b': beta, 'beta_source': src,
                 'interior_support_count': interior_support_count,
                 'phi_raw': phi_raw, 'correction': corr, 'braced': braced}


# ================= 荷载组合 =================
def load_combination(loads, q_self, gamma_0T=1.0):
    """
    GB 51249-2017 3.2.2（偶然组合）与常温基本组合的线荷载。

      火灾：qf = γ0T·[γG·(gk+自重) + ψf·qk (+ ψw·wk)]，γG 一般取 1.0
      常温：qn = γG'·(gk+自重) + γQ·qk            （仅作常温承载能力复核）
    受弯构件按 3.2.5-1 不考虑热膨胀效应，STk = 0；风荷载仅在其有利/不利
    需评估时参与（ψw=0.4），屋面钢梁通常为风吸力，默认不计。
    """
    g_k = float(loads.get('dead') or 0.0) + (q_self if loads.get('self_weight', True) else 0.0)
    q_k = float(loads.get('live') or 0.0)
    w_k = float(loads.get('wind') or 0.0)
    g0 = float(loads.get('gamma_0T', gamma_0T))
    gG = float(loads.get('gamma_G_fire', 1.0))
    pf = float(loads.get('psi_f', 0.5))
    pw = float(loads.get('psi_w', 0.4))
    gGn = float(loads.get('gamma_G', 1.3))
    gQn = float(loads.get('gamma_Q', 1.5))
    if g_k < 0 or q_k < 0 or w_k < 0:
        raise ValueError('恒载、活载、风荷载不能为负')
    q_fire = g0 * (gG * g_k + pf * q_k + pw * w_k)
    q_norm = gGn * g_k + gQn * q_k
    return {
        'g_k': g_k, 'q_k': q_k, 'w_k': w_k, 'gamma_0T': g0, 'gamma_G_fire': gG,
        'psi_f': pf, 'psi_w': pw, 'gamma_G': gGn, 'gamma_Q': gQn,
        'q_fire': q_fire, 'q_norm': q_norm,
    }


# ================= 防火保护层设计 =================
def design_protection(protection, Td, fv_protected, tm_min):
    """
    按 GB 51249-2017 7.2.8 由临界温度反算轻质防火保护层参数。

      design_expanding      : Ri = 5×10⁻⁵ / {[ (Td−T0)/tm + 0.2 ]² − 0.044} · Fi/V
      design_non_expanding  : di = Ri·λi
    适用条件：标准火灾 + 轻质保护层 + Td ≤ 700℃（条文说明 7.2.8）。
    """
    if protection is None:
        return None, None
    kind = protection.get('kind')
    if kind not in ('design_expanding', 'design_non_expanding'):
        return None, None
    if Td > 700.0:
        info_note = '临界温度 Td=%.1f℃ > 700℃，式 7.2.8 的拟合条件不满足，' \
                    '仅以其作为初值，最终以 6.2.2 增量法试算为准' % Td
    else:
        info_note = None
    tm = tm_min * 60.0
    if Td <= T_G0 or tm <= 0:
        raise ValueError('临界温度必须大于初始温度且耐火极限大于 0')
    Ri = light_protection_thermal_resistance(Td, T_G0, tm, fv_protected)
    info = {'kind': kind, 'Ri_formula': Ri, 'alpha_formula': 1.0 / Ri, 'note': info_note}
    if kind == 'design_expanding':
        return {'kind': 'expanding', 'Ri': Ri}, info
    lam = float(protection.get('lambda_i') or 0)
    if lam <= 0:
        raise ValueError('非膨胀型保护层设计需给出等效热传导系数 λi (W/(m·℃))')
    info.update({'lambda_i': lam})
    return {'kind': 'non_expanding', 'di': Ri * lam, 'lam_i': lam,
            'di_mm': Ri * lam * 1000.0}, info


def refine_design(prot, info, Td, F_V, rating, dt, fire_type, round_mm=1.0):
    """
    用 6.2.2 增量法校核式 7.2.8 的设计值，不满足时按条文说明 7.2.8 的试算步骤
    加大保护层热阻（二分法），直至标准火灾下设计耐火极限时刻 Tm ≤ Td。

    式 6.2.3 / 7.2.8 是增量法的拟合式，在 Td≈600~700℃ 区间可比增量法低
    数摄氏度；若直接采用拟合值，按 6.2.2 复核会出现 Tm 略大于 Td 的情况，
    故本程序恒以增量法结果为最终判定依据。
    """
    def Tm_of(p):
        return max(temperature_history('standard', F_V, rating, dt=dt,
                                          protection=p, fire_type=fire_type)[1])

    info = dict(info or {})
    Tm0 = Tm_of(prot)
    info['Tm_formula'] = Tm0
    info['refined'] = False
    if Tm0 <= Td:
        if prot['kind'] == 'non_expanding':
            di_mm = math.ceil(prot['di_mm'] / round_mm - 1e-9) * round_mm
            prot = dict(prot, di=di_mm / 1000.0, di_mm=di_mm)
            info['di_mm'] = di_mm
        info['text'] = _design_text(prot, info)
        return prot, info
    # 拟合值偏小：在 [x0, 20·x0] 内二分搜索
    kind = prot['kind']
    x0 = prot['Ri'] if kind == 'expanding' else prot['di']
    lo, hi = x0, x0
    p = dict(prot)
    for _ in range(60):
        hi *= 2.0
        p['Ri' if kind == 'expanding' else 'di'] = hi
        if Tm_of(p) <= Td or hi > x0 * 1e4:
            break
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        p['Ri' if kind == 'expanding' else 'di'] = mid
        if Tm_of(p) > Td:
            lo = mid
        else:
            hi = mid
        if hi - lo < x0 * 1e-5:
            break
    x_req = hi
    if kind == 'expanding':
        out = {'kind': 'expanding', 'Ri': x_req}
        info['Ri'] = x_req
    else:
        di_mm = math.ceil(x_req * 1000.0 / round_mm - 1e-9) * round_mm
        out = {'kind': 'non_expanding', 'di': di_mm / 1000.0,
               'lam_i': prot['lam_i'], 'di_mm': di_mm}
        info['di_exact_mm'] = x_req * 1000.0
        info['di_mm'] = di_mm
    info['refined'] = True
    info['Tm_refined'] = Tm_of(out)
    info['text'] = _design_text(out, info)
    return out, info


def _design_text(prot, info):
    lam = info.get('lambda_i')
    if prot['kind'] == 'expanding':
        if info.get('refined'):
            return ('膨胀型防火涂料：式7.2.8 得 Ri=%.4f m²·℃/W，增量法复核 Tm=%.1f℃ > Td，'
                    '试算加大至 Ri=%.4f m²·℃/W（α = 1/Ri = %.3f W/(m²·℃)，复核 Tm=%.1f℃）'
                    % (info['Ri_formula'], info['Tm_formula'], info['Ri'], 1.0 / info['Ri'],
                       info['Tm_refined']))
        return ('膨胀型防火涂料等效热阻 Ri = %.4f m²·℃/W（α = 1/Ri = %.3f W/(m²·℃)）'
                % (info['Ri_formula'], info['alpha_formula']))
    if info.get('refined'):
        return ('非膨胀型涂料/防火板（λi=%.3f W/(m·℃)）：式7.2.8 得 di=%.2f mm，增量法复核 '
                'Tm=%.1f℃ > Td，试算加大至 di=%.2f mm，取 %.0f mm（α = λi/di = %.3f W/(m²·℃)，'
                '复核 Tm=%.1f℃）' % (lam, info['Ri_formula'] * lam * 1000.0, info['Tm_formula'],
                                    info['di_exact_mm'], info['di_mm'],
                                    lam / prot['di'], info['Tm_refined']))
    di_mm = prot['di_mm']
    return ('非膨胀型涂料/防火板（λi=%.3f W/(m·℃)）：di = Ri·λi = %.4f×%.3f = %.2f mm，取 %.0f mm'
            '（α = λi/di = %.3f W/(m²·℃)）' % (lam, info['Ri_formula'], lam,
                                             info['Ri_formula'] * lam * 1000.0, di_mm,
                                             lam / (di_mm / 1000.0)))


# ================= 主流程 =================
def _safe_eta(Ts, steel_type='structural'):
    """超过1000℃规范已不适用，视同强度丧失。"""
    try:
        return eta_sT(Ts, steel_type)
    except ValueError:
        return 0.0


def _first_crossing(t_list, values, limit, mode):
    for t, v in zip(t_list, values):
        if (mode == 'ge' and v >= limit) or (mode == 'le' and v <= limit):
            return t
    return None


def verify_beam(case):
    """完整验算，返回结果字典（含温度时程）。"""
    c = case
    # ---- 材料与截面 ----
    grade = normalize_grade(c.get('grade', 'Q355'))
    sec_cfg = c.get('section') or {}
    sec = welded_h_section(sec_cfg.get('h'), sec_cfg.get('b'),
                           sec_cfg.get('tw'), sec_cfg.get('tf'))
    tf_max = sec['tf']
    mat = steel_material(grade, tf_max)
    f, fy, fv, E = mat['f'], mat['fy'], mat['fv'], mat['E']
    steel_type = c.get('steel_type', 'structural')
    if steel_type not in ('structural', 'fire_resistant'):
        raise ValueError('钢材类型无效：%r' % steel_type)

    span = float(c.get('span_m') or 0)
    if span <= 0:
        raise ValueError('跨度必须大于 0')
    rating = float(c.get('fire_rating_min') or 0)
    if rating <= 0:
        raise ValueError('耐火极限必须大于 0')
    dt = float(c.get('dt') or 5.0)
    if not 0 < dt <= 5.0:
        raise ValueError('时间步长 Δt 必须 ≤ 5 s（GB51249 6.2.1）')

    exposure = c.get('exposure', 'three')
    if exposure not in ('three', 'four'):
        raise ValueError('受火工况无效：%r' % exposure)
    eps, eps_src = emissivity(sec, exposure, c.get('epsilon', 'auto'))
    F_V, fv_mode, fv_opts = section_factor(sec, exposure, c.get('fv_mode', 'three' if exposure == 'three' else 'four'),
                                            c.get('fv_override'))

    gamma_x, gx_why, eps_k = plastic_factor(sec, fy, c.get('gamma_x', 'auto'))
    net_factor = float(c.get('net_factor') or 1.0)
    if not 0 < net_factor <= 1.0:
        raise ValueError('净截面系数应在 (0, 1] 区间')
    Wn = sec['Wx'] * net_factor
    phi_b, phi_info = overall_stability_coefficient(sec, fy, span, c.get('lateral') or {'mode': 'restrained'})
    stability_applicable = phi_info.get('stability_applicable', True)
    phi_b_raw = phi_info.get('phi_raw', phi_b)

    # ---- 荷载 ----
    lc = load_combination(c.get('loads') or {}, sec['q_self'])
    qf, qn = lc['q_fire'], lc['q_norm']
    Mf, Vf = qf * span ** 2 / 8.0, qf * span / 2.0
    Mn, Vn = qn * span ** 2 / 8.0, qn * span / 2.0

    # ---- 荷载比与临界温度 ----
    sigma_s = Mf * 1e6 / (gamma_x * Wn)                 # 强度应力（火灾组合）
    sigma_gross = Mf * 1e6 / sec['Wx']                 # 式7.1.4-1：M/W ≤ φbT·fT
    sigma_st = Mf * 1e6 / (phi_b * sec['Wx'])          # 仅用于式7.2.3-2 的 R' 及其报告
    R = sigma_s / f
    R_prime = sigma_st / f
    Td_s = critical_temperature(R, steel_type)
    Td_st = critical_temperature_723(R_prime, phi_b, steel_type)
    Td = min(Td_s, Td_st)

    notes = []
    if R < 0.30:
        notes.append('R=%.4f < 0.30，表7.2.1 下限，按 0.30 取 T\'d=%.1f℃（偏保守）' % (R, Td_s))
    elif R > 0.90:
        notes.append('R=%.4f > 0.90，表7.2.1 上限，按 0.90 取 T\'d=%.1f℃（常温即已超限）' % (R, Td_s))
    if R_prime < 0.30:
        notes.append('R\'=%.4f < 0.30，表7.2.3 下限，按 0.30 取 T\'\'d=%.1f℃（偏保守）' % (R_prime, Td_st))
    elif R_prime > 0.90:
        notes.append('R\'=%.4f > 0.90，表7.2.3 上限，按 0.90 取 T\'\'d=%.1f℃' % (R_prime, Td_st))

    # ---- 防火保护 ----
    fire_type = c.get('fire_type', 'fiber')
    if fire_type not in ('fiber', 'hydrocarbon'):
        raise ValueError('标准火灾类型无效：%r' % fire_type)
    prot_cfg = c.get('protection')
    if prot_cfg in (None, '', {'kind': 'none'}):
        prot_cfg = None
    if prot_cfg is not None and not isinstance(prot_cfg, dict):
        raise ValueError('防火保护参数格式错误')
    design_info = None
    if prot_cfg and prot_cfg.get('kind') in ('design_expanding', 'design_non_expanding'):
        prot, design_info = design_protection(prot_cfg, Td, F_V, rating)
        prot, design_info = refine_design(prot, design_info, Td, F_V, rating, dt, fire_type,
                                          float(prot_cfg.get('round_mm') or 1.0))
    else:
        prot = prot_cfg
    if prot is not None:
        kind = prot.get('kind')
        need = {'expanding': ('Ri',), 'non_expanding': ('di', 'lam_i'),
                'non_light': ('di', 'lam_i', 'rho_i', 'c_i'), 'alpha': ('alpha',)}
        if kind not in need:
            raise ValueError('防火保护类型无效：%r' % kind)
        prot = dict(prot)
        for k in need[kind]:
            v = prot.get(k)
            if k == 'di' and v is None and prot.get('di_mm') is not None:
                v = prot['di_mm'] / 1000.0
            if v is None or float(v) <= 0:
                raise ValueError('防火保护参数 %s 必须给出大于 0 的数值' % k)
            prot[k] = float(v)
    alpha_fixed = protection_alpha(prot, F_V)

    # ---- 温度时程与验算 ----
    ls_cfg = c.get('large_space')
    ls_params = None
    ap = None
    if ls_cfg:
        ap = ls_lookup(float(ls_cfg.get('area') or 0), float(ls_cfg.get('space_height') or 0),
                       float(ls_cfg.get('z') or 0), ls_cfg.get('power_type', 'medium'),
                       ls_cfg.get('growth_rate', 'fast'))
        ls_params = dict(Tz=ap['Tz'], eta=ap['eta'], mu=ap['mu'], beta=ap['beta'],
                         x=float(ls_cfg.get('x') or 0.0), b=float(ls_cfg.get('b') or 0.0))
    curves = {}
    for name in (['standard'] + (['large_space'] if ls_params else [])):
        kw = dict(protection=prot, epsilon=eps, dt=dt, fire_type=fire_type)
        if name == 'large_space':
            kw['large_space'] = ls_params
        t_list, Ts_list, Tg_list = temperature_history(name, F_V, rating, **kw)
        Tm = max(Ts_list)
        # 承载力法：强度 M/(γx·Wn) ≤ fT；整体稳定 M/(φbT·W) ≤ fT
        strength_ok, stab_ok, t_strength, t_stab = [], [], None, None
        for t, Ts in zip(t_list, Ts_list):
            fT = _safe_eta(Ts, steel_type) * f
            if sigma_s > fT:
                if t_strength is None:
                    t_strength = t
                strength_ok.append(False)
            else:
                strength_ok.append(True)
            if stability_applicable:
                phi_bT = bending_stability_coefficient_at_high_temp(
                    alpha_b(Ts, steel_type), phi_b_raw
                )
                if sigma_gross > phi_bT * fT:
                    if t_stab is None:
                        t_stab = t
                    stab_ok.append(False)
                else:
                    stab_ok.append(True)
        t_cap = None
        for tt in (t_strength, t_stab):
            if tt is not None and (t_cap is None or tt < t_cap):
                t_cap = tt
        t_crit = _first_crossing(t_list, Ts_list, Td, 'ge')
        if name == 'standard' and fire_type == 'fiber' and prot is not None and Tm <= 700.0:
            approx = temperature_approx_623(alpha_fixed, F_V, rating * 60.0)
        else:
            approx = None
        phi_bT_at_Tm = (
            bending_stability_coefficient_at_high_temp(alpha_b(Tm, steel_type), phi_b_raw)
            if stability_applicable else None
        )
        curves[name] = {
            't_min': t_list, 'Ts': Ts_list, 'Tg': Tg_list,
            'Tm': Tm, 'Tg_max': max(Tg_list), 'eta_at_Tm': _safe_eta(Tm, steel_type),
            'fT_at_Tm': _safe_eta(Tm, steel_type) * f,
            't_strength': t_strength, 't_stability': t_stab, 't_capacity': t_cap,
            't_critical': t_crit,
            'stability_applicable': stability_applicable,
            'phi_bT_at_Tm': phi_bT_at_Tm,
            'pass_capacity': all(strength_ok) and all(stab_ok),
            'pass_strength': all(strength_ok),
            'pass_stability': all(stab_ok) if stability_applicable else True,
            'pass_critical': t_crit is None,
            'approx_Tm_623': approx,
        }
        curves[name]['pass'] = curves[name]['pass_capacity'] and curves[name]['pass_critical']

    # ---- 常温复核 ----
    eps_limit = 15 * eps_k
    normal = {
        'q': qn, 'M': Mn, 'V': Vn,
        'sigma': Mn * 1e6 / (gamma_x * Wn),
        'sigma_st': Mn * 1e6 / (phi_b * sec['Wx']),
        'tau': Vn * 1e3 * sec['Sx'] / (sec['Ix'] * sec['tw']),
        'f': f, 'fv': fv,
        'strength_ok': Mn * 1e6 / (gamma_x * Wn) <= f,
        'stability_applicable': stability_applicable,
        'stability_ok': (Mn * 1e6 / (phi_b * sec['Wx']) <= f
                         if stability_applicable else True),
        'shear_ok': Vn * 1e3 * sec['Sx'] / (sec['Ix'] * sec['tw']) <= fv,
        'flange_ok': sec['b1_tf'] <= eps_limit,
        'web_ok': sec['h0_tw'] <= 80 * eps_k,
    }
    normal['ok'] = all(normal[k] for k in ('strength_ok', 'stability_ok', 'shear_ok', 'flange_ok', 'web_ok'))

    return {
        'input': c,
        'grade': grade, 'material': mat, 'section': sec,
        'epsilon': eps, 'epsilon_source': eps_src,
        'F_V': F_V, 'F_V_mode': fv_mode, 'F_V_options': fv_opts,
        'gamma_x': gamma_x, 'gamma_x_note': gx_why, 'eps_k': eps_k, 'Wn': Wn,
        'phi_b': phi_b, 'phi_b_raw': phi_b_raw, 'phi_b_info': phi_info,
        'loads': lc, 'M_fire': Mf, 'V_fire': Vf,
        'sigma_strength': sigma_s, 'sigma_stability': sigma_st,
        'R': R, 'R_prime': R_prime,
        'Td_strength': Td_s, 'Td_stability': Td_st, 'Td': Td,
        'Td_note': '；'.join(notes), 'steel_type': steel_type,
        'protection': prot, 'design': design_info, 'alpha': alpha_fixed,
        'large_space': ls_params, 'appendix_d': ap, 'fire_type': fire_type, 'dt': dt,
        'curves': curves, 'normal': normal,
        'overall_pass': all(cv['pass'] for cv in curves.values()),
        'overall_Tm': max(cv['Tm'] for cv in curves.values()),
    }


DEFAULT_CASE = {
    'name': '屋面简支钢梁 H400×200×8×8',
    'section': {'h': 400.0, 'b': 200.0, 'tw': 8.0, 'tf': 8.0},
    'grade': 'Q355B',
    'span_m': 11.4,
    'exposure': 'three',
    'fv_mode': 'three',
    'epsilon': 'auto',
    'lateral': {'mode': 'restrained'},
    'gamma_x': 'auto',
    'net_factor': 1.0,
    'loads': {'dead': 2.1, 'live': 3.0, 'self_weight': True,
              'gamma_0T': 1.0, 'gamma_G_fire': 1.0, 'psi_f': 0.5,
              'gamma_G': 1.3, 'gamma_Q': 1.5, 'wind': 0.0},
    'fire_rating_min': 90.0,
    'steel_type': 'structural',
    'fire_type': 'fiber',
    'protection': None,
    'large_space': None,
    'dt': 5.0,
}
