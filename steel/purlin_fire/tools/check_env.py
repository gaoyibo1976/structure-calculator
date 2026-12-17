# -*- coding: utf-8 -*-
"""
环境自检：确认当前 Python 能完整运行檩条耐火验算。

两种用途：
  1) 人工查看详细报告：  python check_env.py
  2) start_ui.bat 自动挑选可用解释器：python check_env.py --quiet
     （--quiet 不打印、只用退出码：0 = 环境完整，1 = 有缺失）
  3) 端到端复算一次：    python check_env.py --full

绿色包用户不需要装任何东西；若自检失败，报告会指出缺什么、怎么补。
"""
from __future__ import print_function

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _locate_steel():
    """与 steel_bridge._resolve_steel_lib 同一套候选顺序，但只查文件不导入。"""
    cands = [os.environ.get('STEEL_LIB'),
             os.path.join(HERE, 'vendor'),
             HERE,
             r'D:/My Python/结构计算程序']
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'steel', 'core',
                                             'inward_lipped_channel.py')):
            return c
    return None


def main(quiet=False, full=False):
    ok = True

    def say(s):
        if not quiet:
            print(s)

    say('=' * 66)
    say('檩条耐火验算 —— 运行环境自检')
    say('=' * 66)
    say('解释器   : %s' % sys.executable)
    say('版本     : %s' % sys.version.split()[0])
    say('架构     : %s' % ('64 位' if sys.maxsize > 2 ** 32 else '32 位'))
    say('prefix   : %s' % sys.prefix)
    say('')

    # ---- 核心第三方库 ----
    # 这些库是绿色包换机器时最可能崩的地方（numpy/scipy/triangle/shapely
    # 都带编译好的 C 扩展，一有 ABI 或缺失 DLL 就 import 失败），必须真跑一遍。
    # 单次 import 合计约 0.35 s，可接受。
    for mod, label in (('numpy', 'numpy'),
                       ('scipy', 'scipy'),
                       ('matplotlib', 'matplotlib'),
                       ('shapely', 'shapely'),
                       ('triangle', 'triangle')):
        try:
            m = __import__(mod)
            v = getattr(m, '__version__', '')
            say('  [OK]   %-22s %s' % (label, v))
        except Exception as exc:
            ok = False
            say('  [缺失] %-22s %s' % (label, exc))

    # sectionproperties 是纯 Python 包，但它在模块级 import 上面那几个库、
    # 连带着 matplotlib 一起加载，实际导入约 1.1 s。自检只为确认"在不在"，
    # 用 find_spec 定位即可，不执行导入——这是双击启动快慢的关键。
    # 它真正能不能用，由 --full 的端到端复算来兜底。
    try:
        import importlib.util
        if importlib.util.find_spec('sectionproperties') is None:
            raise ImportError('未找到模块')
        say('  [OK]   %-22s %s' % ('sectionproperties', '已就位（自检不加载）'))
    except Exception as exc:
        ok = False
        say('  [缺失] %-22s %s' % ('sectionproperties', exc))

    # ---- 本项目计算内核 ----
    # 不 import steel_bridge：它会触发 steel/core/__init__.py，进而加载
    # sectionproperties + matplotlib（约 1.1 s）。自检只需确认 steel 库找得到
    # ——按 _resolve_steel_lib 的同一套候选路径查文件即可，纯 IO，几毫秒。
    steel_lib = _locate_steel()
    if steel_lib:
        say('  [OK]   steel 库定位         %s' % steel_lib)
        miss = [rel for rel in ('core/inward_lipped_channel.py',
                                'core/c_section_stress.py',
                                'core/steel_section_properties.py',
                                'core/fire/temperature.py',
                                'core/fire/material.py',
                                'core/config/appendix_d.py')
                if not os.path.isfile(os.path.join(steel_lib, 'steel', *rel.split('/')))]
        if miss:
            ok = False
            say('  [缺失] steel 计算内核       缺少 %s' % '、'.join(miss))
        else:
            say('  [OK]   steel 计算内核        截面 / fire / config 共享核心')
    else:
        ok = False
        say('  [缺失] steel 库定位         vendor/steel 未找到，'
            '可用环境变量 STEEL_LIB 指定')

    # ---- 关键文件 ----
    for rel in ('gui.py', 'verify.py', 'main.py', 'appendix_d.py',
                'table_723.py', 'pkpm_import.py', 'case.json',
                os.path.join('ui', 'index.html')):
        if os.path.isfile(os.path.join(HERE, rel)):
            say('  [OK]   %s' % rel.replace('\\', '/'))
        else:
            ok = False
            say('  [缺失] %s' % rel.replace('\\', '/'))

    # ---- 输出目录可写 ----
    out = os.path.join(HERE, 'output')
    try:
        if not os.path.isdir(out):
            os.makedirs(out)
        probe = os.path.join(out, '.write_test')
        with open(probe, 'w') as f:
            f.write('ok')
        os.remove(probe)
        say('  [OK]   output/ 可写')
    except Exception as exc:
        ok = False
        say('  [失败] output/ 不可写       %s' % exc)

    # ---- 可选：端到端复算一次 ----
    if full and ok:
        try:
            from verify import verify_purlin
            from main import DEFAULT_CASE
            r = verify_purlin(**DEFAULT_CASE)
            s = r['section']
            say('  [OK]   截面特性计算         A=%.2f mm², F/V=%.2f m⁻¹, r=%.2ft'
                % (s['A'], s['F_V'], s['r_ratio']))
            say('  [OK]   端到端验算           R=%.4f, Td=%.1f ℃'
                % (r['R'], r['Td']))
        except Exception as exc:
            ok = False
            say('  [失败] 端到端验算           %s' % exc)

    say('')
    if ok:
        say('结论：环境完整，可以运行。')
    else:
        say('结论：环境不完整。')
        say('  · 若使用绿色包：请确认 runtime/ 目录已随文件夹一起完整拷贝。')
        say('  · 若是自备 Python：需要 64 位 Python 3.7/3.8 + numpy 1.21.6 +')
        say('    scipy 1.7.3 + matplotlib 3.5.3 + sectionproperties 2.1.4，')
        say('    并把 steel/ 放到本程序 vendor/ 目录下。')
        say('  · 想一键生成绿色运行时：在原电脑运行 make_portable.py。')
    say('=' * 66)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main('--quiet' in sys.argv, '--full' in sys.argv))
