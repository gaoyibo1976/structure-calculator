from decimal import Decimal, getcontext
import sympy as sp

# 步骤1：设置精度（远大于目标小数位数，避免误差）
dp = 3  # 保留3位小数
getcontext().prec = 60  # 全局高精度

x = sp.symbols("x", real=True)
eq = x ** 2 - 8 * x + 4  # 方程
sol = list(sp.solveset(eq, x, domain=sp.Reals))

x = [round(float(i),dp) for i in sol]
print(x)

import sympy as sp

# 定义符号变量
x = sp.Symbol('x')
# 求解方程x² - 4 = 0
solution = sp.solve(x**2 - 4, x)
print("方程x²-4=0的解：", solution)  # 输出：[-2, 2]