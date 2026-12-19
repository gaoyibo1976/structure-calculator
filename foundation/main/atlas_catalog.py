# -*- coding: utf-8 -*-
"""PHC 桩库严格装载与按变体选桩（PHC-G1.1 结构，D03 集成正式模块）。

由 D03 候选经主审复核后提升；修正公称直径规范化、bar_area 与公称面积核对。

边界：
- 只做结构、类型、单位、几何和唯一性校验，以及“桩型 + 配筋变体”选桩；
- 不求解、不读参考表、不写文件、不联网，无全局可变状态；
- 不签发新桩型：某键能否求解仍由主审签发的生产接口决定；
- 所有校验失败项写入 Issue 保留，不静默丢弃、不默认取第一行；
- 字段名必须带单位后缀（如 mr_knm、fc_mpa、d_mm）；G1 字典约定无量纲的
  字段（alpha_1、gamma_cr 等）不带后缀；缺单位后缀单独报 MISSING_UNIT，
  单位不符报 UNIT_MISMATCH，与完全未知字段区分。

Python 3.12+，UTF-8，仅标准库。
"""
from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import asdict, dataclass, fields
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from foundation.core.models import NOMINAL_BAR_AREA_MM2

SCHEMA = "PHC-G1.1"
MODE = "atlas"
METHOD = "PHC-23G409-R1"
PROCESSES: tuple[str, ...] = ("hammer", "side_press", "top_press")

ST_OK = "OK"
ST_INVALID = "INVALID_INPUT"
ST_AMBIGUOUS = "AMBIGUOUS"
ST_DUPLICATE = "DUPLICATE"
ST_MISSING_UNIT = "MISSING_UNIT"
ST_UNIT_MISMATCH = "UNIT_MISMATCH"
ST_UNKNOWN_FIELD = "UNKNOWN_FIELD"
ST_MISSING_FIELD = "MISSING_FIELD"
ST_UNVERIFIED = "UNVERIFIED"

# 九项可对比指标（字段名含单位）与两项仅存档字段，见 PHC-G1.1 数据字典。
METRICS: tuple[str, ...] = (
    "sigma_pc_mpa", "mr_knm", "mcr1_knm", "mcr2_knm", "nt_kn",
    "ncr1_kn", "ncr2_kn", "nr_side_hammer_kn", "nr_top_kn",
)
ARCHIVE_FIELDS: tuple[str, ...] = ("vr_kn", "lift_limit_m")

# 字段后缀 -> 单位文本；长后缀在前，避免 _mm 抢先匹配 _mm2。
UNIT_SUFFIXES: tuple[tuple[str, str], ...] = (
    ("_mm2", "mm²"), ("_mpa", "MPa"), ("_knm", "kN·m"),
    ("_mm", "mm"), ("_kn", "kN"), ("_m", "m"),
)

_KEY_RE = re.compile(r"^([A-Z]+)(\d+)([A-Z]+)(\d+)/(\d+)x(\d+(?:\.\d+)?)$")
_DIAM_RE = re.compile(r"^\d+(?:\.\d+)?$")
_TEXT_RE = re.compile(r"^[A-Z]+$")

# 多个问题并存时用于选出代表状态（靠前优先）。
_STATUS_PRIORITY: tuple[str, ...] = (
    ST_DUPLICATE, ST_MISSING_UNIT, ST_UNIT_MISMATCH, ST_UNKNOWN_FIELD,
    ST_MISSING_FIELD, ST_INVALID,
)


@dataclass(frozen=True)
class Issue:
    """一个保留的校验/选桩问题；不丢弃任何失败项。"""

    status: str
    reason: str
    stage: str = "load"
    pile_type: str = ""
    variant: str = ""
    key: str = ""
    field: str = ""
    seq: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class CatalogError(ValueError):
    """装载期阻断错误；保留全部问题明细，不吞异常信息。"""

    def __init__(self, status: str, message: str, issues: Sequence[Issue] = ()):
        super().__init__(message)
        self.status = status
        self.message = message
        self.issues = tuple(issues)


class _DuplicateJsonKey(ValueError):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for key, value in pairs:
        if key in data:
            raise _DuplicateJsonKey(key)
        data[key] = value
    return data


