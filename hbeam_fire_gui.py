# -*- coding: utf-8 -*-
"""
H 型钢梁防火验算 —— 图形界面程序

计算依据：GB 51249-2017《建筑钢结构防火技术规范》
          GB 50017-2017《钢结构设计标准》

设计思路：
    1. calc_beam() 只做计算，不碰界面，方便单独测试（--selftest）和复用；
    2. App 类只负责取参数、显示结果、画图，不写任何规范公式；
    3. 所有防火计算都调用 steel.core.steel_fire_protection 里的函数，
       保证和命令行的 test_hbeam_fire.py 同源同结果。

运行：python hbeam_fire_gui.py
自检：python hbeam_fire_gui.py --selftest
"""

import os
import sys
import math

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from steel.core.steel_material_properties import get_steel_material_properties
from steel.core.steel_fire_protection import (
    get_critical_temperature_by_R,
    get_standard_fire_temperature,
    get_steel_temperature_time_history_standard,
    get_expanding_coating_equivalent_thermal_resistance,
    get_structural_steel_design_strength_at_high_temp,
    _get_heat_transfer_non_lightweight,
)


# ==================== 常量 ====================
UNIT_WEIGHT = 78.5      # 钢材容重 kN/m³
GAMMA_X = 1.05          # H 型钢强轴截面塑性发展系数
TS0 = 20.0              # 初始温度 ℃
DT = 5.0                # 时间步长 s（规范要求不宜大于 5 s）
RHO_I = 400.0           # 非轻质保护层密度 kg/m³（典型值，实算按产品检测报告）
C_I = 1047.0            # 非轻质保护层比热容 J/(kg·℃)（典型值）

EXPOSURE_LIST = [
    '三面受火（上翼缘被屋面覆盖）',
    '四面受火',
    '两面受火（上翼缘埋入楼板）',
]
PROT_LIST = [
    '无防火保护',
    '轻质保护层（按等效热阻 Ri）',
    '非轻质保护层（按厚度 d）',
]
GRADE_LIST = ['Q235', 'Q345', 'Q355', 'Q390', 'Q420', 'Q460']
TD_LIST = ['0.5', '1.0', '1.5', '2.0', '2.5', '3.0']

DEFAULTS = {
    'H': 400.0, 'b': 200.0, 'tw': 8.0, 'tf': 8.0,
    'grade': 'Q355', 'L': 11.4,
    'gk': 2.1, 'qk': 3.0, 'psif': 0.5, 'g0T': 1.0,
    'td': 1.5, 'exposure': 0, 'prot': 0,
    'ri': 0.22, 'd': 20.0, 'lam': 0.116,
}


# ==================== 计算内核 ====================
def interp_temperature(hist, t_min):
    """在温度历程里线性插值，取 t_min 时刻的钢材温度。"""
    if t_min <= hist[0][0]:
        return hist[0][1]
    for (t1, T1), (t2, T2) in zip(hist, hist[1:]):
        if t1 <= t_min <= t2:
            if t2 == t1:
                return T2
            return T1 + (T2 - T1) * (t_min - t1) / (t2 - t1)
    return hist[-1][1]


