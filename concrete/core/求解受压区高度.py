import sympy as sp

b = 300
h = 600
ast = 42.5
asc = 42.5
fc = 14.3
fy = 360
fyc = 360
α1 = 1.0
Ast = 1000
Asc = 0
Es = 2e5
εcu = 0.0033
β1 = 0.8
ξb = 0.518

h0 = h - ast
h0c = asc

x = sp.Symbol("x", real=True)

# 定义应变
εs = εcu * (β1 * h0 / x - 1)
εsc = -εcu * (β1 * h0c / x - 1)

# 定义应力（使用Piecewise函数表示限值条件）
σs = sp.Piecewise(
    (εs * Es, (εs * Es) <= fy),  # 当σs <= fy时，取σs
    (fy, True)  # 否则取fy
)

σsc = sp.Piecewise(
    (εsc * Es, (εsc * Es) <= fyc),  # 当σsc <= fyc时，取σsc
    (fyc, True)  # 否则取fyc
)

# 求解方程
solution = sp.solve(α1 * fc * b * x - σs * Ast + σsc * Asc, x)

# 过滤解，找到在合理范围内的x
def filter_x(solution, x_min=0, x_max=h):
    for sol in solution:
        x_val = float(sol)
        if x_min <= x_val <= x_max:
            return x_val
    return None

x_result = filter_x(solution)

if x_result is not None:
    # 计算σs和σsc的数值
    εs_val = εcu * (β1 * h0 / x_result - 1)
    σs_val = εs_val * Es
    if σs_val > fy:
        σs_val = fy
    
    εsc_val = -εcu * (β1 * h0c / x_result - 1)
    σsc_val = εsc_val * Es
    if σsc_val > fyc:
        σsc_val = fyc
    
    # 判断梁的类型
    if σs_val < fy and σsc_val == fyc:
        beam_type = "超筋梁"
    elif σs_val == fy and σsc_val < fyc:
        beam_type = "少筋梁"
    elif σs_val == fy and σsc_val == fyc:
        beam_type = "适筋梁"
    else:
        beam_type = "其他情况"
    
    # 输出结果
    print(f"梁的类型：{beam_type}")
    print(f"受压区高度x={x_result:.2f}mm，受拉钢筋应力σs={σs_val:.2f}N/mm²，受压钢筋应力σsc={σsc_val:.2f}N/mm²")
    Mu = (α1 * fc * b * x_result * (h0 - 0.5 * x_result) + σsc_val * Asc * (h0 - asc)) / 1e6
    print(f"弯矩设计值M={Mu:.2f}kN·m")
else:
    print("没有找到有效解")