def _reject_constant(token: str) -> Any:
    raise ValueError(f"非法 JSON 常量 {token}")


def split_unit(field_name: str) -> tuple[str, str | None]:
    """返回 (去掉单位后缀的基名, 单位文本或 None)。"""
    for suffix, unit in UNIT_SUFFIXES:
        if field_name.endswith(suffix) and len(field_name) > len(suffix):
            return field_name[: -len(suffix)], unit
    return field_name, None


def classify_unknown_field(name: str, expected_names: Iterable[str]) -> tuple[str, str]:
    """把不属于 expected_names 的字段名归类。

    返回 ``(status, 对应期望字段名或空串)``：
    - 与某期望字段同基名但缺单位后缀 -> ``("MISSING_UNIT", 期望字段)``
    - 与某期望字段同基名但单位/后缀不符 -> ``("UNIT_MISMATCH", 期望字段)``
    - 其余 -> ``("UNKNOWN_FIELD", "")``
    """
    expected = tuple(expected_names)
    if name in expected:
        return ST_OK, name
    base, unit = split_unit(name)
    for exp in expected:
        ebase, eunit = split_unit(exp)
        if eunit is None:
            continue
        if unit is None:
            if name == ebase:
                return ST_MISSING_UNIT, exp
            if name.startswith(ebase + "_") and len(name) > len(ebase) + 1:
                return ST_UNIT_MISMATCH, exp
        elif base == ebase and unit != eunit:
            return ST_UNIT_MISMATCH, exp
    return ST_UNKNOWN_FIELD, ""


def _pick_status(statuses: Iterable[str]) -> str:
    seen = set(statuses)
    for status in _STATUS_PRIORITY:
        if status in seen:
            return status
    return ST_INVALID


def _unknown_issue(name: str, expected_names: Iterable[str], scope: str,
                   index: int | None = None) -> Issue:
    status, expected = classify_unknown_field(name, expected_names)
    where = f"第 {index} 条配筋记录" if index is not None else scope
    if status == ST_MISSING_UNIT:
        reason = f"{where}字段 {name} 缺单位后缀，应为 {expected}"
    elif status == ST_UNIT_MISMATCH:
        reason = f"{where}字段 {name} 单位不符，应为 {expected}"
    else:
        reason = f"{where}出现未知字段 {name}"
        status = ST_UNKNOWN_FIELD
    return Issue(status=status, reason=reason, stage="load", field=name)


@dataclass(frozen=True)
class ParsedKey:
    """规范键 PHC400AB95/7x10.7 的解析结果。"""

    series: str
    d_mm: int
    kind: str
    t_mm: int
    bars: int
    diam_text: str

    @property
    def pile_type(self) -> str:
        return f"{self.series}{self.d_mm}{self.kind}{self.t_mm}"

    @property
    def variant(self) -> str:
        return f"{self.bars}x{self.diam_text}"

    @property
    def key(self) -> str:
        return f"{self.pile_type}/{self.variant}"


def parse_key(key: str) -> ParsedKey | None:
    """严格解析完整配筋键；非法返回 None（不猜测、不补零）。"""
    if not isinstance(key, str):
        return None
    match = _KEY_RE.fullmatch(key)
    if match is None:
        return None
    series, d_text, kind, t_text, bars_text, diam_text = match.groups()
    if any(text != str(int(text)) for text in (d_text, t_text, bars_text)):
        return None
    try:
        canonical = (str(Decimal(diam_text)) == diam_text
                     and diam_text in NOMINAL_BAR_AREA_MM2)
    except InvalidOperation:
        return None
    if not canonical:
        return None
    return ParsedKey(series, int(d_text), kind, int(t_text), int(bars_text), diam_text)


def make_key(series: str, d_mm: float, kind: str, t_mm: float,
             bars: int, diam_mm: str) -> str:
    """由字段生成规范键文本（与 PileSpec.key 口径一致）。"""
    return f"{series}{d_mm:g}{kind}{t_mm:g}/{bars}x{diam_mm}"


def split_query(query: str) -> tuple[str, str]:
    """从任意查询串提取 (桩型, 配筋变体)；无法解析的部分保留原文。"""
    parsed = parse_key(query)
    if parsed is not None:
        return parsed.pile_type, parsed.variant
    if "/" in query:
        head, _, tail = query.partition("/")
        return head, tail
    return query, ""


