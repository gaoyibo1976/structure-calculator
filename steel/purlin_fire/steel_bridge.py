# -*- coding: utf-8 -*-
"""
钢结构计算适配层（兼容入口）。

防火升温、传热、高温材性、临界温度和保护层反算已统一迁入
structure_calc.modules.steel.fire；本文件只保留旧名称、钢材路径定位，
以及 C 型钢截面/内力/应力的既有适配逻辑，不再保留第二套防火公式。
"""
import math
import os
import sys

# Windows 控制台默认 GBK，而计算书/报告含 ²、⁻¹、℃、ε 等字符。
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def _resolve_steel_lib():
    """自动定位既有 steel 库父目录：环境变量 STEEL_LIB > vendor > 源码根 > 原路径。"""
    here = os.path.dirname(os.path.abspath(__file__))
    pkg_parent = os.path.dirname(os.path.dirname(here))
    candidates = []
    env = os.environ.get('STEEL_LIB')
    if env:
        candidates.append(env)
    candidates += [
        os.path.join(here, 'vendor'),
        pkg_parent,
        here,
        r'D:/My Python/结构计算程序',
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, 'steel', 'core', 'inward_lipped_channel.py')):
            return c
    return candidates[-1]


STEEL_LIB = _resolve_steel_lib()
if STEEL_LIB not in sys.path:
    sys.path.insert(0, STEEL_LIB)

try:
    from steel.core.steel_material_properties import get_steel_material_properties
    from steel.core.c_section_stress import calculate_bending_moments
    # 仅用于旧版 validate.py 的兼容对照；该函数内部也委托到同一防火共享库。
    from steel.core.steel_fire_protection import (
        get_structural_steel_design_strength_at_high_temp,
    )
except ImportError as exc:
    raise ImportError(
        '无法加载钢结构计算库（当前查找路径：%s）。\n'
        '请运行 check_env.py 自检；或把 steel/ 放到本程序 vendor/ 目录下，\n'
        '或用环境变量 STEEL_LIB 指定 steel/ 的父目录。\n'
        '原始错误：%s' % (STEEL_LIB, exc)
    )

from structure_calc.config.steel_fire import (
    AMBIENT_TEMPERATURE as T_G0,
    STEEL_SPECIFIC_HEAT as CS,
    STEEL_DENSITY as RHO_S,
    STEFAN_BOLTZMANN as SIGMA,
    CONVECTION_COEFFICIENT as ALPHA_C,
)
from structure_calc.modules.steel.fire.temperature import (
    standard_fire_temperature as fire_standard,
    large_space_fire_temperature as fire_large_space,
    steel_temperature_history as temperature_history,
)
from structure_calc.modules.steel.fire.heat_transfer import (
    bare_heat_transfer_coefficient as alpha_bare,
    protection_heat_transfer_coefficient as protection_alpha,
    light_protection_temperature_approx as temperature_approx_623,
)
from structure_calc.modules.steel.fire.material import (
    strength_reduction_factor as eta_sT,
    high_temperature_design_strength as steel_high_temp_strength,
)
from structure_calc.modules.steel.fire.critical_temperature import (
    critical_temperature_by_strength_ratio as critical_temperature,
)


def steel_material(grade, thickness=2.5):
    """钢材常温材性（GB 50017-2017），返回 fy / f / fv / E / rho 等。"""
    return get_steel_material_properties(grade, thickness)

# ================= 截面与檩条内力 =================
# ---------- 截面特性快速路径 ----------
_SECTION_CACHE = {}


def _section_fast(h, b, a, t, r_out):
    """
    只求毛截面几何特性（A / Ix / Iy / Wx / Wy），跳过翘曲求解。

    为什么能跳过（2026-12-08 实测，C200×70×20×2.5）：
      sectionproperties 2.1.4 的 Section(geometry=...) 强制要求几何体带网格，
      但面积 / 惯性矩 / 弹性截面模量由几何轮廓积分得出，与网格尺寸无关
      —— mesh_sizes 取 1.0 / 3.0 / 5.0 / 10.0 mm 四档，A=897.3529、
      Ix=5373914.6、Iy=561588.8、Wx=53739.1、Wy=11221.8 完全一致。
      单次耗时的大头是 calculate_warping_properties()（约 4.55 s，占 84%），
      它只产出 It（扭转常数）、Iw（翘曲常数）和剪心，耐火验算用不到。
      本路径：网格 5.0 mm + 仅几何特性，约 0.16 s，比完整算法快约 30 倍。

    结果与用户库 inward_lipped_channel_section 逐位相同（同 cee_section、
    同 n_r=8、同 r_out），已用 C200 / C80 两个规格核对。
    """
    from sectionproperties.analysis.section import Section
    from sectionproperties.pre.library.steel_sections import cee_section

    geom = cee_section(d=h, b=b, l=a, t=t, r_out=r_out, n_r=8)
    geom.create_mesh(mesh_sizes=5.0)   # 仅为满足 Section 的断言，不参与积分
    sec = Section(geometry=geom)
    sec.calculate_geometric_properties()
    xc, yc = sec.get_c()
    Ix, Iy, _ = sec.get_ic()
    Wx1, Wx2, Wy1, Wy2 = sec.get_z()
    return {'A': sec.get_area(), 'xc': xc, 'yc': yc,
            'Ix': Ix, 'Iy': Iy,
            'Wx1': Wx1, 'Wx2': Wx2, 'Wy1': Wy1, 'Wy2': Wy2}


