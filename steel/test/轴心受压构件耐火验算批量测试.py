# -*- coding: utf-8 -*-
"""
已停用的旧批量脚本。

原脚本引用已删除的 steel.core.steel_structrue，且把 λn、设计强度误传给常温
稳定系数函数，并用“降低屈服强度后重算 φ”的错误方法代替 GB51249-2017
第7.1.2条的 φT=αc·φ。为免继续产生误导性结果，本脚本不再执行旧算法。

当前正确入口：
  * 单算例示例：steel/main/轴心受压构件耐火验算.py
  * 共享公式：structure_calc.modules.steel.stability（常温φ）
              structure_calc.modules.steel.fire.material（ηsT、αc、φT）
  * 自动回归：python -m unittest discover -s tests -t .
"""


def main():
    print(__doc__.strip())
    return 0


if __name__ == '__main__':
    main()
