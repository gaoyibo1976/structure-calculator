# -*- coding: utf-8 -*-
"""
生成《檩条防火计算程序·代码调用思维导图》。

只读取静态信息并绘图，不导入/执行验算程序。关系依据 steel/purlin_fire
源码中的入口、HTTP 路由和 verify_purlin 调用链整理。
运行：
    D:\\Python37\\python.exe docs\\purlin_fire_call_mindmap.py
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.path import Path
import matplotlib.patheffects as path_effects


HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = os.path.join(HERE, 'purlin_fire_call_mindmap.png')

# Windows 宋的黑体不覆盖上标/箭头时由 DejaVu 回退；本机已有微软雅黑。
FONT_REGULAR = font_manager.FontProperties(fname=r'C:\Windows\Fonts\msyh.ttc')
FONT_BOLD = font_manager.FontProperties(fname=r'C:\Windows\Fonts\msyhbd.ttc')

BG = '#F5F8FD'
INK = '#14213D'
MUTED = '#52627A'


def mix_hex(c1, c2, t):
    """线性混合两个 #RRGGBB 颜色，t=1 取 c2。"""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02X%02X%02X' % tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# 画布物理尺寸与字号一起决定成图的可读性。这里用较紧凑的画布、相对更大的字号，
# 使整张图缩到屏幕宽度时仍能辨认主要节点。
FONT_SCALE = 1.22
fig = plt.figure(figsize=(34, 27), dpi=150, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')
ax.set_facecolor(BG)


def text(cx, cy, value, size, color=INK, bold=False, ha='center', va='center',
         linespacing=1.28, zorder=6):
    return ax.text(cx, cy, value, ha=ha, va=va, fontsize=size * FONT_SCALE, color=color,
                   fontproperties=(FONT_BOLD if bold else FONT_REGULAR),
                   linespacing=linespacing, zorder=zorder)


def box(cx, cy, w, h, value, edge, fill, size=12.0, color=INK, bold=False,
        rounding=0.014, lw=1.8, shadow=True, linespacing=1.28):
    """画圆角卡片，返回中心、左右连接点；文本不自动换行，均由手工分行。"""
    patch = FancyBboxPatch((cx - w / 2.0, cy - h / 2.0), w, h,
                           boxstyle='round,pad=0.002,rounding_size=%s' % rounding,
                           linewidth=lw, edgecolor=edge, facecolor=fill, zorder=3)
    if shadow:
        patch.set_path_effects([
            path_effects.SimplePatchShadow(offset=(3.0, -3.0), shadow_rgbFace='#7C8BA1',
                                           alpha=0.15, rho=0.96),
            path_effects.Normal(),
        ])
    ax.add_patch(patch)
    text(cx, cy, value, size, color=color, bold=bold, linespacing=linespacing)
    return {'cx': cx, 'cy': cy, 'l': cx - w / 2.0, 'r': cx + w / 2.0,
            't': cy + h / 2.0, 'b': cy - h / 2.0, 'w': w, 'h': h}


def arrow(parent, child, color, rad=0.0, lw=1.9, alpha=0.72, dashed=False,
          arrowstyle='-|>', shrink_a=1.0, shrink_b=1.0):
    """从父节点右缘向子节点左缘画水平贝塞尔调用线。"""
    x1, y1 = parent['r'], parent['cy']
    x2, y2 = child['l'], child['cy']
    midx = x1 + (x2 - x1) * 0.50
    if abs(y2 - y1) < 0.0001:
        verts = [(x1, y1), (x2, y2)]
        codes = [Path.MOVETO, Path.LINETO]
    else:
        bend = (y2 - y1) * rad
        verts = [(x1, y1), (midx, y1 + bend), (midx, y2 - bend), (x2, y2)]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
    patch = FancyArrowPatch(path=Path(verts, codes), arrowstyle=arrowstyle,
                            mutation_scale=13, linewidth=lw, color=color,
                            alpha=alpha, linestyle='--' if dashed else '-',
                            shrinkA=shrink_a, shrinkB=shrink_b, zorder=1)
    ax.add_patch(patch)


# ---------- 标题区 ----------
text(0.035, 0.979, '檩条防火计算程序  ·  代码调用思维导图', 33, '#0F172A', True, ha='left')
text(0.036, 0.955,
     'steel/purlin_fire  ｜  按当前源码静态整理  ｜  “→” 表示调用或数据流，“≡” 表示同一函数对象',
     15, MUTED, False, ha='left')
ax.plot([0.035, 0.965], [0.942, 0.942], color='#D6DFEC', linewidth=1.5, zorder=0)

# ---------- 中心主题 ----------
root = box(0.078, 0.505, 0.150, 0.104,
           '檩条防火\n计算程序\n代码调用导图',
           '#0F172A', '#14213D', size=27, color='#FFFFFF', bold=True,
           rounding=0.022, lw=1.0)

COLORS = {
    'orange': ('#D97706', '#FFF6E8', '#B45309'),
    'blue': ('#2563EB', '#EEF6FF', '#1D4ED8'),
    'green': ('#059669', '#ECFDF5', '#047857'),
    'violet': ('#7C3AED', '#F3F0FF', '#6D28D9'),
}

# ---------- ① 启动入口 ----------
c, fill, dark = COLORS['orange']
h1 = box(0.245, 0.858, 0.128, 0.040, '① 启动入口', c, c, size=19,
         color='#FFFFFF', bold=True, rounding=0.018)

a1 = box(0.495, 0.900, 0.285, 0.032,
         '启动界面.bat  →  选定可用 Python  →  执行 gui.py [--port] [--no-browser]',
         c, fill, size=12.2)
a2 = box(0.495, 0.854, 0.285, 0.043,
         'gui.main() → pick_port() → ThreadedServer(Handler).serve_forever()\n后台线程：threading.Thread(_warmup) / threading.Timer(webbrowser.open)',
         c, fill, size=12.2)
a3 = box(0.495, 0.782, 0.285, 0.045,
         'main.py → main(argv) → run(case)\nverify_purlin → format_report → plot_curves → dump_json\n命令行写 output/：计算书.txt、升温曲线.png、result.json',
         c, fill, size=11.7)
arrow(root, h1, c, rad=0.18)
for node in (a1, a2, a3):
    arrow(h1, node, c, rad=0.16)

# ---------- ② 界面交互层 ----------
c, fill, dark = COLORS['blue']
h2 = box(0.245, 0.630, 0.128, 0.040, '② 界面交互层\ngui.py · Handler', c, c, size=17.5,
         color='#FFFFFF', bold=True, rounding=0.018)

b1 = box(0.495, 0.736, 0.285, 0.033,
         'GET /api/meta → build_meta() → _default_case()\n返回默认工况、钢材/保护类型、附录D查表档位等界面选项',
         c, fill, size=12.0)
b2 = box(0.495, 0.690, 0.285, 0.042,
         'POST /api/calc → do_calc(payload)\nbuild_case → verify_purlin → summarize / time_table / plot_b64 / format_report\n返回 JSON：summary、时程表、base64 曲线图、计算书文本',
         c, fill, size=11.7)
b3 = box(0.495, 0.627, 0.285, 0.043,
         'POST /api/export → do_export(payload)\nbuild_case → verify_purlin → format_report / plot_b64 / summarize / time_table\n写 output/：计算书.txt、升温曲线.png、case.json、result.json',
         c, fill, size=11.7)
b4 = box(0.495, 0.553, 0.285, 0.050,
         'POST /api/pkpm → do_pkpm(raw, filename)\npkpm_import：decode_bytes → parse_text → compare_section / load_ratio\n→ gui_payload / summary_dict → 缓存 _LAST_IMPORT\n后续 build_case 读取 PKPM 截面与 R 明细',
         c, fill, size=11.5)
arrow(root, h2, c, rad=0.10)
for node in (b1, b2, b3, b4):
    arrow(h2, node, c, rad=0.12)

# ---------- ③ 核心验算 ----------
c, fill, dark = COLORS['green']
h3 = box(0.245, 0.360, 0.128, 0.040, '③ 核心验算\nverify_purlin', c, c, size=17.5,
         color='#FFFFFF', bold=True, rounding=0.018)

c1 = box(0.485, 0.487, 0.275, 0.033,
         '① 材料：steel_material() → get_steel_material_properties(grade, t)\n取得设计强度 f、屈服强度 fy、fv、E 等',
         c, fill, size=11.8)
c2 = box(0.485, 0.434, 0.275, 0.044,
         '② 截面：purlin_section() → _section_fast() → sectionproperties\ncee_section → Section → 几何特性 → A / Ix / Iy / Wx / Wy\nF/V 口径计算；warping=True 时才走 inward_lipped_channel_section',
         c, fill, size=11.3)
c3 = box(0.485, 0.375, 0.275, 0.044,
         '③ 内力/应力\npurlin_moments ≡ bending_moments → Mx、My\nsection_corner_stress → c_section_corner_stresses → σ1..σ4 → σmax、R',
         c, fill, size=11.5)
c4 = box(0.485, 0.313, 0.275, 0.047,
         '④ 临界温度\ncritical_temperature → 表7.2.1 强度比 T′d\ncritical_temperature_723 → 表7.2.3 稳定比 T″d\nTd = min(T′d, T″d)；R_override 时以接力荷载比为判定应力',
         c, fill, size=11.4)
arrow(root, h3, c, rad=0.05)
for node in (c1, c2, c3, c4):
    arrow(h3, node, c, rad=0.09)

cr1 = box(0.795, 0.487, 0.270, 0.033,
          '⑤ 高大空间查表：appendix_d.lookup(...)\narea / space_height / z / power_type / growth_rate → Tz、η、μ、β',
          c, fill, size=11.7)
cr2 = box(0.795, 0.432, 0.270, 0.037,
          '⑥ 两条曲线循环：standard、large_space\nsb.temperature_history → t_list、Ts_list、Tg_list',
          c, fill, size=11.8)
cr3 = box(0.795, 0.369, 0.270, 0.047,
          '⑦ 承载力法 + 临界温度法\n_safe_eta → sb.eta_sT → strength_reduction_factor → fT\n_first_crossing → t_capacity / t_critical / pass\n结果：eta_at_Tm、fT_at_Tm、overall',
          c, fill, size=11.4)
cr4 = box(0.795, 0.305, 0.270, 0.033,
          '⑧ 报告：format_report(res)\n汇总输入、截面、内力、R/Td、两法时程 → 中文计算书',
          c, fill, size=11.8)
for node in (cr1, cr2, cr3, cr4):
    arrow(h3, node, c, rad=0.10, alpha=0.62)

# ---------- ④ 共享基础库 ----------
c, fill, dark = COLORS['violet']
h4 = box(0.245, 0.151, 0.128, 0.040, '④ 共享基础库\nstructure_calc', c, c, size=17.5,
         color='#FFFFFF', bold=True, rounding=0.018)
arrow(root, h4, c, rad=0.14)

d1 = box(0.490, 0.236, 0.290, 0.043,
         'fire.temperature\nstandard_fire_temperature\nlarge_space_fire_temperature\nsteel_temperature_history',
         c, fill, size=12.2)
d2 = box(0.820, 0.236, 0.290, 0.043,
         'fire.heat_transfer\nbare_heat_transfer_coefficient\nprotection_heat_transfer_coefficient / steel_temperature_rate',
         c, fill, size=12.0)
d3 = box(0.490, 0.167, 0.290, 0.047,
         'fire.material + steel.purlin\nstrength_reduction_factor → ηsT\nbending_moments\nc_section_corner_stresses',
         c, fill, size=12.0)
d4 = box(0.820, 0.167, 0.290, 0.047,
         'fire.critical_temperature\ncritical_temperature_by_strength_ratio\nbending_critical_temperature_by_stability_ratio\n（R_detail 提供 R′/φb 时经 table_723 调用）',
         c, fill, size=11.7)
d5 = box(0.490, 0.096, 0.290, 0.047,
         'steel.material_properties + config\nsteel_material_properties.get_steel_material_properties\nconfig.steel_fire：规范常数与参数表\nconfig.appendix_d：附录D唯一数据源',
         c, fill, size=11.2)
d6 = box(0.820, 0.096, 0.290, 0.047,
         '兼容入口 / 适配层\nsteel_bridge.py → 共享 fire / purlin 函数\nsteel.core.steel_material_properties → 共享材性\nappendix_d.py / table_723.py → 共享规范表',
         c, fill, size=11.2)
for node in (d1, d2, d3, d4, d5, d6):
    arrow(h4, node, c, rad=0.18, alpha=0.62)

# ---------- 图例 ----------
ax.plot([0.035, 0.965], [0.039, 0.039], color='#D6DFEC', linewidth=1.2, zorder=0)
text(0.036, 0.023,
     '读图：先看中心主题，再按 ①→④ 分区阅读；卡片内箭头是函数调用/数据流。'
     '本图只列主要调用链，参数校验、缓存、绘图细节与测试代码从略。',
     12.2, MUTED, False, ha='left')

fig.savefig(OUT_PNG, dpi=150, facecolor=BG, bbox_inches='tight', pad_inches=0.15)
plt.close(fig)
print('saved:', OUT_PNG)
