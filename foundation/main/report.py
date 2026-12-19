# -*- coding: utf-8 -*-
"""E01 候选：报告格式化（待审，集成时对应 foundation/main/report.py）。

职责边界：
- 纯函数，只消费 foundation.main.service 返回的冻结结果字典与桩库显示字段；
- 只做文本 / CSV / JSON 序列化与显示舍入，不重算承载力、抗裂、余量或判定结论，
  也不导入任何求解、几何或截面模块（见 test_cli.py 的导入守卫）；
- 显示舍入采用十进制 ROUND_HALF_UP，仅影响展示；判定状态与结论字段原样转述；
- 不读写文件、不联网、无全局可变状态。

Python 3.12+，UTF-8，仅标准库。
"""
from __future__ import annotations

import csv
import io
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from math import isfinite
from typing import Any, Mapping, Sequence

__all__ = [
    "display_number",
    "format_quantity",
    "pile_fields",
    "pile_line",
    "check_report",
    "curve_summary",
    "curve_csv",
    "curve_json",
    "select_report",
    "check_title",
    "diagnostic_title",
    "warning_text",
    "process_text",
    "detail_value_text",
    "LEGEND",
]

# 显示位数（力 kN、弯矩 kN·m 取 3 位；应力 MPa 取 4 位；几何按原值去尾零）。
_UNIT_SPECS: tuple[tuple[str, str, int], ...] = (
    ("_mpa", "MPa", 4),
    ("_knm", "kN·m", 3),
    ("_kn", "kN", 3),
    ("_mm2", "mm²", 2),
    ("_mm", "mm", 3),
)

_PROCESS_TEXT: dict[str, str] = {
    "hammer": "锤击",
    "side_press": "抱压",
    "top_press": "顶压",
}

_CHECK_TITLES: dict[str, str] = {
    "design_bearing": "设计组合受弯承载力（23G409 7.6 候选包络）",
    "design_pure_compression": "设计组合纯轴压承载力（23G409 7.5）",
    "design_pure_tension": "设计组合纯轴拉承载力（23G409 7.4）",
    "service_bending": "标准组合受弯抗裂（23G409 7.7）",
    "service_axial_tension": "标准组合轴拉抗裂（23G409 7.8）",
    "service_standard": "标准组合抗裂（未提供标准组合）",
    "quasi_permanent_tensile_stress": "准永久组合拉应力附加检查（Q06，尚未实现）",
    "general_crack_width": "通用三级裂缝宽度适用性检查（Q06，尚未实现）",
}

_DIAGNOSTIC_TITLES: dict[str, str] = {
    "standard_eccentric_stress": "Q17 标准组合偏心应力诊断（仅诊断，不参与 PASS/FAIL）",
    "quasi_permanent_eccentric_stress": "Q17 准永久组合偏心应力诊断（仅诊断，不参与 PASS/FAIL）",
}

_WARNING_TEXT: dict[str, str] = {
    "ATLAS_ONLY": "仅 23G409 图集复现工况，不是工程设计验算",
    "G4_LIMITED_CANDIDATE": "仅限 G4 签发的图集候选范围；配筋归属未确认处双候选并列，不按误差挑选",
    "NOT_DESIGN_APPROVAL": "不得作为工程设计、施工或实际工程合格判定依据",
    "NO_BUCKLING": "未计压屈",
    "C45_PROXY": "放张模量采用 C45 代理值 33500 MPa（图集复现假设）",
    "P0_LOSS_ASSUMPTION": "有效预应力 p0 采用方案 L 复现假设",
}

_UPPER_CONTROL_TEXT: dict[str, str] = {
    "AXIAL_CAP": "轴压平台端点",
    "ZERO_MOMENT": "M=0 端点",
}

_LEGEND = (
    "status=OK 仅表示评估已执行，不是合格标记；",
    "conclusion=PASS 仅表示本报告已执行的图集受限子项全部通过；",
    "conclusion=FAIL 表示至少一项已执行子项不通过；",
    "conclusion=UNDETERMINED 表示存在未验、缺失或超域项，不得当作满足。",
)

LEGEND = _LEGEND

_CHECK_RULE = "=" * 62


