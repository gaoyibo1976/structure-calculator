import sympy as sp

def calc_rect_fc2(b, h, ast, asc, fc, fy, fyc, Ast, Asc, α1, β1, ξb, Es):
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
  
    # 固定参数：混凝土极限压应变，根据GB50010-2010规范取值
    εcu = 0.0033
    
    # 计算有效高度
    # h0: 受拉钢筋合力点至受压边缘的距离，用于计算受拉钢筋应变和弯矩
    h0 = h - ast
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
        (α1 * fc * b * x - σs_expr * Ast + σsc_expr * Asc, (x >= 0) & (x <= h)),
        (1, True)  # x超出范围时，方程值为1（无解）
    )
    
    # 使用符号求解方法求解平衡方程
    solution = sp.solve(equation, x)
    
    # 从解中提取有效的x值
    # 遍历所有解，找到第一个在有效范围内的实数解
    x_result = None
    for sol in solution:
        try:
            x_val = float(sol)
            # 验证解是否在物理合理范围内
            if 0 <= x_val <= h:
                x_result = x_val
                break
        except (TypeError, ValueError):
            # 忽略无法转换为浮点数的解（如复数解）
            continue
    
    # 如果没有找到有效解，返回None
    if x_result is None:
        return {
            "x": None,
            "σs": None,
            "σsc": None,
            "Mu": None
        }
    
    # 计算受拉钢筋应力σs的数值（仅当Ast > 0时）
    if Ast > 0:
        # 计算受拉钢筋应变
        εs_val = εcu * (β1 * h0 / x_result - 1)
        # 计算受拉钢筋应力，取弹性应力和屈服强度的较小值
        σs_val = min(εs_val * Es, fy)
    else:
        # 无受拉钢筋时，应力为0
        σs_val = 0
    
    # 计算受压钢筋应力σsc的数值（仅当Asc > 0时）
    if Asc > 0:
        # 计算受压钢筋应变
        εsc_val = -εcu * (β1 * h01 / x_result - 1)
        # 计算受压钢筋应力，取弹性应力和屈服强度的较小值
        σsc_val = min(εsc_val * Es, fyc)
    else:
        # 无受压钢筋时，应力为0
        σsc_val = 0
    
    # 计算截面抗弯承载力Mu
    # Mu = 混凝土受压区弯矩 + 受压钢筋弯矩
    # α1 * fc * b * x * (h0 - 0.5 * x): 混凝土受压区对受拉钢筋合力点的弯矩
    # σsc_val * Asc * (h0 - asc): 受压钢筋对受拉钢筋合力点的弯矩
    # 除以1e6将单位从N·mm转换为kN·m
    Mu = (α1 * fc * b * x_result * (h0 - 0.5 * x_result) + σsc_val * Asc * (h0 - asc)) / 1e6
    
    # 返回计算结果
    return {
        "x": x_result,
        "σs": σs_val,
        "σsc": σsc_val,
        "Mu": Mu
    }


if __name__ == "__main__":
    # 测试示例：双筋矩形截面梁
    # 截面参数
    b = 300  # 截面宽度 (mm)
    h = 600  # 截面高度 (mm)
    ast = 42.5  # 受拉钢筋保护层厚度 (mm)
    asc = 42.5  # 受压钢筋保护层厚度 (mm)
    
    # 材料参数
    fc = 14.3  # C30混凝土轴心抗压强度设计值 (N/mm²)
    fy = 360  # HRB400钢筋抗拉强度设计值 (N/mm²)
    fyc = 360  # HRB400钢筋抗压强度设计值 (N/mm²)
    Es = 200000  # 钢筋弹性模量 (N/mm²)
    
    # 配筋参数
    Ast = 2000  # 受拉钢筋面积 (mm²)
    Asc = 500  # 受压钢筋面积 (mm²)
    
    # 等效矩形应力图形参数
    α1 = 1.0  # C30混凝土的α1值
    β1 = 0.8  # C30混凝土的β1值
    ξb = 0.518  # HRB400钢筋的界限相对受压区高度
    
    # 调用函数进行计算
    result = calc_rect_fc(b, h, ast, asc, fc, fy, fyc, Ast, Asc, α1, β1, ξb, Es)
    
    # 输出计算结果
    print(f"""
    受压区高度x= {result['x']:.2f} mm
    受拉钢筋应力σs= {result['σs']:.2f} N/mm²
    受压钢筋应力σsc= {result['σsc']:.2f} N/mm²
    抗弯承载力值Mu= {result['Mu']:.2f} kN·m
    """)
