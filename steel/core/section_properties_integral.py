
"""
积分法计算任意截面形状的截面特性

本模块提供基于多边形截面和数值积分方法
计算任意截面形状的截面特性。
"""

import math


class PolygonSection:
    """
    多边形截面类，用于表示和计算任意多边形截面的特性
    """

    def __init__(self, vertices, t=None):
        """
        初始化多边形截面

        参数:
            vertices (list): 多边形顶点坐标列表 [(x1, y1), (x2, y2), ...]
                            按顺时针或逆时针顺序排列
            t (float, optional): 壁厚 (mm)，用于薄壁截面
        """
        self.vertices = vertices
        self.t = t
        self.n = len(vertices)
        if self.n < 3:
            raise ValueError("多边形至少需要3个顶点")

    def _shoelace_formula(self):
        """
        使用鞋带公式计算多边形的面积和形心坐标

        返回:
            tuple: (A, xc, yc)
                A: 面积
                xc: 形心x坐标
                yc: 形心y坐标
        """
        n = self.n
        vertices = self.vertices

        A = 0.0
        Sx = 0.0
        Sy = 0.0

        for i in range(n):
            x_i, y_i = vertices[i]
            x_j, y_j = vertices[(i + 1) % n]

            term = x_i * y_j - x_j * y_i
            A += term
            Sx += (y_i + y_j) * term
            Sy += (x_i + x_j) * term

        A = 0.5 * abs(A)
        xc = Sy / (6 * A) if A != 0 else 0.0
        yc = Sx / (6 * A) if A != 0 else 0.0

        return A, xc, yc

    def _calculate_inertia(self, xc, yc):
        """
        计算对形心轴的惯性矩

        参数:
            xc (float): 形心x坐标
            yc (float): 形心y坐标

        返回:
            tuple: (Ix, Iy, Ixy)
                Ix: 对形心x轴的惯性矩
                Iy: 对形心y轴的惯性矩
                Ixy: 惯性积
        """
        n = self.n
        vertices = self.vertices

        Ix_origin = 0.0
        Iy_origin = 0.0
        Ixy_origin = 0.0

        for i in range(n):
            x_i, y_i = vertices[i]
            x_j, y_j = vertices[(i + 1) % n]

            term = x_i * y_j - x_j * y_i

            Ix_origin += (y_i ** 2 + y_i * y_j + y_j ** 2) * term
            Iy_origin += (x_i ** 2 + x_i * x_j + x_j ** 2) * term
            Ixy_origin += (x_i * y_j + 2 * x_i * y_i + 2 * x_j * y_j + x_j * y_i) * term

        Ix_origin /= 24.0
        Iy_origin /= 24.0
        Ixy_origin /= 24.0

        A, _, _ = self._shoelace_formula()

        Ix = Ix_origin - A * yc ** 2
        Iy = Iy_origin - A * xc ** 2
        Ixy = Ixy_origin - A * xc * yc

        return Ix, Iy, Ixy

    def calculate_properties(self):
        """
        计算完整的截面特性

        返回:
            dict: 包含截面特性的字典
                - A: 面积
                - xc: 形心x坐标
                - yc: 形心y坐标
                - Ix: 对形心x轴的惯性矩
                - Iy: 对形心y轴的惯性矩
                - Ixy: 惯性积
                - ix: x方向回转半径
                - iy: y方向回转半径
                - vertices: 顶点坐标
        """
        A, xc, yc = self._shoelace_formula()
        Ix, Iy, Ixy = self._calculate_inertia(xc, yc)

        ix = math.sqrt(Ix / A) if A > 0 else 0.0
        iy = math.sqrt(Iy / A) if A > 0 else 0.0

        return {
            'A': A,
            'xc': xc,
            'yc': yc,
            'Ix': Ix,
            'Iy': Iy,
            'Ixy': Ixy,
            'ix': ix,
            'iy': iy,
            'vertices': self.vertices
        }


def create_rectangle_section(b, h, x0=0.0, y0=0.0):
    """
    创建矩形截面

    参数:
        b (float): 宽度 (mm)
        h (float): 高度 (mm)
        x0 (float): 左下角x坐标 (mm)
        y0 (float): 左下角y坐标 (mm)

    返回:
        PolygonSection: 矩形截面对象
    """
    vertices = [
        (x0, y0),
        (x0 + b, y0),
        (x0 + b, y0 + h),
        (x0, y0 + h)
    ]
    return PolygonSection(vertices)


