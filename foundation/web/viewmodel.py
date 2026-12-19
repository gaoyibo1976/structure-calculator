"""PHC Web 第一阶段视图模型。

把 ``service.check_load`` 返回的冻结结果与本次请求快照整理成页面和 HTML
报告共用的纯数据（全部为 JSON 可序列化对象）。本模块只做显示文本与分组，
不重新计算承载力、抗裂、余量或结论，也不改变任何 status/conclusion。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from foundation.main import report

SCHEMA = "phc-web-view-v1"

TITLE = "PHC 管桩图集工况单次验算报告"
NOTICE = (
    "仅 23G409 图集复现（atlas 模式）；本报告只转述 service.check_load 的冻结结果，"
    "不重新计算承载力或抗裂，不作为工程设计、施工或实际工程合格判定依据。"
)

_OPTION_LABELS: tuple[tuple[str, str], ...] = (
    ("process", "工艺"),
    ("environment", "环境类别"),
    ("section_region", "截面区段"),
    ("needs_buckling", "是否考虑压屈"),
    ("eta", "偏心距增大系数 η"),
    ("eta_source", "η 来源"),
    ("moment_basis", "弯矩计算基准"),
)

_LOAD_LABELS: tuple[tuple[str, str], ...] = (
    ("design", "设计组合"),
    ("standard", "标准组合"),
    ("quasi_permanent", "准永久组合"),
)

_MISSING_LABELS: dict[str, str] = {
    "design": "设计组合",
    "standard": "标准组合",
    "quasi_permanent": "准永久组合",
    "environment": "环境类别",
    "section_region": "截面区段",
    "needs_buckling": "是否考虑压屈",
    "eta": "偏心距增大系数 η",
    "eta_source": "η 来源",
    "moment_basis": "弯矩计算基准",
}

_SECTION_TITLES: tuple[tuple[str, str], ...] = (
    ("bearing", "一、承载力（设计组合）"),
    ("serviceability", "二、抗裂（标准组合）"),
)

_STATUS_HEADLINES: dict[str, str] = {
    "AMBIGUOUS": "未选择配筋变体，未执行验算",
    "INVALID_INPUT": "输入无效，未执行验算",
    "UNVERIFIED": "条件未核实，未执行验算",
    "NON_CONVERGED": "计算未收敛，未执行验算",
}


def _option_text(name: str, value: Any) -> str:
    if value is None:
        return "未提供"
    if name == "process":
        return f"{report.process_text(value)}（{value}）"
    if name == "section_region" and value == "pile_body":
        return "pile_body（充分传力桩身）"
    if name == "moment_basis" and value == "first_order_untreated":
        return "first_order_untreated（未放大、未加 ea 的一阶输入）"
    if name == "needs_buckling":
        return "true" if value else "false"
    return str(value)


def _load_view(name: str, label: str, case: Mapping[str, Any] | None) -> dict[str, Any]:
    if case is None:
        return {"name": name, "label": label, "present": False,
                "n_kn": None, "m_knm": None, "text": "未提供"}
    n_kn = case["n_kn"]
    m_knm = case["m_knm"]
    return {
        "name": name,
        "label": label,
        "present": True,
        "n_kn": n_kn,
        "m_knm": m_knm,
        "text": (f"N={report.display_number(n_kn, 3)} kN，"
                 f"M={report.display_number(m_knm, 3)} kN·m"),
    }


def _check_view(check: Mapping[str, Any]) -> dict[str, Any]:
    check_id = str(check.get("id", ""))
    details: list[dict[str, str]] = []
    for name, value in check.items():
        if name in ("id", "category", "status", "clause", "reason"):
            continue
        details.append({"name": str(name),
                        "text": report.detail_value_text(str(name), value)})
    return {
        "id": check_id,
        "title": report.check_title(check_id),
        "status": str(check.get("status", "")),
        "clause": str(check.get("clause") or ""),
        "reason": str(check.get("reason") or ""),
        "details": details,
    }


def _sections(checks: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for check in checks:
        category = str(check.get("category") or "other")
        if category not in grouped:
            grouped[category] = []
            order.append(category)
        grouped[category].append(_check_view(check))
    sections: list[dict[str, Any]] = []
    used: set[str] = set()
    for category, title in _SECTION_TITLES:
        if category in grouped:
            sections.append({"id": category, "title": title,
                             "checks": grouped[category]})
            used.add(category)
    for category in order:
        if category not in used:
            sections.append({"id": category, "title": f"其他检查（{category}）",
                             "checks": grouped[category]})
    return sections


def _verdict(result: Mapping[str, Any]) -> dict[str, str]:
    status = str(result.get("status", ""))
    conclusion = str(result.get("conclusion", ""))
    if status == "OK" and conclusion == "PASS":
        tone = "pass"
        headline = "已执行子项全部通过（限图集复现范围）"
        detail = "PASS 仅表示本报告已执行的图集受限子项全部通过，不是工程设计合格结论。"
    elif status == "OK" and conclusion == "FAIL":
        tone = "fail"
        headline = "存在已执行子项不通过"
        detail = "至少一项已执行子项 FAIL，不得作为满足要求的结论。"
    elif status == "OK":
        tone = "undetermined"
        headline = "存在未验、缺失或超域项，不得当作满足"
        detail = "UNDETERMINED 表示存在未验、缺失或超域项，不得当作满足。"
    else:
        tone = "undetermined"
        headline = _STATUS_HEADLINES.get(status, "未执行验算")
        reason = str(result.get("reason") or "")
        detail = reason if reason else f"status={status}，未执行验算。"
    return {"status": status, "conclusion": conclusion, "tone": tone,
            "headline": headline, "detail": detail}


def build_check_view(
    *,
    snapshot: Mapping[str, Any],
    result: Mapping[str, Any],
    pile: Any | None,
    candidates: Sequence[Mapping[str, Any]] = (),
    inputs_label: str = "",
    generated_at: str | None = None,
) -> dict[str, Any]:
    """生成页面与 HTML 报告共用的视图模型（schema=phc-web-view-v1）。"""
    if generated_at is None:
        generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    options = snapshot.get("options") or {}
    option_rows = [
        {"name": name, "label": label, "value": options.get(name),
         "text": _option_text(name, options.get(name))}
        for name, label in _OPTION_LABELS
    ]
    load_rows = [
        _load_view(name, label, snapshot.get(name))
        for name, label in _LOAD_LABELS
    ]
    diagnostics: list[dict[str, Any]] = []
    raw_diagnostics = result.get("diagnostics") or {}
    if isinstance(raw_diagnostics, Mapping):
        for diag_id, data in raw_diagnostics.items():
            rows: list[dict[str, str]] = []
            if isinstance(data, Mapping):
                for name, value in data.items():
                    rows.append({"name": str(name),
                                 "text": report.detail_value_text(str(name), value)})
            diagnostics.append({"id": str(diag_id),
                                "title": report.diagnostic_title(str(diag_id)),
                                "rows": rows})
    missing = [
        {"field": str(field), "label": _MISSING_LABELS.get(str(field), str(field))}
        for field in (result.get("missing") or [])
    ]
    warnings = [
        {"code": str(code), "text": report.warning_text(code) or str(code)}
        for code in (result.get("warnings") or [])
    ]
    candidate_rows = [
        {"key": str(item.get("key", "")), "pile_line": str(item.get("pile_line", ""))}
        for item in candidates
    ]
    return {
        "schema": SCHEMA,
        "title": TITLE,
        "notice": NOTICE,
        "meta": {
            "method": result.get("method", ""),
            "generated_at": generated_at,
            "inputs_label": inputs_label,
            "schema": SCHEMA,
        },
        "snapshot": {
            "key": str(snapshot.get("key", result.get("key", ""))),
            "pile_line": report.pile_line(pile) if pile is not None else "",
            "pile": report.pile_fields(pile) if pile is not None else None,
            "options": option_rows,
            "loads": load_rows,
        },
        "verdict": _verdict(result),
        "sections": _sections(result.get("checks") or []),
        "diagnostics": diagnostics,
        "missing": missing,
        "warnings": warnings,
        "candidates": candidate_rows,
        "legend": list(report.LEGEND),
    }
