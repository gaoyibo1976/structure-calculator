"""G1 单位边界。类型错误抛 TypeError，非有限或溢出抛 ValueError。"""
import math


def _scale(value: float, factor: float) -> float:
    if type(value) not in (int, float):
        raise TypeError("必须为实数")
    try:
        result = value * factor
    except OverflowError as exc:
        raise ValueError("单位转换溢出") from exc
    if not math.isfinite(result):
        raise ValueError("单位转换结果非有限")
    return result


def to_n(kn: float) -> float:
    """kN 转 N。"""
    return _scale(kn, 1000.0)


def to_nmm(knm: float) -> float:
    """kN·m 转 N·mm。"""
    return _scale(knm, 1e6)


def to_kn(n: float) -> float:
    """N 转 kN。"""
    return _scale(n, 1e-3)


def to_knm(nmm: float) -> float:
    """N·mm 转 kN·m。"""
    return _scale(nmm, 1e-6)
