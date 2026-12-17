# -*- coding: utf-8 -*-
"""
已停用的旧腹板屈曲范围示例。

原脚本调用 calculate_web_buckling_range，而该函数依赖的冷弯板件函数签名已在
GB/T 50018-2025 迁移中出现不兼容，且腹板屈曲范围的近似逻辑尚未重新核对。
现在该函数明确抛出 NotImplementedError，不再输出可能误导的洞口/有效宽度结果。
有效宽厚比可直接调用 steel.core.cold_formed_steel_functions 的
calculate_effective_width_ratio；其是否符合设计使用条件仍须人工复核。
"""

if __name__ == '__main__':
    print(__doc__.strip())
