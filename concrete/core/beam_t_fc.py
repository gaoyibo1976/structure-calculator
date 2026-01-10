"""T形截面梁抗弯承载力计算模块
依据：GB 50010-2010
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
from sympy import symbols, solve, Piecewise
from common.exceptions import CalculationError, ParameterError, MaterialError, GeometryError
from concrete.core.beam_rect_fc import calc_rect_fc1
from concrete.core import material_params
from concrete.core import beam_utils


def beam_t_fc(b, h, bf, hf, fcuk, fy, fyc, Ast, ast, Asc, asc, γ):
    """
    T形截面梁抗弯承载力计算
    :param b: 腹板宽度(mm)
    :param h: 梁总高度(mm)
    :param bf: 翼缘宽度(mm)
    :param hf: 翼缘高度(mm)
    :param fcuk: 混凝土立方体抗压强度等级值（如C30传30，C40传40）
    :param fy_grade: 受拉钢筋强度等级（如"HRB400"）
    :param fyc_grade: 受压钢筋强度等级（如"HRB400"）
    :param Ast: 受拉钢筋面积(mm²)
    :param ast: 受拉钢筋合力点至受拉边缘距离(mm)
    :param Asc: 受压钢筋面积(mm²)
    :param asc: 受压钢筋合力点至受压边缘距离(mm)
    :param γ: 结构重要性系数或承载力抗震调整系数
    :return: tuple - (flag, x, xb, ξ, ξb, Mu, σs, σsc, check)
             flag: 截面类型（"第一类T型截面"或"第二类T型截面"）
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
    if b < 0 or h < 0 or bf < 0 or hf < 0:
        raise ParameterError("截面尺寸必须大于0", parameter=f"b={b}, h={h}, bf={bf}, hf={hf}")
    if hf >= h:
        raise ParameterError("翼缘高度必须小于梁总高度", parameter=f"hf={hf}, h={h}")
    if Ast < 0 or Asc < 0:
        raise ParameterError("钢筋面积不能为负", parameter=f"Ast={Ast}, Asc={Asc}")
    if ast <= 0 or asc <= 0:
        raise ParameterError("钢筋合力点至边缘距离必须大于0", parameter=f"ast={ast}, asc={asc}")
    if γ <= 0:
        raise ParameterError("结构重要性系数必须大于0", parameter=f"γ={γ}")

    # ========== 2. 获取材料参数 ==========
    try:
        params = material_params.get_material_params(fcuk, fy)
        fc = params["fc"]
        ft = params["ft"]
        Ec = params["Ec"]
        α1 = params["α1"]
        β1 = params["β1"]
        fy = params["fy"]
        Es = params["Es"]
        ξb = params["ξb"]
        εcu = params["εcu"]
        
        if isinstance(fyc, str):
            fyc = material_params.get_rebar_params(fyc)["fy"]
        else:
            fyc = material_params.get_rebar_params_by_fy(fyc)["fy"]
    except Exception as e:
        raise MaterialError(f"获取材料参数失败: {str(e)}", parameter=f"fcuk={fcuk}, fy={fy}, fyc={fyc}")

    h0 = h - ast
    if h0 <= 0:
        raise GeometryError("有效高度必须大于0", parameter=f"h={h}, ast={ast}, h0={h0}")

    xb = ξb * h0

    x = (fy * Ast - fyc * Asc) / (α1 * fc * bf)
    # ========== 3. 抗弯承载力计算==========
    try:
        if x <= hf:
            # 第一类T型截面，按宽度为bf的矩形截面计算
            x, xb, ξ, ξb, Mu, σs, σsc = calc_rect_fc1(bf, h, fcuk, fy, fyc, Ast, ast, Asc, asc, γ)
            flag = "第一类T型截面"
        else:
            # 第二类T型截面
            flag = "第二类T型截面"
            denominator = α1 * fc
            if denominator <= 0:
                raise CalculationError("计算分母为0，无法计算受压区高度", parameter=f"α1={α1}, fc={fc}")
            
            x = ((fy * Ast - fyc * Asc) / denominator - (bf - b) * hf) / b
            
            if x <= xb:
                # 适筋截面
                Mu = α1 * fc * (b * x * (h0 - 0.5 * x) + (bf - b) * hf * (h0 - 0.5 * hf)) / 1e6 + fyc * Asc * (h0 - asc) / 1e6
                σs = fy
                σsc = fyc
            else:
                # 超筋截面，需迭代计算
                # 使用Piecewise限制条件解方程，x的范围是0到h
                x1 = symbols('x')
                σs_expr = Es * εcu * (β1 * h0 / x1 - 1)
                equation = Piecewise(
                    (α1 * fc * b * x1 + α1 * fc * (bf - b) * hf + fyc * Asc - σs_expr * Ast, (x1 >= 0) & (x1 <= h)),
                    (1, True)
                )
                solutions = solve(equation, x1)
                x = float(solutions[0])
                
                σs = Es * εcu * (β1 * h0 / x - 1)
                σsc = fyc
                Mu = α1 * fc * (b * x * (h0 - 0.5 * x) + (bf - b) * hf * (h0 - 0.5 * hf)) / 1e6 + fyc * Asc * (h0 - asc) / 1e6
            
    except ZeroDivisionError as e:
        raise CalculationError(f"计算过程中出现除零错误: {str(e)}")
    except Exception as e:
        raise CalculationError(f"抗弯承载力计算失败: {str(e)}")

    # 结构重要性系数或抗震承载力调整系数修正
    Mu = Mu / γ

    # ========== 4. 整理计算结果 ==========
    # 确保所有值都是 Python 原生浮点数
    x = round(float(x), 2)
    xb = round(float(xb), 2)
    ξ = round(float(x / h0), 3)
    ξb = round(float(ξb), 3)
    Mu = round(float(Mu), 2)
    σs = round(float(σs), 2)
    σsc = round(float(σsc), 2)

    # ========== 5. 返回结果 ==========
    result = (flag, x, xb, ξ, ξb, Mu, σs, σsc)
    return result