def calc_beam(p):
    """核心计算。p 为参数字典，返回结果字典（含绘图数据和报告文本）。"""
    H, b, tw, tf = p['H'], p['b'], p['tw'], p['tf']
    t_plate = max(tw, tf)

    # --- 1. 材料 ---
    mat = get_steel_material_properties(p['grade'], t_plate)
    f = float(mat['f'])
    fy = float(mat['fy'])
    E = float(mat['E'])

    # --- 2. 截面特性（焊接 H 型钢，等厚翼缘）---
    A = 2.0 * b * tf + (H - 2.0 * tf) * tw
    Ix = b * H ** 3 / 12.0 - (b - tw) * (H - 2.0 * tf) ** 3 / 12.0
    Wx = Ix / (H / 2.0)
    hw = H - 2.0 * tf

    # --- 3. 受火周长与综合辐射率 ---
    if p['exposure'] == 0:                          # 三面受火
        F = 2.0 * hw + 3.0 * b - 2.0 * tw
        eps = 0.5 if (b / H) >= 0.5 else 0.7        # 表 6.2.1 第 3/4 类
        exp_txt = EXPOSURE_LIST[0]
    elif p['exposure'] == 1:                        # 四面受火
        F = 2.0 * hw + 4.0 * b - 2.0 * tw
        eps = 0.7                                   # 表 6.2.1 第 1 类
        exp_txt = EXPOSURE_LIST[1]
    else:                                           # 两面受火（上翼缘埋入）
        F = 2.0 * hw + b
        eps = 0.5                                   # 表 6.2.1 第 2 类
        exp_txt = EXPOSURE_LIST[2]

    FV = F / A * 1000.0                             # 截面形状系数 m⁻¹

    # --- 4. 荷载与内力 ---
    G = A * UNIT_WEIGHT / 1e6                       # 自重 kN/m
    gk_tot = p['gk'] + G
    q_fire = p['g0T'] * (gk_tot + p['psif'] * p['qk'])
    M_fire = q_fire * p['L'] ** 2 / 8.0
    M_rd = GAMMA_X * f * Wx / 1e6                   # 常温抗弯承载力 kN·m
    R = M_fire / M_rd
    Td = get_critical_temperature_by_R(R, steel_type='structural')
    R_below = R < 0.30                              # 低于表 7.2.1 下限

    # --- 5. 升温历程 ---
    td_min = p['td'] * 60.0
    total = max(td_min * 1.2, 60.0)
    prot = p['prot']
    alpha_used = None
    if prot == 0:
        hist = get_steel_temperature_time_history_standard(
            epsilon=eps, F_V=FV, time_step=DT, total_time=total, Ts0=TS0)
        prot_txt = '无防火保护'
    elif prot == 1:
        alpha_used = 1.0 / p['ri']
        hist = get_steel_temperature_time_history_standard(
            alpha=alpha_used, F_V=FV, time_step=DT, total_time=total, Ts0=TS0)
        prot_txt = '轻质保护层 Ri = %.4f m²·℃/W' % p['ri']
    else:
        alpha_used = _get_heat_transfer_non_lightweight(
            p['d'] / 1000.0, p['lam'], RHO_I, C_I, FV)
        hist = get_steel_temperature_time_history_standard(
            alpha=alpha_used, F_V=FV, time_step=DT, total_time=total, Ts0=TS0)
        prot_txt = '非轻质保护层 d = %.0f mm，λ = %.3f W/(m·℃)' % (p['d'], p['lam'])

    # 达到临界温度的时间
    t_reach = None
    for t, T in hist:
        if T >= Td:
            t_reach = t
            break

    T_at_td = interp_temperature(hist, td_min)      # 设计耐火时间时的钢温
    T_90 = interp_temperature(hist, 90.0)
    T_max = hist[-1][1]
    ok = T_at_td < Td

    # --- 6. 高温承载力（承载力法）---
    T_for_strength = min(T_at_td, 1000.0)
    eta = float(get_structural_steel_design_strength_at_high_temp(f, T_for_strength)[0])
    sigma_fire = M_fire * 1e6 / (GAMMA_X * Wx)
    M_fire_cap = GAMMA_X * eta * f * Wx / 1e6

    # --- 7. 满足耐火极限所需保护 ---
    Ri_req = None
    try:
        Ri_req = get_expanding_coating_equivalent_thermal_resistance(
            Td, TS0, td_min * 60.0, FV)
    except Exception:
        Ri_req = None

    d_req = None
    if p['lam'] > 0:
        def _T_at(d_mm):
            a = _get_heat_transfer_non_lightweight(
                d_mm / 1000.0, p['lam'], RHO_I, C_I, FV)
            h = get_steel_temperature_time_history_standard(
                alpha=a, F_V=FV, time_step=DT, total_time=td_min, Ts0=TS0)
            return h[-1][1]

        if _T_at(100.0) < Td:                       # 100mm 内能达标才二分
            lo, hi = 1.0, 100.0
            for _ in range(30):
                mid = (lo + hi) / 2.0
                if _T_at(mid) > Td:
                    lo = mid
                else:
                    hi = mid
            d_req = hi

    # --- 8. 常温校核（参考）---
    q_std = gk_tot + p['qk']
    delta = 5.0 * q_std * (p['L'] * 1000.0) ** 4 / (384.0 * E * Ix)
    lim250 = p['L'] * 1000.0 / 250.0
    lim400 = p['L'] * 1000.0 / 400.0
    q_u = 1.3 * gk_tot + 1.5 * p['qk']
    M_u = q_u * p['L'] ** 2 / 8.0
    sigma_u = M_u * 1e6 / (GAMMA_X * Wx)

    r = dict(
        # 材料与截面
        grade=p['grade'], f=f, fy=fy, E=E, t_plate=t_plate,
        thickness_range=mat.get('thickness_range', ''),
        A=A, Ix=Ix, Wx=Wx, hw=hw,
        # 受火
        F=F, FV=FV, eps=eps, exp_txt=exp_txt,
        # 荷载与内力
        G=G, gk_tot=gk_tot, q_fire=q_fire, M_fire=M_fire, M_rd=M_rd,
        R=R, Td=Td, R_below=R_below,
        # 升温
        prot_txt=prot_txt, alpha_used=alpha_used, hist=hist,
        t_reach=t_reach, T_at_td=T_at_td, T_90=T_90, T_max=T_max,
        total=total, td_min=td_min, ok=ok,
        # 承载力
        eta=eta, sigma_fire=sigma_fire, M_fire_cap=M_fire_cap,
        # 保护层建议
        Ri_req=Ri_req, d_req=d_req,
        # 常温
        q_std=q_std, delta=delta, lim250=lim250, lim400=lim400,
        q_u=q_u, M_u=M_u, sigma_u=sigma_u,
    )
    r['report'] = build_report(p, r)
    return r


