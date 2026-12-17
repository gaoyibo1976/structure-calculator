# -*- coding: utf-8 -*-
"""
生成免安装便携运行时 runtime/ —— 只需在"原电脑"上运行一次。

把当前 Python 环境精简复制成可整体搬移的独立运行时：
    python.exe / *.dll         解释器与运行库
    DLLs/                      标准扩展模块
    Lib/                       标准库 + 必需第三方包
                               （剔除无关大包、标准库测试、__pycache__）

生成后，整个项目文件夹拷到任何 64 位 Windows 电脑，双击 start_ui.bat 即可，
目标电脑无需安装 Python、无需联网、无需管理员权限。

用法（在装有依赖的原电脑上）：
    D:/python37/python.exe make_portable.py
    D:/python37/python.exe make_portable.py D:/python37     # 手动指定源环境

注意：脚本只读取源环境，不会修改或删除源目录中的任何文件。
"""
from __future__ import print_function

import datetime
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(HERE, 'runtime')

# Lib/ 下不复制的标准库子目录（与檩条验算无关，且占空间）
EXCLUDE_LIB_DIRS = {'test', 'turtledemo', 'idlelib', '__pycache__'}

# site-packages 中明确无关的大包（前缀匹配，同时命中对应的 .dist-info / .egg-info）
# 保留：numpy / scipy / matplotlib / sectionproperties 及其全部依赖
#       （shapely、triangle、more_itertools、rich、cad_to_shapely、fontTools、
#         PIL、cycler、kiwisolver、pyparsing、dateutil、packaging、six 等）
EXCLUDE_PKGS = (
    'pyside6', 'shiboken6',                       # Qt，462 MB
    'sympy',                                       # 58 MB
    'pandas',                                      # 46 MB
    'fitz', 'pymupdf',                            # 21 MB
    'pyinstaller', 'altgraph', 'pefile',
    'pyinstaller_hooks_contrib',
    'ezdxf', 'lxml', 'cryptography',
    'pdfminer', 'pdfplumber', 'pypdf', 'pypdf2',
    'markdown_it', 'mdurl',
    'ipython', 'jupyter', 'jupyterlab', 'notebook',
    'nbformat', 'nbconvert', 'qtconsole', 'qtpy',
    'pyqt5', 'pyqt6', 'wx',
    'numpydoc', 'sphinx', 'sphinxcontrib', 'docutils',
    'pytest', '_pytest', 'pytest_check', 'pluggy', 'iniconfig',
    'win32', 'pywin32', 'pythoncom', 'pywintypes',
    'opencv', 'cv2', 'torch', 'tensorflow', 'sklearn', 'scikit',
)
EXCLUDE_PKGS_L = tuple(p.lower() for p in EXCLUDE_PKGS)


def _ignore(src, names):
    """copytree 的忽略回调：按所在目录剔除缓存、测试、无关包。"""
    low = src.replace('\\', '/').lower()
    in_lib = low.endswith('/lib')
    in_sp = low.endswith('/lib/site-packages')
    skip = []
    for n in names:
        ln = n.lower()
        if n == '__pycache__' or ln.endswith(('.pyc', '.pyo')):
            skip.append(n)
            continue
        full = os.path.join(src, n)
        if not os.path.isdir(full):
            continue
        if in_lib and n in EXCLUDE_LIB_DIRS:
            skip.append(n)
            continue
        if in_sp and any(ln.startswith(p) for p in EXCLUDE_PKGS_L):
            skip.append(n)
            continue
    return skip


def _tree_size(path):
    total, count = 0, 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
                count += 1
            except OSError:
                pass
    return total, count


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else sys.prefix
    src = os.path.abspath(src)
    if not os.path.isfile(os.path.join(src, 'python.exe')):
        print('错误：源目录里没有 python.exe -> %s' % src)
        print('请用 "python make_portable.py <Python安装目录>" 指定源环境。')
        return 1
    for must in ('DLLs', 'Lib', os.path.join('Lib', 'site-packages')):
        if not os.path.isdir(os.path.join(src, must)):
            print('错误：源环境缺少 %s -> %s' % (must, src))
            return 1

    # 防止误用不带依赖的 Python（例如系统自带的 3.10+）生成残缺运行时
    sp = os.path.join(src, 'Lib', 'site-packages')
    names = [n.lower() for n in os.listdir(sp)]
    missing = [pkg for pkg in ('numpy', 'scipy', 'matplotlib',
                               'sectionproperties', 'shapely', 'triangle')
               if not any(n.startswith(pkg) for n in names)]
    if missing:
        print('错误：源环境缺少必需依赖：%s' % ', '.join(missing))
        print('请用装有完整依赖的 Python 3.7/3.8 运行本脚本，')
        print('或用 "python make_portable.py <Python安装目录>" 手动指定源环境。')
        return 1

    print('源环境 : %s' % src)
    print('目标   : %s' % DST)
    print('Python : %s' % sys.version.split()[0])
    print('正在复制（剔除无关大包与缓存），请稍候...')

    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST)

    # 1) 顶层可执行文件与 DLL
    for n in os.listdir(src):
        p = os.path.join(src, n)
        if os.path.isfile(p) and n.lower().endswith(('.exe', '.dll', '.txt')):
            shutil.copy2(p, os.path.join(DST, n))

    # 2) DLLs/ 与 Lib/
    for sub in ('DLLs', 'Lib'):
        shutil.copytree(os.path.join(src, sub), os.path.join(DST, sub),
                        ignore=_ignore)

    # 3) 标记文件
    with open(os.path.join(DST, 'PORTABLE.txt'), 'w', encoding='utf-8') as f:
        f.write('檩条耐火验算 —— 便携运行时（请勿删除本目录）\n')
        f.write('生成时间 : %s\n' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        f.write('Python   : %s\n' % sys.version.split()[0])
        f.write('来源     : %s\n' % src)
        f.write('说明     : 由 make_portable.py 自动生成，包含运行所需的全部依赖。\n')
        f.write('           目标电脑无需安装 Python 或任何第三方库。\n')

    size, count = _tree_size(DST)
    src_size, _ = _tree_size(src)
    print('')
    print('完成：%d 个文件，%.1f MB（源环境 %.1f MB，精简掉 %.1f%%）' %
          (count, size / 1048576.0, src_size / 1048576.0,
           (1 - size / float(src_size)) * 100 if src_size else 0))
    print('')
    print('下一步：运行 check_env.py 自检，或双击 start_ui.bat 启动。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
