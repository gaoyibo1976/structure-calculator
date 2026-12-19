"""R5 组合判定：图集工况承载能力与标准组合抗裂。

本模块只使用 G4 已签发的 69 个 PHC 截面与 G1/G2/G3/G4 公式。
它不是通用工程设计验算：压屈、二阶效应、非充分传力区、准永久/裂缝宽度
附加检查和通用 Mu 检查尚未实现，相应输入一律不输出 PASS。
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .interaction import PROCESSES, Envelope
from .models import METHOD, Material, PileSpec
from .section import solve_section


@dataclass(frozen=True)
class LoadCase:
    """一组未处理的内力，单位 kN、kN·m；压为正、拉为负。"""

    n_kn: float
    m_knm: float

    def __post_init__(self) -> None:
        for name in ("n_kn", "m_knm"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError(f"{name} 须为有限实数")


@dataclass(frozen=True)
class CalculationOptions:
    """验算工况的显式边界；文件/全局工况不进入本类。"""

    process: str = "hammer"
    mode: str = "atlas"
    environment: str | None = None
    section_region: str | None = None
    needs_buckling: bool | None = None
    eta: float | None = None
    eta_source: str | None = None
    moment_basis: str | None = None
    soil: str | None = None
    phi: float | None = None
    phi_source: str | None = None


# Q06：环境类别 -> 图集抗裂控制等级；未列出的环境不猜测。
_CRACK_LEVEL = {
    "二a": 2, "二b": 2,
    "三类": 1, "三a": 1, "三b": 1,
    "中腐蚀": 1, "强腐蚀": 1,
}

_BASE_WARNINGS = ("ATLAS_ONLY", "G4_LIMITED_CANDIDATE", "NOT_DESIGN_APPROVAL")


def _check(check_id: str, category: str, status: str, **details: object) -> dict:
    return {"id": check_id, "category": category, "status": status, **details}


def _conclusion(checks: list[dict]) -> str:
    """FAIL 优先；只有全部检查 PASS 才 PASS，其他为 UNDETERMINED。"""
    statuses = {check["status"] for check in checks}
    if "FAIL" in statuses:
        return "FAIL"
    if checks and statuses == {"PASS"}:
        return "PASS"
    return "UNDETERMINED"


def _design_prerequisites(options: CalculationOptions) -> tuple[list[dict], list[str]]:
    """仅支持一阶、η=1、未考虑压屈的充分传力桩身图集工况。"""
    problems: list[str] = []
    missing: list[str] = []
    if options.section_region is None:
        missing.append("section_region")
        problems.append("缺少 section_region")
    elif options.section_region != "pile_body":
        problems.append("仅支持 section_region='pile_body'（充分传力桩身）")
    if options.needs_buckling is None:
        missing.append("needs_buckling")
        problems.append("缺少 needs_buckling")
    elif options.needs_buckling is not False:
        problems.append("needs_buckling=true 的压屈验算尚未实现")
    if options.eta is None:
        missing.append("eta")
        problems.append("缺少 eta")
    elif type(options.eta) not in (int, float) or not isfinite(options.eta) or options.eta != 1.0:
        problems.append("首期只接受未放大的 eta=1.0（Q11）")
    if not isinstance(options.eta_source, str) or not options.eta_source.strip():
        missing.append("eta_source")
        problems.append("缺少 eta_source")
    if options.moment_basis is None:
        missing.append("moment_basis")
        problems.append("缺少 moment_basis")
    elif options.moment_basis != "first_order_untreated":
        problems.append("仅接受未放大且未加 ea 的一阶输入 moment_basis='first_order_untreated'")
    return [_check("design_bearing", "bearing", "UNVERIFIED", reason="；".join(problems))] if problems else [], missing


def _eccentric_stress(values: dict, case: LoadCase) -> dict:
    """Q17：原文 M/W0+N/A0 的压正、拉应力正坐标转换；仅诊断，不作限值判定。"""
    m_stress = case.m_knm * 1e6 / values["w0_mm3"]
    n_stress = case.n_kn * 1000 / values["a0_mm2"]
    edge_plus = m_stress - n_stress
    edge_minus = -m_stress - n_stress
    larger = edge_plus if edge_plus >= edge_minus else edge_minus
    if edge_plus > edge_minus:
        control = "+M_edge"
    elif edge_minus > edge_plus:
        control = "-M_edge"
    else:
        control = "both_edges"
    return {
        "tension_positive_mpa": True,
        "edge_plus_m_mpa": edge_plus,
        "edge_minus_m_mpa": edge_minus,
        "max_edge_load_tension_mpa": larger,
        "after_sigma_pc_mpa": larger - values["sigma_pc_mpa"],
        "control_edge": control,
        "axial_tension_demand_kn": max(-case.n_kn, 0.0),
    }


def _standard_checks(pile: PileSpec, material: Material, options: CalculationOptions,
                     standard: LoadCase) -> tuple[list[dict], list[str], dict]:
    """23G409 7.7/7.8 的受弯、轴拉标准组合抗裂，按 Q06 环境等级。"""
    checks: list[dict] = []
    missing: list[str] = []
    env = (options.environment or "").strip()
    level = _CRACK_LEVEL.get(env)
    if level is None:
        reason = ("缺少 environment" if not env else
                  "environment 未覆盖或未细分（支持 二a/二b/三类/三a/三b/中腐蚀/强腐蚀；二类需细分）")
        if not env:
            missing.append("environment")
        checks.append(_check("service_bending", "serviceability", "UNVERIFIED", reason=reason))
        checks.append(_check("service_axial_tension", "serviceability", "UNVERIFIED", reason=reason))
        return checks, missing, {}

    values = solve_section(pile, material)
    mcr = values["mcr1_knm"] if level == 1 else values["mcr2_knm"]
    ncr = values["ncr1_kn"] if level == 1 else values["ncr2_kn"]
    m_demand = abs(standard.m_knm)
    n_demand = max(-standard.n_kn, 0.0)
    checks.append(_check(
        "service_bending", "serviceability",
        "PASS" if m_demand <= mcr else "FAIL",
        clause="23G409 7.7", control_level=level, environment=env,
        demand_m_abs_knm=m_demand, capacity_mcr_knm=mcr, margin_knm=mcr - m_demand))
    checks.append(_check(
        "service_axial_tension", "serviceability",
        "PASS" if n_demand <= ncr else "FAIL",
        clause="23G409 7.8", control_level=level, environment=env,
        demand_tension_kn=n_demand, capacity_ncr_kn=ncr, margin_kn=ncr - n_demand))

    if env == "二a":
        # Q06：二a 的图集抗裂仍按二级，但还必须另列两项；本版未实现限值，
        # 因此不得输出综合 PASS。不把未实现写成通过。
        checks.append(_check(
            "quasi_permanent_tensile_stress", "serviceability", "UNVERIFIED",
            reason="Q06 要求的准永久组合拉应力附加检查尚未实现"))
        checks.append(_check(
            "general_crack_width", "serviceability", "UNVERIFIED",
            reason="Q06 要求的通用三级裂缝宽度适用性检查尚未实现"))
    return checks, missing, values


def check_load(pile: PileSpec, material: Material, options: CalculationOptions, *,
               design: LoadCase | None = None,
               standard: LoadCase | None = None,
               quasi_permanent: LoadCase | None = None) -> dict:
    """执行图集工况承载能力判定及标准组合抗裂检查。

    design 与 standard 是两组不同的荷载组合，不互相填充；标准组合抗裂
    使用 23G409 7.7/7.8 的专用检查，偏心应力仅作为 Q17 诊断。
    """
    if not isinstance(options, CalculationOptions):
        raise TypeError("options 须为 CalculationOptions")
    if options.mode != "atlas":
        raise ValueError("当前 R5 组合判定只签发图集工况 mode='atlas'")
    if options.process not in PROCESSES:
        raise ValueError("未知工艺；须为 hammer、side_press 或 top_press")
    for name, case in (("design", design), ("standard", standard),
                       ("quasi_permanent", quasi_permanent)):
        if case is not None and not isinstance(case, LoadCase):
            raise TypeError(f"{name} 须为 LoadCase")

    checks: list[dict] = []
    missing: list[str] = []
    values = solve_section(pile, material)
    diagnostics: dict = {}

    if design is None:
        missing.append("design")
        checks.append(_check("design_bearing", "bearing", "UNVERIFIED", reason="缺少设计组合"))
    else:
        gates, gate_missing = _design_prerequisites(options)
        missing.extend(gate_missing)
        if gates:
            checks.extend(gates)
        else:
            try:
                model = Envelope.build(pile, material, options.process)
                peak, end, upper_control = model.bounds()
                if model.lower_kn <= design.n_kn <= end.n_kn:
                    capacity = max(0.0, model.external(design.n_kn))
                    demand = abs(design.m_knm)
                    checks.append(_check(
                        "design_bearing", "bearing", "PASS" if demand <= capacity else "FAIL",
                        clause="23G409 7.6 / G1 Q12", n_kn=design.n_kn, m_knm=design.m_knm,
                        demand_m_abs_knm=demand, capacity_m_knm=capacity,
                        margin_knm=capacity - demand, lower_kn=model.lower_kn,
                        upper_kn=end.n_kn, upper_control=upper_control))
                else:
                    checks.append(_check(
                        "design_bearing", "bearing", "OUT_OF_DOMAIN",
                        clause="23G409 7.6 / G1 Q12", n_kn=design.n_kn, m_knm=design.m_knm,
                        reason="轴力超出 7.6 偏心包络域", lower_kn=model.lower_kn,
                        upper_kn=end.n_kn, upper_control=upper_control))
            except ArithmeticError as exc:
                checks.append(_check("design_bearing", "bearing", "NON_CONVERGED",
                                     n_kn=design.n_kn, m_knm=design.m_knm, reason=str(exc)))

            if design.m_knm == 0 and design.n_kn > 0:
                nr = values["nr_top_kn"] if options.process == "top_press" else values["nr_side_hammer_kn"]
                checks.append(_check(
                    "design_pure_compression", "bearing",
                    "PASS" if design.n_kn <= nr else "FAIL",
                    clause="23G409 7.5", n_kn=design.n_kn, capacity_nr_kn=nr,
                    margin_kn=nr - design.n_kn))
            if design.m_knm == 0 and design.n_kn < 0:
                checks.append(_check(
                    "design_pure_tension", "bearing",
                    "PASS" if -design.n_kn <= values["nt_kn"] else "FAIL",
                    clause="23G409 7.4", n_kn=design.n_kn, capacity_nt_kn=values["nt_kn"],
                    margin_kn=values["nt_kn"] + design.n_kn))

    if standard is None:
        missing.append("standard")
        checks.append(_check("service_standard", "serviceability", "UNVERIFIED", reason="缺少标准组合"))
    else:
        std_checks, std_missing, _ = _standard_checks(pile, material, options, standard)
        checks.extend(std_checks)
        missing.extend(std_missing)
        if (options.environment or "").strip() == "二a" and quasi_permanent is None:
            missing.append("quasi_permanent")

    if standard is not None:
        diagnostics["standard_eccentric_stress"] = _eccentric_stress(values, standard)
    if quasi_permanent is not None:
        diagnostics["quasi_permanent_eccentric_stress"] = _eccentric_stress(values, quasi_permanent)

    return {
        "key": pile.key,
        "method": METHOD,
        "mode": options.mode,
        "process": options.process,
        "environment": options.environment,
        "status": "OK",
        "conclusion": _conclusion(checks),
        "checks": checks,
        "missing": sorted(set(missing)),
        "diagnostics": diagnostics,
        "warnings": list(_BASE_WARNINGS),
    }