def build_report(p, r):
    """生成可导出的纯文本计算书（简明版）。"""
    L = []
    add = L.append
    add('H 型钢梁防火验算计算书')
    add('=' * 56)
    add('计算依据：GB 51249-2017、GB 50017-2017')
    add('')
    add('一、构件与材料')
    add('  截面规格：H%g×%g×%g×%g（焊接 H 型钢）' % (p['H'], p['b'], p['tw'], p['tf']))
    add('  钢材牌号：%s，板厚 %.1f mm（%s）' % (r['grade'], r['t_plate'], r['thickness_range']))
    add('  f = %.0f N/mm²，f_y = %.0f N/mm²，E = %.0f N/mm²' % (r['f'], r['fy'], r['E']))
    add('  计算跨度 L = %.2f m，设计耐火极限 t_d = %.2f h' % (p['L'], p['td']))
    add('  受火工况：%s' % r['exp_txt'])
    add('')
    add('二、截面特性')
    add('  面积 A = %.0f mm² = %.2f cm²' % (r['A'], r['A'] / 100))
    add('  惯性矩 I_x = %.4e mm⁴' % r['Ix'])
    add('  截面模量 W_x = %.0f mm³ = %.2f cm³' % (r['Wx'], r['Wx'] / 1000))
    add('')
    add('三、受火特征参数')
    add('  腹板高度 h_w = %.1f mm' % r['hw'])
    add('  受火周长 F = %.0f mm' % r['F'])
    add('  截面形状系数 F/V = %.1f m⁻¹' % r['FV'])
    add('  综合辐射率 ε_r = %.1f（GB 51249 表 6.2.1）' % r['eps'])
    add('')
    add('四、荷载与内力')
    add('  自重 %.3f kN/m，恒载合计 %.3f kN/m，活载 %.2f kN/m' % (r['G'], r['gk_tot'], p['qk']))
    add('  火灾组合：S_m = %.1f×(%.3f + %.2f×%.2f) = %.3f kN/m'
        % (p['g0T'], r['gk_tot'], p['psif'], p['qk'], r['q_fire']))
    add('  跨中弯矩 M = %.2f kN·m' % r['M_fire'])
    add('  常温抗弯承载力 M_Rd = 1.05×%.0f×%.0f = %.2f kN·m'
        % (r['f'], r['Wx'], r['M_rd']))
    add('  荷载比 R = M/M_Rd = %.2f/%.2f = %.4f' % (r['M_fire'], r['M_rd'], r['R']))
    if r['R_below']:
        add('  注：R 低于表 7.2.1 下限 0.30，临界温度按 0.30 对应值取 %.0f ℃。' % r['Td'])
    add('  临界温度 T_d = %.0f ℃' % r['Td'])
    add('')
    add('五、升温计算（%s）' % r['prot_txt'])
    if r['alpha_used'] is not None:
        add('  综合传热系数 α = %.2f W/(m²·℃)（常数）' % r['alpha_used'])
    else:
        add('  综合传热系数 α 按式(6.2.1-3) 每个时间步重算')
    add('  时间步长 %g s，计算至 %.0f min' % (DT, r['total']))
    add('  %8s %10s' % ('时间/min', '钢温/℃'))
    for t, T in r['hist']:
        if t in (0, 15, 30, 45, 60, 75, 90, 120) and t <= r['total']:
            add('  %8.0f %10.1f' % (t, T))
    add('  t_d = %.0f min 时钢温 %.1f ℃，T_90 = %.1f ℃' % (r['td_min'], r['T_at_td'], r['T_90']))
    if r['t_reach'] is not None:
        add('  达到临界温度的时间 %.1f min = %.2f h' % (r['t_reach'], r['t_reach'] / 60))
    add('')
    add('六、判定')
    add('  临界温度法：T_d = %.0f ℃，t_d 时刻钢温 %.1f ℃ → %s'
        % (r['Td'], r['T_at_td'], '满足' if r['ok'] else '不满足'))
    add('  耐火极限法：%s'
        % ('满足' if (r['t_reach'] is None or r['t_reach'] >= r['td_min']) else '不满足'))
    add('  承载力法：η_sT = %.3f，高温承载力 M = %.2f kN·m，荷载效应 M = %.2f kN·m → %s'
        % (r['eta'], r['M_fire_cap'], r['M_fire'], '满足' if r['M_fire_cap'] >= r['M_fire'] else '不满足'))
    add('  结论：%s' % ('满足设计耐火极限要求' if r['ok'] else '不满足设计耐火极限要求，需设防火保护'))
    add('')
    add('七、防火保护建议')
    if r['Ri_req'] is not None:
        add('  轻质保护层所需等效热阻 R_i ≥ %.4f m²·℃/W（按式 7.2.8）' % r['Ri_req'])
    if r['d_req'] is not None:
        add('  非轻质保护层（λ=%.3f）所需厚度 d ≥ %.1f mm' % (p['lam'], r['d_req']))
    add('  注：式 7.2.8 为临界解，选型时应向上取档并留余量。')
    add('  注：λ、ρ、c 应按产品型式检验报告取值，本计算采用典型值。')
    add('')
    add('八、常温校核（参考）')
    add('  基本组合 q = %.3f kN/m，M = %.2f kN·m，σ = %.1f N/mm²（应力比 %.3f）'
        % (r['q_u'], r['M_u'], r['sigma_u'], r['sigma_u'] / r['f']))
    add('  挠度 δ = %.1f mm（L/%.0f）；限值 L/250 = %.1f mm，L/400 = %.1f mm'
        % (r['delta'], (p['L'] * 1000.0) / r['delta'], r['lim250'], r['lim400']))
    add('')
    add('注：本计算假定上翼缘与屋面构件有可靠连接，整体稳定不控制；')
    add('    若连接不可靠，应按 GB 51249 表 7.2.3 以稳定荷载比另取临界温度。')
    return '\n'.join(L)


