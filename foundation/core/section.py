"""G1 字典，23G409 §7.2、7.4、7.5、7.7、7.8，仅图集截面。"""
from dataclasses import asdict
from math import isfinite, pi, sin

from .geometry import ring_geometry
from .models import Material, PileSpec
from .prestress import losses
from .units import to_kn, to_knm


def solve_section(p: PileSpec, m: Material) -> dict[str, float]:
    """已核样本的纯弯、轴向及抗裂量。平衡异常抛 ArithmeticError。"""
    g = ring_geometry(p.d_mm, p.t_mm, p.dp_mm)
    ap = p.bars * p.bar_area_mm2
    v = asdict(g) | losses(g.area_mm2, ap, m)
    extra = (v["n"] - 1) * ap
    a0 = g.area_mm2 + extra
    i0 = g.i_mm4 + extra * g.rp_mm**2 / 2
    w0 = i0 / g.r_outer_mm

    # 纯弯平衡，拉区等效力系数按 Q01 方案 L，不能用 pe 替代 p0。
    concrete = m.alpha_1 * m.fc_mpa * g.area_mm2
    compression = m.fpy_comp_mpa * ap
    def bending(p0: float) -> tuple[float, float, float, float]:
        initial = p0 * ap
        tension = (m.fpy_mpa - p0) * ap
        alpha = (initial + 0.45 * tension) / (concrete + compression + 0.45 * tension)
        alpha_t = 0.45 * (1 - alpha)
        residual = alpha * (concrete + compression) - alpha_t * tension - initial
        if not (0 <= alpha <= 1 and abs(residual) <= 1e-6 + 1e-10 * abs(initial)):
            raise ArithmeticError("纯弯轴力回代失败")
        lever = (g.r_outer_mm + g.r_inner_mm) / 2
        moment = ((concrete * lever + compression * g.rp_mm) * sin(pi * alpha)
                  + tension * g.rp_mm * sin(pi * alpha_t)) / pi
        return moment, alpha, alpha_t, residual

    moment, alpha, alpha_t, residual = bending(v["p0_mpa"])
    alt_moment = bending(v["p0_compat_mpa"])[0]  # Q01 E 方案仅作诊断
    pc = v["sigma_pc_mpa"]
    v.update(a0_mm2=a0, i0_mm4=i0, w0_mm3=w0, alpha=alpha, alpha_t=alpha_t,
             mr_compat_knm=to_knm(alt_moment), mr_l_minus_e_knm=to_knm(moment - alt_moment),
             residual_n=residual, mr_knm=to_knm(moment),
             mcr1_knm=to_knm(pc * w0), mcr2_knm=to_knm((pc + m.gamma_cr * m.ftk_mpa) * w0),
             nt_kn=to_kn(m.tension_factor * m.fpy_mpa * ap),
             ncr1_kn=to_kn(pc * a0), ncr2_kn=to_kn((pc + m.ftk_mpa) * a0),
             nr_side_hammer_kn=to_kn(0.7 * m.fc_mpa * g.area_mm2),
             nr_top_kn=to_kn(0.8 * m.fc_mpa * g.area_mm2))
    if not all(map(isfinite, v.values())):
        raise ArithmeticError("截面结果非有限")
    return v
