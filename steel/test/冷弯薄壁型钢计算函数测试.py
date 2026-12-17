# -*- coding: utf-8 -*-
"""
已停用的旧冷弯薄壁型钢函数测试脚本。

原脚本按旧接口导入不存在的 calculate_partially_stiffened_plate_moment_of_inertia、
calculate_distortional_buckling_wavelength，并将旧 case_type 参数传给已改为
GB/T 50018-2025 参数体系的板件稳定系数函数，因此不能作为有效回归测试。
为避免输出误导结论，本脚本不再执行旧公式。当前函数仍位于
steel.core.cold_formed_steel_functions，但在完成规范逐式复核前仅作探索代码，
不得作为正式设计依据。
"""

if __name__ == '__main__':
    print(__doc__.strip())
