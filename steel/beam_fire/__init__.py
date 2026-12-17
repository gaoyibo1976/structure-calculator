# -*- coding: utf-8 -*-
"""
steel.beam_fire —— 焊接 H 型钢梁耐火验算（GB 51249-2017 第7章）

    beam_core.py    验算内核（承载力法 + 临界温度法 + 防火保护层设计）
    beam_report.py  计算书（文本）与升温曲线图
    gui_beam.py     本地网页界面后端（ui/index.html 为前端，默认端口 8766）
    main.py         命令行入口（写 beam_fire/output/）
    selftest.py     自检脚本（表10 升温比对、表7.2.1 一致性、φb 量级等 7 项）

与 steel.purlin_fire 共用同一套内核：升温迭代、高温材性、表7.2.1 临界温度
直接复用平级目录 purlin_fire 的 steel_bridge / table_723 / appendix_d，
本包只补充钢梁特有的截面特性、荷载组合、整体稳定系数 φb、表7.1.4 稳定
验算参数 αb 与保护层设计。

包内模块之间是平铺 import，故把本目录与平级的 purlin_fire 一并追加进
sys.path（append，不遮蔽标准库）；直接 python gui_beam.py 运行同样可用。
"""
import os as _os
import sys as _sys

_HERE = _os.path.dirname(_os.path.abspath(__file__))
_SHARED = _os.path.join(_os.path.dirname(_HERE), 'purlin_fire')
for _p in (_HERE, _SHARED):
    if _p not in _sys.path:
        _sys.path.append(_p)