# -*- coding: utf-8 -*-
"""E01 候选：PHC 管桩命令行入口（待审，集成时对应 foundation/main/cli.py）。

三个应用入口（只消费已签发 service / atlas_catalog 的冻结结果，不重算承载力）：
- ``select``：选桩查询，支持完整配筋键、仅桩型（返回全部候选，不默认第一行）和列出全库；
- ``check``：单次验算，调用 ``foundation.main.service.check_load``，分节显示承载力与抗裂；
- ``curve``：N–M 候选包络曲线导出（JSON 全精度或点列 CSV），可写文件。

兼容：argv 首项不是子命令时，沿用旧版 ``foundation.main.cli`` 的图集复现入口
（位置参数配筋键 + ``--curve`` / ``--n-kn`` / ``--process`` / ``--steps``）。

退出码：
- 0：命令成功且结果满足——select 全部查询 status=OK（列表模式只要桩库装载成功）；
     check status=OK 且 conclusion=PASS；curve status=OK 且（如指定 --out）写出成功；
- 1：结果未求解或未整体通过——select 存在非 OK 项；check status!=OK、conclusion=FAIL
     或 UNDETERMINED（含缺标准组合、超域、未验）；curve status!=OK；
- 2：命令行参数错误、文件不可读/不可写、桩库装载阻断，或输出文件已存在且未显式
     ``--overwrite``（默认拒绝静默覆盖）。

输出文件一律 UTF-8；默认用独占创建（open 'x'）拒绝覆盖，显式 ``--overwrite`` 才覆盖。

Python 3.12+，UTF-8，仅标准库。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from foundation.core.checks import CalculationOptions, LoadCase
from foundation.core.interaction import PROCESSES
from foundation.core.models import METHOD

try:  # 正式集成到 foundation/main/cli.py 时走包内相对导入
    from . import report
    from .atlas_catalog import CatalogError, load_catalog as load_strict_catalog, select_pile
    from .catalog import load_catalog as load_simple_catalog
    from .service import capacity_at_n, check_load, interaction_curve, solve_many
except ImportError:  # 作为 incoming/E01 候选模块独立运行
    import report  # type: ignore[no-redef]
    from foundation.main.atlas_catalog import (  # type: ignore[no-redef]
        CatalogError, load_catalog as load_strict_catalog, select_pile,
    )
    from foundation.main.catalog import load_catalog as load_simple_catalog  # type: ignore[no-redef]
    from foundation.main.service import (  # type: ignore[no-redef]
        capacity_at_n, check_load, interaction_curve, solve_many,
    )

__all__ = ["main", "write_text_output", "OutputExistsError"]

OVERWRITE_HINT = "（如确需覆盖请显式加 --overwrite）"

# check 子命令的工况门槛默认全部留空：缺少的字段由 service 返回 UNVERIFIED 与 missing，
# 命令行不得替用户静默填入一阶、eta=1、不计压屈等假定。


class OutputExistsError(FileExistsError):
    """目标输出文件已存在且未显式允许覆盖。"""


def write_text_output(path: Path, text: str, *, overwrite: bool = False) -> None:
    """UTF-8 写出文本文件；默认独占创建，拒绝静默覆盖已有文件。

    - 父目录不存在时创建；
    - 目标已存在且 overwrite=False -> 抛 OutputExistsError（不修改原文件）；
    - 其他 IO 错误按 OSError 抛出，不吞。
    """
    target = Path(path)
    if target.exists() and not overwrite:
        raise OutputExistsError(f"输出文件已存在，拒绝覆盖：{target}{OVERWRITE_HINT}")
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if overwrite else "x"
    try:
        with target.open(mode, encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError as exc:
        raise OutputExistsError(f"输出文件已存在，拒绝覆盖：{target}{OVERWRITE_HINT}") from exc


def _guard_output_path(out: Path, inputs: Path) -> None:
    """拒绝把输出写到输入桩库同一路径（即使给了 --overwrite）。"""
    try:
        same = Path(out).resolve() == Path(inputs).resolve()
    except OSError:
        same = False
    if same:
        raise OutputExistsError(f"输出路径与输入桩库相同，拒绝写入：{out}")


def _default_inputs() -> Path:
    """定位主项目内 foundation/data/inputs/full_phc.json（集成前后均可用）。"""
    here = Path(__file__).resolve()
    for base in here.parents:
        candidate = base / "foundation" / "data" / "inputs" / "full_phc.json"
        if candidate.is_file():
            return candidate
    return here.parents[1] / "data" / "inputs" / "full_phc.json"


def _bool_flag(text: str) -> bool:
    value = text.strip().lower()
    if value in ("false", "0", "no"):
        return False
    if value in ("true", "1", "yes"):
        return True
    raise argparse.ArgumentTypeError("须为 true 或 false")


def _pile_for_display(inputs: Path, key: str) -> Any | None:
    """仅用于报告显示：读取桩库中的几何/配筋字段；失败返回 None，不改变结果状态。"""
    try:
        _material, piles = load_simple_catalog(inputs)
    except (OSError, ValueError):  # MissingBasis 是 ValueError 子类
        return None
    return piles.get(key)


def _candidate_items(inputs: Path, query: str) -> list[dict[str, Any]] | None:
    """仅用于显示：按桩型筛出同名多配筋候选（与 select 同一规则），不改变 service 结果。

    service.check_load 对 ``PHC400AB95`` 返回的 candidates 为整库键列表；在 69 键全库下
    会混入其他桩型，因此界面只把与查询同桩型的候选展示出来，status/conclusion 原样转述。
    """
    try:
        catalog = load_strict_catalog(inputs)
    except (OSError, ValueError):  # CatalogError 是 ValueError 子类
        return None
    selection = select_pile(catalog, query)
    if selection.status != "AMBIGUOUS":
        return None
    return [
        {"key": key, "pile": report.pile_fields(catalog.piles[key]) if key in catalog.piles else None}
        for key in selection.candidates
    ]


def _parse_case(values: Sequence[float] | None, flag: str) -> LoadCase | None:
    if values is None:
        return None
    if len(values) != 2:
        raise ValueError(f"{flag} 需要两个数：轴力 N(kN) 弯矩 M(kN·m)")
    return LoadCase(float(values[0]), float(values[1]))


def _resolve_inputs(value: Path | None) -> Path:
    return value if value is not None else _default_inputs()


def _selection_item(selection: Any, catalog: Any) -> dict[str, Any]:
    candidates = []
    for key in selection.candidates:
        pile = catalog.piles.get(key)
        candidates.append({"key": key,
                           "pile": report.pile_fields(pile) if pile is not None else None})
    return {
        "seq": selection.seq,
        "query": selection.query,
        "status": selection.status,
        "key": selection.key,
        "pile": report.pile_fields(selection.pile) if selection.pile is not None else None,
        "candidates": candidates,
        "reason": selection.reason,
    }


def _run_select(args: argparse.Namespace) -> int:
    inputs = _resolve_inputs(args.inputs)
    try:
        catalog = load_strict_catalog(inputs)
    except OSError as exc:
        print(f"文件错误：{exc}", file=sys.stderr)
        return 2
    except CatalogError as exc:
        print(f"桩库装载失败 [{exc.status}] {exc.message}", file=sys.stderr)
        return 2
    items: list[dict[str, Any]] = []
    all_ok = True
    if args.queries:
        for index, query in enumerate(args.queries, 1):
            selection = select_pile(catalog, query, seq=index)
            items.append(_selection_item(selection, catalog))
            if selection.status != "OK":
                all_ok = False
    else:
        ordered = tuple(catalog.declared) or tuple(list(catalog.piles) + list(catalog.rejected))
        for index, key in enumerate(ordered, 1):
            if key in catalog.piles:
                items.append({"seq": index, "query": "", "status": "OK", "key": key,
                              "pile": report.pile_fields(catalog.piles[key]),
                              "candidates": [], "reason": ""})
            else:
                issue = catalog.rejected.get(key)
                items.append({"seq": index, "query": "", "key": key,
                              "status": issue.status if issue is not None else "INVALID_INPUT",
                              "pile": None, "candidates": [],
                              "reason": issue.reason if issue is not None else "被拒绝的配筋键"})
    if args.json:
        sys.stdout.write(json.dumps(items, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    else:
        sys.stdout.write(report.select_report(
            items, inputs_path=str(inputs), method=METHOD,
            total_piles=len(catalog.piles), rejected_count=len(catalog.rejected)))
    return 0 if all_ok else 1


def _run_check(args: argparse.Namespace) -> int:
    inputs = _resolve_inputs(args.inputs)
    try:
        design = _parse_case(args.design, "--design")
        standard = _parse_case(args.standard, "--standard")
        quasi_permanent = _parse_case(args.quasi_permanent, "--quasi-permanent")
    except ValueError as exc:
        print(f"参数错误：{exc}", file=sys.stderr)
        return 2
    options = CalculationOptions(
        process=args.process, mode="atlas", environment=args.environment,
        section_region=args.section_region, needs_buckling=args.needs_buckling,
        eta=args.eta, eta_source=args.eta_source, moment_basis=args.moment_basis)
    try:
        result = check_load(inputs, args.key, options, design=design, standard=standard,
                            quasi_permanent=quasi_permanent)
    except OSError as exc:
        print(f"文件错误：{exc}", file=sys.stderr)
        return 2
    key = result.get("key") or args.key
    pile = _pile_for_display(inputs, key)
    candidates = None
    if result.get("status") == "AMBIGUOUS":
        candidates = _candidate_items(inputs, args.key)
    text = report.check_report(result, pile=pile, options=options, design=design,
                               standard=standard, quasi_permanent=quasi_permanent,
                               inputs_path=str(inputs), candidates=candidates)
    if args.out is not None:
        try:
            _guard_output_path(args.out, inputs)
            write_text_output(args.out, text, overwrite=args.overwrite)
        except OSError as exc:
            print(f"输出错误：{exc}", file=sys.stderr)
            return 2
    sys.stdout.write(text)
    passed = result.get("status") == "OK" and result.get("conclusion") == "PASS"
    return 0 if passed else 1


def _run_curve(args: argparse.Namespace) -> int:
    inputs = _resolve_inputs(args.inputs)
    steps = 64 if args.steps is None else args.steps
    try:
        result = interaction_curve(inputs, args.key, args.process, steps)
    except OSError as exc:
        print(f"文件错误：{exc}", file=sys.stderr)
        return 2
    fmt = args.format
    if fmt is None:
        fmt = "csv" if args.out is not None and args.out.suffix.lower() == ".csv" else "json"
    candidates = None
    if result.get("status") == "AMBIGUOUS":
        candidates = _candidate_items(inputs, args.key)
    if result.get("status") != "OK":
        sys.stdout.write(report.curve_summary(
            result, pile=None, process=args.process, steps=steps,
            inputs_path=str(inputs), candidates=candidates))
        return 1
    pile = _pile_for_display(inputs, result.get("key") or args.key)
    exported = report.curve_csv(result) if fmt == "csv" else report.curve_json(result)
    if args.out is not None:
        # 先完整生成摘要再写文件：渲染失败时不留下半成品输出。
        summary = report.curve_summary(
            result, pile=pile, process=args.process, steps=steps, inputs_path=str(inputs))
        try:
            _guard_output_path(args.out, inputs)
            write_text_output(args.out, exported, overwrite=args.overwrite)
        except OSError as exc:
            print(f"输出错误：{exc}", file=sys.stderr)
            return 2
        sys.stdout.write(summary)
        sys.stdout.write(f"已导出（{fmt}）：{args.out}\n")
        return 0
    sys.stdout.write(exported)
    if not exported.endswith("\n"):
        sys.stdout.write("\n")
    return 0


def _add_inputs_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--inputs", type=Path, default=None,
        help="桩库 JSON（PHC-G1.1 结构）；默认 foundation/data/inputs/full_phc.json")


def _build_top_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="foundation.main.cli",
        description=("PHC 管桩图集复现命令行（仅 23G409 图集工况，不得作为工程设计或施工合格依据）。"
                     "子命令：select 选桩查询、check 单次验算、curve 曲线导出；"
                     "首项不是子命令时沿用旧版直接键入口。"),
        epilog=("示例：python -B -m foundation.main.cli select PHC400AB95 ；"
                "python -B -m foundation.main.cli check PHC400AB95/7x10.7 --process hammer "
                "--environment 二b --section-region pile_body --needs-buckling false "
                "--eta 1.0 --eta-source 示例 --moment-basis first_order_untreated "
                "--design 800 100 --standard -300 60 ；"
                "python -B -m foundation.main.cli curve PHC400AB95/7x10.7 "
                "--process hammer --steps 8 --out 曲线.json"))
    sub = parser.add_subparsers(dest="command", metavar="{select,check,curve}")

    select_parser = sub.add_parser(
        "select", help="选桩查询：完整配筋键、仅桩型（列全部候选）或不给查询列出全库")
    select_parser.add_argument("queries", nargs="*", metavar="QUERY",
                               help="完整键（如 PHC400AB95/7x10.7）或仅桩型（如 PHC400AB95）")
    select_parser.add_argument("--json", action="store_true", help="输出 JSON 列表而非文本")
    _add_inputs_option(select_parser)
    select_parser.set_defaults(handler=_run_select)

    check_parser = sub.add_parser(
        "check", help="单次验算：调用 service.check_load，分节显示承载力与抗裂")
    check_parser.add_argument("key", metavar="KEY", help="完整配筋键（不接受仅桩型）")
    check_parser.add_argument("--process", required=True, choices=PROCESSES,
                              help="工艺：hammer 锤击、side_press 抱压、top_press 顶压")
    check_parser.add_argument("--environment", default=None,
                              help="环境类别：二a/二b/三类/三a/三b/中腐蚀/强腐蚀；缺失不猜控制等级")
    check_parser.add_argument("--section-region", default=None,
                              help="截面区域；本版仅支持 pile_body（充分传力桩身）")
    check_parser.add_argument("--needs-buckling", type=_bool_flag, default=None,
                              help="是否需要压屈验算（true/false）；本版只接受 false，不填则该子项 UNVERIFIED")
    check_parser.add_argument("--eta", type=float, default=None,
                              help="偏心距增大系数；本版只接受 1.0，不填则该子项 UNVERIFIED")
    check_parser.add_argument("--eta-source", default=None,
                              help="eta 取值来源说明；必填字符串，不填则 UNVERIFIED")
    check_parser.add_argument("--moment-basis", default=None,
                              help="弯矩基准；本版只接受 first_order_untreated，不填则 UNVERIFIED")
    check_parser.add_argument("--design", nargs=2, type=float, metavar=("N_KN", "M_KNM"),
                              default=None, help="设计组合：轴力 kN（压正拉负）与弯矩 kN·m")
    check_parser.add_argument("--standard", nargs=2, type=float, metavar=("N_KN", "M_KNM"),
                              default=None, help="标准组合：轴力 kN 与弯矩 kN·m")
    check_parser.add_argument("--quasi-permanent", nargs=2, type=float,
                              metavar=("N_KN", "M_KNM"), default=None,
                              help="准永久组合：轴力 kN 与弯矩 kN·m（二a 附加检查需要）")
    check_parser.add_argument("--out", type=Path, default=None,
                              help="同时把报告文本写入文件（默认拒绝覆盖已存在文件）")
    check_parser.add_argument("--overwrite", action="store_true",
                              help="允许覆盖已存在的 --out 文件（默认拒绝）")
    _add_inputs_option(check_parser)
    check_parser.set_defaults(handler=_run_check)

    curve_parser = sub.add_parser(
        "curve", help="曲线导出：service.interaction_curve 候选点列，可导出 JSON 或 CSV")
    curve_parser.add_argument("key", metavar="KEY", help="完整配筋键（不接受仅桩型）")
    curve_parser.add_argument("--process", required=True, choices=PROCESSES,
                              help="工艺：hammer 锤击、side_press 抱压、top_press 顶压")
    curve_parser.add_argument("--steps", type=int, default=None,
                              help="每段等分数（2 至 10000，默认 64）")
    curve_parser.add_argument("--out", type=Path, default=None,
                              help="导出文件路径；省略时把完整导出内容写到标准输出")
    curve_parser.add_argument("--format", choices=("json", "csv"), default=None,
                              help="导出格式；省略时 .csv 后缀用 CSV，其余用 JSON")
    curve_parser.add_argument("--overwrite", action="store_true",
                              help="允许覆盖已存在的 --out 文件（默认拒绝）")
    _add_inputs_option(curve_parser)
    curve_parser.set_defaults(handler=_run_curve)
    return parser


def _legacy_main(argv: Sequence[str]) -> int:
    """旧版图集复现入口（位置参数配筋键，输出 JSON），行为与原 cli.py 一致。"""
    parser = argparse.ArgumentParser(description="PHC-G1.1 图集复现，禁止用于工程合格判定（旧入口）")
    parser.add_argument("keys", nargs="+", help="完整配筋键，可连续输入多个")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--curve", action="store_true", help="输出 G3 待核候选曲线")
    mode.add_argument("--n-kn", type=float, help="指定轴力 kN，受压为正")
    parser.add_argument("--process", choices=PROCESSES, help="曲线和指定轴力必须明确工艺")
    parser.add_argument("--steps", type=int, help="曲线每段等分数，默认 64")
    parser.add_argument("--inputs", type=Path, default=Path(__file__).resolve().parents[1]
                        / "data" / "inputs" / "inputs.json")
    args = parser.parse_args(list(argv))
    try:
        if (args.curve or args.n_kn is not None) != bool(args.process):
            parser.error("--curve 或 --n-kn 必须与 --process 配套使用")
        if args.steps is not None and not args.curve:
            parser.error("--steps 只用于 --curve")
        if args.curve:
            steps = 64 if args.steps is None else args.steps
            results = [interaction_curve(args.inputs, k, args.process, steps) for k in args.keys]
        elif args.n_kn is not None:
            results = [capacity_at_n(args.inputs, k, args.process, args.n_kn) for k in args.keys]
        else:
            results = solve_many(args.inputs, args.keys)
    except OSError as exc:
        parser.error(str(exc))
    sys.stdout.write(json.dumps(results, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    return int(any(item["status"] != "OK" for item in results))


def main(argv: Sequence[str] | None = None) -> int:
    """命令行主入口；返回退出码（0/1/2），参数错误由 argparse 以退出码 2 结束。"""
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] in ("-h", "--help"):
        _build_top_parser().parse_args(args_list)  # 打印帮助并以 0 退出
    if args_list and args_list[0] in ("select", "check", "curve"):
        namespace = _build_top_parser().parse_args(args_list)
        return int(namespace.handler(namespace))
    return _legacy_main(args_list)


if __name__ == "__main__":
    raise SystemExit(main())