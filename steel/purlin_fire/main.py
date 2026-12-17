# -*- coding: utf-8 -*-
"""
檩条耐火验算程序 —— 主入口

运行（绿色包直接双击 start_ui.bat 起界面；命令行用法如下）：
    python main.py                   使用默认算例
    python main.py case.json         使用自定义参数
    python main.py --template        生成参数模板 case.json

需用随包 runtime/python.exe，或任意装齐 numpy/scipy/matplotlib/
sectionproperties 的 Python 3.7/3.8；不依赖任何绝对路径。

输出（默认写到 ./output/）：
    计算书.txt      完整验算计算书
    升温曲线.png    两种升温曲线与构件温度对比图
    result.json     结构化结果，便于二次处理
"""
import json
import os
import sys

# matplotlib 与 verify 延迟导入：界面的 GET /api/meta 只取本模块的 DEFAULT_CASE，
# 若在此处顶层导入，只为读一个 dict 就要等 1.4 s（matplotlib 0.26 s +
# sectionproperties 链 1.1 s）。改用函数内导入后界面可秒开。
_PLT = None


def _get_plt():
    global _PLT
    if _PLT is None:
        import matplotlib
        matplotlib.use('Agg')          # 不弹窗，直接存图
        import matplotlib.pyplot as plt
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        _PLT = plt
    return _PLT


HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, 'output')

DEFAULT_CASE = {
    # 构件：C200×70×20×2.5，Q235
    'h': 200.0, 'b': 70.0, 'a': 20.0, 't': 2.5, 'grade': 'Q235',
    # 受火面积口径（GB51249 6.2.1 条文说明表9 / CECS200 附录E）：
    #   code4(默认, 表9四面受火+卷边) / code4_plain(表9原式) / code3(三面受火)
    #   box(盒式防火保护 Fi/V) / double(≈2/t) / single(≈1/t)
    #   lib(用户既有库旧口径，无规范依据、偏不安全，仅供复现旧结果)
    # 也可直接给定数值：'fv_override': 836.20
    'fv_mode': 'code4', 'fv_override': None,
    # 转角外圆弧半径 r = r_ratio·t，默认 3.0（GB/T 50018-2025 表 D.1.4 与
    #   PKPM 檩条库口径）；复现 JG/T 380-2012 产品表列值（r=2.5t）时改 2.5。
    #   也可直接给定 r_out（mm），优先于 r_ratio。
    'r_ratio': 3.0, 'r_out': None,
    # 荷载比 R：self（本程序毛截面自算）/ pkpm（PKPM 接力）/ manual
    #   接力时由 pkpm_import.gui_payload 填入 R_used = max(R_direct, R_legacy)，
    #   并在 R_detail 中带 φb、R′ 等明细；临界温度取表7.2.1 与表7.2.3 较小者。
    'R_override': None, 'R_source': 'self', 'R_detail': None,
    'sec_pkpm': None,
    # 荷载与几何
    'span_m': 6.0, 'q_kN_m': 1.59, 'slope_deg': 5.71,
    'brace_count': 1, 'N_axial': 0.0,
    # 耐火要求
    'fire_rating_min': 60.0, 'steel_type': 'structural',
    # 升温与保护（protection=None 为裸钢；
    #   膨胀型涂料示例：{'kind':'expanding','Ri':0.05}）
    'fire_type': 'fiber', 'epsilon': 0.7, 'protection': None, 'dt': 5.0,
    # 高大空间场景
    'large_space': {
        'area': 3000,          # 地面面积 m²（规范档 500/1000/3000/6000）
        'space_height': 12,    # 空间高度 m（规范档 4/6/9/12/15/20）
        'z': 9,                # 檩条距地面高度 m
        'power_type': 'medium',    # small / medium / large
        'growth_rate': 'fast',     # slow / moderate / fast / ultra_fast
        'x': 0.0,              # 檩条与火源中心水平距离 m
        'b': 0.0,              # 火源中心至最外边缘距离 m
    },
}


def plot_curves(res, path):
    plt = _get_plt()
    s = res['curves']['standard']
    g = res['curves']['large_space']
    Td = res['Td']
    rating = res['input']['fire_rating_min']

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), facecolor='white')

    # 左：空气升温曲线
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

    # 右：构件温度 + 临界温度
    ax = axes[1]
    ax.plot(s['t_min'], s['Ts'], color='#c0392b', lw=2, label='构件温度·标准火灾')
    ax.plot(g['t_min'], g['Ts'], color='#2980b9', lw=2, label='构件温度·高大空间')
    ax.axhline(Td, color='#27ae60', ls='--', lw=1.8,
               label='临界温度 Td = %.1f ℃' % Td)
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
    fig.savefig(path, dpi=200, facecolor='white')
    plt.close(fig)


def dump_json(res, path):
    """结构化结果（温度时程较长，单独保存，便于复算或绘图）"""
    out = {
        'input': res['input'],
        'material': {k: v for k, v in res['material'].items() if isinstance(v, (int, float, str))},
        'section': {k: v for k, v in res['section'].items() if isinstance(v, (int, float))},
        'moments': res['moments'],
        'stress': res['stress'],
        'sigma_max': res['sigma_max'],
        'R': res['R'], 'Td': res['Td'],
        'appendix_d': {k: v for k, v in res['appendix_d'].items() if k != 'notes'},
        'appendix_d_notes': res['appendix_d']['notes'],
        'curves': {},
        'overall': res['overall'],
    }
    for name, c in res['curves'].items():
        out['curves'][name] = {k: v for k, v in c.items()
                               if k not in ('t_min', 'Ts', 'Tg')}
        out['curves'][name]['time_history'] = {
            't_min': c['t_min'], 'Ts': c['Ts'], 'Tg': c['Tg']
        }
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


def run(case, outdir=OUTDIR):
    from verify import verify_purlin, format_report
    os.makedirs(outdir, exist_ok=True)
    res = verify_purlin(**case)

    report = format_report(res)
    p_report = os.path.join(outdir, '计算书.txt')
    with open(p_report, 'w', encoding='utf-8') as f:
        f.write(report)

    p_png = os.path.join(outdir, '升温曲线.png')
    plot_curves(res, p_png)

    p_json = os.path.join(outdir, 'result.json')
    dump_json(res, p_json)

    print(report)
    print()
    print('输出文件：')
    for p in (p_report, p_png, p_json):
        print('  ' + p)
    return res


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == '--template':
        p = os.path.join(HERE, 'case.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CASE, f, ensure_ascii=False, indent=2)
        print('已生成参数模板：' + p)
        print('编辑后运行： python main.py case.json')
        return 0

    case = DEFAULT_CASE
    if argv:
        with open(argv[0], encoding='utf-8') as f:
            case = json.load(f)
        print('读取参数文件：' + argv[0])

    run(case)
    return 0


if __name__ == '__main__':
    sys.exit(main())