def _require_finite(value: Any, what: str) -> None:
    """确认 value 是非 bool 的有限实数；否则抛 ValueError。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{what} 须为有限实数")
    try:
        finite = isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"{what} 须为有限实数")


def display_number(value: int | float, decimals: int) -> str:
    """按十进制 ROUND_HALF_UP 做显示舍入，仅用于展示，不改变判定。"""
    _require_finite(value, "显示值")
    if type(decimals) is not int or not 0 <= decimals <= 12:
        raise ValueError("decimals 须为 0 至 12 的整数")
    quantum = Decimal(1).scaleb(-decimals)
    try:
        rounded = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError(f"数值超出显示范围：{value!r}") from exc
    return format(rounded, "f")


def _trim_number(value: int | float, what: str = "数值") -> str:
    """几何 / 面积展示：按原值去尾零，不做有理逼近。"""
    _require_finite(value, what)
    if type(value) is int:
        return str(value)
    try:
        text = format(Decimal(str(value)).normalize(), "f")
    except InvalidOperation as exc:
        raise ValueError(f"{what} 超出显示范围：{value!r}") from exc
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def format_quantity(field_name: str, value: int | float) -> str:
    """按字段名单位后缀输出带单位的展示文本（如 142.335 kN·m）。"""
    if not isinstance(field_name, str):
        raise ValueError("字段名须为字符串")
    for suffix, unit, decimals in _UNIT_SPECS:
        if field_name.endswith(suffix):
            return f"{display_number(value, decimals)} {unit}"
    raise ValueError(f"字段 {field_name} 没有可用的单位后缀")


def _attr(obj: Any, name: str, default: Any = None) -> Any:
    """兼容对象属性与映射读取；不存在的字段返回 default。"""
    if obj is None:
        return default
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _show(value: Any) -> str:
    """工况 / 标志位的纯展示：None 显示“未提供”，bool 显式写 true/false。"""
    if value is None:
        return "未提供"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return str(value)
    return str(value)


def pile_fields(pile: Any) -> dict[str, Any]:
    """从 PileSpec 或等价映射读取配筋与几何字段；只读，不推导、不计算。"""
    def read(name: str, *, required: bool = True) -> Any:
        if isinstance(pile, Mapping):
            if name in pile:
                return pile[name]
        elif hasattr(pile, name):
            return getattr(pile, name)
        if required:
            raise ValueError(f"桩记录缺少字段 {name}")
        return None

    fields: dict[str, Any] = {"key": read("key", required=False)}
    for name in ("series", "kind", "d_mm", "t_mm", "dp_mm", "bars", "diam_mm",
                 "bar_area_mm2", "as_mm2"):
        fields[name] = read(name)
    for name in ("series", "kind", "diam_mm"):
        if not isinstance(fields[name], str) or not fields[name]:
            raise ValueError(f"桩字段 {name} 须为非空字符串")
    for name in ("d_mm", "t_mm", "dp_mm", "bar_area_mm2", "as_mm2"):
        _require_finite(fields[name], f"桩字段 {name}")
    if type(fields["bars"]) is not int or fields["bars"] <= 0:
        raise ValueError("桩字段 bars 须为正整数")
    if not isinstance(fields["key"], str) or not fields["key"]:
        fields["key"] = (f"{fields['series']}{fields['d_mm']:g}{fields['kind']}"
                         f"{fields['t_mm']:g}/{fields['bars']}x{fields['diam_mm']}")
    return fields


def pile_line(pile: Any) -> str:
    """桩配筋与几何的单行显示文本（含单位）。"""
    fields = pile_fields(pile)
    return (
        f"{fields['key']}｜系列 {fields['series']}，型号 {fields['kind']}，"
        f"外径 D={_trim_number(fields['d_mm'], 'd_mm')} mm，"
        f"壁厚 t={_trim_number(fields['t_mm'], 't_mm')} mm，"
        f"纵筋重心圆直径 Dp={_trim_number(fields['dp_mm'], 'dp_mm')} mm，"
        f"配筋 {fields['bars']}×{fields['diam_mm']}"
        f"（单根公称面积 {_trim_number(fields['bar_area_mm2'], 'bar_area_mm2')} mm²），"
        f"普通纵筋 as={_trim_number(fields['as_mm2'], 'as_mm2')} mm²"
    )


def detail_value_text(name: str, value: Any) -> str:
    """单个结果字段值的显示文本（不含字段名）：数值按单位后缀格式化，布尔/文本原样。"""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        if name.endswith(("_mpa", "_knm", "_kn", "_mm2", "_mm")):
            return format_quantity(name, value)
        return str(value)
    if value is None:
        return "（无）"
    return str(value)


def _detail_text(name: str, value: Any) -> str:
    """单个结果字段的展示：数值按单位后缀格式化，布尔/文本原样。"""
    return f"{name}={detail_value_text(name, value)}"


def check_title(check_id: str) -> str:
    """检查项中文标题；未知 id 原样返回。"""
    return _CHECK_TITLES.get(check_id, check_id)


def diagnostic_title(key: str) -> str:
    """诊断项中文标题；未知键原样返回。"""
    return _DIAGNOSTIC_TITLES.get(key, key)


def warning_text(code: Any) -> str:
    """警告代码的中文说明；未知代码返回空串。"""
    return _WARNING_TEXT.get(str(code), "")


def process_text(process: Any) -> str:
    """工艺中文名；未知工艺返回“未知工艺”。"""
    return _PROCESS_TEXT.get(str(process), "未知工艺")


def _render_checks(checks: Sequence[Mapping[str, Any]]) -> list[str]:
    lines: list[str] = []
    for index, check in enumerate(checks, 1):
        check_id = str(check.get("id", "?"))
        status = check.get("status", "?")
        title = _CHECK_TITLES.get(check_id, check_id)
        lines.append(f"  {index}) {check_id}｜状态 {status}｜{title}")
        if "clause" in check:
            lines.append(f"     条款：{check['clause']}")
        details = [
            _detail_text(str(name), value)
            for name, value in check.items()
            if name not in ("id", "category", "status", "clause", "reason")
        ]
        if details:
            lines.append("     数值：" + "；".join(details))
        reason = check.get("reason")
        if reason not in (None, ""):
            lines.append(f"     说明：{reason}")
    return lines


def _render_candidates(candidates: Sequence[Any]) -> list[str]:
    lines = [f"候选配筋（candidates，共 {len(candidates)} 项，未默认选择）："]
    for item in candidates:
        if isinstance(item, Mapping) and item.get("pile"):
            lines.append(f"  - {pile_line(item['pile'])}")
        elif isinstance(item, Mapping) and item.get("key"):
            lines.append(f"  - {item['key']}")
        else:
            lines.append(f"  - {item}")
    return lines


def _render_warnings(warnings: Sequence[Any]) -> list[str]:
    if not warnings:
        return ["  （无）"]
    lines = []
    for code in warnings:
        note = _WARNING_TEXT.get(str(code))
        lines.append(f"  - {code}" + (f"：{note}" if note else ""))
    return lines


def _case_line(title: str, case: Any | None) -> str:
    if case is None:
        return f"{title}：未提供"
    n_kn = _attr(case, "n_kn")
    m_knm = _attr(case, "m_knm")
    if n_kn is None or m_knm is None:
        raise ValueError(f"{title} 缺少 n_kn 或 m_knm")
    return (f"{title}：N={display_number(n_kn, 3)} kN，"
            f"M={display_number(m_knm, 3)} kN·m")


def _pile_or_key_line(key: str, pile: Any | None) -> str:
    if pile is not None:
        return pile_line(pile)
    return f"{key}（未提供桩库几何/配筋字段，仅键内配筋变体可读）"


def check_report(result: Mapping[str, Any], *, pile: Any | None = None,
                 options: Any | None = None, design: Any | None = None,
                 standard: Any | None = None, quasi_permanent: Any | None = None,
                 inputs_path: str | None = None,
                 candidates: Sequence[Any] | None = None) -> str:
    """把 service.check_load 的冻结结果排成中文报告（承载力与抗裂分节）。

    不重算任何数值；只读取 result / options / 荷载对象里的字段。
    """
    if not isinstance(result, Mapping):
        raise TypeError("result 须为 service.check_load 返回的映射")
    key = str(result.get("key", ""))
    method = result.get("method", "（未提供）")
    status = result.get("status", "（未提供）")
    conclusion = result.get("conclusion", "（未提供）")
    mode = result.get("mode") or _attr(options, "mode")
    process = result.get("process") or _attr(options, "process")
    environment = result.get("environment")
    if environment is None:
        environment = _attr(options, "environment")

    lines = [
        "PHC 管桩图集工况单次验算报告",
        "说明：仅 23G409 图集复现（atlas 模式）；本报告只转述 service.check_load 的冻结结果，"
        "不重新计算承载力或抗裂，不作为工程设计、施工或实际工程合格判定依据。",
        _CHECK_RULE,
        f"计算版本（method）：{method}",
    ]
    if inputs_path:
        lines.append(f"输入文件：{inputs_path}")
    lines.append(f"桩键（key）：{key}")
    lines.append(f"配筋与几何：{_pile_or_key_line(key, pile)}")
    process_text = (f"{process}（{_PROCESS_TEXT.get(str(process), '未知工艺')}）"
                    if process else "未提供")
    lines.append("工况（options）：")
    lines.append(f"  mode={_show(mode)}；process={process_text}；environment={_show(environment)}")
    lines.append(
        "  " + "；".join([
            f"section_region={_show(_attr(options, 'section_region'))}",
            f"needs_buckling={_show(_attr(options, 'needs_buckling'))}",
            f"eta={_show(_attr(options, 'eta'))}",
            f"eta_source={_show(_attr(options, 'eta_source'))}",
            f"moment_basis={_show(_attr(options, 'moment_basis'))}",
        ]))
    lines.append(_case_line("设计组合（design 输入）", design))
    lines.append(_case_line("标准组合（standard 输入）", standard))
    lines.append(_case_line("准永久组合（quasi_permanent 输入）", quasi_permanent))
    lines.append(f"结果状态（status）：{status}"
                 + ("（评估已执行，不是合格标记）" if status == "OK" else "（评估未完成，不是合格标记）"))
    lines.append(f"综合结论（conclusion）：{conclusion}")
    reason = result.get("reason")
    if reason not in (None, ""):
        lines.append(f"原因（reason）：{reason}")
    shown_candidates = candidates if candidates is not None else result.get("candidates")
    if shown_candidates:
        lines.extend(_render_candidates(list(shown_candidates)))

    checks = list(result.get("checks") or [])
    bearing = [c for c in checks if c.get("category") == "bearing"]
    serviceability = [c for c in checks if c.get("category") == "serviceability"]
    other = [c for c in checks if c.get("category") not in ("bearing", "serviceability")]

    def section(title: str, subset: list[Mapping[str, Any]], empty_note: str) -> None:
        lines.append("")
        lines.append(title)
        if subset:
            lines.extend(_render_checks(subset))
        elif status != "OK":
            lines.append(f"  （未执行：status={status}" + (f"，{reason}" if reason else "") + "）")
        else:
            lines.append(f"  {empty_note}")

    section("【一、承载力（设计组合）】", bearing, "（本结果没有承载力子项）")
    section("【二、抗裂（标准组合）】", serviceability, "（本结果没有抗裂子项）")
    if other:
        lines.append("")
        lines.append("【其他检查】")
        lines.extend(_render_checks(other))

    diagnostics = result.get("diagnostics") or {}
    lines.append("")
    lines.append("【三、诊断量（不参与 PASS/FAIL）】")
    if isinstance(diagnostics, Mapping) and diagnostics:
        for name, diag in diagnostics.items():
            title = _DIAGNOSTIC_TITLES.get(str(name), str(name))
            lines.append(f"  {name}｜{title}")
            if isinstance(diag, Mapping):
                for diag_name, value in diag.items():
                    lines.append(f"     {_detail_text(str(diag_name), value)}")
            else:
                lines.append(f"     {diag}")
    else:
        lines.append("  （无）")

    missing = result.get("missing") or []
    lines.append("")
    lines.append("【四、缺失输入（missing）】")
    lines.append("  " + ("、".join(str(item) for item in missing) if missing else "（无）"))

    lines.append("")
    lines.append("【五、警告（warnings）】")
    lines.extend(_render_warnings(list(result.get("warnings") or [])))

    lines.append("")
    lines.append("【图例】")
    lines.extend(_LEGEND)
    lines.append("本报告只转述冻结结果，不重新计算承载力；原精度数值以 service 返回的 JSON 为准。")
    return "\n".join(lines) + "\n"


def _point_brief(point: Mapping[str, Any]) -> str:
    parts = [f"status={point.get('status', '?')}"]
    for field in ("n_kn", "m_knm"):
        if field in point:
            parts.append(f"{field}={format_quantity(field, point[field])}")
    if "residual_n" in point:
        _require_finite(point["residual_n"], "residual_n")
        parts.append(f"residual_n={point['residual_n']:.6e} N")
    for field in ("branch", "alpha", "alpha_t"):
        if field in point:
            parts.append(f"{field}={point[field]}")
    return "，".join(parts)


def _curve_body(result: Mapping[str, Any]) -> list[str]:
    lines: list[str] = []
    for field in ("lower_kn", "upper_kn", "axial_cap_kn"):
        if field in result:
            lines.append(f"{field}：{format_quantity(field, result[field])}")
    if "upper_control" in result:
        control = result["upper_control"]
        lines.append(f"upper_control：{control}"
                     f"（{_UPPER_CONTROL_TEXT.get(str(control), '未知端点类型')}）")
    if "compression_ea_mm" in result:
        lines.append(f"compression_ea_mm：{format_quantity('compression_ea_mm', result['compression_ea_mm'])}")
    if "eta" in result:
        lines.append(f"eta：{_show(result['eta'])}")
    if "moment_basis" in result:
        lines.append(f"moment_basis：{result['moment_basis']}")
    points = result.get("points") or []
    lines.append(f"点列数（points）：{len(points)}")
    peak = result.get("peak")
    if isinstance(peak, Mapping):
        lines.append("峰值（peak）：" + _point_brief(peak))
    platforms = result.get("platforms") or []
    if platforms:
        lines.append("轴压平台（platforms）：")
        for platform in platforms:
            lines.append(
                f"  - n_kn={format_quantity('n_kn', platform['n_kn'])}，"
                f"m_min_knm={format_quantity('m_min_knm', platform['m_min_knm'])}，"
                f"m_max_knm={format_quantity('m_max_knm', platform['m_max_knm'])}，"
                f"branch={platform.get('branch', '')}")
    return lines


def curve_summary(result: Mapping[str, Any], *, pile: Any | None = None,
                  process: str | None = None, steps: int | None = None,
                  inputs_path: str | None = None,
                  candidates: Sequence[Any] | None = None) -> str:
    """曲线导出摘要：只转述 service.interaction_curve 的冻结结果。"""
    if not isinstance(result, Mapping):
        raise TypeError("result 须为 service.interaction_curve 返回的映射")
    key = str(result.get("key", ""))
    show_process = result.get("process") or process
    status = result.get("status", "（未提供）")
    lines = [
        "PHC 管桩 N–M 候选包络曲线导出摘要",
        "说明：仅 23G409 图集复现（atlas 模式）的待核候选点列；本摘要只转述 "
        "service.interaction_curve 的冻结结果，不重新计算承载力，不作为工程设计或施工合格依据。",
        _CHECK_RULE,
        f"计算版本（method）：{result.get('method', '（未提供）')}",
    ]
    if inputs_path:
        lines.append(f"输入文件：{inputs_path}")
    lines.append(f"桩键（key）：{key}")
    lines.append(f"配筋与几何：{_pile_or_key_line(key, pile)}")
    if show_process:
        lines.append(f"工艺（process）：{show_process}"
                     f"（{_PROCESS_TEXT.get(str(show_process), '未知工艺')}）")
    if steps is not None:
        lines.append(f"每段等分数（steps）：{steps}")
    lines.append(f"结果状态（status）：{status}")
    reason = result.get("reason")
    if reason not in (None, ""):
        lines.append(f"原因（reason）：{reason}")
    shown_candidates = candidates if candidates is not None else result.get("candidates")
    if shown_candidates:
        lines.extend(_render_candidates(list(shown_candidates)))
    if status == "OK":
        lines.extend(_curve_body(result))
    lines.append("")
    lines.append("【警告（warnings）】")
    lines.extend(_render_warnings(list(result.get("warnings") or [])))
    lines.append("")
    lines.append("【图例】")
    lines.append("点列与平台为图集复现候选，不是工程承载力结论；原精度数值以导出的 JSON 为准。")
    return "\n".join(lines) + "\n"


_CURVE_COLUMNS: tuple[str, ...] = (
    "series_id", "branch", "segment", "seq", "status",
    "n_kn", "m_knm", "internal_knm", "eccentric_knm",
    "alpha", "alpha_t", "residual_n", "residual_nmm",
)


def curve_csv(result: Mapping[str, Any]) -> str:
    """把 status=OK 的曲线点列转成 UTF-8 CSV 文本（全精度、显式单位列名）。

    仅 status=OK 且含非空 points 时可导出；全部数值必须有限，否则抛 ValueError。
    """
    if not isinstance(result, Mapping):
        raise TypeError("result 须为映射")
    if result.get("status") != "OK":
        raise ValueError("仅 status=OK 的曲线结果可导出点列 CSV")
    points = result.get("points")
    if isinstance(points, (str, bytes)) or not isinstance(points, Sequence) or not points:
        raise ValueError("曲线结果缺少 points 点列")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(_CURVE_COLUMNS)
    for index, point in enumerate(points, 1):
        if not isinstance(point, Mapping):
            raise ValueError(f"第 {index} 个点不是映射")
        row: list[str] = []
        for column in _CURVE_COLUMNS:
            if column not in point:
                raise ValueError(f"第 {index} 个点缺少列 {column}")
            value = point[column]
            if isinstance(value, bool):
                raise ValueError(f"第 {index} 个点 {column} 不是数值或文本")
            if isinstance(value, (int, float)):
                _require_finite(value, f"第 {index} 个点 {column}")
                row.append(repr(value) if isinstance(value, float) else str(value))
            elif isinstance(value, str):
                row.append(value)
            else:
                raise ValueError(f"第 {index} 个点 {column} 类型不支持：{type(value).__name__}")
        writer.writerow(row)
    return buffer.getvalue()


def curve_json(result: Mapping[str, Any]) -> str:
    """冻结结果的全精度 JSON 文本（UTF-8，拒绝 NaN/Infinity）。"""
    if not isinstance(result, Mapping):
        raise TypeError("result 须为映射")
    return json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def select_report(items: Sequence[Mapping[str, Any]], *, inputs_path: str,
                  method: str, total_piles: int, rejected_count: int = 0) -> str:
    """选桩查询结果文本；不求解、不计算承载力、不默认选择第一候选。"""
    lines = [
        "PHC 管桩选桩查询",
        "说明：仅列出输入桩库中的已签发配筋键；仅型号不足以选桩时列全部候选，"
        "不默认取第一条；本查询不求解、不计算承载力。",
        _CHECK_RULE,
        f"计算版本（method）：{method}",
        f"输入文件：{inputs_path}",
        f"有效配筋键：{total_piles}    被拒绝键：{rejected_count}",
    ]
    if not items:
        lines.append("查询结果：（无）")
        return "\n".join(lines) + "\n"
    listing = all(not item.get("query") for item in items)
    if listing:
        lines.append(f"全部配筋键列表（{len(items)} 项，含被拒绝项）：")
    else:
        lines.append(f"查询结果（{len(items)} 项）：")
    for index, item in enumerate(items, 1):
        seq = item.get("seq", index)
        status = item.get("status", "?")
        if listing:
            lines.append(f"[{seq}] 状态 {status}")
        else:
            lines.append(f"[{seq}] 查询 {item.get('query', '')} -> 状态 {status}")
        reason = item.get("reason")
        if reason not in (None, ""):
            lines.append(f"    说明：{reason}")
        if item.get("pile"):
            lines.append(f"    配筋与几何：{pile_line(item['pile'])}")
        candidates = item.get("candidates") or []
        if candidates:
            lines.append(f"    候选（{len(candidates)} 项，未默认选择）：")
            for candidate in candidates:
                if isinstance(candidate, Mapping):
                    pile = candidate.get("pile")
                    text = pile_line(pile) if pile else str(candidate.get("key", ""))
                    lines.append(f"      - {text}")
                else:
                    lines.append(f"      - {candidate}")
    return "\n".join(lines) + "\n"
