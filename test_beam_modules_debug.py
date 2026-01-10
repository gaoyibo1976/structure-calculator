import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from concrete.core.beam_rect_fc import calc_rect_fc1
from concrete.core.beam_t_fc import beam_t_fc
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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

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
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("所有测试完成")
print("=" * 60)
