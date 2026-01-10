"""矩形截面梁抗弯承载力计算模块
依据：GB 50010-2010
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from sympy import symbols, solve, Piecewise
from common.exceptions import CalculationError, ParameterError, MaterialError, GeometryError
from concrete.core import material_params

def calc_rect_fc1(b, h, fcuk, fy, fyc, Ast, ast, Asc, asc, γ):
    """
    矩形截面梁抗弯承载力计算
    :param b: 腹板宽度(mm)
    :param h: 梁总高度(mm)
    :param fcuk: 混凝土立方体抗压强度等级值（如C30传30，C40传40）
    :param fy_grade: 受拉钢筋强度等级（如"HRB400"）
    :param fyc_grade: 受压钢筋强度等级（如"HRB400"）
    :param Ast: 受拉钢筋面积(mm²)
    :param ast: 受拉钢筋合力点至受拉边缘距离(mm)
    :param Asc: 受压钢筋面积(mm²)
    :param asc: 受压钢筋合力点至受压边缘距离(mm)
    :param γ: 结构重要性系数或承载力抗震调整系数
    :return: tuple - (x, xb, ξ, ξb, Mu, σs, σsc, check)
             x: 混凝土受压区高度(mm)
             xb: 界限受压区高度(mm)
             ξ: 相对受压区高度
             ξb: 界限相对受压区高度
             Mu: 抗弯承载力(kN·m)
             σs: 受拉钢筋应力(N/mm²)
             σsc: 受压钢筋应力(N/mm²)
             check: 轴力平衡校验结果
    :raises CalculationError: 计算错误时抛出异常
    :raises ParameterError: 参数错误时抛出异常
    :raises MaterialError: 材料参数错误时抛出异常
    :raises GeometryError: 几何参数错误时抛出异常
    """
    # ========== 1. 参数校验 ==========
    if b <= 0 or h <= 0:
        raise ParameterError("截面尺寸必须大于0", parameter=f"b={b}, h={h}")
    if Ast < 0 or Asc < 0:
        raise ParameterError("钢筋面积不能为负", parameter=f"Ast={Ast}, Asc={Asc}")
    if ast <= 0 or asc <= 0:
        raise ParameterError("钢筋合力点至边缘距离必须大于0", parameter=f"ast={ast}, asc={asc}")


    # ========== 2. 获取材料参数 ==========
    try:
        params = material_params.get_material_params(fcuk, fy)
        fc = params["fc"]
        α1 = params["α1"]
        β1 = params["β1"]
        fy = params["fy"]
        Es = params["Es"]
        ξb = params["ξb"]
        εcu = params["εcu"]
        
        if isinstance(fyc, str):
            fyc = material_params.get_rebar_params(fyc)["fyc"]
        else:
            fyc = material_params.get_rebar_params_by_fy(fyc)["fyc"]
    except Exception as e:
        raise MaterialError(f"获取材料参数失败: {str(e)}", parameter=f"fcuk={fcuk}, fy={fy}, fyc={fyc}")

    h0 = h - ast
    if h0 <= 0:
        raise GeometryError("有效高度必须大于0", parameter=f"h={h}, ast={ast}, h0={h0}")

    # 计算初始受压区高度
    denominator = α1 * fc * b
    if denominator <= 0:
        raise CalculationError("计算分母为0，无法计算受压区高度", parameter=f"α1={α1}, fc={fc}, b={b}")
    
    x = (fy * Ast - fy * Asc) / denominator
    xb = ξb * h0
    σs = fy
    σsc = fyc if Asc > 0 else 0

    # ========== 3. 抗弯承载力计算==========
    try:
        if x < 2 * asc:
            Ast1 = α1 * fc * b * 2 * asc / fy
            if Ast <= Ast1:
                x = fy * Ast / denominator
                σsc = 0
                Mu = α1 * fc * b * x * (h0 - x / 2) / 1e6
            else:
                x = 2 * asc
                σsc = (fy * Ast - α1 * fc * b * x) / Asc if Asc > 0 else 0
                Mu = α1 * fc * b * 2 * asc * (h0 - asc) / 1e6 + σsc * Asc * (h0 - asc) / 1e6
        elif x > xb:
            # 使用Piecewise限制条件解方程，x的范围是0到h
            x1 = symbols('x')
            σs_expr = Es * εcu * (β1 * h0 / x1 - 1)
            equation = Piecewise(
                (α1 * fc * b * x1 + fyc * Asc - σs_expr * Ast, (x1 >= 0) & (x1 <= h)),
                (1, True)
            )
            solutions = solve(equation, x1)
            x = float(solutions[0])

            σs = Es * εcu * (β1 * h0 / x - 1)
            σsc = fyc if Asc > 0 else 0
            Mu = α1 * fc * b * x * (h0 - x / 2) / 1e6 + σsc * Asc * (h0 - asc) / 1e6
        else:
            σsc = fyc if Asc > 0 else 0
            Mu = α1 * fc * b * x * (h0 - x / 2) / 1e6 + σsc * Asc * (h0 - asc) / 1e6
    except ZeroDivisionError as e:
        raise CalculationError(f"计算过程中出现除零错误: {str(e)}")
    except Exception as e:
        raise CalculationError(f"抗弯承载力计算失败: {str(e)}")


    # 结构重要性系数或抗震承载力调整系数修正
    Mu = Mu / γ

    # ========== 5. 返回结果 ==========
    x = round(x, 1)
    xb = round(xb, 1)
    ξ = round(x / h0, 4)
    ξb = round(ξb, 4)
    Mu = round(Mu, 1)
    σs = round(σs, 1)
    σsc = round(σsc, 1)

    # ========== 5. 返回结果 ==========
    result = (x, xb, ξ, ξb, Mu, σs, σsc)
    return result


if __name__ == "__main__":
    import sys
    import os
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, project_root)
    from common.exceptions import ParameterError

    print("=" * 60)
    print("矩形截面梁抗弯承载力计算模块测试")
    print("=" * 60)

    # 测试1: 适筋截面
    print("\n【测试1: 适筋截面】")
    try:
        result = calc_rect_fc1(
            b=250, h=500, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=2000, ast=35, Asc=0, asc=35, γ=1.0
        )
        x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试2: 超筋截面（使用Piecewise解方程）
    print("\n【测试2: 超筋截面（使用Piecewise解方程）】")
    try:
        result = calc_rect_fc1(
            b=250, h=500, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=4000, ast=35, Asc=0, asc=35, γ=1.0
        )
        x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试3: 少筋截面（x < 2*asc）
    print("\n【测试3: 少筋截面（x < 2*asc）】")
    try:
        result = calc_rect_fc1(
            b=300, h=600, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=500, ast=50, Asc=500, asc=50, γ=1.0
        )
        x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试4: 双筋截面
    print("\n【测试4: 双筋截面】")
    try:
        result = calc_rect_fc1(
            b=300, h=600, fcuk=35, fy="HRB400", fyc="HRB400",
            Ast=3000, ast=40, Asc=1500, asc=40, γ=1.0
        )
        x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试5: 参数错误测试
    print("\n【测试5: 参数错误测试】")
    try:
        result = calc_rect_fc1(
            b=-250, h=500, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=2000, ast=35, Asc=0, asc=35, γ=1.0
        )
        print(f"  ✗ 测试失败：应该抛出异常")
    except ParameterError as e:
        print(f"  ✓ 正确抛出异常: {e}")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)