def create_i_section(h, b, tw, tf, x0=0.0, y0=0.0):
    """
    创建工字钢截面

    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        tw (float): 腹板厚度 (mm)
        tf (float): 翼缘厚度 (mm)
        x0 (float): 左下角x坐标 (mm)
        y0 (float): 左下角y坐标 (mm)

    返回:
        PolygonSection: 工字钢截面对象
    """
    vertices = [
        (x0, y0),
        (x0 + b, y0),
        (x0 + b, y0 + tf),
        (x0 + (b - tw) / 2 + tw, y0 + tf),
        (x0 + (b - tw) / 2 + tw, y0 + h - tf),
        (x0 + b, y0 + h - tf),
        (x0 + b, y0 + h),
        (x0, y0 + h),
        (x0, y0 + h - tf),
        (x0 + (b - tw) / 2, y0 + h - tf),
        (x0 + (b - tw) / 2, y0 + tf),
        (x0, y0 + tf)
    ]
    return PolygonSection(vertices)


def create_inward_lipped_channel_section(h, b, a, t, x0=0.0, y0=0.0):
    """
    创建向内卷边槽钢截面（简化多边形表示）

    参数:
        h (float): 截面高度 (mm)
        b (float): 翼缘宽度 (mm)
        a (float): 卷边高度 (mm)
        t (float): 壁厚 (mm)
        x0 (float): 左下角x坐标 (mm)
        y0 (float): 左下角y坐标 (mm)

    返回:
        PolygonSection: 卷边槽钢截面对象
    """
    vertices = [
        (x0, y0),
        (x0 + t, y0),
        (x0 + t, y0 + h),
        (x0, y0 + h),
        (x0, y0 + h - t),
        (x0 + b - t, y0 + h - t),
        (x0 + b - t, y0 + h - t - a + t),
        (x0 + b, y0 + h - t - a + t),
        (x0 + b, y0 + h - t - a),
        (x0 + b - t, y0 + h - t - a),
        (x0 + b - t, y0 + t),
        (x0 + b, y0 + t),
        (x0 + b, y0),
        (x0, y0)
    ]
    return PolygonSection(vertices, t=t)


def print_section_properties(props, unit='mm'):
    """
    打印截面特性

    参数:
        props (dict): 截面特性字典
        unit (str): 输出单位，'mm' 或 'cm'
    """
    if unit == 'cm':
        len_scale = 10.0
        area_scale = 100.0
        moment_scale = 10000.0
        unit_str = 'cm'
    else:
        len_scale = 1.0
        area_scale = 1.0
        moment_scale = 1.0
        unit_str = 'mm'

    print("=" * 70)
    print("多边形截面特性（积分法）")
    print("=" * 70)
    print("面积 A     = {:.3f} {}2".format(props['A'] / area_scale, unit_str))
    print("形心 xc    = {:.3f} {}".format(props['xc'] / len_scale, unit_str))
    print("形心 yc    = {:.3f} {}".format(props['yc'] / len_scale, unit_str))
    print("惯性矩 Ix  = {:.3f} {}4".format(props['Ix'] / moment_scale, unit_str))
    print("惯性矩 Iy  = {:.3f} {}4".format(props['Iy'] / moment_scale, unit_str))
    print("惯性积 Ixy = {:.3f} {}4".format(props['Ixy'] / moment_scale, unit_str))
    print("回转半径 ix = {:.3f} {}".format(props['ix'] / len_scale, unit_str))
    print("回转半径 iy = {:.3f} {}".format(props['iy'] / len_scale, unit_str))
    print("=" * 70)


if __name__ == "__main__":
    print("测试1: 矩形截面")
    rect = create_rectangle_section(100, 200)
    props_rect = rect.calculate_properties()
    print_section_properties(props_rect)

    print("\n\n测试2: 工字钢截面")
    i_section = create_i_section(200, 100, 8, 12)
    props_i = i_section.calculate_properties()
    print_section_properties(props_i)

    print("\n\n测试3: 卷边槽钢截面")
    channel = create_inward_lipped_channel_section(200, 70, 20, 2.5)
    props_channel = channel.calculate_properties()
    print_section_properties(props_channel)