@dataclass(frozen=True)
class Selection:
    """一次选桩请求的结果；失败也保留请求与原因。"""

    seq: int
    query: str
    status: str
    key: str = ""
    pile: Any | None = None  # 成功时为 foundation.core.models.PileSpec
    pile_type: str = ""
    variant: str = ""
    candidates: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class Catalog:
    """已装载桩库：valid 集合与 rejected 问题集分开保留。"""

    material: Any                 # foundation.core.models.Material
    piles: Mapping[str, Any]      # key -> PileSpec（仅有效记录，保持输入顺序）
    rejected: Mapping[str, Issue] # key -> 该键被拒绝的主要原因
    issues: tuple[Issue, ...]     # 全部记录级问题
    processes: tuple[str, ...]
    declared: tuple[str, ...] = ()  # 输入中声明过的键（含被拒绝键），保持原始顺序

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(self.piles)

    def pile_types(self) -> dict[str, tuple[str, ...]]:
        """桩型 -> 该桩型下全部键（含被拒绝的键），供调用方核对候选。"""
        grouped: dict[str, list[str]] = {}
        ordered = self.declared or tuple(list(self.piles) + list(self.rejected))
        for key in ordered:
            parsed = parse_key(key)
            if parsed is None:
                continue
            bucket = grouped.setdefault(parsed.pile_type, [])
            if key not in bucket:
                bucket.append(key)
        return {pt: tuple(keys) for pt, keys in grouped.items()}


def _import_models():
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from foundation.core.models import METHOD as signed_method, Material, PileSpec
    return signed_method, Material, PileSpec


def _check_header(work: Mapping[str, Any], expected: Mapping[str, Any]) -> None:
    issues: list[Issue] = []
    for name in expected:
        if name not in work:
            issues.append(Issue(status=ST_MISSING_FIELD, reason=f"缺少字段 {name}",
                                stage="load", field=name))
    for name in work:
        if name not in expected:
            issues.append(_unknown_issue(name, expected, "顶层"))
    if issues:
        status = _pick_status(i.status for i in issues)
        raise CatalogError(status, "；".join(i.reason for i in issues), issues)
    for name, exp in expected.items():
        actual = work[name]
        if name == "processes":
            ok = (isinstance(actual, list)
                  and all(isinstance(x, str) for x in actual)
                  and actual == exp)
        else:
            ok = isinstance(actual, str) and actual == exp
        if not ok:
            reason = f"{name} 不符合 PHC-G1.1（期望 {exp!r}）"
            issue = Issue(status=ST_INVALID, reason=reason, stage="load", field=name)
            raise CatalogError(ST_INVALID, reason, [issue])


def _material(material_raw: Any, material_defaults: Mapping[str, Any], Material) -> Any:
    if not isinstance(material_raw, dict):
        issue = Issue(status=ST_INVALID, reason="material 须为对象", stage="load")
        raise CatalogError(ST_INVALID, "material 须为对象", [issue])
    # 放张依据缺失时先报 UNVERIFIED，禁止自动代入代理值（与 G1.1 一致）。
    if material_raw.get("ec_release_mpa") in (None, "") or material_raw.get("release_basis") in (None, ""):
        reason = "缺少 ec_release_mpa 或 release_basis，禁止自动代入代理值"
        issue = Issue(status=ST_UNVERIFIED, reason=reason, stage="load",
                      field="ec_release_mpa" if material_raw.get("ec_release_mpa") in (None, "") else "release_basis")
        raise CatalogError(ST_UNVERIFIED, reason, [issue])
    issues: list[Issue] = []
    missing = [name for name in material_defaults if name not in material_raw]
    covered: set[str] = set()
    for name in material_raw:
        if name in material_defaults:
            continue
        status, expected = classify_unknown_field(name, material_defaults)
        issues.append(_unknown_issue(name, material_defaults, "material"))
        if status in (ST_MISSING_UNIT, ST_UNIT_MISMATCH) and expected in missing:
            covered.add(expected)
    for name in missing:
        if name in covered:
            continue  # 已有缺单位/单位不符说明，不重复报缺字段
        issues.append(Issue(status=ST_MISSING_FIELD, reason=f"material 缺少字段 {name}",
                            stage="load", field=name))
    if not issues:
        for name, exp in material_defaults.items():
            value = material_raw[name]
            if isinstance(exp, str):
                if not isinstance(value, str) or value != exp:
                    issues.append(Issue(status=ST_INVALID,
                                        reason=f"material.{name} 不符合 PHC-G1.1（期望 {exp}）",
                                        stage="load", field=name))
            else:
                if type(value) not in (int, float) or not math.isfinite(value):
                    issues.append(Issue(status=ST_INVALID,
                                        reason=f"material.{name} 须为有限实数",
                                        stage="load", field=name))
                elif float(value) != float(exp):
                    issues.append(Issue(status=ST_INVALID,
                                        reason=f"material.{name}={value} 不符合 PHC-G1.1（期望 {exp:g}）",
                                        stage="load", field=name))
    if issues:
        status = _pick_status(i.status for i in issues)
        raise CatalogError(status, "；".join(i.reason for i in issues), issues)
    return Material(**material_raw)


