"""
GB/T 50018-2025 5.6.1 构件中的受压板件
冷弯薄壁型钢计算相关函数
"""

import math


def calculate_effective_width_ratio(b, t, sigma_max, sigma_min, sigma1, k, k1, plate_type='stiffened', use_simple=False):
    """
    计算受压板件的有效宽厚比
    
    Args:
        b: 板件宽度 (mm)
        t: 板件厚度 (mm)
        sigma_max: 受压板件边缘的最大压应力，取正值 (N/mm²)
        sigma_min: 受压板件另一边缘的应力（压应力为正，拉应力为负）(N/mm²)
        sigma1: 最大压应力为正，以N/mm²为单位 (N/mm²)
        k: 受压板件的稳定系数
        k1: 板组约束系数
        plate_type: 板件类型，'stiffened' 表示加劲板件，
                    'partially_stiffened' 表示部分加劲板件，
                    'unstiffened' 表示非加劲板件
        use_simple: 是否使用简化方法，True 表示使用简化方法（b_e1=0.4b_e, b_e2=0.6b_e)
    
    Returns:
        dict: 包含计算结果的字典
    """
    if t <= 0:
        raise ValueError("板件厚度t必须大于0")
    
    if sigma_max <= 0:
        raise ValueError("最大压应力sigma_max必须大于0")
    
    if sigma1 <= 0:
        raise ValueError("最大压应力sigma1必须大于0")
    
    if k <= 0:
        raise ValueError("受压板件的稳定系数k必须大于0")
    
    if k1 <= 0:
        raise ValueError("板组约束系数k1必须大于0")
    
    # 计算压应力分布不均匀系数 ψ
    psi = sigma_min / sigma_max

    # 计算有效宽度 bc
    if psi >= 0:
        bc = b
    else:
        bc = b / (1 - psi)
       
    # 计算 αₑ
    if psi < 0:
        alpha_e = 1.15
    else:
        alpha_e = 1.15 - 0.15 * psi
    
    # 计算 ρₑ
    rho_e = math.sqrt(205 * k1 * k / sigma1)
    
    # 计算宽厚比 b/t
    b_t_ratio = b / t
    
    # 计算临界值 18αₑρₑ 和 38αₑρₑ
    critical1 = 18 * alpha_e * rho_e
    critical2 = 38 * alpha_e * rho_e
    
    # 根据不同情况计算有效宽厚比 bₑ/t
    if b_t_ratio <= critical1:
        be_t_ratio = bc / t
        case = "情况1: b/t ≤ 18αₑρₑ"
    elif critical1 < b_t_ratio < critical2:
        temp = (21.8 * alpha_e * rho_e) / b_t_ratio
        if temp <= 0:
            raise ValueError("计算公式中 temp <= 0，请检查输入参数")
        be_t_ratio = (math.sqrt(temp) -0.1)* bc / t
        case = "情况2: 18αₑρₑ < b/t < 38αₑρₑ"
    else:
        be_t_ratio = 25 * alpha_e * rho_e * (bc / t) / b_t_ratio
        case = "情况3: b/t ≥ 38αₑρₑ"
    
    be = be_t_ratio * t
    
    # 计算有效宽度分布 b_e1 和 b_e2 (GB/T 50018-2025 5.6.8)
    psi_clamped = psi if psi >= -1 else -1
    
    if psi_clamped >= 0:
        if use_simple or plate_type in ['partially_stiffened', 'unstiffened']:
            be1 = 0.4 * be
            be2 = 0.6 * be
        else:
            be1 = 2 * be / (5 - psi_clamped)
            be2 = be - be1
    else:
        be1 = be / 2
        be2 = be / 2
    
    result = {
        'b': b,
        't': t,
        'sigma_max': sigma_max,
        'sigma_min': sigma_min,
        'sigma1': sigma1,
        'k': k,
        'k1': k1,
        'bc': bc,
        'psi': psi,
        'alpha_e': alpha_e,
        'rho_e': rho_e,
        'b_t_ratio': b_t_ratio,
        'critical1': critical1,
        'critical2': critical2,
        'case': case,
        'be_t_ratio': be_t_ratio,
        'be': be,
        'be1': be1,
        'be2': be2,
        'plate_type': plate_type,
        'use_simple': use_simple
    }
    
    return result


