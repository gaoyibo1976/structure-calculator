import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import sympy as sp
from common.exceptions import MaterialError, GeometryError, CalculationError
from concrete.core import material_params

def calc_rect_fc3(b, h, fcuk, fy, fyc, Ast, ast, Asc, asc, γ):
    """
    求解双筋矩形截面梁的受压区高度和抗弯承载力
    
    基于平截面假定和平衡条件，使用符号求解方法计算受压区高度x，
    然后计算钢筋应力和截面抗弯承载力。
    
    Args:
        b: 截面宽度 (mm)
        h: 截面高度 (mm)
        ast: 受拉钢筋合力点至受拉边缘距离（保护层厚度+钢筋半径）(mm)
        asc: 受压钢筋合力点至受压边缘距离（保护层厚度+钢筋半径）(mm)
        fc: 混凝土轴心抗压强度设计值 (N/mm²)
        fy: 受拉钢筋抗拉强度设计值 (N/mm²)
        fyc: 受压钢筋抗压强度设计值 (N/mm²)
        Ast: 受拉钢筋面积 (mm²)
        Asc: 受压钢筋面积 (mm²)
        α1: 等效矩形应力图形系数，与混凝土强度等级相关
        β1: 等效矩形受压区高度系数，与混凝土强度等级相关
        ξb: 界限相对受压区高度
        Es: 钢筋弹性模量 (N/mm²)
    
    Returns:
        dict: 包含计算结果的字典
            - x: 受压区高度 (mm)，如果无解则为None
            - σs: 受拉钢筋应力 (N/mm²)，如果无解则为None
            - σsc: 受压钢筋应力 (N/mm²)，如果无解则为None
            - Mu: 弯矩设计值 (kN·m)，如果无解则为None
    """
  
      # ========== 获取材料参数 ==========
    try:
        params = material_params.get_material_params(fcuk, fy)
        fc = params["fc"]
        α1 = params["α1"]
        β1 = params["β1"]
        fy = params["fy"]
        Es = params["Es"]
        ξb = params["ξb"]
        εcu = params["εcu"]
        ε0 = params["ε0"]
        
        if isinstance(fyc, str):
            fyc = material_params.get_rebar_params(fyc)["fyc"]
        else:
            fyc = material_params.get_rebar_params_by_fy(fyc)["fyc"]
    except Exception as e:
        raise MaterialError(f"获取材料参数失败: {str(e)}", parameter=f"fcuk={fcuk}, fy={fy}, fyc={fyc}")

    
    # 计算有效高度
    # h0: 受拉钢筋合力点至受压边缘的距离，用于计算受拉钢筋应变和弯矩
    h0 = h - ast
    if h0 <= 0:
        raise GeometryError("有效高度必须大于0", parameter=f"h={h}, ast={ast}, h0={h0}")
    
    # 计算界限受压区高度
    xb = ξb * h0
    
    # h01: 受压钢筋合力点至受压边缘的距离，用于计算受压钢筋应变
    h01 = asc
    
    # 定义符号变量x，表示受压区高度
    x = sp.Symbol("x", real=True)
    
    # 定义应变（基于平截面假定）
    # εs: 受拉钢筋应变，根据相似三角形原理计算
    # 当x增大时，受拉钢筋应变减小
    εs = εcu * (β1 * h0 / x - 1)
    
    # εsc: 受压钢筋应变
    # 负号表示受压钢筋处于受压状态
    εsc = -εcu * (β1 * h01 / x - 1)

    # εc: 混凝土压应变
    # 负号表示混凝土处于受压状态
    εc = -εcu * (β1 * 0.5 * x / x - 1)
    
    # σc: 混凝土压应力
    # 定义混凝土应力-应变关系（使用Piecewise函数表示限值条件）
    # 压应变：弹性阶段时σc = εc * Ec，屈服后保持为fc
    n = min(2.0, 2 - (fcuk - 50) / 60)
    σc_expr = sp.Piecewise(
        (fc * (1 - (1- εc/ε0) ** n), εc <= ε0),  # 弹性阶段
        (fc, True)  # 屈服阶段
    )
    
    # 定义应力-应变关系（使用Piecewise函数表示限值条件）
    # 受拉钢筋应力：弹性阶段时σs = εs * Es，屈服后保持为fy
    σs_expr = sp.Piecewise(
        (εs * Es, (εs * Es) <= fy),  # 弹性阶段
        (fy, True)  # 屈服阶段
    )
    
    # 受压钢筋应力：弹性阶段时σsc = εsc * Es，屈服后保持为fyc
    σsc_expr = sp.Piecewise(
        (εsc * Es, (εsc * Es) <= fyc),  # 弹性阶段
        (fyc, True)  # 屈服阶段
    )
    
    # 定义平衡方程，并使用Piecewise约束x的范围为0~h
    # 平衡方程：混凝土受压合力 + 受压钢筋合力 = 受拉钢筋合力
    # α1 * fc * b * x: 混凝土受压区合力
    # σs_expr * Ast: 受拉钢筋拉力
    # σsc_expr * Asc: 受压钢筋压力
    # (x >= 0) & (x <= h): 物理约束，受压区高度必须在0到截面高度之间
    equation = sp.Piecewise(
        (α1 * σc_expr * b * x + σsc_expr * Asc - σs_expr * Ast, (x >= 0) & (x <= h)),
        (1, True)  # x超出范围时，方程值为1（无解）
    )
    
    # 使用符号求解方法求解平衡方程
    x_solutions = sp.solve(equation, x)
    
    # 提取第一个有效的数值解
    x = None
    for sol in x_solutions:
        try:
            x_val = float(sol)
            if 0 <= x_val <= h:
                x = x_val
                break
        except (TypeError, ValueError):
            continue
    
    if x is None:
        raise CalculationError("无法找到有效的受压区高度解", parameter=f"b={b}, h={h}, Ast={Ast}, Asc={Asc}")
    
    # 计算受拉钢筋应力σs的数值（仅当Ast > 0时）
    if Ast > 0:
        # 计算受拉钢筋应变
        εs = εcu * (β1 * h0 / x - 1)
        # 计算受拉钢筋应力，取弹性应力和屈服强度的较小值
        σs = min(εs * Es, fy)
    else:
        # 无受拉钢筋时，应力为0
        σs = 0
    
    # 计算受压钢筋应力σsc的数值（仅当Asc > 0时）
    if Asc > 0:
        # 计算受压钢筋应变
        εsc = -εcu * (β1 * h01 / x - 1)
        # 计算受压钢筋应力，取弹性应力和屈服强度的较小值
        σsc = min(εsc * Es, fyc)
    else:
        # 无受压钢筋时，应力为0
        σsc = 0
    
    # 计算截面抗弯承载力Mu
    # Mu = 混凝土受压区弯矩 + 受压钢筋弯矩
    # α1 * fc * b * x * (h0 - 0.5 * x): 混凝土受压区对受拉钢筋合力点的弯矩
    # σsc_val * Asc * (h0 - asc): 受压钢筋对受拉钢筋合力点的弯矩
    # 除以1e6将单位从N·mm转换为kN·m
    Mu = (α1 * fc * b * x * (h0 - 0.5 * x) + σsc * Asc * (h0 - asc)) / 1e6

    # 结构重要性系数或抗震承载力调整系数修正
    Mu = Mu / γ
    
    # 计算混凝土压应力σc的数值
    εc_val = -εcu * (β1 * 0.5 * x / x - 1)
    n = min(2.0, 2 - (fcuk - 50) / 60)
    if εc_val <= ε0:
        σc = fc * (1 - (1 - εc_val/ε0) ** n)
    else:
        σc = fc
    
    # ========== 5. 返回结果 ==========
    x = round(x, 1)
    xb = round(xb, 1)
    ξ = round(x / h0, 4)
    ξb = round(ξb, 4)
    Mu = round(Mu, 1)
    σs = round(σs, 1)
    σsc = round(σsc, 1)
    σc = round(σc, 1)

    # ========== 5. 返回结果 ==========
    result = (x, xb, ξ, ξb, Mu, σs, σsc, σc)
    return result  