def _validate_pile_row(row: Any, index: int, pile_fields: tuple[str, ...], PileSpec):
    """校验单条配筋记录；返回 (issues, pile_or_None, key_claim)。"""
    issues: list[Issue] = []
    if not isinstance(row, dict):
        issues.append(Issue(status=ST_INVALID, reason=f"第 {index} 条配筋记录须为对象", stage="load"))
        return issues, None, ""
    key_claim = row.get("key") if isinstance(row.get("key"), str) else ""
    where = f"第 {index} 条配筋记录"

    def add(status: str, field: str, reason: str) -> None:
        issues.append(Issue(status=status, reason=reason, stage="load", field=field, key=key_claim))

    missing = [name for name in pile_fields if name not in row]
    if "key" not in row:
        missing.append("key")
    covered: set[str] = set()
    for name in row:
        if name == "key" or name in pile_fields:
            continue
        status, expected = classify_unknown_field(name, pile_fields)
        issues.append(_unknown_issue(name, pile_fields, "", index))
        if status in (ST_MISSING_UNIT, ST_UNIT_MISMATCH) and expected in missing:
            covered.add(expected)
    for name in missing:
        if name in covered:
            continue
        add(ST_MISSING_FIELD, name, f"{where}缺少字段 {name}")

    if issues:
        return issues, None, key_claim

    # ---- 值类型与域校验 ----
    for name in ("series", "kind"):
        value = row[name]
        if not isinstance(value, str) or not _TEXT_RE.fullmatch(value):
            add(ST_INVALID, name, f"{where} {name} 须为大写字母串")
    diam = row["diam_mm"]
    if not isinstance(diam, str) or not _DIAM_RE.fullmatch(diam):
        add(ST_INVALID, "diam_mm", f"{where} diam_mm 须为十进制字符串（如 10.7），不得用数值")
    else:
        try:
            if str(Decimal(diam)) != diam or diam not in NOMINAL_BAR_AREA_MM2:
                add(ST_INVALID, "diam_mm",
                    f"{where} diam_mm={diam} 不是签发的公称直径文本（7.1/9.0/10.7/12.6/14.0，不得带尾随零）")
        except InvalidOperation:
            add(ST_INVALID, "diam_mm", f"{where} diam_mm={diam} 非法")
    bars = row["bars"]
    if type(bars) is not int or bars <= 0:
        add(ST_INVALID, "bars", f"{where} bars 须为正整数")
    numeric: dict[str, float] = {}
    for name in ("d_mm", "t_mm", "dp_mm", "bar_area_mm2", "as_mm2"):
        value = row[name]
        if type(value) not in (int, float) or not math.isfinite(value):
            add(ST_INVALID, name, f"{where} {name} 须为有限实数")
        else:
            numeric[name] = float(value)
    key = row["key"]
    if not isinstance(key, str) or parse_key(key) is None:
        add(ST_INVALID, "key", f"{where} key 缺失或格式非法（应为 PHC400AB95/7x10.7）")

    if issues:
        return issues, None, key_claim

    d, t, dp = numeric["d_mm"], numeric["t_mm"], numeric["dp_mm"]
    if not (d > 2 * t > 0 and d - 2 * t < dp < d):
        add(ST_INVALID, "d_mm/t_mm/dp_mm", f"{where}几何域非法：须 D>2t>0 且 D−2t<Dp<D")
    if numeric["bar_area_mm2"] <= 0:
        add(ST_INVALID, "bar_area_mm2", f"{where} bar_area_mm2 须为正")
    elif isinstance(diam, str) and diam in NOMINAL_BAR_AREA_MM2 and numeric["bar_area_mm2"] != NOMINAL_BAR_AREA_MM2[diam]:
        add(ST_INVALID, "bar_area_mm2",
            f"{where} bar_area_mm2={numeric['bar_area_mm2']:g} 与公称直径 {diam} 的公称面积 "
            f"{NOMINAL_BAR_AREA_MM2[diam]} mm² 不符")
    if numeric["as_mm2"] != 0:
        add(ST_INVALID, "as_mm2", f"{where} as_mm2 须为 0（本结构仅 PHC，无纵向普通筋）")
    expected_key = make_key(row["series"], d, row["kind"], t, bars, diam)
    if key != expected_key:
        add(ST_INVALID, "key", f"{where} key={key} 键与字段不一致，按字段应为 {expected_key}")
    if issues:
        return issues, None, key_claim
    pile = PileSpec(**{name: row[name] for name in pile_fields})
    return [], pile, key_claim


