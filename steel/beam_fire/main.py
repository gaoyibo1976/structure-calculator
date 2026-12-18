# -*- coding: utf-8 -*-
"""
钢梁（焊接 H 型钢）耐火验算程序 —— 命令行入口

运行：
    python main.py                    使用内置算例（屋面简支钢梁 H400×200×8×8）
    python main.py case.json          使用自定义参数
    python main.py --template         导出参数模板 case_beam.json

环境：上级目录 runtime/python.exe（Python 3.7，含 numpy / matplotlib），或任意
装齐这些库的 Python 3.7+。验算核心位于 steel.core.fire.beam。

输出（写到本目录 output/）：
    计算书.txt      完整验算计算书
    升温曲线.png    火灾升温曲线与构件温度、临界温度
    result.json     结构化结果（不含温度时程）
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
OUTDIR = os.path.join(HERE, 'output')


def run(case, outdir=OUTDIR, quiet=False):
    from steel.core.fire.beam import verify_beam
    from beam_report import format_report, plot_curves

    res = verify_beam(case)
    os.makedirs(outdir, exist_ok=True)
    report = format_report(res)
    p_report = os.path.join(outdir, '计算书.txt')
    with open(p_report, 'w', encoding='utf-8') as f:
        f.write(report)
    p_png = os.path.join(outdir, '升温曲线.png')
    plotted = plot_curves(res, p_png)
    p_json = os.path.join(outdir, 'result.json')
    with open(p_json, 'w', encoding='utf-8') as f:
        json.dump(summarize(res), f, ensure_ascii=False, indent=2)
    if not quiet:
        print(report)
        print()
        print('输出文件：')
        for p in (p_report, p_png if plotted else None, p_json):
            if p:
                print('  ' + p)
        if not plotted:
            print('  （未安装 matplotlib，跳过升温曲线图）')
    return res


def summarize(res):
    """去掉温度时程，便于查看和存档。"""
    out = {k: v for k, v in res.items() if k not in ('curves', 'material', 'input')}
    out['input'] = res['input']
    out['material'] = res['material']
    out['curves'] = {n: {k: v for k, v in cv.items() if k not in ('t_min', 'Ts', 'Tg')}
                     for n, cv in res['curves'].items()}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description='钢梁耐火验算程序')
    ap.add_argument('case', nargs='?', help='参数文件 JSON（缺省用内置算例）')
    ap.add_argument('--template', action='store_true', help='导出参数模板后退出')
    ap.add_argument('--quiet', action='store_true', help='只写文件，不打印计算书')
    args = ap.parse_args(argv)

    from steel.core.fire.beam import DEFAULT_CASE
    if args.template:
        p = os.path.join(HERE, 'case_beam.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CASE, f, ensure_ascii=False, indent=2)
        print('已导出参数模板：%s' % p)
        print('编辑后运行： python main.py case_beam.json')
        return 0
    case = DEFAULT_CASE
    if args.case:
        with open(args.case, encoding='utf-8') as f:
            case = json.load(f)
        base = json.loads(json.dumps(DEFAULT_CASE))
        _merge(base, case)
        if 'exposure' in case and 'fv_mode' not in case:
            base['fv_mode'] = base['exposure']
        case = base
        if not args.quiet:
            print('读取参数文件：%s' % args.case)
    run(case, quiet=args.quiet)
    return 0


def _merge(base, over):
    """递归合并：用户文件只需写要改的项。None 表示显式清空（如 protection、large_space）。"""
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v


if __name__ == '__main__':
    sys.exit(main())
