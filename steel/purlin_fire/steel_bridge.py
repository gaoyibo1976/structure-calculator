# -*- coding: utf-8 -*-
"""
适配层：把用户既有钢结构计算库封装成本程序需要的接口，并修正其中的错误。

依赖库位置（自动探测，无需配置）：
    环境变量 STEEL_LIB > 随包 vendor/steel > 项目根目录 > 原机绝对路径
运行环境：随包 runtime/python.exe（Python 3.7，含 numpy / scipy /
    matplotlib / sectionproperties）；也可用任意装齐依赖的 Python 3.7/3.8。
    整个文件夹拷到别的电脑无需安装任何软件。

相对用户原库所作的修正：
  1. 【时间单位】CECS 200:2006 式(6.2.2) 中 t 的单位是 s，β 量级为 1/s；
     原库 get_high_space_fire_temperature / get_steel_temperature_time_history_high_space
     把 t_min（分钟）直接代入 exp(-βt)，60min 时升温仅为规范值的约 1/8，
     结果严重偏于不安全。本模块内部时间轴统一用 s。
     GB 51249-2017 式(6.1.1) 标准火灾曲线的 t 用 min，两者不可混用。
  2. 【附录D 查表】原库 get_high_space_fire_parameters 只有 4 个参数，
     把 height 同时当作空间高度和测点高度 z，遍历后返回第一个命中，
     无法分别指定空间高度与檩条标高；且 6000 m² 只录了 4m 一档。
     改用 appendix_d.lookup（完整表 + 5 个参数 + 越界提示）。
  3. 【传热系数 α】原库温度时程函数接收固定标量 α，但 GB 51249-2017
     式(6.2.1-3) 的 α = αc + 辐射项，随 (Tg, Ts) 逐步变化，本模块逐步重算。
  4. 【檩条受力】原库按单轴弯矩 M=qL²/8 的简化只在 main.py 的旧实现里；
     改用原库 c_section_stress.calculate_bending_moments，
     考虑屋面坡度分解 qx/qy 与拉条数量决定的平面外计算长度（双向受弯）。

计算依据：
  GB 51249-2017《建筑钢结构防火技术规范》5.1.2 / 6.1.1 / 6.2.1 / 6.2.2 / 7.2.1
  CECS 200:2006《建筑钢结构防火技术规范》6.2 及附录D（高大空间火灾升温）
  GB 50017-2017《钢结构设计标准》钢材强度设计值
"""
import math
import os
import sys

