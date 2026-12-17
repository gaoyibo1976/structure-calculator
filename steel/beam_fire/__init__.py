# -*- coding: utf-8 -*-
"""
steel.beam_fire —— 焊接 H 型钢梁耐火验算（GB 51249-2017 第7章）

    steel/core/beam_fire.py  验算内核（已归并到唯一核心 steel.core）
    beam_core.py    旧导入名兼容包装，转发到 steel.core.beam_fire
    beam_report.py  计算书（文本）与升温曲线图
    gui_beam.py     本地网页界面后端（ui/index.html 为前端，默认端口 8766）
    main.py         命令行入口（写 beam_fire/output/）
    selftest.py     自检脚本（表10 升温比对、表7.2.1 一致性、φb 量级等 7 项）

升温、高温材性、临界温度、附录D和钢材材性直接复用 steel.core 内的共享
实现；钢梁特有的截面特性、荷载组合、整体稳定系数 φb、表7.1.4 稳定参数
αb 与保护层设计也已集中在 steel.core.beam_fire。
"""
import os as _os
import sys as _sys

_HERE = _os.path.dirname(_os.path.abspath(__file__))
_PROJECT_ROOT = _os.path.dirname(_os.path.dirname(_HERE))
for _p in (_HERE, _PROJECT_ROOT):
    if _p not in _sys.path:
        _sys.path.append(_p)
