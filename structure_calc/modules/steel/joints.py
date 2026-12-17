# -*- coding: utf-8 -*-
"""无加劲钢管直接焊接节点刚度（GB 50017-2017 附录H）。"""
import math

from structure_calc.config.steel_stability import STEEL_ELASTIC_MODULUS

E = STEEL_ELASTIC_MODULUS  # 弹性模量 N/mm²


def _require_positive(**values):
    for name, value in values.items():
        value = float(value)
        if not math.isfinite(value) or value <= 0:
            raise ValueError('%s 必须为大于0的有限数值，当前为 %r' % (name, value))


def circular_tube_inertia(D, t):
    """圆钢管截面惯性矩 I=π(D⁴-d⁴)/64，d=D-2t，单位 mm⁴。"""
    _require_positive(D=D, t=t)
    d = D - 2.0 * t
    if d <= 0:
        raise ValueError('内径 d=D-2t 必须大于0，当前 d=%s mm' % d)
    return math.pi * (D ** 4 - d ** 4) / 64.0


def rectangular_tube_inertia(B, H, t):
    """
    矩形钢管截面惯性矩，返回绕两个形心轴惯性矩的较大值，单位 mm⁴。

    若需区分强弱轴，可按同一空心矩形公式分别取较大的 Ix 或 Iy。
    """
    _require_positive(B=B, H=H, t=t)
    b, h = B - 2.0 * t, H - 2.0 * t
    if b <= 0 or h <= 0:
        raise ValueError('内尺寸 B-2t、H-2t 必须大于0')
    Ix = (B * H ** 3 - b * h ** 3) / 12.0
    Iy = (B ** 3 * H - b ** 3 * h) / 12.0
    return max(Ix, Iy)


def circular_t_joint_stiffness(D, d, t_main, t_branch, theta):
    """平面T形（Y形）圆钢管节点刚度，GB50017 式(H.0.1-1)、(H.0.1-2)。"""
    _require_positive(D=D, d=d, t_main=t_main, t_branch=t_branch)
    beta, gamma, tau = d / D, D / (2.0 * t_main), t_branch / t_main
    if not 30.0 <= theta <= 90.0:
        raise ValueError('夹角 theta=%s 度不在有效范围[30,90]内' % theta)
    if not 0.2 <= beta <= 1.0:
        raise ValueError('外径比 beta=%.4f 不在有效范围[0.2,1.0]内' % beta)
    if not 10.0 <= gamma <= 50.0:
        raise ValueError('半径壁厚比 gamma=%.4f 不在有效范围[10,50]内' % gamma)
    if not 0.2 <= tau <= 1.0:
        raise ValueError('壁厚比 tau=%.4f 不在有效范围[0.2,1.0]内' % tau)
    s = math.sin(math.radians(theta))
    K_nT = 0.105 * E * D * s ** (-2.36) * gamma ** (-1.90) * tau ** (-0.12) * math.exp(2.44 * beta)
    K_mT = 0.362 * E * D ** 3 * s ** (-1.47) * gamma ** (-1.79) * tau ** (-0.08) * beta ** 2.29
    return {
        'K_ijT': K_nT, 'K_imT': K_mT,
        'K_nT': K_nT, 'K_mT': K_mT,
        'beta': beta, 'gamma': gamma, 'tau': tau, 'theta': theta,
    }


