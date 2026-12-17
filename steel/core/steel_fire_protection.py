"""
高温下结构钢设计强度计算模块

本模块根据GB 51249-2017《建筑钢结构防火技术规范》提供的公式，
1. 计算不同温度下结构钢的设计强度折减系数及折减后的设计强度
2. 计算常见建筑的室内火灾升温曲线
3. 计算钢构件在火灾下的温度变化
"""

import math
import numpy as np
from .high_space_fire_parameters import get_high_space_fire_parameters

# 高温下钢材的物理参数（GB 51249-2017 表5.1.1）
ALPHA_S = 1.4e-5  # 热膨胀系数 (m/(m·℃))
LAMBDA_S = 45     # 热传导系数 (W/(m·℃))
CS = 600          # 比热容 (J/(kg·℃))
RHO_S = 7850      # 密度 (kg/m³)

# 热传递相关常数
SIGMA = 5.67e-8   # 斯蒂芬-玻尔兹曼常数，W/(m²·K⁴)
ALPHA_C = 25      # 热对流传热系数，W/(m²·℃)


def get_standard_fire_temperature(t, fire_type='fiber', Tg0=20):
    """
    计算标准火灾升温曲线（ISO 834-1:1999）
    
    参数:
        t (float): 火灾持续时间 (min)
        fire_type (str): 火灾类型
            - 'fiber': 以纤维类物质为主的火灾
            - 'hydrocarbon': 以烃类物质为主的火灾
        Tg0 (float): 火灾前室内环境的温度 (℃)，可取20℃
    
    返回:
        float: 火灾发展到t时刻的热烟气平均温度 (℃)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.1.1
    """
    if fire_type == 'fiber':
        # 以纤维类物质为主的火灾
        # 公式: Tg - Tg0 = 345lg(8t + 1)
        Tg = Tg0 + 345 * math.log10(8 * t + 1)
    elif fire_type == 'hydrocarbon':
        # 以烃类物质为主的火灾
        # 公式: Tg - Tg0 = 1080 × (1 - 0.325e^-t/6 - 0.675e^-2.5t)
        Tg = Tg0 + 1080 * (1 - 0.325 * math.exp(-t/6)  - 0.675 * math.exp(-2.5 * t) )
    else:
        raise ValueError("火灾类型输入错误，仅支持'fiber'或'hydrocarbon'")
    
    return round(Tg, 1)


def get_high_space_fire_temperature(t, x, z, Ts, beta, b, eta, mu, Tg0=20):
    """
    计算高大空间建筑火灾中的空气升温
    
    参数:
        t (float): 火灾持续时间 (min)
        x (float): 与火源中心水平距离 (m)
        z (float): 与地面垂直距离 (m)
        Ts (float): 火源中心距地面垂直距离为z处的最高空气升温 (℃)
        beta (float): 根据火源功率类型和火灾增长类型确定的系数
        b (float): 火源形状中心至火源最外边缘的距离 (m)
        eta (float): 与火源中心水平距离为x处的温度衰减系数（无量纲）
        mu (float): 系数
        Tg0 (float): 火灾前高大空间内平均空气温度，取20℃
    
    返回:
        float: t时刻，距离火源中心水平距离x、垂直距离z处的空气温度 (℃)
    
    公式来源: 高大空间建筑火灾升温公式
    """
    import math
    
    # 计算时间因子部分
    time_factor = 1 - 0.8 * math.exp(-beta * t) - 0.2 * math.exp(-0.1 * beta * t)
    
    # 计算水平距离衰减部分
    if x < b:
        # 当x < b时，eta = 1
        distance_factor = 1
    else:
        # 当x >= b时，使用指数衰减公式
        distance_factor = eta + (1 - eta) * math.exp(-(x - b) / mu)
    
    # 计算温度
    T_xzt = Tg0 + Ts * time_factor * distance_factor
    
    return round(T_xzt, 1)