def purlin_section(h, b, a, t, r_out=None, fv_mode='code4', fv_override=None,
                   r_ratio=3.0, warping=False):
    """
    C 型卷边槽钢（檩条）截面特性，调用原库 inward_lipped_channel_section。

    转角外圆弧半径：默认 r_out = r_ratio·t，r_ratio 默认 3.0（见下文）。
    r_ratio 仅在 r_out 为 None 时生效；r_out 直接给定（mm）时优先。

    ★ F/V 口径（2026-12-07 依据规范原文核定，取代此前不明确的 lib 口径）

    GB 51249-2017 术语 2.1.5：截面形状系数 = 钢构件的【受火表面积】/体积。
    即按「实际暴露于火灾热烟气的钢材表面」计，不是笼统的单面或双面。

    直接条文依据：
      * GB51249-2017 6.2.1 条文说明 表9 / 6.2.2 条文说明 表11
        C 型卷边槽钢（四面受火、外边缘型保护）： F/V = (2h+4b-2t)/A
        上翼缘有楼板遮挡（三面受火）：           F/V = (2h+3b-2t)/A
        矩形管（闭口，仅外表面受火）：           F/V = (a+b)/[t(a+b-2t)] ≈ 1/t
      * CECS 200:2006 附录E 表E / 续表E：同上；非外边缘型（防火板盒式包覆）
        的 C 型截面取外包矩形盒 Fi/V = 2(h+b)/A。
      * EN 1993-1-2 Table 4.2 / DIN 4102-4 / SCI P363：
        等壁厚开口截面各面均受火 Am/V = 2/t；扁钢单面受火 1/t；
        闭口空心截面仅外表面受火 1/t；沿轮廓喷涂取钢截面暴露周长，
        盒式包覆取 (2h+2b)/A。

    结论：C/Z 型冷弯薄壁檩条属【开口薄壁截面】，钢板两面均暴露于火，
    F/V 应接近 2/t（≈800 m⁻¹ @ t=2.5mm），只算单面 (1/t) 会严重低估升温。

    可选口径：
      'code4'      默认。(2h+4b+4a-2t)/A —— 表9 四面受火公式，并按术语2.1.5
                   把卷边两侧暴露面计入 (+4a)，偏保守。规范原式未列卷边项。
      'code4_plain' 表9 / 附录E 原式 (2h+4b-2t)/A（不计卷边，供对照）。
      'code3'       (2h+3b+4a-2t)/A —— 表9 三面受火（上翼缘被屋面板可靠遮挡）。
      'box'         2(h+b)/A —— 非外边缘型盒式防火保护的 Fi/V（GB51249 6.2.2）。
                   仅用于有防火板包覆的工况，裸钢不得选用。
      'double'      2(h+2b+2a)/A —— 全展开两面，≈2/t（欧标简化式）。
      'single'      (h+2b+2a)/A —— 仅单面，≈1/t；只适用于确实单面受火的工况。
      'lib'         2(h+b+a)/A —— 用户既有库公式。经核对无规范依据，比规范
                    四面受火值小约 24%，会低估升温速率、偏于不安全；保留仅供
                    复现旧结果，不得用于正式鉴定报告。
      fv_override   直接给定数值 (m⁻¹)，优先于 fv_mode。

    计算书第三节会列出全部口径数值与依据，便于核对。

    ★ 转角外圆弧半径 r_out（2026-12-08 实测反推核定；默认 r = 3.0t）

      三家口径实测结果：
        GB/T 50018-2025 表 D.1.4（现行设计国标）  r = 3.0t
            C80×40×15×2.0：A=347 / Ix=341600 / Iy=77900 / Wx=8540 / Wy=5360,3060
            C200×70×20×2.5：A=8.98cm² / Ix=538.21cm⁴
            本程序 r=3.0t：以上各项偏差 −0.07%~−0.15%，逐位吻合。
        PKPM 檩条库                              r = 3.0t（直接引用表 D.1.4）
        JG/T 380-2012 表 A5（产品行标）           r = 2.5t
            C140/C160/C200 反推偏差 0.03%~0.26%，即产品实物圆角。

      → 本程序默认 r_ratio = 3.0，与现行国标表 D.1.4 及 PKPM 完全对齐；
        需要复现行标表列值（产品实测口径）时传 r_ratio=2.5。
        两者对防火计算影响极小：C200×70×20×2.5 的 F/V 由 836.2（2.5t）
        变为 841.3 m⁻¹（3.0t），+0.6%，升温差 1~2 ℃。

      另注：GB 50018-2002 附录 B.2 的近似公式「按截面中心线计算」、不计圆角
      （A=(h+2b+2a)t），数值最大，与上面三者又不是一套口径，勿混用。
      计算书第三节会写明本次采用的 r/t 比值。
    """
    if r_out is None:
        r_out = float(r_ratio) * t
    else:
        r_out = float(r_out)

    key = (float(h), float(b), float(a), float(t), r_out, bool(warping))
    if key in _SECTION_CACHE:
        return dict(_SECTION_CACHE[key])

    if warping:
        from steel.core.inward_lipped_channel import inward_lipped_channel_section
        p = inward_lipped_channel_section(h=h, b=b, a=a, t=t, r_out=r_out)
        It, Iw, q_line = p['It'], p['Iw'], p['q']
    else:
        p = _section_fast(h, b, a, t, r_out)
        It = Iw = None
        q_line = p['A'] * RHO_S / 1e6        # 线密度 kg/m，与用户库同式
    A = p['A']
    fv_options = {
        'code4':       (2 * h + 4 * b + 4 * a - 2 * t) / A * 1000.0,
        'code4_plain': (2 * h + 4 * b - 2 * t) / A * 1000.0,
        'code3':       (2 * h + 3 * b + 4 * a - 2 * t) / A * 1000.0,
        'box':         2 * (h + b) / A * 1000.0,
        'double':      2 * (h + 2 * b + 2 * a) / A * 1000.0,
        'single':      (h + 2 * b + 2 * a) / A * 1000.0,
        'lib':         (2 * h + 2 * b + 2 * a) / A * 1000.0,
    }
    if fv_override is not None:
        F_V = float(fv_override)
    elif fv_mode in fv_options:
        F_V = fv_options[fv_mode]
    else:
        raise ValueError('fv_mode 无效: %r，可选 %s' % (fv_mode, list(fv_options)))

    out = {
        'A': A, 'Ix': p['Ix'], 'Iy': p['Iy'],
        'Wx1': p['Wx1'], 'Wx2': p['Wx2'],
        'Wy1': p['Wy1'], 'Wy2': p['Wy2'],
        'Wx': min(p['Wx1'], p['Wx2']),
        'Wy': min(p['Wy1'], p['Wy2']),
        'F_V': F_V, 'F_V_options': fv_options,
        'F_V_mode': 'override' if fv_override is not None else fv_mode,
        'F_V_lib': fv_options['lib'],          # 用户库口径（2(h+b+a)/A），仅供对照
        'It': It, 'Iw': Iw, 'q': q_line,
        'warping': bool(warping),
        'h': h, 'b': b, 'a': a, 't': t,
        'r_out': r_out, 'r_ratio': r_out / t if t else r_ratio,
        'raw': p,
    }
    if len(_SECTION_CACHE) > 64:
        _SECTION_CACHE.clear()
    _SECTION_CACHE[key] = out
    return dict(out)


