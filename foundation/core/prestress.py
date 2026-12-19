"""G1 Q01、Q02，附录 A 放张、长期损失与两种零应力映射。"""
from .models import Material


def losses(area_mm2: float, ap_mm2: float, m: Material) -> dict[str, float]:
    """输入毛面积和钢筋面积 mm²。净面积非法抛 ValueError。应力单位 MPa。"""
    ac = area_mm2 - ap_mm2
    if not 0 < ac < area_mm2:
        raise ValueError("钢筋或净混凝土面积非法")
    rho = ap_mm2 / ac
    n_release = m.ep_mpa / m.ec_release_mpa
    n = m.ep_mpa / m.ec_mpa
    con = m.control_ratio * m.fptk_mpa
    pt = con / (1 + n_release * rho)
    cpt = pt * rho
    creep = (n * m.creep_factor * cpt + m.ep_mpa * m.shrinkage) / (
        1 + n * rho * (1 + m.creep_factor / 2))
    relax = m.relaxation_ratio * (pt - 2 * creep)
    pe = pt - creep - relax
    pc = pe * rho
    return dict(ap_mm2=ap_mm2, ac_mm2=ac, n_release=n_release, n=n,
                con_mpa=con, pt_mpa=pt, cpt_mpa=cpt, creep_mpa=creep,
                relax_mpa=relax, pe_mpa=pe, sigma_pc_mpa=pc,
                release_loss_mpa=con - pt, long_loss_mpa=creep + relax,
                p0_mpa=con - creep - relax, p0_compat_mpa=pe + n * pc)