# Windows 控制台默认 GBK，而计算书/报告含 ²、⁻¹、℃、ε 等字符。
# 绿色包以 -E -s 启动（会忽略 PYTHONIOENCODING 等环境变量），故在此主动
# 统一标准输出编码，避免双击 bat、CMD 运行或重定向到文件时 UnicodeEncodeError。
# 所有入口（main / validate / gui / check_env）都会经本模块加载，一处生效即可。
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def _resolve_steel_lib():
    """
    自动定位用户既有钢结构计算库 steel/ 的父目录，使整个文件夹可整体拷走。
    优先级：环境变量 STEEL_LIB > 随包 vendor/ > 源码库根（上两级）> 项目根目录 >
    原机绝对路径。不改动用户原库文件，随包 vendor/ 只是只读副本。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    # 入源码库后本模块位于 <库根>/steel/purlin_fire/，上两级即库根；
    # 绿色包形态下该层不含 steel/core/inward_lipped_channel.py，判断会自然跳过。
    pkg_parent = os.path.dirname(os.path.dirname(here))
    candidates = []
    env = os.environ.get('STEEL_LIB')
    if env:
        candidates.append(env)
    candidates += [
        os.path.join(here, 'vendor'),
        pkg_parent,
        here,
        r'D:/My Python/结构计算程序',      # 兼容原机
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, 'steel', 'core', 'inward_lipped_channel.py')):
            return c
    return candidates[-1]                  # 找不到就留给 ImportError 报出


STEEL_LIB = _resolve_steel_lib()
if STEEL_LIB not in sys.path:
    sys.path.insert(0, STEEL_LIB)

try:
    from steel.core.steel_fire_protection import (
        get_standard_fire_temperature,
        get_structural_steel_design_strength_at_high_temp,
        get_critical_temperature_by_R,
        get_critical_temperature_by_R_prime,
        get_comprehensive_emissivity,
        get_expanding_coating_equivalent_thermal_resistance,
        _get_heat_transfer_non_lightweight,
    )
    from steel.core.steel_material_properties import get_steel_material_properties
    from steel.core.c_section_stress import calculate_bending_moments
    # inward_lipped_channel 不在此处导入：它在模块级 import sectionproperties，
    # 而 sectionproperties 导入本身要约 1.1 s（shapely / triangle / scipy 链）。
    # 改为按需导入（见 _section_fast / purlin_section），界面启动即可秒开。
except ImportError as exc:
    raise ImportError(
        '无法加载钢结构计算库（当前查找路径：%s）。\n'
        '请运行 check_env.py 自检；或把 steel/ 放到本程序 vendor/ 目录下，\n'
        '或用环境变量 STEEL_LIB 指定 steel/ 的父目录。\n'
        '原始错误：%s' % (STEEL_LIB, exc)
    )

# ---------- 物理常数（GB 51249-2017 表5.1.1 / 6.2.1） ----------
T_G0 = 20.0          # 火灾前环境温度 (℃)
CS = 600.0           # 钢材比热容 J/(kg·℃)
RHO_S = 7850.0       # 钢材密度 kg/m³
SIGMA = 5.67e-8      # 斯蒂芬-玻尔兹曼常数 W/(m²·K⁴)
ALPHA_C = 25.0       # 对流传热系数 W/(m²·℃)


# ================= 火灾升温曲线 =================
def fire_standard(t_min, fire_type='fiber'):
    """标准火灾升温曲线。t_min 单位 min。GB 51249-2017 式(6.1.1)"""
    return get_standard_fire_temperature(t_min, fire_type, T_G0)


def fire_large_space(t_sec, x, Tz, beta, b=0.0, eta=1.0, mu=None):
    """
    高大空间火灾空气升温。CECS 200:2006 式(6.2.2)

        T(x,z,t) - Tg0 = Tz·[1 - 0.8e^(-βt) - 0.2e^(-0.1βt)]
                          ·[η + (1-η)e^(-(x-b)/μ)]      (x ≥ b)
        x < b 时方括号取 1

    ★ t_sec 单位必须是 s（β 为 1/s）。这是本模块对原库的关键修正。
    Tz、η、μ、β 由 appendix_d.lookup 按 (面积, 空间高度, z, 功率, 增长类型) 查取。
    mu=None 表示表中该档 η=1.00（水平衰减恒为 1），μ 不参与计算。
    """
    time_factor = 1.0 - 0.8 * math.exp(-beta * t_sec) - 0.2 * math.exp(-0.1 * beta * t_sec)
    if x < b:
        distance_factor = 1.0
    elif mu is None:
        # η=1.00 时 η+(1-η)·exp(...) = 1，指数项失效
        distance_factor = eta
    else:
        distance_factor = eta + (1.0 - eta) * math.exp(-(x - b) / mu)
    return T_G0 + Tz * time_factor * distance_factor


# ================= 传热系数 =================
def alpha_bare(Tg, Ts, epsilon=0.7):
    """
    无防火保护钢构件的综合传热系数 α = αc + αr。GB 51249-2017 式(6.2.1-3)

        αr = ε·σ·(TgK⁴ - TsK⁴)/(Tg - Ts)

    epsilon：综合辐射率，按表6.2.1。檩条上翼缘有屋面板、
    上翼缘宽高比通常 <0.5，取类型4 = 0.7（偏保守），可按需改为 0.5。
    """
    if abs(Tg - Ts) < 1e-9:
        return ALPHA_C
    TgK, TsK = Tg + 273.0, Ts + 273.0
    alpha_r = epsilon * SIGMA * (TgK ** 4 - TsK ** 4) / (Tg - Ts)
    return ALPHA_C + alpha_r


def protection_alpha(protection, F_V=None):
    """
    有防火保护时的等效综合传热系数 α（GB 51249-2017 式6.2.2-2 ~ 6.2.2-4）。

    protection 为 None（裸钢）或 dict：
      {'kind':'expanding',      'Ri': 0.05}
          膨胀型涂料（轻质），式6.2.2-3：α = 1/Ri，Ri 单位 m²·℃/W
      {'kind':'non_expanding',  'di': 0.02, 'lam_i': 0.10}
          非膨胀型涂料/防火板（轻质），式6.2.2-4：α = λi/di，di 单位 m
      {'kind':'non_light',      'di':0.02, 'lam_i':0.10,
       'rho_i':400, 'c_i':1000}
          非轻质保护层，式6.2.2-2：
          α = (λi/di) / [1 + ρi·ci·di·(Fi/V)/(2·ρs·cs)]，需提供 F_V
      {'kind':'alpha',          'alpha': 8.0}
          直接给定 α
    """
    if protection is None:
        return None
    kind = protection['kind']
    if kind == 'expanding':
        return 1.0 / protection['Ri']
    if kind == 'non_expanding':
        return protection['lam_i'] / protection['di']
    if kind == 'non_light':
        if F_V is None:
            raise ValueError('non_light 保护层需要提供 F_V')
        return _get_heat_transfer_non_lightweight(
            protection['di'], protection['lam_i'],
            protection['rho_i'], protection['c_i'], F_V
        )
    if kind == 'alpha':
        return protection['alpha']
    raise ValueError('未知防火保护类型: %r' % kind)


def temperature_approx_623(alpha, Fi_V, t_sec, Ts0=20.0):
    """
    标准火灾下轻质保护层钢构件温度近似式（GB 51249-2017 式6.2.3）：

        Ts = [sqrt(0.044 + 5.0e-5·α·(Fi/V)) - 0.2]·t + Ts0 ,  Ts ≤ 700℃

    t_sec 单位 s。作为迭代解在标准火灾 + 轻质保护层工况下的独立校核。
    ★ 式6.2.3 的适用条件是 Ts ≤ 700℃；超出时该近似式不再适用，
      调用方应自行判断，本函数不封顶以免掩盖失效。
    """
    return (math.sqrt(0.044 + 5.0e-5 * alpha * Fi_V) - 0.2) * t_sec + Ts0


# ================= 构件温度时程 =================
def temperature_history(curve, F_V, t_end_min, dt=5.0, Ts0=20.0,
                        protection=None, epsilon=0.7, fire_type='fiber',
                        large_space=None):
    """
    钢构件在火灾下的温度时程（增量迭代，Δt ≤ 5s，GB 51249-2017 6.2.1/6.2.2）。

        ΔTs = α/(ρs·cs) · (F/V) · (Tg - Ts) · Δt

    无保护时 α 每步按 alpha_bare(Tg, Ts) 重算（式6.2.1-3 辐射项随温度变）；
    有保护时 α 按 6.2.2-2/3/4 取值，其中非轻质保护层已含保护层蓄热修正。

    参数:
        curve: 'standard' | 'large_space'
        F_V: 截面形状系数 (m⁻¹)
        t_end_min: 耐火极限时间 (min)
        large_space: 高大空间参数 dict，需含 Tz/eta/mu/beta/x/b
    返回:
        (t_min_list, Ts_list, Tg_list)
    """
    if dt > 5.0:
        raise ValueError('规范 6.2.1 要求 Δt ≤ 5s')
    steps = int(math.ceil(t_end_min * 60.0 / dt))
    fixed_alpha = protection_alpha(protection, F_V)

    t_list, Ts_list, Tg_list = [0.0], [Ts0], [T_G0]
    Ts = Ts0
    for i in range(1, steps + 1):
        t_sec = i * dt
        t_min = t_sec / 60.0
        if curve == 'standard':
            Tg = fire_standard(t_min, fire_type)
        elif curve == 'large_space':
            p = large_space
            Tg = fire_large_space(
                t_sec, p['x'], p['Tz'], p['beta'],
                b=p.get('b', 0.0), eta=p['eta'], mu=p['mu']
            )
        else:
            raise ValueError('未知曲线类型: %r' % curve)

        alpha = fixed_alpha if fixed_alpha is not None else alpha_bare(Tg, Ts, epsilon)
        dTs = (alpha / (CS * RHO_S)) * F_V * (Tg - Ts) * dt
        Ts += dTs
        t_list.append(round(t_min, 4))
        Ts_list.append(Ts)
        Tg_list.append(Tg)
    return t_list, Ts_list, Tg_list


# ================= 高温材性与临界温度 =================
def eta_sT(Ts):
    """
    高温下结构钢强度折减系数 ηsT（GB 51249-2017 式5.1.2-1）。
    与原库 get_structural_steel_design_strength_at_high_temp(1.0, Ts)[0] 一致，
    此处保留未取整的精确值用于承载力法逐时刻验算。
    """
    if Ts <= 300.0:
        return 1.0
    if Ts < 800.0:
        return 1.24e-8 * Ts ** 3 - 2.096e-5 * Ts ** 2 + 9.228e-3 * Ts - 0.2168
    if Ts <= 1000.0:
        return 0.5 - Ts / 2000.0
    raise ValueError('钢材温度 %.1f℃ 超出规范 5.1.2 适用范围 (≤1000℃)' % Ts)


def steel_high_temp_strength(f, Ts):
    """高温下钢材强度设计值 fT = ηsT·f (N/mm²)"""
    return eta_sT(Ts) * f


def critical_temperature(R, steel_type='structural'):
    """按截面强度荷载比 R 查临界温度 Td（GB 51249-2017 表7.2.1）"""
    return get_critical_temperature_by_R(R, steel_type)


def steel_material(grade, thickness=2.5):
    """钢材常温材性（GB 50017-2017），返回 fy / f / fv / E / rho 等"""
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