def get_comprehensive_emissivity(emissivity_type):
    """
    根据构件类型编号获取综合辐射率
    
    参数:
        emissivity_type (int): 构件类型编号 (1-5)
            1: 四面受火的钢柱
            2: 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
            3: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
            4: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
            5: 箱梁、格构梁
    
    返回:
        float: 综合辐射率 ε
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 表6.2.1
    """
    emissivity_map = {
        1: 0.7,  # 四面受火的钢柱
        2: 0.5,  # 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
        3: 0.5,  # 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
        4: 0.7,  # 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
        5: 0.7   # 箱梁、格构梁
    }
    
    if emissivity_type not in emissivity_map:
        raise ValueError("emissivity_type参数错误，仅支持1-5之间的整数")
    
    return emissivity_map[emissivity_type]


def _get_heat_transfer_no_insulation(Tg, Ts, epsilon=None, emissivity_type=3):
    """
    计算无防火保护时的综合传热系数
    
    参数:
        Tg (float): 火灾温度 (℃)
        Ts (float): 钢构件当前温度 (℃)
        epsilon (float): 综合辐射率，若为None则根据构件类型编号自动获取
        emissivity_type (int): 构件类型编号 (1-5)，当epsilon为None时使用
    
    返回:
        float: 综合传热系数 α (W/(m²·℃))
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1-3
    """
    # 获取综合辐射率
    if epsilon is None:
        epsilon = get_comprehensive_emissivity(emissivity_type)
    
    # 将温度转换为开尔文温度
    Tg_K = Tg + 273
    Ts_K = Ts + 273
    
    # 计算热辐射传热系数
    if Tg == Ts:
        raise ValueError("火灾温度Tg和钢构件温度Ts不能相等")
    alpha_r = epsilon * SIGMA * (Tg_K ** 4 - Ts_K ** 4) / (Tg - Ts)
    
    # 计算综合传热系数
    alpha = ALPHA_C + alpha_r
    return alpha


def _get_heat_transfer_non_lightweight(di, lam_i, rho_i, c_i, F_V):
    """
    计算非轻质防火保护层的综合传热系数
    
    参数:
        di (float): 防火保护层厚度 (m)
        lam_i (float): 防火保护材料的热传导系数 (W/(m·℃))
        rho_i (float): 防火保护材料的密度 (kg/m³)
        c_i (float): 防火保护材料的比热容 (J/(kg·℃))
        F_V (float): 钢构件的截面系数 (m^-1)
    
    返回:
        float: 综合传热系数 α (W/(m²·℃))
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.2
    """
    if rho_i is None or c_i is None or F_V is None:
        raise ValueError("非轻质防火保护层需要提供材料密度rho_i、比热容c_i和截面系数F_V")
    # 公式：α=1/（1+ρi*ci*di*(Fi/V)/(2ρs*cs）)*(λi/di）
    # 使用全局变量ρs和cs
    denominator = 1 + rho_i * c_i * di * F_V / (2 * RHO_S * CS)
    alpha = (lam_i / di) / denominator
    return alpha


def _get_heat_transfer_expanding(Ri):
    """
    计算膨胀型轻质防火保护层的综合传热系数
    
    参数:
        Ri (float): 防火保护层的热阻 (m·℃/W)
    
    返回:
        float: 综合传热系数 α (W/(m²·℃))
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.2
    """
    # 膨胀型防火涂料：α=1/Ri
    alpha = 1 / Ri
    return alpha


def _get_heat_transfer_non_expanding(di, lam_i):
    """
    计算非膨胀型轻质防火保护层的综合传热系数
    
    参数:
        di (float): 防火保护层厚度 (m)
        lam_i (float): 防火保护材料的热传导系数 (W/(m·℃))
    
    返回:
        float: 综合传热系数 α (W/(m²·℃))
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.2
    """
    # 非膨胀型防火涂料：α=λi/di
    alpha = lam_i / di
    return alpha


def get_steel_specific_heat(T):
    """
    钢材比热容随温度变化 (GB 51249-2017 表5.1.1)

    参数:
        T (float): 钢材温度 (℃)

    返回:
        float: 比热容 c_s (J/(kg·℃))
    """
    if T <= 600:
        return 425 + 0.773 * T - 1.69e-3 * T ** 2 + 2.22e-6 * T ** 3
    elif T < 735:
        return 666 + 13002 / (738 - T)
    elif T < 900:
        return 545 + 17820 / (T - 731)
    else:
        return 650