def load_catalog(path: str | Path) -> Catalog:
    """严格装载桩库 JSON（PHC-G1.1 结构）。

    - 文件不存在抛 FileNotFoundError；
    - 结构性阻断、放张依据缺失（UNVERIFIED）、材料不符合字典抛 CatalogError；
    - 单条配筋记录非法、配筋键重复 -> 记入 ``Catalog.rejected`` 与 ``Catalog.issues``，
      不进入可选桩集，不影响其他有效记录；同键多行全部拒绝，禁止默认取第一行；
    - 不读参考表、不求解、不写文件。
    """
    signed_method, Material, PileSpec = _import_models()
    if METHOD != signed_method:
        raise RuntimeError(f"候选常量 METHOD={METHOD} 与签发 models.METHOD={signed_method} 不一致")
    material_defaults = asdict(Material())
    pile_fields = tuple(f.name for f in fields(PileSpec))

    source = Path(path)
    try:
        raw = source.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        issue = Issue(status=ST_INVALID, reason=f"输入不是有效 UTF-8：{exc}", stage="load")
        raise CatalogError(ST_INVALID, issue.reason, [issue]) from exc
    try:
        data = json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)
    except _DuplicateJsonKey as exc:
        issue = Issue(status=ST_INVALID, reason=f"JSON 存在重复字段 {exc.key}", stage="load",
                      field=exc.key)
        raise CatalogError(ST_INVALID, issue.reason, [issue]) from exc
    except ValueError as exc:
        issue = Issue(status=ST_INVALID, reason=f"JSON 无法解析：{exc}", stage="load")
        raise CatalogError(ST_INVALID, issue.reason, [issue]) from exc
    if not isinstance(data, dict):
        issue = Issue(status=ST_INVALID, reason="输入顶层须为 JSON 对象", stage="load")
        raise CatalogError(ST_INVALID, issue.reason, [issue])

    work = dict(data)
    material_raw = work.pop("material", None)
    piles_raw = work.pop("piles", None)
    _check_header(work, {"schema": SCHEMA, "mode": MODE, "method": METHOD,
                         "processes": list(PROCESSES)})
    material = _material(material_raw, material_defaults, Material)
    if not isinstance(piles_raw, list) or not piles_raw:
        issue = Issue(status=ST_INVALID, reason="piles 须为非空数组", stage="load", field="piles")
        raise CatalogError(ST_INVALID, issue.reason, [issue])

    issues: list[Issue] = []
    rows: list[tuple[int, str, list[Issue], Any]] = []
    key_counts: dict[str, list[int]] = {}
    for index, row in enumerate(piles_raw, 1):
        row_issues, pile, key_claim = _validate_pile_row(row, index, pile_fields, PileSpec)
        if key_claim:
            key_counts.setdefault(key_claim, []).append(index)
        rows.append((index, key_claim, row_issues, pile))

    duplicate_keys = {key for key, idxs in key_counts.items() if len(idxs) > 1}
    piles: dict[str, Any] = {}
    rejected: dict[str, Issue] = {}
    for index, key_claim, row_issues, pile in rows:
        if key_claim in duplicate_keys:
            idxs = "、".join(str(i) for i in key_counts[key_claim])
            dup_issue = Issue(status=ST_DUPLICATE,
                              reason=f"配筋键 {key_claim} 重复出现于第 {idxs} 条配筋记录，禁止默认取第一行",
                              stage="load", key=key_claim,
                              pile_type=parse_key(key_claim).pile_type if parse_key(key_claim) else "",
                              variant=parse_key(key_claim).variant if parse_key(key_claim) else "")
            row_issues = [dup_issue] + row_issues
        issues.extend(row_issues)
        if key_claim in duplicate_keys:
            rejected[key_claim] = next(i for i in row_issues if i.status == ST_DUPLICATE)
            continue
        if row_issues or pile is None:
            if not row_issues:
                row_issues = [Issue(status=ST_INVALID, reason=f"第 {index} 条配筋记录无效", stage="load")]
            status = _pick_status(i.status for i in row_issues)
            primary = next(i for i in row_issues if i.status == status)
            target = key_claim if key_claim else f"#{index}"
            rejected[target] = primary
            continue
        piles[key_claim] = pile

    declared = tuple(dict.fromkeys(key_claim for _, key_claim, _, _ in rows if key_claim))
    return Catalog(material=material, piles=piles, rejected=rejected,
                   issues=tuple(issues), processes=PROCESSES, declared=declared)