def calculate_stiffened_plate_stability_coefficient(psi):
    """
    计算受压加劲板件的稳定系数 k
    
    Args:
        psi: 压应力分布不均匀系数
    
    Returns:
        float: 加劲板件的稳定系数 k
    """
    # 当 ψ < -1 时，按 ψ = -1 取值
    if psi < -1:
        psi = -1
    
    if not (-1 <= psi <= 1):
        raise ValueError(f"压应力分布不均匀系数 psi={psi} 超出有效范围 [-1, 1]")
    
    # 根据不同 ψ 范围计算稳定系数 k
    if 0 < psi <= 1:
        k = 7.8 - 8.15 * psi + 4.35 * psi ** 2
    elif -1 <= psi <= 0:
        k = 7.8 - 6.29 * psi + 9.78 * psi ** 2
    else:
        raise ValueError(f"压应力分布不均匀系数 psi={psi} 超出有效范围 [-1, 1]")
    
    return k


def calculate_partially_stiffened_plate_moment_of_inertia(a, b, t):
    """
    计算卷边对卷边板件形心轴的惯性矩 I
    
    Args:
        a: 卷边的高度 (mm)
        b: 带卷边板件的宽度 (mm)
        t: 板件的厚度 (mm)
    
    Returns:
        float: 卷边对卷边板件形心轴的惯性矩 I (mm⁴)
    """
    if a <= 0 or b <= 0 or t <= 0:
        raise ValueError("参数 a、b、t 必须大于 0")
    
    numerator = a ** 3 * t * (1 + 4 * b / a)
    denominator = 12 * (1 + b / a)
    I = numerator / denominator
    
    return I


def calculate_distortional_buckling_wavelength(a, b, h, t, psi):
    """
    计算畸变屈曲半波长 λd
    
    Args:
        a: 卷边的高度 (mm)
        b: 带卷边板件的宽度 (mm)
        h: 型钢高度 (mm)
        t: 板件的厚度 (mm)
        psi: 压应力分布不均匀系数
    
    Returns:
        float: 畸变屈曲半波长 λd (mm)
    """
    if a <= 0 or b <= 0 or h <= 0 or t <= 0:
        raise ValueError("参数 a、b、h、t 必须大于 0")
    
    if psi >= 3:
        raise ValueError(f"psi={psi} 必须小于 3 以避免分母为 0 或负数")
    
    I = calculate_partially_stiffened_plate_moment_of_inertia(a, b, t)
    
    term1 = b ** 2 * h / (3 * (3 - psi))
    term2 = b + 32.8 * I / (t ** 3)
    
    lambda_d = math.pi * (term1 * term2) ** 0.25
    
    return lambda_d


def calculate_partially_stiffened_plate_stability_coefficient(
    psi, a, b, t, lambda_n, case_type='support'
):
    """
    计算受压部分加劲板件的稳定系数 k
    
    Args:
        psi: 压应力分布不均匀系数
        a: 卷边的高度 (mm)
        b: 带卷边板件的宽度 (mm)
        t: 板件的厚度 (mm)
        lambda_n: 畸变屈曲半波长和构件计算长度中的较小值 (mm)
        case_type: 情况类型，'support' 表示最大压应力作用于支承边，
                   'edge' 表示最大压应力作用于部分加劲边
    
    Returns:
        float: 部分加劲板件的稳定系数 k
    """
    if a <= 0 or b <= 0 or t <= 0:
        raise ValueError("参数 a、b、t 必须大于 0")
    
    if lambda_n <= 0:
        raise ValueError("lambda_n 必须大于 0")
    
    # 当 ψ < -1 时，按 ψ = -1 取值
    if psi < -1:
        psi = -1
    
    if not (-1 <= psi <= 1):
        raise ValueError(f"压应力分布不均匀系数 psi={psi} 超出有效范围 [-1, 1]")
    
    # 计算卷边对卷边板件形心轴的惯性矩 I
    I = calculate_partially_stiffened_plate_moment_of_inertia(a, b, t)
    
    # 计算分母部分的共同项
    term_a = (b / lambda_n) ** 2 / 3
    term_b = 0.142
    term_c = 10.92 * I * b / (lambda_n ** 2 * t ** 3)
    numerator = term_a + term_b + term_c
    
    if case_type == 'support':
        # 情况1：最大压应力作用于支承边
        psi_critical = -1 / (3 + 12 * a / b)
        
        if -1 <= psi <= psi_critical:
            # 使用加劲板件公式
            k = calculate_stiffened_plate_stability_coefficient(psi)
        elif psi_critical < psi <= 1:
            # 使用部分加劲板件公式 (5.6.3-3)
            denominator = 0.083 + (0.25 + a / b) * psi
            k = numerator / denominator
        else:
            raise ValueError(f"psi={psi} 超出有效范围")
    elif case_type == 'edge':
        # 情况2：最大压应力作用于部分加劲边
        # 使用部分加劲板件公式 (5.6.3-4)
        denominator = psi / 12 + a / b + 0.25
        k = numerator / denominator
    else:
        raise ValueError(f"未知的 case_type: {case_type}，请使用 'support' 或 'edge'")
    
    # 确保 k 值不超过加劲板件的 k 值
    k_stiffened = calculate_stiffened_plate_stability_coefficient(psi)
    if k > k_stiffened:
        k = k_stiffened
    
    return k


