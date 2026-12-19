# -*- coding: utf-8 -*-
"""D03 候选：PHC 桩库批量选桩、求解、参考比较与分组统计。

候选实现，待主审审核；不进入生产模块搜索路径，不修改生产代码。

阶段分离：
1. ``solve_batch``：只加载桩库（catalog.py）并逐条选桩、求解，完全不接触参考表；
2. ``compare_batch``：仅对求解成功的记录读取参考 CSV（委托已签发
   ``foundation.validation.compare.compare_one``），不改写求解结果；
3. ``summarize``：按桩型、配筋变体、指标、状态分组，并核对总数守恒。

失败保留：
- 选桩/装载/求解失败的请求保留在结果中，其九项指标格全部继承该失败状态；
- 因此指标格总数始终等于 请求数 × 9，失败数量不会从分母消失；
- 求解器返回结构违约（缺指标、非有限值、key 不一致）直接抛异常，不吞。

退出码（CLI）：
- 0：全部请求选桩、求解 OK，且九项指标均完成比对（MATCH 或 DIFFERENCE），守恒成立；
- 1：存在逐项失败、缺参考/单位异常/UNCERTAIN，或守恒失败；
- 2：命令行或输入/参考文件不可读等文件级错误。

Python 3.12+，UTF-8，仅标准库。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

try:
    from . import catalog as cat
except ImportError:  # 作为同目录脚本/模块运行
    import catalog as cat

_COMPARE_PRIORITY: tuple[str, ...] = (
    cat.ST_MISSING_UNIT, cat.ST_UNIT_MISMATCH, "UNCERTAIN", "DIFFERENCE",
    "NO_REFERENCE", "MATCH",
)
_COMPARE_REASON: dict[str, str] = {
    "MATCH": "",
    "DIFFERENCE": "显示值不一致（计算减参考，按 Q14 显示精度）",
    "NO_REFERENCE": "无参考文件、参考表无该键或未提供参考",
    "UNCERTAIN": "参考值非有限、缺列、格式非法、重复键/重复列或计算值非法",
}
_COMPLETED_METRIC_STATUSES = ("MATCH", "DIFFERENCE")

Solver = Callable[[Path, str], Mapping[str, Any]]


@dataclass(frozen=True)
class BatchItem:
    """一条请求的完整记录；失败项同样保留，不回填零值或空横线。"""

    seq: int
    query: str
    key: str
    pile_type: str
    variant: str
    status: str
    stage: str
    reason: str
    solve_status: str
    method: str
    warnings: tuple[str, ...]
    compare_status: str
    metrics: Mapping[str, Mapping[str, Any]]

    def as_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq, "query": self.query, "key": self.key,
            "pile_type": self.pile_type, "variant": self.variant,
            "status": self.status, "stage": self.stage, "reason": self.reason,
            "solve_status": self.solve_status, "method": self.method,
            "warnings": list(self.warnings), "compare_status": self.compare_status,
            "metrics": {name: dict(cell) for name, cell in self.metrics.items()},
        }


@dataclass(frozen=True)
class BatchReport:
    items: tuple[BatchItem, ...]
    summary: Mapping[str, Any]
    exit_code: int

    def as_dict(self) -> dict[str, Any]:
        data = dict(self.summary)
        data["items"] = [item.as_dict() for item in self.items]
        data["exit_code"] = self.exit_code
        return data


def _blank_metric(status: str, reason: str) -> dict[str, Any]:
    return {"computed": None, "reference": None, "delta": None,
            "display_delta": None, "status": status, "reason": reason}


def _blank_metrics(status: str, reason: str) -> dict[str, dict[str, Any]]:
    return {name: _blank_metric(status, reason) for name in cat.METRICS}


def _query_parts(query: Any) -> tuple[str, str, str]:
    """返回 (规范 key 或空串, 桩型, 配筋变体)。"""
    if not isinstance(query, str):
        return "", "", ""
    parsed = cat.parse_key(query.strip())
    if parsed is not None:
        return parsed.key, parsed.pile_type, parsed.variant
    pile_type, variant = cat.split_query(query.strip())
    return "", pile_type, variant


def _default_solver() -> Solver:
    root = Path(__file__).resolve().parents[3]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from foundation.main.service import solve_one
    return solve_one


def _solver_result(result: Any, expected_key: str
                   ) -> tuple[str, str, dict[str, float], tuple[str, ...], str]:
    """严格检查求解器返回；结构违约抛 TypeError/ValueError，不吞异常。"""
    if not isinstance(result, Mapping):
        raise TypeError("求解器必须返回映射（dict）")
    if result.get("key") != expected_key:
        raise ValueError(f"求解结果 key={result.get('key')!r} 与请求 {expected_key!r} 不一致")
    status = result.get("status")
    if not isinstance(status, str) or not status:
        raise ValueError("求解结果缺少非空 status")
    warnings_raw = result.get("warnings", ())
    if warnings_raw is None:
        warnings_raw = ()
    if isinstance(warnings_raw, (str, bytes)) or not isinstance(warnings_raw, Iterable):
        raise ValueError("求解结果 warnings 须为字符串序列")
    warnings = tuple(str(w) for w in warnings_raw)
    method = result.get("method", cat.METHOD)
    if not isinstance(method, str) or not method:
        raise ValueError("求解结果 method 须为非空字符串")
    reason = result.get("reason", "")
    if reason is None:
        reason = ""
    if not isinstance(reason, str):
        raise ValueError("求解结果 reason 须为字符串")
    values_raw = result.get("values", {})
    if status != cat.ST_OK:
        return status, reason, {}, warnings, method
    if not isinstance(values_raw, Mapping):
        raise ValueError("求解结果 values 须为映射")
    values: dict[str, float] = {}
    for name in cat.METRICS:
        if name not in values_raw:
            raise ValueError(f"求解结果 status=OK 但缺少指标 {name}")
        value = values_raw[name]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"求解结果指标 {name} 须为有限实数")
        values[name] = float(value)
    return status, reason, values, warnings, method


def _load_failure_item(seq: int, query: str, status: str, reason: str) -> BatchItem:
    key, pile_type, variant = _query_parts(query)
    return BatchItem(seq=seq, query=query, key=key or query, pile_type=pile_type,
                     variant=variant, status=status, stage="load", reason=reason,
                     solve_status=status, method=cat.METHOD, warnings=(),
                     compare_status="", metrics=_blank_metrics(status, reason))


def _selection_failure_item(selection: cat.Selection) -> BatchItem:
    return BatchItem(seq=selection.seq, query=selection.query,
                     key=selection.key or selection.query,
                     pile_type=selection.pile_type, variant=selection.variant,
                     status=selection.status, stage="select", reason=selection.reason,
                     solve_status=selection.status, method=cat.METHOD, warnings=(),
                     compare_status="", metrics=_blank_metrics(selection.status, selection.reason))


def solve_batch(inputs_path: str | Path, queries: Sequence[str], *,
                solver: Solver | None = None,
                catalog: cat.Catalog | None = None) -> list[BatchItem]:
    """只装载桩库、选桩、求解；不读取参考表、不写文件。

    文件不存在抛 FileNotFoundError；装载/结构问题转为逐项失败状态保留；
    求解器自身抛出的意外异常原样上抛。
    """
    if isinstance(queries, (str, bytes)) or not isinstance(queries, Sequence):
        raise TypeError("queries 须为键字符串序列")
    requests = list(queries)
    path = Path(inputs_path)
    if catalog is None:
        try:
            catalog = cat.load_catalog(path)
        except cat.CatalogError as exc:
            return [_load_failure_item(index, query if isinstance(query, str) else str(query),
                                       exc.status, exc.message)
                    for index, query in enumerate(requests, 1)]
    solve = solver if solver is not None else _default_solver()
    items: list[BatchItem] = []
    for selection in cat.select_many(catalog, requests):
        if selection.status != cat.ST_OK:
            items.append(_selection_failure_item(selection))
            continue
        result = solve(path, selection.key)
        status, reason, values, warnings, method = _solver_result(result, selection.key)
        if status == cat.ST_OK:
            metrics = {name: {"computed": values[name], "reference": None, "delta": None,
                              "display_delta": None, "status": "PENDING",
                              "reason": "尚未与参考比较"}
                       for name in cat.METRICS}
            items.append(BatchItem(seq=selection.seq, query=selection.query, key=selection.key,
                                   pile_type=selection.pile_type, variant=selection.variant,
                                   status=cat.ST_OK, stage="", reason="",
                                   solve_status=status, method=method, warnings=warnings,
                                   compare_status="", metrics=metrics))
        else:
            detail = reason or f"求解状态 {status}"
            items.append(BatchItem(seq=selection.seq, query=selection.query, key=selection.key,
                                   pile_type=selection.pile_type, variant=selection.variant,
                                   status=status, stage="solve", reason=detail,
                                   solve_status=status, method=method, warnings=warnings,
                                   compare_status="", metrics=_blank_metrics(status, detail)))
    return items


def _compare_overall(statuses: Iterable[str]) -> str:
    seen = set(statuses)
    for status in _COMPARE_PRIORITY:
        if status in seen:
            return status
    return "UNCERTAIN"


def _reference_header_issues(reference_path: Path) -> dict[str, tuple[str, str]]:
    """检查参考表列名：缺单位后缀或单位不符时按指标保留问题。"""
    issues: dict[str, tuple[str, str]] = {}
    try:
        with reference_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)
    except (OSError, UnicodeError, csv.Error):
        return issues
    if not header:
        return issues
    for column in header:
        if column in cat.METRICS:
            continue
        status, expected = cat.classify_unknown_field(column, cat.METRICS)
        if status == cat.ST_MISSING_UNIT:
            issues.setdefault(expected, (cat.ST_MISSING_UNIT,
                                         f"参考表列名 {column} 缺单位后缀，应为 {expected}"))
        elif status == cat.ST_UNIT_MISMATCH:
            issues.setdefault(expected, (cat.ST_UNIT_MISMATCH,
                                         f"参考表列名 {column} 单位与 {expected} 不符"))
    return issues


def compare_batch(items: Sequence[BatchItem], reference_path: str | Path | None
                  ) -> list[BatchItem]:
    """对求解成功项与参考表比较（只读参考，不改写求解结果）。

    - ``reference_path is None``：全部指标标为 NO_REFERENCE；
    - 失败项原样保留，不参与比较；
    - 缺参考文件/无对应键 -> NO_REFERENCE；缺单位列 -> MISSING_UNIT。
    """
    ref = Path(reference_path) if reference_path is not None else None
    header_issues = _reference_header_issues(ref) if ref is not None else {}
    compare_one = None
    if ref is not None and any(item.status == cat.ST_OK for item in items):
        root = Path(__file__).resolve().parents[3]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from foundation.validation.compare import compare_one  # 延迟导入，保持求解阶段隔离
    out: list[BatchItem] = []
    for item in items:
        if item.status != cat.ST_OK:
            out.append(item)
            continue
        if ref is None:
            metrics = {name: _blank_metric("NO_REFERENCE", "未提供参考文件")
                       for name in cat.METRICS}
            out.append(replace(item, metrics=metrics, compare_status="NO_REFERENCE"))
            continue
        result = {"key": item.key, "status": "OK",
                  "values": {name: item.metrics[name]["computed"] for name in cat.METRICS}}
        report = compare_one(result, ref)
        metrics: dict[str, dict[str, Any]] = {}
        for name in cat.METRICS:
            cell = report["items"][name]
            status = cell["status"]
            reason = _COMPARE_REASON.get(status, "")
            if name in header_issues:
                status, reason = header_issues[name]
            metrics[name] = {
                "computed": item.metrics[name]["computed"],
                "reference": cell["reference"],
                "delta": cell["delta"],
                "display_delta": cell["display_delta"],
                "status": status,
                "reason": reason,
            }
        out.append(replace(item, metrics=metrics,
                           compare_status=_compare_overall(c["status"] for c in metrics.values())))
    return out


def summarize(items: Sequence[BatchItem]) -> dict[str, Any]:
    """按桩型、配筋变体、指标、状态分组并核对总数守恒。"""
    entries = list(items)
    item_groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    metric_groups: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for item in entries:
        if tuple(item.metrics) != cat.METRICS:
            raise ValueError(f"第 {item.seq} 项指标集合须为九项且顺序固定")
        key = (item.pile_type, item.variant, item.status)
        bucket = item_groups.setdefault(key, {
            "pile_type": item.pile_type, "variant": item.variant, "status": item.status,
            "count": 0, "seqs": []})
        bucket["count"] += 1
        bucket["seqs"].append(item.seq)
        for name in cat.METRICS:
            status = item.metrics[name]["status"]
            mkey = (item.pile_type, item.variant, name, status)
            mbucket = metric_groups.setdefault(mkey, {
                "pile_type": item.pile_type, "variant": item.variant, "metric": name,
                "status": status, "count": 0, "seqs": []})
            mbucket["count"] += 1
            mbucket["seqs"].append(item.seq)

    item_rows = [item_groups[key] for key in sorted(item_groups)]
    metric_rows = [metric_groups[key] for key in sorted(metric_groups)]
    expected_cells = len(entries) * len(cat.METRICS)
    actual_cells = sum(row["count"] for row in metric_rows)
    item_total = sum(row["count"] for row in item_rows)
    ok_count = sum(1 for item in entries if item.status == cat.ST_OK)
    failed_count = len(entries) - ok_count
    item_status_counts: dict[str, int] = {}
    metric_status_counts: dict[str, int] = {}
    for item in entries:
        item_status_counts[item.status] = item_status_counts.get(item.status, 0) + 1
        for name in cat.METRICS:
            status = item.metrics[name]["status"]
            metric_status_counts[status] = metric_status_counts.get(status, 0) + 1
    conservation = {
        "requests": len(entries),
        "item_groups_total": item_total,
        "item_ok": ok_count,
        "item_failed": failed_count,
        "item_counts_conserved": item_total == len(entries) == ok_count + failed_count,
        "metric_cells_expected": expected_cells,
        "metric_groups_total": actual_cells,
        "metric_counts_conserved": expected_cells == actual_cells,
    }
    conservation["ok"] = (conservation["item_counts_conserved"]
                          and conservation["metric_counts_conserved"])
    return {
        "requests_total": len(entries),
        "item_ok": ok_count,
        "item_failed": failed_count,
        "item_status_counts": dict(sorted(item_status_counts.items())),
        "metric_status_counts": dict(sorted(metric_status_counts.items())),
        "item_groups": item_rows,
        "metric_groups": metric_rows,
        "conservation": conservation,
    }


def batch_exit_code(items: Sequence[BatchItem], conservation: Mapping[str, Any]) -> int:
    """0=全部完成比对且守恒；1=存在失败/未完成比对/守恒失败。"""
    if not conservation.get("ok"):
        return 1
    for item in items:
        if item.status != cat.ST_OK:
            return 1
        if len(item.metrics) != len(cat.METRICS):
            return 1
        for name in cat.METRICS:
            if item.metrics[name]["status"] not in _COMPLETED_METRIC_STATUSES:
                return 1
    return 0


def run_batch(inputs_path: str | Path, queries: Sequence[str],
              reference_path: str | Path | None = None, *,
              solver: Solver | None = None) -> BatchReport:
    """组合三阶段，返回不可变报告（含逐项记录、分组统计与退出码）。"""
    items = solve_batch(inputs_path, queries, solver=solver)
    items = compare_batch(items, reference_path)
    summary = summarize(items)
    code = batch_exit_code(items, summary["conservation"])
    return BatchReport(items=tuple(items), summary=summary, exit_code=code)


def _write_outputs(report: BatchReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(
        json.dumps(report.as_dict(), ensure_ascii=False, allow_nan=False, indent=2),
        encoding="utf-8")
    with (out_dir / "items.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["seq", "query", "key", "pile_type", "variant", "status", "stage",
                         "solve_status", "compare_status", "reason"])
        for item in report.items:
            writer.writerow([item.seq, item.query, item.key, item.pile_type, item.variant,
                             item.status, item.stage, item.solve_status,
                             item.compare_status, item.reason])
    with (out_dir / "metric_groups.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["pile_type", "variant", "metric", "status", "count", "seqs"])
        for row in report.summary["metric_groups"]:
            writer.writerow([row["pile_type"], row["variant"], row["metric"], row["status"],
                             row["count"], ";".join(map(str, row["seqs"]))])


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(
        description="D03 候选：PHC 桩库批量选桩、求解与参考比较（待审，不用于工程判定）")
    parser.add_argument("keys", nargs="+", help="请求键；仅桩型返回 AMBIGUOUS")
    parser.add_argument("--inputs", type=Path,
                        default=root / "foundation" / "协作" / "签发" / "G1" / "inputs.json",
                        help="桩库 JSON（PHC-G1.1 结构）")
    parser.add_argument("--reference", type=Path, default=None,
                        help="参考 CSV；省略时全部指标标为 NO_REFERENCE")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="输出目录；省略时只打印 JSON 到标准输出")
    args = parser.parse_args(argv)
    try:
        report = run_batch(args.inputs, args.keys, args.reference)
    except OSError as exc:
        print(f"文件错误：{exc}", file=sys.stderr)
        return 2
    if args.out_dir is not None:
        _write_outputs(report, args.out_dir)
    print(json.dumps(report.as_dict(), ensure_ascii=False, allow_nan=False, indent=2))
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())