def select_pile(catalog: Catalog, query: str, *, seq: int = 0) -> Selection:
    """按“桩型/配筋变体”选桩。

    - 完整键且存在 -> OK；
    - 仅桩型（如 PHC400AB95）-> AMBIGUOUS，列出候选，禁止自动选第一行；
    - 完整键被装载拒绝 -> 透传该键的失败状态（DUPLICATE / MISSING_UNIT 等）；
    - 未知或格式非法 -> INVALID_INPUT。
    """
    if not isinstance(query, str):
        return Selection(seq=seq, query=str(query), status=ST_INVALID, reason="键必须为字符串")
    raw = query
    text = query.strip()
    if not text:
        return Selection(seq=seq, query=raw, status=ST_INVALID, reason="键为空")
    parsed = parse_key(text)
    if parsed is None:
        if "/" in text:
            return Selection(seq=seq, query=raw, status=ST_INVALID, key=text,
                             reason=f"键格式非法：{text}；应为 桩型/配筋变体，如 PHC400AB95/7x10.7")
        matches: list[str] = []
        ordered = tuple(catalog.declared) or tuple(list(catalog.piles) + list(catalog.rejected))
        for key in ordered:
            pk = parse_key(key)
            if pk is not None and pk.pile_type == text and key not in matches:
                matches.append(key)
        if not matches:
            return Selection(seq=seq, query=raw, status=ST_INVALID,
                             reason=f"未找到桩型 {text}")
        return Selection(seq=seq, query=raw, status=ST_AMBIGUOUS, key=text,
                         pile_type=text, variant="", candidates=tuple(matches),
                         reason="仅型号不足以选桩，须指定配筋变体")
    key = parsed.key
    if key in catalog.piles:
        return Selection(seq=seq, query=raw, status=ST_OK, key=key, pile=catalog.piles[key],
                         pile_type=parsed.pile_type, variant=parsed.variant)
    if key in catalog.rejected:
        issue = catalog.rejected[key]
        return Selection(seq=seq, query=raw, status=issue.status, key=key,
                         pile_type=parsed.pile_type, variant=parsed.variant, reason=issue.reason)
    return Selection(seq=seq, query=raw, status=ST_INVALID, key=key,
                     pile_type=parsed.pile_type, variant=parsed.variant,
                     reason=f"未找到配筋键 {key}")


def select_many(catalog: Catalog, queries: Sequence[str]) -> list[Selection]:
    """同序保留每次请求（含重复键）；输入非序列抛 TypeError。"""
    if isinstance(queries, (str, bytes)) or not isinstance(queries, Sequence):
        raise TypeError("queries 须为字符串序列")
    return [select_pile(catalog, query, seq=index) for index, query in enumerate(queries, 1)]