def get_steel_temperature_rate(Tg, Ts, F_V, alpha, c_s=None):
    """
    计算钢构件在火灾下的温度变化速率

    参数:
        Tg (float): 火灾温度 (℃)
        Ts (float): 钢构件当前温度 (℃)
        F_V (float): 钢构件的截面系数 (m^-1)，即构件周长与截面面积之比
        alpha (float): 综合传热系数 (W/(m²·℃))
        c_s (float): 比热容 (J/(kg·℃))，若为 None 则按 GB 51249-2017 表5.1.1 随温度取值

    返回:
        float: 钢构件温度变化速率 (℃/s)

    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1-6.2.2
    """
    if c_s is None:
        c_s = get_steel_specific_heat(Ts)
    temperature_rate = (alpha / (c_s * RHO_S)) * F_V * (Tg - Ts)
    return temperature_rate


def get_steel_temperature_time_history_standard(
    alpha=None,
    epsilon=None,
    fire_type='fiber',
    Tg0=20,
    F_V=100,
    time_step=5,
    total_time=60,
    Ts0=20
):
    """
    计算钢构件在标准火灾下的温度随时间变化（使用标准升温曲线）

    参数:
        alpha (float): 综合传热系数 (W/(m²·℃))，常数（有防火保护时用）
        epsilon (float): 综合辐射率（无防火保护时用，每步动态重算 α）
        fire_type (str): 火灾类型，'fiber'或'hydrocarbon'
        Tg0 (float): 火灾前室内环境的温度 (℃)
        F_V (float): 钢构件的截面系数 (m^-1)
        time_step (float): 时间步长 (s)
        total_time (float): 总计算时间 (min)
        Ts0 (float): 钢构件初始温度 (℃)

    返回:
        list: [(时间min, 钢构件温度℃), ...]

    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1-6.2.2

    说明:
        - alpha 和 epsilon 至少传一个
        - 传 epsilon 时为无防火保护工况，α 按式(6.2.1-3) 每步重算
        - 传 alpha 时为有防火保护工况，α 取常数
    """
    Ts = Ts0
    time_history = [(0, Ts)]

    total_seconds = total_time * 60
    current_time = 0

    while current_time < total_seconds:
        current_time += time_step
        t_min = current_time / 60

        Tg = get_standard_fire_temperature(t_min, fire_type, Tg0)

        if epsilon is not None:
            a = _get_heat_transfer_no_insulation(Tg, Ts, epsilon)
        elif alpha is not None:
            a = alpha
        else:
            raise ValueError("必须传入 alpha 或 epsilon")

        temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, a)

        Ts += temperature_rate * time_step

        time_history.append((round(t_min, 2), round(Ts, 3)))

    return time_history


def get_steel_temperature_time_history_high_space(
    alpha=None,
    epsilon=None,
    Tg0=20,
    F_V=100,
    time_step=5,
    total_time=60,
    Ts0=20,
    x=0,
    z=0,
    Ts_high=500,
    beta=0.1,
    b=1,
    eta=1,
    mu=10
):
    """
    计算钢构件在高大空间建筑火灾下的温度随时间变化（使用高大空间升温曲线）

    参数:
        alpha (float): 综合传热系数 (W/(m²·℃))，常数（有防火保护时用）
        epsilon (float): 综合辐射率（无防火保护时用，每步动态重算 α）
        Tg0 (float): 火灾前高大空间内平均空气温度，取20℃
        F_V (float): 钢构件的截面系数 (m^-1)
        time_step (float): 时间步长 (s)
        total_time (float): 总计算时间 (min)
        Ts0 (float): 钢构件初始温度 (℃)
        x (float): 与火源中心水平距离 (m)
        z (float): 与地面垂直距离 (m)
        Ts_high (float): 火源中心距地面垂直距离为z处的最高空气升温 (℃)
        beta (float): 根据火源功率类型和火灾增长类型确定的系数
        b (float): 火源形状中心至火源最外边缘的距离 (m)
        eta (float): 与火源中心水平距离为x处的温度衰减系数（无量纲）
        mu (float): 系数

    返回:
        list: [(时间min, 钢构件温度℃), ...]

    公式来源: 高大空间建筑火灾升温公式
    """
    Ts = Ts0
    time_history = [(0, Ts)]

    total_seconds = total_time * 60
    current_time = 0

    while current_time < total_seconds:
        current_time += time_step
        t_min = current_time / 60

        Tg = get_high_space_fire_temperature(t_min, x, z, Ts_high, beta, b, eta, mu, Tg0)

        if epsilon is not None:
            a = _get_heat_transfer_no_insulation(Tg, Ts, epsilon)
        elif alpha is not None:
            a = alpha
        else:
            raise ValueError("必须传入 alpha 或 epsilon")

        temperature_rate = get_steel_temperature_rate(Tg, Ts, F_V, a)

        Ts += temperature_rate * time_step

        time_history.append((round(t_min, 2), round(Ts, 3)))

    return time_history