# ==================== 图形界面 ====================
def _enable_dpi_awareness():
    """让窗口在高分屏下不发虚。"""
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


class App(object):
    def __init__(self, root):
        self.root = root
        self.root.title('H 型钢梁防火验算  ·  GB 51249-2017')
        self.root.geometry('1140x740')
        self.root.minsize(1020, 680)

        self.vars = {}
        self.last_result = None
        self.last_params = None

        self._build_style()
        self._build_layout()
        self._reset_defaults()
        self.on_calc()

    # ---------- 样式 ----------
    def _build_style(self):
        style = ttk.Style()
        try:
            style.theme_use('vista')
        except Exception:
            pass
        base = ('Microsoft YaHei UI', 9)
        style.configure('.', font=base)
        style.configure('Group.TLabelframe.Label', font=('Microsoft YaHei UI', 9, 'bold'))
        style.configure('Go.TButton', font=('Microsoft YaHei UI', 10, 'bold'))
        style.configure('Verdict.TLabel', font=('Microsoft YaHei UI', 12, 'bold'))
        style.configure('Hint.TLabel', foreground='#666666')

    # ---------- 布局 ----------
    def _build_layout(self):
        outer = ttk.Frame(self.root, padding=(8, 8))
        outer.pack(fill='both', expand=True)

        left = ttk.Frame(outer, width=352)
        left.pack(side='left', fill='y')
        left.pack_propagate(False)

        right = ttk.Frame(outer)
        right.pack(side='left', fill='both', expand=True, padx=(10, 0))

        self._build_inputs(left)
        self._build_outputs(right)

        self.status = ttk.Label(self.root, text='就绪', style='Hint.TLabel',
                                anchor='w', padding=(10, 3))
        self.status.pack(side='bottom', fill='x')

    def _row(self, parent, r, text, widget, unit=''):
        ttk.Label(parent, text=text).grid(row=r, column=0, sticky='w', pady=3)
        widget.grid(row=r, column=1, sticky='ew', pady=3, padx=(6, 4))
        ttk.Label(parent, text=unit, style='Hint.TLabel', width=9).grid(
            row=r, column=2, sticky='w')
        return widget

    def _entry(self, parent, key, width=10):
        var = tk.StringVar()
        self.vars[key] = var
        e = ttk.Entry(parent, textvariable=var, width=width, justify='right')
        return e

    def _combo(self, parent, key, values, width=16, readonly=True):
        var = tk.StringVar()
        self.vars[key] = var
        cb = ttk.Combobox(parent, textvariable=var, values=values, width=width,
                          state='readonly' if readonly else 'normal')
        return cb

    def _pair(self, parent, r, left, right):
        """一行放两个“短标签 + 输入框 + 单位”，压缩纵向占用。"""
        for i, (label, widget, unit) in enumerate((left, right)):
            col = i * 3
            ttk.Label(parent, text=label, width=5).grid(
                row=r, column=col, sticky='w', pady=2)
            widget.grid(row=r, column=col + 1, sticky='ew', pady=2, padx=(2, 2))
            ttk.Label(parent, text=unit, style='Hint.TLabel', width=7).grid(
                row=r, column=col + 2, sticky='w')
            parent.columnconfigure(col + 1, weight=1)

    def _build_inputs(self, parent):
        parent.columnconfigure(1, weight=1)

        # --- 截面 ---
        g1 = ttk.LabelFrame(parent, text=' 截面尺寸 ', padding=(6, 4))
        g1.pack(fill='x')
        self._pair(g1, 0, ('H', self._entry(g1, 'H'), 'mm'),
                   ('b', self._entry(g1, 'b'), 'mm'))
        self._pair(g1, 1, ('t_w', self._entry(g1, 'tw'), 'mm'),
                   ('t_f', self._entry(g1, 'tf'), 'mm'))

        # --- 材料与跨度 ---
        g2 = ttk.LabelFrame(parent, text=' 材料与跨度 ', padding=(6, 4))
        g2.pack(fill='x', pady=(6, 0))
        g2.columnconfigure(1, weight=1)
        self._row(g2, 0, '钢材牌号', self._combo(g2, 'grade', GRADE_LIST, width=12), '')
        self._row(g2, 1, '计算跨度 L', self._entry(g2, 'L'), 'm')

        # --- 荷载 ---
        g3 = ttk.LabelFrame(parent, text=' 荷载 (kN/m) ', padding=(6, 4))
        g3.pack(fill='x', pady=(6, 0))
        self._pair(g3, 0, ('恒载', self._entry(g3, 'gk'), ''),
                   ('活载', self._entry(g3, 'qk'), ''))
        self._pair(g3, 1, ('ψ_f', self._entry(g3, 'psif'), ''),
                   ('γ_0T', self._entry(g3, 'g0T'), ''))

        # --- 耐火 ---
        g4 = ttk.LabelFrame(parent, text=' 耐火要求 ', padding=(6, 4))
        g4.pack(fill='x', pady=(6, 0))
        g4.columnconfigure(1, weight=1)
        self._row(g4, 0, '设计耐火极限', self._combo(g4, 'td', TD_LIST, width=8), 'h')
        self._row(g4, 1, '受火工况', self._combo(g4, 'exposure', EXPOSURE_LIST, width=19), '')

        # --- 保护层 ---
        g5 = ttk.LabelFrame(parent, text=' 防火保护 ', padding=(6, 4))
        g5.pack(fill='x', pady=(6, 0))
        g5.columnconfigure(1, weight=1)
        self._row(g5, 0, '保护方式', self._combo(g5, 'prot', PROT_LIST, width=19), '')
        self._pair(g5, 1, ('R_i', self._entry(g5, 'ri'), ''),
                   ('d', self._entry(g5, 'd'), 'mm'))
        self._row(g5, 2, '导热系数 λ', self._entry(g5, 'lam'), 'W/(m·℃)')

        # --- 按钮 ---
        box = ttk.Frame(parent)
        box.pack(fill='x', pady=(10, 0))
        ttk.Button(box, text='计  算  (F5)', style='Go.TButton',
                   command=self.on_calc).pack(side='left', fill='x', expand=True)
        ttk.Button(box, text='导出报告', command=self.on_export).pack(
            side='left', padx=(6, 0))
        ttk.Button(box, text='恢复默认', command=self.on_reset).pack(
            side='left', padx=(6, 0))

        self.root.bind('<F5>', lambda e: self.on_calc())

    def _build_outputs(self, parent):
        # 用 grid 按权重分配高度：曲线占 3 份、结果文本占 2 份
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=3)
        parent.rowconfigure(2, weight=2)

        # 结论条
        bar = ttk.Frame(parent)
        bar.grid(row=0, column=0, sticky='ew')
        self.verdict = ttk.Label(bar, text='—', style='Verdict.TLabel')
        self.verdict.pack(side='left')
        self.verdict_note = ttk.Label(bar, text='', style='Hint.TLabel')
        self.verdict_note.pack(side='left', padx=(10, 0))

        # 曲线
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import matplotlib
        matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
        matplotlib.rcParams['axes.unicode_minus'] = False

        self.fig = Figure(figsize=(6.6, 2.9), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.canvas.get_tk_widget().grid(row=1, column=0, sticky='nsew', pady=(6, 6))

        # 结果文本
        txt_frame = ttk.LabelFrame(parent, text=' 计算结果 ', padding=(4, 4))
        txt_frame.grid(row=2, column=0, sticky='nsew')
        self.text = tk.Text(txt_frame, height=12, width=84, wrap='none',
                            font=('Consolas', 9), relief='flat', background='#fbfbfb')
        ys = ttk.Scrollbar(txt_frame, orient='vertical', command=self.text.yview)
        xs = ttk.Scrollbar(txt_frame, orient='horizontal', command=self.text.xview)
        self.text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky='nsew')
        ys.grid(row=0, column=1, sticky='ns')
        xs.grid(row=1, column=0, sticky='ew')
        txt_frame.rowconfigure(0, weight=1)
        txt_frame.columnconfigure(0, weight=1)
        self.text.tag_configure('h', font=('Consolas', 9, 'bold'), foreground='#123e6b')
        self.text.tag_configure('ok', foreground='#1a7f5a')
        self.text.tag_configure('bad', foreground='#b3261e')

    # ---------- 参数 ----------
    def _reset_defaults(self):
        for k, v in DEFAULTS.items():
            if k in ('exposure', 'prot'):
                self.vars[k].set(EXPOSURE_LIST[v] if k == 'exposure' else PROT_LIST[v])
            elif k == 'td':
                self.vars[k].set('%.1f' % v)
            elif k == 'grade':
                self.vars[k].set(v)
            else:
                self.vars[k].set(('%g' % v) if isinstance(v, float) else str(v))

    def on_reset(self):
        self._reset_defaults()
        self.on_calc()

    def _read_params(self):
        def num(key, name, positive=True):
            raw = self.vars[key].get().strip()
            try:
                v = float(raw)
            except ValueError:
                raise ValueError('“%s”必须是数字，当前为“%s”。' % (name, raw))
            if positive and v <= 0:
                raise ValueError('“%s”必须大于 0。' % name)
            return v

        p = {}
        p['H'] = num('H', '截面高度 H')
        p['b'] = num('b', '翼缘宽度 b')
        p['tw'] = num('tw', '腹板厚度 t_w')
        p['tf'] = num('tf', '翼缘厚度 t_f')
        if p['H'] <= 2 * p['tf']:
            raise ValueError('截面高度 H 必须大于 2 倍翼缘厚度。')
        if p['b'] <= p['tw']:
            raise ValueError('翼缘宽度 b 应大于腹板厚度 t_w。')
        p['L'] = num('L', '计算跨度 L')
        p['gk'] = num('gk', '恒载', positive=False)
        p['qk'] = num('qk', '活载', positive=False)
        p['psif'] = num('psif', '频遇值系数 ψ_f', positive=False)
        p['g0T'] = num('g0T', '重要性系数 γ_0T')
        p['ri'] = num('ri', '等效热阻 R_i')
        p['d'] = num('d', '保护层厚度 d')
        p['lam'] = num('lam', '导热系数 λ')
        if not (0.0 <= p['psif'] <= 1.0):
            raise ValueError('频遇值系数 ψ_f 应在 0~1 之间。')
        p['grade'] = self.vars['grade'].get()
        p['td'] = float(self.vars['td'].get())
        p['exposure'] = EXPOSURE_LIST.index(self.vars['exposure'].get())
        p['prot'] = PROT_LIST.index(self.vars['prot'].get())
        return p

    # ---------- 计算与显示 ----------
    def on_calc(self):
        try:
            p = self._read_params()
        except ValueError as e:
            messagebox.showwarning('参数有误', str(e))
            return
        try:
            r = calc_beam(p)
        except Exception as e:
            messagebox.showerror('计算失败', '%s: %s' % (type(e).__name__, e))
            return

        self.last_params, self.last_result = p, r
        self._show_text(p, r)
        self._show_verdict(p, r)
        self._draw(p, r)
        self.status.configure(
            text='计算完成：R = %.4f，T_d = %.0f ℃，t_d 时刻钢温 %.1f ℃'
                 % (r['R'], r['Td'], r['T_at_td']))

    def _show_verdict(self, p, r):
        if r['ok']:
            self.verdict.configure(text='满 足  %.2f h 耐火极限' % p['td'],
                                   foreground='#1a7f5a')
        else:
            if r['t_reach'] is not None:
                extra = '实际耐火极限约 %.1f min' % r['t_reach']
            else:
                extra = 't_d 时刻钢温超临界温度'
            self.verdict.configure(text='不 满 足  %.2f h 耐火极限' % p['td'],
                                   foreground='#b3261e')
            self.verdict_note.configure(text=extra)
            return
        self.verdict_note.configure(text='t_d 时刻钢温 %.0f ℃ < T_d %.0f ℃'
                                    % (r['T_at_td'], r['Td']))

    def _show_text(self, p, r):
        t = self.text
        t.delete('1.0', 'end')

        def line(s, tag=None):
            t.insert('end', s + '\n', tag)

        line('一、截面特性', 'h')
        line('  A = %.0f mm²   I_x = %.4e mm⁴   W_x = %.0f mm³'
             % (r['A'], r['Ix'], r['Wx']))
        line('  f = %.0f N/mm²   f_y = %.0f N/mm²（%s，板厚 %.1f mm）'
             % (r['f'], r['fy'], r['grade'], r['t_plate']))
        line('二、受火特征', 'h')
        line('  %s' % r['exp_txt'])
        line('  h_w = %.0f mm   F = %.0f mm   F/V = %.1f m⁻¹   ε_r = %.1f'
             % (r['hw'], r['F'], r['FV'], r['eps']))
        line('三、荷载与内力', 'h')
        line('  自重 %.3f  恒载合计 %.3f  活载 %.2f  kN/m'
             % (r['G'], r['gk_tot'], p['qk']))
        line('  S_m = %.1f×(%.3f+%.2f×%.2f) = %.3f kN/m'
             % (p['g0T'], r['gk_tot'], p['psif'], p['qk'], r['q_fire']))
        line('  M = %.2f kN·m   M_Rd = %.2f kN·m   R = %.4f'
             % (r['M_fire'], r['M_rd'], r['R']))
        if r['R_below']:
            line('  R < 0.30，临界温度按表 7.2.1 下限取值', 'bad')
        line('  T_d = %.0f ℃' % r['Td'])
        line('四、升温', 'h')
        line('  %s' % r['prot_txt'])
        if r['alpha_used'] is None:
            line('  α 按式(6.2.1-3) 每步重算，Δt = %g s' % DT)
        else:
            line('  α = %.2f W/(m²·℃)（常数），Δt = %g s' % (r['alpha_used'], DT))
        line('  t_d=%.0fmin: %.1f℃   T_90: %.1f℃   末温: %.1f℃'
             % (r['td_min'], r['T_at_td'], r['T_90'], r['T_max']))
        if r['t_reach'] is not None:
            line('  达到 T_d 时间：%.1f min = %.2f h'
                 % (r['t_reach'], r['t_reach'] / 60))
        line('五、判定', 'h')
        line('  临界温度法：%.0f ℃ vs %.0f ℃  %s'
             % (r['T_at_td'], r['Td'], '满足' if r['ok'] else '不满足'),
             'ok' if r['ok'] else 'bad')
        line('  承载力法：η_sT=%.3f  M_高温=%.2f kN·m  M=%.2f kN·m  %s'
             % (r['eta'], r['M_fire_cap'], r['M_fire'],
                '满足' if r['M_fire_cap'] >= r['M_fire'] else '不满足'),
             'ok' if r['M_fire_cap'] >= r['M_fire'] else 'bad')
        line('六、所需防火保护', 'h')
        if r['Ri_req'] is not None:
            line('  轻质：R_i ≥ %.4f m²·℃/W（式 7.2.8，临界解，需向上取档）' % r['Ri_req'])
        if r['d_req'] is not None:
            line('  非轻质（λ=%.3f）：d ≥ %.1f mm' % (p['lam'], r['d_req']))
        else:
            line('  非轻质：100 mm 内无法达标，需复核材料参数')
        line('七、常温校核（参考）', 'h')
        line('  基本组合 M = %.2f kN·m，σ = %.1f N/mm²，应力比 %.3f'
             % (r['M_u'], r['sigma_u'], r['sigma_u'] / r['f']))
        line('  挠度 %.1f mm = L/%.0f（限值 L/250=%.1f，L/400=%.1f）'
             % (r['delta'], (p['L'] * 1000.0) / r['delta'], r['lim250'], r['lim400']))
        line('')
        line('注：假定上翼缘与屋面构件可靠连接，整体稳定不控制；')
        line('    否则应按表 7.2.3 以稳定荷载比另取临界温度。', )

    def _draw(self, p, r):
        ax = self.ax
        ax.clear()
        ts = [t for t, _ in r['hist']]
        T = [v for _, v in r['hist']]
        Tg = [get_standard_fire_temperature(t) for t in ts]

        ax.plot(ts, Tg, lw=1.2, ls='--', label='火灾烟气温度 T_g')
        ax.plot(ts, T, lw=2.0, label='钢构件温度 T_s')
        ax.axhline(r['Td'], lw=1.0, ls=':', color='#1a7f5a')
        ax.text(ts[-1] * 0.03, r['Td'] + 25, '临界温度 T_d = %.0f ℃' % r['Td'],
                fontsize=8, color='#1a7f5a')
        ax.axvline(r['td_min'], lw=1.0, ls='-.', color='#8a5a00')
        ax.text(r['td_min'] + ts[-1] * 0.01, 60, 't_d = %.1f h' % p['td'],
                fontsize=8, color='#8a5a00', rotation=90, va='bottom')

        if r['t_reach'] is not None:
            ax.plot([r['t_reach']], [r['Td']], 'o', ms=5, color='#b3261e')
            ax.annotate('%.1f min 达临界温度' % r['t_reach'],
                        xy=(r['t_reach'], r['Td']),
                        xytext=(r['t_reach'] + ts[-1] * 0.04, r['Td'] - 120),
                        fontsize=8, color='#b3261e',
                        arrowprops=dict(arrowstyle='->', lw=0.8, color='#b3261e'))

        ax.set_xlabel('受火时间 (min)', fontsize=9)
        ax.set_ylabel('温度 (℃)', fontsize=9)
        ax.set_title('H%g×%g×%g×%g  %s  %s'
                     % (p['H'], p['b'], p['tw'], p['tf'], r['grade'], r['exp_txt']),
                     fontsize=9)
        ax.set_xlim(0, ts[-1])
        ax.set_ylim(0, max(max(Tg), 1100) * 1.05)
        ax.tick_params(labelsize=8)
        ax.grid(alpha=0.25, lw=0.6)
        ax.legend(fontsize=8, loc='lower right', framealpha=0.9)
        self.fig.tight_layout()
        self.canvas.draw_idle()

    # ---------- 导出 ----------
    def on_export(self):
        if self.last_result is None:
            messagebox.showinfo('提示', '请先计算。')
            return
        p = self.last_params
        name = 'H型钢梁防火验算_H%gx%gx%gx%g.txt' % (p['H'], p['b'], p['tw'], p['tf'])
        path = filedialog.asksaveasfilename(
            title='导出计算书', defaultextension='.txt', initialfile=name,
            filetypes=[('文本文件', '*.txt'), ('所有文件', '*.*')])
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8-sig') as fh:
                fh.write(self.last_result['report'])
        except Exception as e:
            messagebox.showerror('导出失败', str(e))
            return
        self.status.configure(text='已导出：%s' % path)
        if messagebox.askyesno('导出完成', '计算书已保存。\n是否打开所在文件夹？'):
            try:
                os.startfile(os.path.dirname(path))
            except Exception:
                pass