if __name__ == "__main__":

    # 测试示例：双筋矩形截面梁
    # 截面参数
    b = 300  # 截面宽度 (mm)
    h = 600  # 截面高度 (mm)
    ast = 42.5  # 受拉钢筋保护层厚度 (mm)
    asc = 42.5  # 受压钢筋保护层厚度 (mm)
    γ0 = 1.0  # 结构重要性系数
    
    # 材料参数
    fcuk = 30  # 混凝土强度等级 (N/mm²)
    fy = "HRB400"  # HRB400钢筋抗拉强度设计值 (N/mm²)
    fyc = "HRB400"  # HRB400钢筋抗压强度设计值 (N/mm²)
    
    # 配筋参数
    Ast = 2000  # 受拉钢筋面积 (mm²)
    Asc = 500  # 受压钢筋面积 (mm²)
  
    
    # 调用函数进行计算
    result = calc_rect_fc3(b, h, fcuk, fy, fyc, Ast, ast, Asc, asc, γ0)
    
    # 解包结果
    x, xb, ξ, ξb, Mu, σs, σsc, σc = result
    
    # 输出计算结果
    print(f"""
    受压区高度x= {x:.2f} mm
    界限受压区高度xb= {xb:.2f} mm
    相对受压区高度ξ= {ξ:.4f}
    界限相对受压区高度ξb= {ξb:.4f}
    受拉钢筋应力σs= {σs:.2f} N/mm²
    受压钢筋应力σsc= {σsc:.2f} N/mm²
    抗弯承载力值Mu= {Mu:.2f} kN·m
    混凝土压应力σc= {σc:.2f} N/mm²
    """)