def get_structural_steel_design_strength_at_high_temp(f, Ts):
    """
    计算高温下结构钢的设计强度折减系数和折减后的设计强度
    
    参数:
        f (float): 常温下结构钢的设计强度 (N/mm²)
        Ts (float): 钢材温度 (℃)
    
    返回:
        tuple: (折减系数η, 折减后的设计强度)
            - η: 保留3位小数
            - 折减后的设计强度: 保留1位小数
    
    温度范围:
        - 20℃ ≤ Ts ≤ 300℃: 强度无折减，η=1.0
        - 300℃ < Ts ≤ 800℃: 采用三次多项式计算折减系数
        - 800℃ ≤ Ts ≤ 1000℃: 采用线性公式计算折减系数
        - 超出上述范围: 程序终止并提示错误
        公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 5.1.2-1
    """
    # 根据温度范围计算折减系数η
    if 20 <= Ts <= 300:
        # 20℃-300℃：强度无折减
        η = 1.0
    elif 300 < Ts < 800:
        # 300℃-800℃：三次多项式公式
        η = 1.24 * 1e-8 * Ts ** 3 - 2.096 * 1e-5 * Ts ** 2 + 9.228 * 1e-3 * Ts - 0.2168
    elif 800 <= Ts <= 1000:
        # 800℃-1000℃：线性公式
        η = 0.5 - Ts / 2000
    else:
        # 温度超出范围，抛出异常
        raise ValueError("温度超出范围")
    
    # 返回折减系数和折减后的设计强度
    return (round(η, 3), round(η * f, 1))


def get_critical_temperature_by_R(R, steel_type='structural'):
    """
    按截面强度荷载比R确定钢构件的临界温度
    
    参数:
        R (float): 截面强度荷载比，取值范围0.30-0.90
        steel_type (str): 钢材类型
            - 'structural': 结构钢构件
            - 'fire_resistant': 耐火钢构件
    
    返回:
        float: 钢构件的临界温度 (℃)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 表7.2.1
    """
    # 定义R值和对应的临界温度数据
    R_values = np.array([0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90])
    
    if steel_type == 'structural':
        # 结构钢构件的临界温度
        Td_values = np.array([663, 641, 621, 601, 581, 562, 542, 523, 502, 481, 459, 435, 407])
    elif steel_type == 'fire_resistant':
        # 耐火钢构件的临界温度
        Td_values = np.array([718, 706, 694, 679, 661, 641, 618, 590, 557, 517, 466, 401, 313])
    else:
        raise ValueError("钢材类型输入错误，仅支持'structural'或'fire_resistant'")
    
    # 检查R值是否在有效范围内，超出范围时取边界值
    if R < 0.30:
        R = 0.30
    elif R > 0.90:
        R = 0.90
    
    # 使用线性插值计算临界温度
    critical_temperature = np.interp(R, R_values, Td_values)
    
    return round(critical_temperature, 1)