# ==================== 自检 ====================
def selftest():
    """不开界面，用默认参数跑一遍，核对关键数字。"""
    p = dict(DEFAULTS)
    r = calc_beam(p)
    print('A   = %.0f mm2' % r['A'])
    print('Ix  = %.4e mm4' % r['Ix'])
    print('Wx  = %.0f mm3' % r['Wx'])
    print('F   = %.0f mm   F/V = %.1f 1/m   eps = %.1f' % (r['F'], r['FV'], r['eps']))
    print('q   = %.3f kN/m   M = %.2f kN·m' % (r['q_fire'], r['M_fire']))
    print('R   = %.4f   Td = %.0f' % (r['R'], r['Td']))
    print('T(td=90min) = %.1f   T90 = %.1f   末温 %.1f'
          % (r['T_at_td'], r['T_90'], r['T_max']))
    print('达到 Td 时间 = %s min' % ('%.1f' % r['t_reach'] if r['t_reach'] else '未达到'))
    print('Ri_req = %.4f   d_req = %s'
          % (r['Ri_req'], '%.1f mm' % r['d_req'] if r['d_req'] else '无'))
    print('挠度 %.1f mm  应力比 %.3f' % (r['delta'], r['sigma_u'] / r['f']))
    print('判定：%s' % ('满足' if r['ok'] else '不满足'))
    return r


def main():
    if '--selftest' in sys.argv:
        selftest()
        return
    _enable_dpi_awareness()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()