def circular_x_joint_stiffness(D, d, t_main, t_branch, theta, phi_prime=0.0):
    """
    平面/微曲面 X 形圆钢管节点刚度，GB50017 式(H.0.1-3)~(H.0.1-5)。

    theta 为轴线夹角(度)，phi_prime 为平面外抬起角(度)。
    """
    _require_positive(D=D, d=d, t_main=t_main, t_branch=t_branch)
    beta, gamma, tau = d / D, D / (2.0 * t_main), t_branch / t_main
    if not 60.0 <= theta <= 90.0:
        raise ValueError('夹角 theta=%s 度不在有效范围[60,90]内' % theta)
    if not 0.5 <= beta <= 0.9:
        raise ValueError('外径比 beta=%.4f 不在有效范围[0.5,0.9]内' % beta)
    if not 5.0 <= gamma <= 25.0:
        raise ValueError('半径壁厚比 gamma=%.4f 不在有效范围[5,25]内' % gamma)
    if not 0.5 <= tau <= 1.0:
        raise ValueError('壁厚比 tau=%.4f 不在有效范围[0.5,1.0]内' % tau)
    if not 0.0 <= phi_prime <= 30.0:
        raise ValueError('平面外抬起角 phi_prime=%s 度不在有效范围[0,30]内' % phi_prime)
    if not 0.2 <= beta <= 0.9:
        raise ValueError('平面外弯矩外径比 beta=%.4f 不在有效范围[0.2,0.9]内' % beta)
    if not 5.0 <= gamma <= 50.0:
        raise ValueError('平面外弯矩半径壁厚比 gamma=%.4f 不在有效范围[5,50]内' % gamma)
    if not 0.2 <= tau <= 0.8:
        raise ValueError('平面外弯矩壁厚比 tau=%.4f 不在有效范围[0.2,0.8]内' % tau)
    sr = math.sin(math.radians(theta))
    # KnX：γ 的指数是 0.97·β^2.58−2.65，不是 γ^0.97 与 β^2.58 的乘积。
    K_nX = 0.952 * E * D * sr ** (-1.74) * gamma ** (0.97 * beta ** 2.58 - 2.65) * math.exp(1.16 * beta)
    # KmX：γ 与 sinθ 的指数均随 β 变化。
    K_mX = (0.303 * E * D ** 3 * beta ** 2.35
            * gamma ** (0.3 * beta ** 13.62 - 1.75)
            * sr ** (2.89 * beta - 2.52))
    # KmoX：指数项是支管平面外抬起角 φ' 的余弦。
    K_moX = (2.083 * E * D ** 3 * sr ** (-1.23)
             * math.cos(math.radians(phi_prime)) ** 6.85
             * gamma ** (-2.44) * beta ** 2.27)
    return {
        'K_ix': K_nX, 'K_mx': K_mX, 'K_mox': K_moX,
        'K_nX': K_nX, 'K_mX': K_mX, 'K_moX': K_moX,
        'beta': beta, 'gamma': gamma, 'tau': tau,
        'theta': theta, 'phi_prime': phi_prime,
    }


def rectangular_t_joint_stiffness(b, h, b_branch, h_branch, t_main, t_branch):
    """
    空腹桁架无加劲矩形管 T 形节点刚度，GB50017 式(H.0.2-1)~(H.0.2-3)。

    b 为主管宽度，h 为主管高度，t_main 为主管壁厚（mm）。
    公式中 t 为矩形主管壁厚，不是支管壁厚；轴向、弯曲刚度均只填主管壁厚。
    """
    _require_positive(b=b, h=h, b_branch=b_branch, h_branch=h_branch,
                      t_main=t_main, t_branch=t_branch)
    beta, eta = b_branch / b, h_branch / b
    if not 0.0 < beta <= 0.85:
        raise ValueError('宽度比 beta=%.4f 不在有效范围(0,0.85]内' % beta)
    t = t_main
    mu1 = (2.06 - 1.75 * beta) * (1.09 * eta ** 2 - 1.37 * eta + 1.43)
    K_n = (2.0 * E * t ** 3 / (b ** 2 * (1.0 - beta) ** 3)
           * ((1.0 + beta) * (1.0 - beta) ** 1.5 + 2.0 * eta + math.sqrt(1.0 - beta))
           * mu1)
    K_m = (5.49e8
           * (beta ** 3 - 1.298 * beta ** 2 + 0.59 * beta - 0.073)
           * (eta ** 2 + 0.066 * eta + 0.1)
           * (t ** 2 - 1.659 * t + 0.711))
    return {'K_n': K_n, 'K_m': K_m, 'beta': beta, 'eta': eta}


def judge_joint_stiffness(K_joint, K_member, G, span_count, is_span_center=False):
    """按 GB50017 H.0.3 判别空腹桁架节点为刚接或半刚接。"""
    _require_positive(K_joint=K_joint, K_member=K_member, G=G)
    if isinstance(span_count, bool) or int(span_count) != span_count or span_count < 1:
        raise ValueError('桁架跨数必须为正整数')
    ratio = K_joint / K_member
    if span_count % 2 == 0:
        threshold = 60.0 / (1.0 + G)
    elif is_span_center:
        threshold = 1080.0 * G / ((3.0 * G + 1.0) * (3.0 * G + 4.0))
    else:
        threshold = 60.0 / (1.0 + G)
    return '刚接' if ratio >= threshold else '半刚接'


def member_line_stiffness(E_value, I, L):
    """杆件线刚度 EI/L；E_value 单位 N/mm²，I 为 mm⁴，L 为 mm。"""
    _require_positive(E=E_value, I=I, L=L)
    return E_value * I / L