def get_critical_temperature_by_R_prime(R_prime, lambda_fy, steel_type='structural'):
    """
    根据稳定荷载比R'确定轴心受压钢构件的临界温度
    
    参数:
        R_prime (float): 稳定荷载比，取值范围0.30-0.90
        lambda_fy (float or str): λ√(fy/235)值或区间
            - 数值: 直接根据值确定区间并进行内插
            - 字符串: '≤50', '100', '150', '200', '≥250'
        steel_type (str): 钢材类型
            - 'structural': 结构钢构件
            - 'fire_resistant': 耐火钢构件
    
    返回:
        float: 轴心受压钢构件的临界温度 (℃)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 表7.2.2
    """
    # 定义R'值
    R_prime_values = np.array([0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90])
    
    # 定义λ√(fy/235)区间和对应的列索引
    lambda_intervals = {
        '≤50': 0,
        '100': 1,
        '150': 2,
        '200': 3,
        '≥250': 4
    }
    
    # 定义结构钢构件的临界温度数据
    structural_steel_data = np.array([
        [661, 660, 658, 658, 658],  # R'=0.30
        [640, 640, 640, 640, 640],  # R'=0.35
        [621, 623, 624, 625, 625],  # R'=0.40
        [602, 608, 610, 611, 611],  # R'=0.45
        [582, 590, 594, 596, 597],  # R'=0.50
        [563, 571, 575, 577, 578],  # R'=0.55
        [544, 553, 556, 559, 560],  # R'=0.60
        [524, 531, 534, 537, 539],  # R'=0.65
        [503, 507, 510, 512, 513],  # R'=0.70
        [480, 481, 480, 481, 482],  # R'=0.75
        [456, 450, 443, 442, 441],  # R'=0.80
        [428, 412, 394, 390, 388],  # R'=0.85
        [393, 362, 327, 318, 315]   # R'=0.90
    ])
    
    # 定义耐火钢构件的临界温度数据
    fire_resistant_steel_data = np.array([
        [721, 743, 761, 776, 786],  # R'=0.30
        [709, 727, 743, 758, 767],  # R'=0.35
        [697, 715, 727, 740, 750],  # R'=0.40
        [682, 704, 713, 724, 732],  # R'=0.45
        [666, 692, 702, 710, 717],  # R'=0.50
        [646, 678, 690, 699, 703],  # R'=0.55
        [623, 661, 675, 686, 691],  # R'=0.60
        [596, 638, 655, 669, 676],  # R'=0.65
        [562, 600, 623, 644, 655],  # R'=0.70
        [521, 548, 567, 586, 596],  # R'=0.75
        [468, 481, 492, 498, 504],  # R'=0.80
        [399, 397, 395, 393, 393],  # R'=0.85
        [302, 288, 272, 270, 268]   # R'=0.90
    ])
    
    # 根据钢材类型选择数据
    if steel_type == 'structural':
        data = structural_steel_data
    elif steel_type == 'fire_resistant':
        data = fire_resistant_steel_data
    else:
        raise ValueError("钢材类型输入错误，仅支持'structural'或'fire_resistant'")
    
    # 检查R'值是否在有效范围内，超出范围时取边界值
    if R_prime < 0.30:
        R_prime = 0.30
    elif R_prime > 0.90:
        R_prime = 0.90
    
    # 首先根据R'值进行内插，得到各λ√(fy/235)区间对应的临界温度
    # 提取各列数据
    col_data = []
    for i in range(5):
        # 对每一列数据，根据R'值进行内插
        Td_values = data[:, i]
        col_data.append(np.interp(R_prime, R_prime_values, Td_values))
    
    # 然后根据lambda_fy值进行内插
    if isinstance(lambda_fy, str):
        if lambda_fy not in lambda_intervals:
            raise ValueError("lambda_fy区间输入错误，仅支持'≤50', '100', '150', '200', '≥250'")
        # 如果是字符串区间，直接返回对应列的插值结果
        col_index = lambda_intervals[lambda_fy]
        critical_temperature = col_data[col_index]
    elif isinstance(lambda_fy, (int, float)):
        # 如果是数值，需要在lambda_fy区间之间进行内插
        if lambda_fy <= 50:
            # 小于等于50，直接使用第一列数据
            critical_temperature = col_data[0]
        elif lambda_fy <= 100:
            # 在50-100之间，在第一列和第二列之间内插
            t1, t2 = col_data[0], col_data[1]
            # 计算插值权重
            weight = (lambda_fy - 50) / (100 - 50)
            critical_temperature = t1 + weight * (t2 - t1)
        elif lambda_fy <= 150:
            # 在100-150之间，在第二列和第三列之间内插
            t1, t2 = col_data[1], col_data[2]
            weight = (lambda_fy - 100) / (150 - 100)
            critical_temperature = t1 + weight * (t2 - t1)
        elif lambda_fy <= 200:
            # 在150-200之间，在第三列和第四列之间内插
            t1, t2 = col_data[2], col_data[3]
            weight = (lambda_fy - 150) / (200 - 150)
            critical_temperature = t1 + weight * (t2 - t1)
        else:
            # 大于等于250，直接使用第五列数据
            critical_temperature = col_data[4]
    else:
        raise ValueError("lambda_fy输入错误，必须是数值或区间字符串")
    
    return round(critical_temperature, 1)


