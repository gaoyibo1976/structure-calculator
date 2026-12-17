# -*- coding: utf-8 -*-
"""
打绿色免安装分发包：purlin_fire_绿色版.zip

用法（项目根目录）：
    purlin_fire\\runtime\\python.exe build_zip.py

做什么：
  把 purlin_fire/ 整个目录（含 runtime/ 精简 Python 与 vendor/steel 只读副本）
  压缩成同级的 purlin_fire_绿色版.zip，顶层目录仍是 purlin_fire/，
  对方解压后双击 start_ui.bat 即可用，不用装 Python、不用联网、不用管理员权限。

排除：
  output/   下的运行产物（计算书、曲线图、result.json、验证报告）——
            这些是本机算出来的东西，不该随包分发；程序首次运行会自动重建目录。
  __pycache__/ 位于【项目根】的（steel_bridge / verify / gui 等的 .pyc）——
            换了机器源码 mtime 会变，留着也是失效重编译，不如省几 MB。
            注意 runtime/lib 里的 __pycache__ 必须保留，那是标准库字节码，
            删了首次启动要现场编译，反而更慢。
"""
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOP = os.path.basename(HERE)
OUT = os.path.join(ROOT, TOP + '_绿色版.zip')


def precompile():
    """
    把 runtime/lib/site-packages 重编译为「哈希校验」字节码（PEP 552）。

    为什么要这一步：ZIP 的时间戳精度只有 2 秒，对方解压后 .py 的 mtime
    必然与 mtime 型 pyc 头部记的值对不上，整份 pyc 全部失效——实测同一台
    机器，解压包的首次 check_env 要 6261 ms（现场编译 numpy/scipy/
    matplotlib 的字节码），第二次才回到 521 ms。换成 checked-hash 型后
    pyc 按源码内容校验，解压、改 mtime 都不影响命中，首次启动就是 0.5 s。
    """
    exe = os.path.join(HERE, 'runtime', 'python.exe')
    sp = os.path.join(HERE, 'runtime', 'lib', 'site-packages')
    if not (os.path.isfile(exe) and os.path.isdir(sp)):
        print('跳过预编译：未找到 runtime/python.exe 或 site-packages')
        return
    print('预编译 site-packages（哈希校验型，约 20 s）...')
    sys.stdout.flush()
    try:
        subprocess.check_call([exe, '-E', '-s', '-m', 'compileall', '-q', '-f',
                               '--invalidation-mode', 'checked-hash', sp])
    except subprocess.CalledProcessError as exc:
        print('  预编译有告警（%s），不影响打包' % exc)


def skip(rel):
    """rel 是相对 purlin_fire/ 的路径，用 / 分隔。"""
    if rel.startswith('output/'):
        return True
    if rel.startswith('__pycache__/'):
        return True
    if rel.endswith('.pyc') and rel.count('/') == 0:
        return True
    return False


def main():
    precompile()
    files = []
    dirs = []
    for dirpath, dirnames, filenames in os.walk(HERE):
        dirnames.sort()
        rel_dir = os.path.relpath(dirpath, HERE).replace('\\', '/')
        if rel_dir == '.':
            rel_dir = ''
        if rel_dir and skip(rel_dir + '/'):
            dirnames[:] = []
            continue
        if rel_dir:
            dirs.append(rel_dir)
        for fn in sorted(filenames):
            rel = (rel_dir + '/' + fn) if rel_dir else fn
            if skip(rel):
                continue
            files.append(rel)

    total = sum(os.path.getsize(os.path.join(HERE, f.replace('/', os.sep)))
                for f in files)
    print('打包 %d 个文件，原始 %d 个目录，合计 %.1f MB'
          % (len(files), len(dirs), total / 1048576.0))
    print('输出：%s' % OUT)

    tmp = OUT + '.part'
    if os.path.exists(tmp):
        os.remove(tmp)
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for d in dirs:
            z.writestr(TOP + '/' + d + '/', b'')
        for i, rel in enumerate(files, 1):
            src = os.path.join(HERE, rel.replace('/', os.sep))
            z.write(src, TOP + '/' + rel)
            if i % 1000 == 0:
                print('  %d / %d' % (i, len(files)))
                sys.stdout.flush()
    os.replace(tmp, OUT)
    size = os.path.getsize(OUT)
    print('完成：%d 项，%.1f MB（压缩率 %.0f%%）'
          % (len(files) + len(dirs), size / 1048576.0,
             100.0 * size / total if total else 0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
