
"""
高温下结构钢设计强度计算模块

本模块根据GB 51249-2017《建筑钢结构防火技术规范》提供的公式，
1. 计算不同温度下结构钢的设计强度折减系数及折减后的设计强度
2. 计算常见建筑的室内火灾升温曲线
3. 计算钢构件在火灾下的温度变化
"""

import math


def get_fire_temperature(t, fire_type='fiber', Tg0=20):
    """
    计算火灾发展到t时刻的热烟气平均温度
    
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
        # 公式: Tg - Tg0 = 1080 × (1 - 0.325e^-t/16 - 0.675e^-t/2.5)
        Tg = Tg0 + 1080 * (1 - 0.325 * math.exp(-t/16) - 0.675 * math.exp(-t/2.5))
    else:
        raise ValueError("火灾类型输入错误，仅支持'fiber'或'hydrocarbon'")
    
    return round(Tg, 1)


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


def get_comprehensive_heat_transfer_coefficient(Tg, Ts, epsilon=None, sigma=5.67e-8, alpha_c=25, emissivity_type=3):
    """
    计算综合传热系数
    
    参数:
        Tg (float): 火灾温度 (℃)
        Ts (float): 钢构件当前温度 (℃)
        epsilon (float): 综合辐射率，若为None则根据构件类型编号自动获取
        sigma (float): 斯蒂芬-玻尔兹曼常数，5.67×10⁻⁸ W/(m²·K⁴)
        alpha_c (float): 热对流传热系数，可取25 W/(m²·℃)
        emissivity_type (int): 构件类型编号 (1-5)，当epsilon为None时使用
            1: 四面受火的钢柱
            2: 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
            3: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
            4: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
            5: 箱梁、格构梁
    
    返回:
        float: 综合传热系数 α (W/(m²·℃))
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1-3
    
    说明:
        - 综合传热系数 α = αc + αr
        - 热对流传热系数 αc 可取25 W/(m²·℃)
        - 热辐射传热系数 αr = ε × σ × [(Tg + 273)^4 - (Ts + 273)^4] / (Tg - Ts)
    """
    # 获取综合辐射率
    if epsilon is None:
        epsilon = get_comprehensive_emissivity(emissivity_type)
    
    # 将温度转换为开尔文温度
    Tg_K = Tg + 273
    Ts_K = Ts + 273
    
    # 计算热辐射传热系数
    # 公式: αr = ε × σ × [(Tg + 273)^4 - (Ts + 273)^4] / (Tg - Ts)
    if Tg != Ts:
        alpha_r = epsilon * sigma * (Tg_K ** 4 - Ts_K ** 4) / (Tg - Ts)
    else:
        alpha_r = 0
    
    # 计算综合传热系数
    alpha = alpha_c + alpha_r
    
    return alpha


def get_steel_temperature_increment(Tg, Ts, F_V, cs=600, rho_s=7850, di=None, lam_i=None, epsilon=None, sigma=5.67e-8, alpha_c=25, emissivity_type=3):
    """
    计算钢构件在火灾下的温度增量
    
    参数:
        Tg (float): 火灾温度 (℃)
        Ts (float): 钢构件当前温度 (℃)
        F_V (float): 钢构件的截面系数 (m^-1)，即构件周长与截面面积之比
        cs (float): 钢材比热容 (J/(kg·℃))，可取600
        rho_s (float): 钢材密度 (kg/m³)，可取7850
        di (float): 防火保护层厚度 (m)，无防火保护时为None
        lam_i (float): 防火保护材料的热传导系数 (W/(m·℃))，无防火保护时为None
        epsilon (float): 综合辐射率，若为None则根据构件类型编号自动获取
        sigma (float): 斯蒂芬-玻尔兹曼常数，5.67×10⁻⁸ W/(m²·K⁴)
        alpha_c (float): 热对流传热系数，可取25 W/(m²·℃)
        emissivity_type (int): 构件类型编号 (1-5)，当epsilon为None时使用
            1: 四面受火的钢柱
            2: 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
            3: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
            4: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
            5: 箱梁、格构梁
    
    返回:
        float: 钢构件温度增量 (℃/s)
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1
    
    说明:
        - 无防火保护钢构件: ΔTs = (α / (cs * ρs)) * (F/V) * (Tg - Ts)
        - 有防火保护钢构件: ΔTs = (λi / (di * cs * ρs)) * (F/V) * (Tg - Ts)
        - α为综合传热系数，按6.2.1-3计算
    """
    if di is None and lam_i is None:
        # 无防火保护钢构件
        alpha = get_comprehensive_heat_transfer_coefficient(Tg, Ts, epsilon, sigma, alpha_c, emissivity_type)
        delta_Ts = (alpha / (cs * rho_s)) * F_V * (Tg - Ts)
    elif di is not None and lam_i is not None:
        # 有防火保护钢构件
        delta_Ts = (lam_i / (di * cs * rho_s)) * F_V * (Tg - Ts)
    else:
        raise ValueError("防火保护参数错误：di和lam_i必须同时提供或同时为None")
    
    return delta_Ts


def get_steel_temperature_time_history(fire_type='fiber', Tg0=20, F_V=100, cs=600, 
                                        rho_s=7850, di=None, lam_i=None, 
                                        time_step=5, total_time=60, Ts0=20, 
                                        epsilon=None, sigma=5.67e-8, alpha_c=25, 
                                        emissivity_type=3):
    """
    计算钢构件在火灾下的温度随时间变化
    
    参数:
        fire_type (str): 火灾类型，'fiber'或'hydrocarbon'
        Tg0 (float): 火灾前室内环境的温度 (℃)
        F_V (float): 钢构件的截面系数 (m^-1)
        cs (float): 钢材比热容 (J/(kg·℃))
        rho_s (float): 钢材密度 (kg/m³)
        di (float): 防火保护层厚度 (m)，无防火保护时为None
        lam_i (float): 防火保护材料的热传导系数 (W/(m·℃))
        time_step (float): 时间步长 (s)
        total_time (float): 总计算时间 (min)
        Ts0 (float): 钢构件初始温度 (℃)
        epsilon (float): 综合辐射率，若为None则根据构件类型编号自动获取
        sigma (float): 斯蒂芬-玻尔兹曼常数，5.67×10⁻⁸ W/(m²·K⁴)
        alpha_c (float): 热对流传热系数，可取25 W/(m²·℃)
        emissivity_type (int): 构件类型编号 (1-5)，当epsilon为None时使用
            1: 四面受火的钢柱
            2: 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
            3: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
            4: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
            5: 箱梁、格构梁
    
    返回:
        list: [(时间min, 钢构件温度℃), ...]
    
    公式来源: GB 51249-2017 《建筑钢结构防火技术规范》 6.2.1-6.2.2
    """
    Ts = Ts0
    time_history = [(0, Ts)]
    
    total_seconds = total_time * 60
    current_time = 0
    
    while current_time < total_seconds:
        current_time += time_step
        t_min = current_time / 60
        
        # 计算当前时刻的火灾温度
        Tg = get_fire_temperature(t_min, fire_type, Tg0)
        
        # 计算钢构件温度增量
        delta_Ts = get_steel_temperature_increment(
            Tg, Ts, F_V, cs, rho_s, di, lam_i, 
            epsilon, sigma, alpha_c, emissivity_type
        )
        
        # 更新钢构件温度
        Ts += delta_Ts * time_step
        
        time_history.append((round(t_min, 2), round(Ts, 1)))
    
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
    """
    # 根据温度范围计算折减系数η
    if 20 <= Ts <= 300:
        # 20℃-300℃：强度无折减
        η = 1.0
    elif 300 < Ts <= 800:
        # 300℃-800℃：三次多项式公式
        η = 1.24 * 1e-8 * Ts ** 3 - 2.096 * 1e-5 * Ts ** 2 + 9.228 * 1e-3 * Ts - 0.2168
    elif 800 <= Ts <= 1000:
        # 800℃-1000℃：线性公式
        η = 0.5 - Ts / 2000
    else:
        # 温度超出范围，程序终止
        quit("温度超出范围")
    
    # 返回折减系数和折减后的设计强度
    return (round(η, 3), round(η * f, 1))


