# -*- coding: utf-8 -*-
"""
钢梁整体稳定计算的规范系数（GB 50017-2017 附录 C 表 C.0.1）。

本模块只保存规范表及系数，不实现插值或验算逻辑。
ξ = l1·t1/(b1·h)。
"""

# 项次1~4：跨中无侧向支承。每项为 ((低ξ区一次式截距, 斜率), 高ξ区常数)。
# 一次式 f(ξ)=a+bξ 适用于 ξ≤2.0；ξ>2.0 时取常数。
BETA_B_NO_LATERAL_SUPPORT = {
    'uniform_top': ((0.69, 0.13), 0.95),
    'uniform_bottom': ((1.73, -0.20), 1.33),
    'point_top': ((0.73, 0.18), 1.09),
    'point_bottom': ((2.23, -0.28), 1.67),
}

# 项次5~7：跨度中点有一个侧向支承点。
BETA_B_ONE_MIDSPAN_SUPPORT = {
    'uniform_top': 1.15,     # 项次5：均布荷载作用在上翼缘
    'uniform_bottom': 1.40,  # 项次6：均布荷载作用在下翼缘
    'point_top': 1.75,       # 项次7：集中荷载，作用位置任意
    'point_bottom': 1.75,
}

# 项次8~9：跨中不少于两个等距离侧向支承点。
BETA_B_MULTIPLE_SUPPORTS = {
    'uniform_top': 1.20,     # 项次8：任意荷载作用在上翼缘
    'uniform_bottom': 1.40,  # 项次9：任意荷载作用在下翼缘
    'point_top': 1.20,
    'point_bottom': 1.40,
}
