import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from concrete.core.beam_t_fc import beam_t_fc
from common.exceptions import ParameterError

print("=" * 60)
print("测试参数错误处理")
print("=" * 60)

# 测试: 参数错误测试
print("\n【测试: 参数错误测试 - b=-250】")
try:
    result = beam_t_fc(
        b=-250, h=500, bf=600, hf=120, fcuk=30, fy="HRB400", fyc="HRB400",
        Ast=2000, ast=35, Asc=0, asc=35, γ=1.0
    )
    print(f"  ✗ 测试失败：应该抛出异常，但返回了结果: {result}")
except ParameterError as e:
    print(f"  ✓ 正确抛出ParameterError异常: {e}")
except Exception as e:
    print(f"  ✗ 测试失败: 抛出了其他异常: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
