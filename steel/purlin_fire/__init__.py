# -*- coding: utf-8 -*-
"""
steel.purlin_fire —— 檩条 / 钢梁耐火验算（GB 51249-2017 + CECS 200:2006）

目录：
    appendix_d.py     CECS 200:2006 附录D 高大空间火灾升温参数表（纯数据）
    table_723.py      GB 51249-2017 表7.2.3 稳定荷载比临界温度
    steel_bridge.py   适配层：定位 steel 库并封装防火计算函数
    verify.py         檩条验算内核（承载力法 + 临界温度法）
    main.py           命令行入口（写 output/）
    gui.py            本地网页界面后端（ui/index.html 为前端）
    pkpm_import.py    PKPM LT.OUT 檩条计算书解析与验算接力
    validate.py       算例验证脚本（输出 output/验证报告.txt）
    tools/            绿色包打包 / 环境自检 / 规范扫描脚本（源码库内不参与运行）
    docs/             规范条文文本（gb51249_jn.txt）与截面特性口径资料

钢梁（焊接 H 型钢）验算程序与檩条共用本包内核，但独立成包：见 steel.beam_fire。

用法：
    from steel.purlin_fire import verify
    res = verify.verify_purlin(**case)

说明：包内模块之间沿用原程序的平铺 import（import steel_bridge / from appendix_d
import ...），因此这里把本包目录追加进 sys.path。用 append 而不是 insert，
是为了不遮蔽标准库与第三方同名模块；直接 python main.py / gui.py 运行的方式
（脚本目录自动进 sys.path）也因此保持原样可用。
"""
import os as _os
import sys as _sys

_HERE = _os.path.dirname(_os.path.abspath(__file__))
if _HERE not in _sys.path:
    _sys.path.append(_HERE)