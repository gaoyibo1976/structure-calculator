"""PHC Web 第一阶段适配层：请求校验、service 调用与响应装配。

只做 JSON 请求与 ``foundation.main.service`` / ``atlas_catalog.select_pile``
之间的适配，不复制求解或判定逻辑。service 返回的 status/conclusion 原样透传。
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from foundation.core.checks import CalculationOptions, LoadCase
from foundation.core.interaction import PROCESSES
from foundation.core.models import METHOD
from foundation.main import report
from foundation.main.atlas_catalog import Catalog, select_pile
from foundation.main.service import check_load

from . import viewmodel

SCHEMA = "phc-web-v1"

# 与 core/checks.py 的 _CRACK_LEVEL 键保持一致（test_web_api.py 有对照断言）。
SUPPORTED_ENVIRONMENTS: tuple[str, ...] = (
    "二a", "二b", "三类", "三a", "三b", "中腐蚀", "强腐蚀",
)

_PROCESS_LABELS = {"hammer": "锤击", "side_press": "抱压", "top_press": "顶压"}
_OPTION_KEYS = ("process", "environment", "section_region", "needs_buckling",
                "eta", "eta_source", "moment_basis")
_LOAD_NAMES = ("design", "standard", "quasi_permanent")


class ApiError(ValueError):
    """可安全返回给浏览器的请求错误（HTTP status + 机器可读 code）。"""

    def __init__(self, code: str, message: str, *, status: int = 400,
                 fields: list[str] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.fields = list(fields or [])

    def payload(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message,
                          "fields": list(self.fields)}}


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_inputs_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "inputs" / "full_phc.json"


def inputs_label(inputs_path: Path) -> str:
    """输入库的展示标签：项目内相对路径（POSIX），否则仅文件名。"""
    path = Path(inputs_path)
    try:
        return path.resolve().relative_to(project_root().resolve()).as_posix()
    except ValueError:
        return path.name


def _finite_number(value: Any) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _optional_str(raw: dict[str, Any], name: str, *, prefix: str = "") -> str | None:
    value = raw.get(name)
    if value is not None and not isinstance(value, str):
        field = f"{prefix}.{name}" if prefix else name
        raise ApiError("INVALID_REQUEST", f"{field} 须为字符串或 null", fields=[field])
    return value


def _validate_options(raw: Any) -> tuple[CalculationOptions, dict[str, Any]]:
    if not isinstance(raw, dict):
        raise ApiError("INVALID_REQUEST", "options 须为 JSON 对象", fields=["options"])
    extra = sorted(set(raw) - set(_OPTION_KEYS))
    if extra:
        raise ApiError("INVALID_REQUEST", "options 含未知字段",
                       fields=[f"options.{name}" for name in extra])
    process = raw.get("process")
    if not isinstance(process, str) or process not in PROCESSES:
        raise ApiError("INVALID_REQUEST",
                       "options.process 须为 hammer、side_press 或 top_press 之一",
                       fields=["options.process"])
    environment = _optional_str(raw, "environment", prefix="options")
    section_region = _optional_str(raw, "section_region", prefix="options")
    moment_basis = _optional_str(raw, "moment_basis", prefix="options")
    eta_source = _optional_str(raw, "eta_source", prefix="options")
    needs_buckling = raw.get("needs_buckling")
    if needs_buckling is not None and not isinstance(needs_buckling, bool):
        raise ApiError("INVALID_REQUEST", "options.needs_buckling 须为 true、false 或 null",
                       fields=["options.needs_buckling"])
    eta = raw.get("eta")
    if eta is not None and not _finite_number(eta):
        raise ApiError("INVALID_REQUEST", "options.eta 须为有限数值或 null",
                       fields=["options.eta"])
    options = CalculationOptions(
        process=process, mode="atlas", environment=environment,
        section_region=section_region, needs_buckling=needs_buckling,
        eta=eta, eta_source=eta_source, moment_basis=moment_basis,
    )
    snapshot = {
        "process": process, "mode": "atlas", "environment": environment,
        "section_region": section_region, "needs_buckling": needs_buckling,
        "eta": eta, "eta_source": eta_source, "moment_basis": moment_basis,
    }
    return options, snapshot


def _validate_load(raw: Any, name: str) -> tuple[LoadCase | None, dict[str, Any] | None]:
    if raw is None:
        return None, None
    if not isinstance(raw, dict):
        raise ApiError("INVALID_REQUEST", f"{name} 须为含 n_kn、m_knm 的对象或 null",
                       fields=[name])
    extra = sorted(set(raw) - {"n_kn", "m_knm"})
    if extra:
        raise ApiError("INVALID_REQUEST", f"{name} 含未知字段",
                       fields=[f"{name}.{item}" for item in extra])
    missing = [item for item in ("n_kn", "m_knm") if item not in raw]
    if missing:
        raise ApiError("INVALID_REQUEST", f"{name} 缺少 n_kn 或 m_knm",
                       fields=[f"{name}.{item}" for item in missing])
    for field in ("n_kn", "m_knm"):
        if not _finite_number(raw[field]):
            raise ApiError("INVALID_REQUEST", f"{name}.{field} 须为有限数值",
                           fields=[f"{name}.{field}"])
    case = LoadCase(n_kn=raw["n_kn"], m_knm=raw["m_knm"])
    return case, {"n_kn": raw["n_kn"], "m_knm": raw["m_knm"]}


def validate_check_request(raw: Any) -> dict[str, Any]:
    """校验 /api/check 请求体并返回 service 调用参数与回显快照。"""
    if not isinstance(raw, dict):
        raise ApiError("INVALID_REQUEST", "请求体须为 JSON 对象")
    extra = sorted(set(raw) - {"key", "options", *_LOAD_NAMES})
    if extra:
        raise ApiError("INVALID_REQUEST", "请求体含未知字段", fields=extra)
    key = raw.get("key")
    if not isinstance(key, str) or not key.strip():
        raise ApiError("INVALID_REQUEST", "key 须为非空字符串", fields=["key"])
    options, option_snapshot = _validate_options(raw.get("options"))
    snapshot: dict[str, Any] = {"key": key, "options": option_snapshot}
    parsed: dict[str, Any] = {"key": key, "options": options}
    for name in _LOAD_NAMES:
        case, echo = _validate_load(raw.get(name), name)
        parsed[name] = case
        snapshot[name] = echo
    parsed["snapshot"] = snapshot
    return parsed


def meta_payload(inputs_path: Path, catalog: Catalog) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "app": "PHC 管桩图集工况验算",
        "method": METHOD,
        "scope": "23G409 PHC 首期图集复现版（G5 限制签发）",
        "limitations": [
            "仅 23G409 图集复现（atlas 模式），不是工程设计、施工或实际工程合格判定依据",
            "仅支持 section_region=pile_body、needs_buckling=false、eta=1.0、"
            "moment_basis=first_order_untreated",
            "通用 Mu、二a 附加检查、压屈/φ、η≠1、非充分传力区、抗剪、钩吊未实现",
            "配筋归属未确认处双候选并列，不按误差挑选",
        ],
        "inputs_label": inputs_label(inputs_path),
        "total_keys": len(catalog.piles),
        "rejected_keys": len(catalog.rejected),
        "processes": [{"value": item, "label": _PROCESS_LABELS.get(item, item)}
                      for item in PROCESSES],
        "environments": list(SUPPORTED_ENVIRONMENTS),
        "section_regions": [{"value": "pile_body", "label": "pile_body（充分传力桩身）"}],
        "moment_bases": [{"value": "first_order_untreated",
                          "label": "first_order_untreated（未放大、未加 ea 的一阶输入）"}],
        "eta_note": "首期只接受 eta=1.0；不放大且未加 ea。",
        "legend": list(report.LEGEND),
    }


def catalog_payload(catalog: Catalog) -> dict[str, Any]:
    piles: list[dict[str, Any]] = []
    for key, pile in catalog.piles.items():
        piles.append({
            "key": key,
            "pile_type": key.partition("/")[0],
            "pile_line": report.pile_line(pile),
            "pile": report.pile_fields(pile),
        })
    return {"schema": SCHEMA, "total": len(piles), "rejected": len(catalog.rejected),
            "piles": piles}


def select_payload(catalog: Catalog, raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ApiError("INVALID_REQUEST", "请求体须为 JSON 对象")
    extra = sorted(set(raw) - {"query"})
    if extra:
        raise ApiError("INVALID_REQUEST", "请求体含未知字段", fields=extra)
    query = raw.get("query")
    if not isinstance(query, str):
        raise ApiError("INVALID_REQUEST", "query 须为字符串", fields=["query"])
    selection = select_pile(catalog, query)
    pile = selection.pile
    candidates: list[dict[str, Any]] = []
    for key in selection.candidates:
        item = catalog.piles.get(key)
        candidates.append({
            "key": key,
            "pile": report.pile_fields(item) if item is not None else None,
            "pile_line": report.pile_line(item) if item is not None else "",
        })
    return {
        "schema": SCHEMA,
        "query": selection.query,
        "status": selection.status,
        "key": selection.key,
        "pile_type": selection.pile_type,
        "variant": selection.variant,
        "pile": report.pile_fields(pile) if pile is not None else None,
        "pile_line": report.pile_line(pile) if pile is not None else "",
        "candidates": candidates,
        "reason": selection.reason,
    }


def check_payload(catalog: Catalog, inputs_path: Path, raw: Any, *,
                  generated_at: str | None = None) -> dict[str, Any]:
    parsed = validate_check_request(raw)
    result = check_load(
        inputs_path, parsed["key"], parsed["options"],
        design=parsed["design"], standard=parsed["standard"],
        quasi_permanent=parsed["quasi_permanent"],
    )
    result_key = result.get("key") or parsed["key"]
    pile = catalog.piles.get(result_key)
    candidates: list[dict[str, Any]] = []
    for key in (result.get("candidates") or []):
        item = catalog.piles.get(key)
        candidates.append({"key": key,
                           "pile_line": report.pile_line(item) if item is not None else ""})
    view = viewmodel.build_check_view(
        snapshot=parsed["snapshot"], result=result, pile=pile,
        candidates=candidates, inputs_label=inputs_label(inputs_path),
        generated_at=generated_at,
    )
    return {"schema": SCHEMA, "snapshot": parsed["snapshot"],
            "result": result, "view": view}