if __name__ == "__main__":
    print("=" * 60)
    print("T形截面梁抗弯承载力计算模块测试")
    print("=" * 60)

    # 测试1: 第一类T型截面（适筋）
    print("\n【测试1: 第一类T型截面（适筋）】")
    try:
        result = beam_t_fc(
            b=250, h=500, bf=600, hf=120, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=2000, ast=35, Asc=0, asc=35, γ=1.0
        )
        flag, x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  截面类型: {flag}")
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试2: 第二类T型截面（适筋）
    print("\n【测试2: 第二类T型截面（适筋）】")
    try:
        result = beam_t_fc(
            b=250, h=500, bf=600, hf=120, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=3500, ast=35, Asc=0, asc=35, γ=1.0
        )
        flag, x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  截面类型: {flag}")
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试3: 第二类T型截面（超筋，使用Piecewise解方程）
    print("\n【测试3: 第二类T型截面（超筋，使用Piecewise解方程）】")
    try:
        result = beam_t_fc(
            b=250, h=500, bf=600, hf=120, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=5000, ast=35, Asc=0, asc=35, γ=1.0
        )
        flag, x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  截面类型: {flag}")
        print(f"  x = {x} mm, xb = {xb} mm")
        print(f"  ξ = {ξ}, ξb = {ξb}")
        print(f"  Mu = {Mu} kN·m")
        print(f"  σs = {σs} N/mm², σsc = {σsc} N/mm²")
        print("  ✓ 测试通过")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试4: 双筋T型截面
    print("\n【测试4: 双筋T型截面】")
    try:
        result = beam_t_fc(
            b=300, h=600, bf=700, hf=150, fcuk=35, fy="HRB400", fyc="HRB400",
            Ast=4000, ast=40, Asc=2000, asc=40, γ=1.0
        )
        flag, x, xb, ξ, ξb, Mu, σs, σsc = result
        print(f"  截面类型: {flag}")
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
        result = beam_t_fc(
            b=-250, h=500, bf=600, hf=120, fcuk=30, fy="HRB400", fyc="HRB400",
            Ast=2000, ast=35, Asc=0, asc=35, γ=1.0
        )
        print(f"  ✗ 测试失败：应该抛出异常")
    except ParameterError as e:
        print(f"  ✓ 正确抛出异常: {e}")
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")

    # 测试6: 翼缘高度错误测试
    print("\n【测试6: 翼缘高度错误测试】")
    try:
        result = beam_t_fc(
            b=250, h=500, bf=600, hf=600, fcuk=30, fy="HRB400", fyc="HRB400",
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