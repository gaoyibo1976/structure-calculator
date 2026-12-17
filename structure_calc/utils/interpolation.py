# -*- coding: utf-8 -*-
"""钢结构计算库共用的查表与插值函数。"""


def linear_interpolate(x, xs, ys):
    """
    一维线性插值，端点外按最近端点取值（规范表不外推）。

    xs 必须严格递增，且与 ys 等长。返回 float。
    """
    xs = tuple(xs)
    ys = tuple(ys)
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError('插值节点 xs 与 ys 必须等长且至少有两个节点')
    if any(xs[i] >= xs[i + 1] for i in range(len(xs) - 1)):
        raise ValueError('插值节点 xs 必须严格递增')
    x = float(x)
    if x <= xs[0]:
        return float(ys[0])
    if x >= xs[-1]:
        return float(ys[-1])
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            weight = (x - xs[i]) / (xs[i + 1] - xs[i])
            return float(ys[i] + (ys[i + 1] - ys[i]) * weight)
    return float(ys[-1])


def nearest_option(options, value):
    """返回有序候选中与 value 距离最近的档位。"""
    options = tuple(options)
    if not options:
        raise ValueError('候选档位不能为空')
    return min(options, key=lambda option: abs(option - value))