def get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, tm, Fi_V):
    """
    计算膨胀型防火涂料的等效热阻
    
    参数:
        Td (float): 钢构件的临界温度 (℃)
        Ts0 (float): 钢构件初始温度 (℃)，可取20℃
        tm (float): 钢构件设计耐火极限 (s)
        Fi_V (float): 钢构件的截面系数 (m^-1)
    
    返回:
        float: 膨胀型防火涂料的等效热阻 (m·℃/W)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 7.2.8
    公式: R_i = (5 × 10^-5) / [( (Td - Td0) / tm + 0.2 )² - 0.044] × (Fi_V)
    """
    import math
    
    # 参数验证
    if tm <= 0:
        raise ValueError("耐火时间tm必须为正数")
    if Fi_V <= 0:
        raise ValueError("截面系数Fi_V必须为正数")
    
    # 处理Ts0默认值
    if Ts0 is None:
        Ts0 = 20
    
    # 验证临界温度必须大于初始温度
    if Td <= Ts0:
        raise ValueError("临界温度Td必须大于初始温度Ts0")
    
    # 计算分子
    numerator = 5e-5
    
    # 计算分母
    temp_diff = Td - Ts0
    term = (temp_diff / tm) + 0.2
    denominator = (term ** 2) - 0.044
    
    # 检查分母是否为正值
    if denominator <= 0:
        raise ValueError("计算得到的分母为负值或零，请检查输入参数")
    
    # 计算等效热阻
    Ri = (numerator / denominator) * Fi_V
    
    # 确保热阻为正值
    if Ri < 0:
        raise ValueError("计算得到的等效热阻为负值，请检查输入参数")
    
    return Ri


def get_non_expanding_coating_equivalent_thermal_resistance(di, Td, Ts0, tm, Fi_V):
    """
    计算非膨胀型防火涂料的等效热阻
    
    参数:
        di (float): 涂料厚度 (m)
        Td (float): 钢构件温度 (℃)
        Ts0 (float): 钢构件初始温度 (℃)
        tm (float): 火灾持续时间 (s)
        Fi_V (float): 钢构件的截面系数 (m^-1)
    
    返回:
        float: 非膨胀型防火涂料的等效热阻 (m·℃/W)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 7.2.8
    """
    import math
    
    # 参数验证
    if di <= 0:
        raise ValueError("涂料厚度di必须为正数")
    if tm <= 0:
        raise ValueError("耐火时间tm必须为正数")
    if Fi_V <= 0:
        raise ValueError("截面系数Fi_V必须为正数")
    
    # 处理Ts0默认值
    if Ts0 is None:
        Ts0 = 20
    
    # 验证临界温度必须大于初始温度
    if Td <= Ts0:
        raise ValueError("临界温度Td必须大于初始温度Ts0")
    
    # 计算等效热传导系数
    # 公式: λi = di / [ (5 × 10^-5) / ((Td - Ts0)/tm + 0.2)^2 - 0.044) * (Fi_V) ]
    numerator = 5e-5
    temp_diff = Td - Ts0
    term = (temp_diff / tm) + 0.2
    denominator = (term ** 2) - 0.044
    
    if denominator <= 0:
        raise ValueError("计算得到的分母为负值或零，请检查输入参数")
    
    lam_i_denominator = (numerator / denominator) * Fi_V
    
    if lam_i_denominator <= 0:
        raise ValueError("计算得到的等效热传导系数分母为负值或零，请检查输入参数")
    
    lam_i = di / lam_i_denominator
    
    # 计算等效热阻
    # 公式: Ri = di / λi
    Ri = di / lam_i
    
    # 确保热阻为正值
    if Ri < 0:
        raise ValueError("计算得到的等效热阻为负值，请检查输入参数")
    
    return Ri