def purlin_moments(q, slope_deg, span_m, brace_count=0):
    """
    檩条双向弯矩 (Mx, My)，单位 kN·m。
    q: 线荷载设计值 kN/m；slope_deg: 屋面坡度(度)；
    span_m: 跨度 m；brace_count: 拉条数量，决定平面外计算长度 l0y = L/(n+1)。

    原库 calculate_bending_moments 只接受 0/1/2 道；PKPM 檩条计算允许 3、4 道，
    故此处放宽为任意非负整数，按拉条等间距布置取 l0y = L/(n+1)，
    Mx = qy·L²/8 保持不变。0/1/2 仍走原库，保证与既有结果一致。
    """
    n = int(brace_count or 0)
    if n < 0:
        raise ValueError('拉条数量不能为负（当前 %d）' % n)
    if n in (0, 1, 2):
        return calculate_bending_moments(q, slope_deg, span_m, n)
    qy = q * math.cos(math.radians(slope_deg))
    qx = q * math.sin(math.radians(slope_deg))
    l0y = span_m / (n + 1.0)
    return qy * span_m ** 2 / 8.0, qx * l0y ** 2 / 8.0


def section_corner_stress(N, Mx_Nmm, My_Nmm, sec):
    """
    C 型钢四角正应力 (MPa)，与原库 c_section_stress.calculate_c_section_stress
    相同的公式，但复用已算好的截面，避免重复有限元网格计算。
    """
    A, Wx1, Wx2, Wy1, Wy2 = sec['A'], sec['Wx1'], sec['Wx2'], sec['Wy1'], sec['Wy2']
    return {
        'sigma_LU': N / A + Mx_Nmm / Wx1 - My_Nmm / Wy2,
        'sigma_RU': N / A + Mx_Nmm / Wx1 + My_Nmm / Wy1,
        'sigma_LD': N / A - Mx_Nmm / Wx2 - My_Nmm / Wy2,
        'sigma_RD': N / A - Mx_Nmm / Wx2 + My_Nmm / Wy1,
    }