def calculate_unstiffened_plate_stability_coefficient(psi, case_type='support'):
    """
    计算受压非加劲板件的稳定系数 k
    
    Args:
        psi: 压应力分布不均匀系数
        case_type: 情况类型，'support' 表示最大压应力作用于支承边，
                   'free' 表示最大压应力作用于自由边
    
    Returns:
        float: 非加劲板件的稳定系数 k
    """
    # 当 ψ < -1 时，按 ψ = -1 取值
    if psi < -1:
        psi = -1
    
    if not (-1 <= psi <= 1):
        raise ValueError(f"压应力分布不均匀系数 psi={psi} 超出有效范围 [-1, 1]")
    
    if case_type == 'support':
        # 情况1：最大压应力作用于支承边
        if 0 < psi <= 1:
            k = 1.70 - 3.025 * psi + 1.75 * psi ** 2
        elif -0.4 < psi <= 0:
            k = 1.70 - 1.75 * psi + 55 * psi ** 2
        elif -1 <= psi <= -0.4:
            k = 6.07 - 9.51 * psi + 8.33 * psi ** 2
        else:
            raise ValueError(f"psi={psi} 超出有效范围")
    elif case_type == 'free':
        # 情况2：最大压应力作用于自由边
        k = 0.567 - 0.213 * psi + 0.071 * psi ** 2
    else:
        raise ValueError(f"未知的 case_type: {case_type}，请使用 'support' 或 'free'")
    
    return k


def calculate_plate_group_constraint_coefficient(
    xi, plate_type='stiffened', one_side_tension=False
):
    """
    计算受压板件的板组约束系数 k1
    
    Args:
        xi: 板组约束系数的计算参数（c/b，其中 c 为与计算板件邻接的板件宽度）
        plate_type: 板件类型，'stiffened' 表示加劲板件，
                    'partially_stiffened' 表示部分加劲板件，
                    'unstiffened' 表示非加劲板件
        one_side_tension: 当计算板件只有一边有邻接板件，且邻接板件受拉时，设为 True
    
    Returns:
        float: 板组约束系数 k1
    """
    if xi <= 0:
        raise ValueError("xi 必须大于 0")
    
    # 确定 k1 的上限值 k1'
    if plate_type == 'stiffened':
        k1_prime = 1.7
    elif plate_type == 'partially_stiffened':
        k1_prime = 2.4
    elif plate_type == 'unstiffened':
        k1_prime = 3.0
    else:
        raise ValueError(f"未知的 plate_type: {plate_type}，请使用 'stiffened'、'partially_stiffened' 或 'unstiffened'")
    
    # 如果只有一边有邻接板件且邻接板件受拉，直接取 k1'
    if one_side_tension:
        return k1_prime
    
    # 计算 k1
    if xi <= 1.1:
        k1 = 1.0 / math.sqrt(xi)
    else:
        k1 = 0.11 + 0.93 / (xi - 0.05) ** 2
    
    # 当 k1 > k1' 时，取 k1'
    if k1 > k1_prime:
        k1 = k1_prime
    
    return k1