if __name__ == "__main__":
    """
    模块测试
    """
    # 测试1: 计算Q355钢材在550℃时的设计强度
    print("测试1: Q355钢材在550℃时的设计强度")
    result1 = get_structural_steel_design_strength_at_high_temp(355, 550)
    print(f"结果: 折减系数η={result1[0]}, 折减后设计强度={result1[1]} N/mm²")
    print()
    
    # 测试2: 计算纤维类火灾在不同时间的温度
    print("测试2: 纤维类火灾升温曲线")
    for t in [5, 10, 30, 60]:
        temp = get_fire_temperature(t, fire_type='fiber')
        print(f"火灾持续时间 {t}min: 温度 = {temp}℃")
    print()
    
    # 测试3: 计算烃类火灾在不同时间的温度
    print("测试3: 烃类火灾升温曲线")
    for t in [5, 10, 30, 60]:
        temp = get_fire_temperature(t, fire_type='hydrocarbon')
        print(f"火灾持续时间 {t}min: 温度 = {temp}℃")
    print()
    
    # 测试4: 计算不同构件类型的综合辐射率
    print("测试4: 不同构件类型的综合辐射率计算")
    # 1: 四面受火的钢柱
    epsilon_1 = get_comprehensive_emissivity(1)
    print(f"1: 四面受火的钢柱: 综合辐射率 ε = {epsilon_1}")
    # 2: 上翼缘埋于混凝土楼板内，仅下翼缘、腹板受火的钢梁
    epsilon_2 = get_comprehensive_emissivity(2)
    print(f"2: 上翼缘埋于混凝土楼板内的钢梁: 综合辐射率 ε = {epsilon_2}")
    # 3: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比≥0.5的钢梁
    epsilon_3 = get_comprehensive_emissivity(3)
    print(f"3: 上翼缘宽高比≥0.5的钢梁: 综合辐射率 ε = {epsilon_3}")
    # 4: 混凝土楼板放置在上翼缘，上翼缘的宽度与梁高之比<0.5的钢梁
    epsilon_4 = get_comprehensive_emissivity(4)
    print(f"4: 上翼缘宽高比<0.5的钢梁: 综合辐射率 ε = {epsilon_4}")
    # 5: 箱梁、格构梁
    epsilon_5 = get_comprehensive_emissivity(5)
    print(f"5: 箱梁、格构梁: 综合辐射率 ε = {epsilon_5}")
    print()
    
    # 测试5: 计算不同构件类型的综合传热系数
    print("测试5: 不同构件类型的综合传热系数计算")
    Tg = 600
    Ts = 200
    # 1: 四面受火的钢柱
    alpha_1 = get_comprehensive_heat_transfer_coefficient(Tg, Ts, emissivity_type=1)
    print(f"1: 四面受火的钢柱: 综合传热系数 α = {alpha_1:.2f} W/(m²·℃)")
    # 2: 上翼缘埋于混凝土楼板内的钢梁
    alpha_2 = get_comprehensive_heat_transfer_coefficient(Tg, Ts, emissivity_type=2)
    print(f"2: 上翼缘埋于混凝土楼板内的钢梁: 综合传热系数 α = {alpha_2:.2f} W/(m²·℃)")
    # 3: 上翼缘宽高比≥0.5的钢梁
    alpha_3 = get_comprehensive_heat_transfer_coefficient(Tg, Ts, emissivity_type=3)
    print(f"3: 上翼缘宽高比≥0.5的钢梁: 综合传热系数 α = {alpha_3:.2f} W/(m²·℃)")
    # 4: 上翼缘宽高比<0.5的钢梁
    alpha_4 = get_comprehensive_heat_transfer_coefficient(Tg, Ts, emissivity_type=4)
    print(f"4: 上翼缘宽高比<0.5的钢梁: 综合传热系数 α = {alpha_4:.2f} W/(m²·℃)")
    # 5: 箱梁、格构梁
    alpha_5 = get_comprehensive_heat_transfer_coefficient(Tg, Ts, emissivity_type=5)
    print(f"5: 箱梁、格构梁: 综合传热系数 α = {alpha_5:.2f} W/(m²·℃)")
    print()
    
    # 测试5: 计算钢构件温度增量
    print("测试5: 钢构件温度增量计算")
    Tg = 600
    Ts = 200
    F_V = 100
    delta_Ts = get_steel_temperature_increment(Tg, Ts, F_V)
    print(f"火灾温度={Tg}℃, 钢构件温度={Ts}℃, 截面系数={F_V}m⁻¹")
    print(f"温度增量 = {delta_Ts:.4f} ℃/s")
    print()
    
    # 测试6: 计算无防火保护钢构件的温度随时间变化
    print("测试6: 无防火保护钢构件温度随时间变化（纤维类火灾）")
    time_history = get_steel_temperature_time_history(
        fire_type='fiber', F_V=100, time_step=5, total_time=30
    )
    for t, temp in time_history[::6]:  # 每6个点输出一次
        print(f"时间={t}min, 钢构件温度={temp}℃")
    print()
    
    # 测试7: 计算有防火保护钢构件的温度随时间变化
    print("测试7: 有防火保护钢构件温度随时间变化（纤维类火灾）")
    time_history = get_steel_temperature_time_history(
        fire_type='fiber', F_V=100, di=0.02, lam_i=0.1, time_step=5, total_time=30
    )
    for t, temp in time_history[::6]:  # 每6个点输出一次
        print(f"时间={t}min, 钢构件温度={temp}℃")
    print()
    
    # 测试8: 综合测试 - 纤维类火灾下Q355钢材强度随时间变化
    print("测试8: 纤维类火灾下Q355钢材强度随时间变化（无防火保护）")
    time_history = get_steel_temperature_time_history(
        fire_type='fiber', F_V=100, time_step=5, total_time=30
    )
    for t, temp in time_history[::6]:
        if temp <= 1000:
            eta, strength = get_structural_steel_design_strength_at_high_temp(355, temp)
            print(f"时间={t}min, 温度={temp}℃, 折减系数η={eta}, 设计强度={strength} N/mm²")
        else:
            print(f"时间={t}min, 温度={temp}℃, 超出钢材温度计算范围")

