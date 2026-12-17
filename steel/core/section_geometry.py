# -*- coding: utf-8 -*-
"""由 shapely 截面几何计算静矩等派生量的共享函数。"""


def static_moments_from_geometry(section_geometry, xc, yc):
    """
    由实际截面几何计算半截面对形心轴的静矩 (Sx, Sy)，单位 mm³。

    用形心水平轴/竖直轴切分几何：Sx 为上半部对 x 轴的面积一阶矩绝对值，
    Sy 为右半部对 y 轴的面积一阶矩绝对值；全截面对形心轴的一阶矩为零，
    故两侧矩绝对值相等。支持 Polygon、MultiPolygon 及孔洞。
    sectionproperties 的 Geometry 可传入，也可直接传其 .geom。
    """
    from shapely.geometry import box

    shape = getattr(section_geometry, 'geom', section_geometry)
    if shape.is_empty or shape.area <= 0:
        raise ValueError('截面几何为空，无法计算静矩')
    xmin, ymin, xmax, ymax = shape.bounds
    pad = max(xmax - xmin, ymax - ymin, 1.0) * 2.0
    upper = shape.intersection(box(xmin - pad, yc, xmax + pad, ymax + pad))
    right = shape.intersection(box(xc, ymin - pad, xmax + pad, ymax + pad))
    Sx = abs(upper.area * (upper.centroid.y - yc)) if upper.area > 0 else 0.0
    Sy = abs(right.area * (right.centroid.x - xc)) if right.area > 0 else 0.0
    return Sx, Sy
