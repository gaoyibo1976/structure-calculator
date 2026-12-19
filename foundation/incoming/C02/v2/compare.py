# -*- coding: utf-8 -*-
"""C02｜PHC N-M 曲线同 N 对比工具（PHC-G2.1 协议候选实现）。

只依据《PHC-G2.1 点列协议与人工折线样本》的合成/读图点工作，不读取工程
数据库、真实曲线或程序求解结果。

坐标约定（协议第 3 行）：

- ``n_kn``：轴力 N，单位 kN，受压为正、受拉为负；
- ``m_knm``：弯矩幅值 M，单位 kN·m，非负；
- 分组键为 ``(series_id, branch, segment)``，组内按 ``seq`` 原序；
- 同一分支折返必须分段，本模块不跨 segment、不跨缺测断点拼接；
- 计算点仅 ``status == "OK"`` 可参与插值；读图参考点 ``quality`` 原样保留，
  ``missing`` 点不参与数值对比但保留输出行。

对比规则：在同一分组内，对每个参考 N 只在“唯一相邻线段区间”作线性插值；
不外推、不跨断点、不在多个候选根中自动挑选。零参考 M 时相对差留空。
本模块只报告差异与原因，不定义通过/失败阈值。

Python 3.12，仅标准库。
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# 浮点重合判定：仅用于识别同一顶点/同一线段给出的相同插值结果，
# 不用于工程容差或合格判定。
_COINCIDE_REL = 1e-9
_COINCIDE_ABS = 1e-9

# 输出状态（reason 同时给中文说明）
ST_MATCHED = "MATCHED"                 # 唯一区间插值成功
ST_EXACT = "EXACT"                     # 精确落在数据点（顶点只计一次）
ST_OUT_OF_RANGE = "OUT_OF_RANGE"       # 超出计算段范围，禁止外推
ST_GAP = "BROKEN_OR_VERTICAL"          # 范围内但被缺测截断/竖直段，无法唯一插值
ST_AMBIGUOUS = "AMBIGUOUS"             # 折返/重复 N/多值，存在多个不同候选 M
ST_MISSING_REF = "MISSING_REFERENCE"   # 参考点 quality=missing
ST_NON_FINITE = "NON_FINITE"           # 输入数值非法或非有限

_REASON_CN = {
    ST_MATCHED: "唯一相邻区间线性插值",
    ST_EXACT: "精确匹配数据点；相邻两段在该顶点给出同一值，只计一次",
    ST_OUT_OF_RANGE: "参考 N 超出该段计算点范围，按协议不外推，保留为未匹配",
    ST_GAP: "该 N 位于缺测断点之间或竖直 N 段，无唯一可插值函数区间",
    ST_AMBIGUOUS: "同一 N 存在多个不同 M 候选（折返/重复 N/多值），不自动选根",
    ST_MISSING_REF: "参考点 quality=missing，截断/缺测，不计算差值",
    ST_NON_FINITE: "输入 N/M 缺失或不是有限数值，未参与插值",
}

DIFF_FIELDS = [
    "series_id", "branch", "segment", "ref_seq", "source_row",
    "ref_quality", "n_kn", "ref_m_knm", "calc_m_knm",
    "signed_diff_knm", "abs_diff_knm", "rel_diff",
    "status", "reason",
]

KEYPOINT_FIELDS = [
    "series_id", "branch", "segment", "point_type",
    "calc_seq", "calc_n_kn", "calc_m_knm",
    "ref_seq", "ref_n_kn", "ref_m_knm",
    "n_diff_kn", "m_diff_knm", "reason",
]


@dataclass(frozen=True)
class Point:
    """一个折线点。

    参数单位：``n_kn`` 为 kN（压正拉负），``m_knm`` 为 kN·m（非负幅值）。
    ``source_row`` 为源 CSV 的物理行号（含表头，首条数据为 2）。
    """

    series_id: str
    branch: str
    segment: str
    seq: int
    n_kn: float
    m_knm: float
    source_row: int
    status: str = "OK"
    quality: str = "clear"


def _is_finite_number(value: object) -> bool:
    try:
        return math.isfinite(float(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False


def _parse_float(value: str) -> float:
    """解析数值，空串/非法值抛 ValueError，不静默默认。"""
    if value is None or str(value).strip() == "":
        raise ValueError("空数值")
    out = float(str(value).strip())
    if not math.isfinite(out):
        raise ValueError("非有限数值")
    return out


_SEQ_INT_RE = re.compile(r"[+-]?\d+")


def _parse_seq(value: object, row_no: int, path: str | Path) -> int:
    """严格解析整数序号。

    禁止 ``1.9``、``1.0``、``x``、空串等被 ``int(float(...))`` 截断或兜底；
    非法值直接报错并给出行号，不使用物理行号替代业务 seq。
    """
    text = "" if value is None else str(value).strip()
    if not text or not _SEQ_INT_RE.fullmatch(text):
        raise ValueError(
            f"{path} 第 {row_no} 行 seq={text!r} 非法：必须是严格整数，"
            "不接受小数、文本或空值，也不得用行号替代。"
        )
    return int(text)


def read_points(path: str | Path, *, kind: str) -> list[Point]:
    """读取计算点或参考点 CSV。

    ``kind`` 为 ``"calc"`` 时要求 ``status`` 列且每行非空（仅显式 ``OK``
    可参与插值，其他非空状态表示失效/不参与，空值按严格输入报错）；
    为 ``"ref"`` 时要求 ``quality`` 列且每行非空（``clear/uncertain/missing``
    等原样保留，空值不升级为 ``clear``）。

    ``n_kn/m_knm`` 属于测量值，允许空/非有限：保留为 NaN 并在对比阶段显式
    报 :data:`ST_NON_FINITE`，不在读取阶段伪造数值。
    同组 ``(series_id, branch, segment)`` 内 seq 重复直接报错；合法序号缺口
    不在此填补，由线段构造按断点处理。
    """
    if kind not in {"calc", "ref"}:
        raise ValueError("kind 只能是 calc 或 ref")

    base_required = {"series_id", "branch", "segment", "seq", "n_kn", "m_knm"}
    status_col = "status" if kind == "calc" else "quality"
    required = base_required | {status_col}

    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        if not fieldnames or not required.issubset(fieldnames):
            missing = sorted(required - set(fieldnames))
            raise ValueError(
                f"{path} 缺少协议必填列 {missing}；实际列: {fieldnames}"
            )

        points: list[Point] = []
        seen_seq: dict[tuple[str, str, str], dict[int, int]] = {}
        for row in reader:
            row_no = reader.line_num
            series_id = (row.get("series_id") or "").strip()
            branch = (row.get("branch") or "").strip()
            segment = (row.get("segment") or "").strip()
            seq = _parse_seq(row.get("seq"), row_no, path)

            group_key = (series_id, branch, segment)
            dup = seen_seq.setdefault(group_key, {})
            if seq in dup:
                raise ValueError(
                    f"{path} 同组 {group_key} 内 seq={seq} 重复："
                    f"首次出现于第 {dup[seq]} 行，再次出现于第 {row_no} 行。"
                )
            dup[seq] = row_no

            # 非法/缺失 N、M 保留为 NaN，交由对比阶段显式报告。
            try:
                n_kn = _parse_float(row.get("n_kn", ""))
                m_knm = _parse_float(row.get("m_knm", ""))
            except ValueError:
                n_kn = math.nan
                m_knm = math.nan

            if kind == "calc":
                status = (row.get("status") or "").strip()
                if not status:
                    raise ValueError(
                        f"{path} 第 {row_no} 行计算点 status 为空："
                        "协议规定仅显式 OK 可参与，空状态阻断且不得按 OK 处理。"
                    )
                quality = ""
            else:
                status = ""
                quality = (row.get("quality") or "").strip()
                if not quality:
                    raise ValueError(
                        f"{path} 第 {row_no} 行参考点 quality 为空："
                        "不得静默升级为 clear，请显式给出 "
                        "clear/uncertain/missing 等质量标记。"
                    )

            points.append(Point(
                series_id=series_id, branch=branch, segment=segment,
                seq=seq, n_kn=n_kn, m_knm=m_knm, source_row=row_no,
                status=status, quality=quality,
            ))
    return points


def group_series(points: list[Point]) -> dict[tuple[str, str, str], list[Point]]:
    """按 (series_id, branch, segment) 分组，组内按 seq 升序稳定排列。"""
    groups: dict[tuple[str, str, str], list[Point]] = {}
    for p in points:
        groups.setdefault((p.series_id, p.branch, p.segment), []).append(p)
    for key in groups:
        groups[key].sort(key=lambda p: (p.seq, p.source_row))
    return groups


def _coincide(a: float, b: float) -> bool:
    scale = max(1.0, abs(a), abs(b))
    return abs(a - b) <= max(_COINCIDE_ABS, _COINCIDE_REL * scale)


def _segments(points: list[Point]) -> list[tuple[Point, Point]]:
    """构造可插值线段。

    - 仅连接两个有效（OK/有限）点；
    - seq 不连续（中间有被剔除或缺测点）时截断，不跨断点；
    - 竖直 N 段保留给调用方识别（不能对 N 唯一插值）。
    """
    usable = [p for p in points
              if p.status == "OK" and math.isfinite(p.n_kn) and math.isfinite(p.m_knm)]
    segs: list[tuple[Point, Point]] = []
    for a, b in zip(usable, usable[1:]):
        # seq 为整数编号；差不为 1 说明存在缺口（含非 OK 点被剔除）。
        if b.seq - a.seq != 1:
            continue
        segs.append((a, b))
    return segs


def interpolate_m(n_query_kn: float,
                  segments: list[tuple[Point, Point]]) -> tuple[Optional[float], str, str]:
    """在唯一相邻区间求 M。

    返回 ``(calc_m, status, detail)``。``calc_m`` 为 None 表示未取得唯一值。
    候选为所有 N 区间包含查询 N 的线段；同一顶点被左右两段命中且 M 相同，
    去重后只计一次。多个不同 M 候选时返回 :data:`ST_AMBIGUOUS`，不选根。
    """
    # 候选为 (M, 区间说明, 是否精确数据点)。N 域判定不使用容差外扩：
    # 像 -1e-12 这样严格落在 [lo,hi] 外的查询必须 OUT_OF_RANGE，
    # 精确顶点直接返回 Point 原值，不经过线段插值系数（避免 3.999999999999）。
    candidates: list[tuple[float, str, bool]] = []
    vertical_hit = False
    vertical_multi = False

    for a, b in segments:
        lo = min(a.n_kn, b.n_kn)
        hi = max(a.n_kn, b.n_kn)
        if n_query_kn < lo or n_query_kn > hi:
            continue

        if a.n_kn == b.n_kn:
            # 竖直段：N 相同而 M 变化，不能表达为 M(N) 单值，按多值处理，
            # 不允许相邻斜线段在该 N 自动挑选其中一个端点作为唯一解。
            vertical_hit = True
            if a.m_knm == b.m_knm:
                candidates.append(
                    (a.m_knm, f"seq{a.seq}-{b.seq}(竖直但M相同)", True))
            else:
                vertical_multi = True
            continue

        # 严格命中数据点 N（同一浮点值，含共享顶点）：使用原始 M。
        if n_query_kn == a.n_kn:
            candidates.append((a.m_knm, f"seq{a.seq}端点原值", True))
            continue
        if n_query_kn == b.n_kn:
            candidates.append((b.m_knm, f"seq{b.seq}端点原值", True))
            continue

        # 仅严格位于线段内部才线性插值（端点已在上方按原值处理）。
        if lo < n_query_kn < hi:
            frac = (n_query_kn - a.n_kn) / (b.n_kn - a.n_kn)
            m_val = a.m_knm + frac * (b.m_knm - a.m_knm)
            candidates.append(
                (m_val, f"seq{a.seq}-{b.seq}线性", False))

    if vertical_multi:
        return None, ST_AMBIGUOUS, (
            "命中 N 不变而 M 变化的竖直段（同 N 多值），"
            "按协议不自动选根；应先按折返/加载分支分段后再比"
        )

    if not candidates:
        if segments:
            n_min = min(min(a.n_kn, b.n_kn) for a, b in segments)
            n_max = max(max(a.n_kn, b.n_kn) for a, b in segments)
            # 严格整体包络：落在包络内却无连续线段，说明被断点/竖直段截断。
            if n_min <= n_query_kn <= n_max or vertical_hit:
                return None, ST_GAP, _REASON_CN[ST_GAP]
        return None, ST_OUT_OF_RANGE, _REASON_CN[ST_OUT_OF_RANGE]

    # 合并同一 M（共享顶点/重合区间），顶点只计一次；保留是否精确命中。
    unique: list[tuple[float, list[str], bool]] = []
    for m_val, tag, is_exact in candidates:
        for idx, (um, tags, ex) in enumerate(unique):
            if _coincide(m_val, um):
                if tag not in tags:
                    tags.append(tag)
                unique[idx] = (um, tags, ex or is_exact)
                break
        else:
            unique.append((m_val, [tag], is_exact))

    if len(unique) > 1:
        vals = ", ".join(f"{m:.6g}" for m, _, _ in unique)
        return None, ST_AMBIGUOUS, f"{_REASON_CN[ST_AMBIGUOUS]}；候选M={vals}"

    m_val, tags, exact = unique[0]
    if exact or len(tags) >= 2:
        return m_val, ST_EXACT, f"{_REASON_CN[ST_EXACT]}；区间:{ ';'.join(tags) }"
    return m_val, ST_MATCHED, f"{_REASON_CN[ST_MATCHED]}；区间:{tags[0]}"


def compare_groups(calc_points: list[Point],
                   ref_points: list[Point]) -> list[dict[str, str]]:
    """按分组对每个参考点生成一行差异记录（保留未匹配/缺测/异常点）。"""
    calc_groups = group_series(calc_points)
    ref_groups = group_series(ref_points)
    rows: list[dict[str, str]] = []

    # 以参考分组为驱动；计算侧缺失的分组也显式报未匹配。
    for key in ref_groups:
        series_id, branch, segment = key
        refs = ref_groups[key]
        segs = _segments(calc_groups.get(key, []))
        for rp in refs:
            base = {
                "series_id": series_id, "branch": branch, "segment": segment,
                "ref_seq": str(rp.seq), "source_row": str(rp.source_row),
                "ref_quality": rp.quality,
                "n_kn": _fmt(rp.n_kn), "ref_m_knm": _fmt(rp.m_knm),
                "calc_m_knm": "", "signed_diff_knm": "", "abs_diff_knm": "",
                "rel_diff": "", "status": "", "reason": "",
            }

            if rp.quality == "missing":
                base["status"] = ST_MISSING_REF
                base["reason"] = _REASON_CN[ST_MISSING_REF]
                rows.append(base)
                continue

            if not (math.isfinite(rp.n_kn) and math.isfinite(rp.m_knm)):
                base["status"] = ST_NON_FINITE
                base["reason"] = _REASON_CN[ST_NON_FINITE]
                rows.append(base)
                continue

            if not segs:
                base["status"] = ST_GAP
                base["reason"] = "该分组无连续可用计算线段（全部缺测/非OK/缺失）"
                rows.append(base)
                continue

            calc_m, status, detail = interpolate_m(rp.n_kn, segs)
            base["status"] = status
            base["reason"] = detail

            if calc_m is None:
                rows.append(base)
                continue

            signed = calc_m - rp.m_knm
            abs_diff = abs(signed)
            base["calc_m_knm"] = _fmt(calc_m)
            base["signed_diff_knm"] = _fmt(signed)
            base["abs_diff_knm"] = _fmt(abs_diff)
            # M 为非负幅值；零参考时相对差无定义，留空并说明。
            if abs(rp.m_knm) <= _COINCIDE_ABS:
                base["rel_diff"] = ""
                base["reason"] += "；参考M=0，相对差留空"
            else:
                base["rel_diff"] = _fmt(abs_diff / abs(rp.m_knm))
            rows.append(base)

    return rows


def _calc_point_usable(p: Point) -> bool:
    return (p.status == "OK"
            and math.isfinite(p.n_kn) and math.isfinite(p.m_knm))


def _ref_point_usable(p: Point) -> bool:
    # uncertain 仍可参与（来源在 reason 保留）；missing 与非有限值不可用。
    return (p.quality != "missing"
            and math.isfinite(p.n_kn) and math.isfinite(p.m_knm))


def _seq_is_continuous(points: list[Point]) -> bool:
    return all(b.seq - a.seq == 1 for a, b in zip(points, points[1:]))


def _endpoint_description(p: Optional[Point], side: str,
                          kind: str) -> tuple[bool, list[str]]:
    """按“原始组首/末 seq”定位端点后再验证可用性。

    返回 ``(可用, 说明列表)``。缺测/失效时**不把端点移位到相邻内点**，
    由调用方保留原始 seq 并将差值留空。
    """
    end_cn = "起始" if side == "start" else "终止"
    if p is None:
        return False, [f"{end_cn}端点：该分组无任何点"]

    if kind == "calc":
        if p.status != "OK":
            state = "status 为空" if not p.status else f"status={p.status}"
            return False, [
                f"计算{end_cn}端点 seq={p.seq} 失效（{state}）；"
                "端点仍按原始最小/最大 seq 定位，不移位至下一可用点"
            ]
        if not (math.isfinite(p.n_kn) and math.isfinite(p.m_knm)):
            return False, [
                f"计算{end_cn}端点 seq={p.seq} 的 N/M 非有限或缺测；端点不移位"
            ]
        return True, [f"计算 seq 最小端点 seq={p.seq}"] if side == "start" \
            else [f"计算 seq 最大端点 seq={p.seq}"]

    # ref
    if p.quality == "missing":
        return False, [
            f"参考{end_cn}端点 seq={p.seq} quality=missing 缺测；"
            "端点仍按原始最小/最大 seq 定位，不移位至相邻参考点"
        ]
    if not (math.isfinite(p.n_kn) and math.isfinite(p.m_knm)):
        return False, [
            f"参考{end_cn}端点 seq={p.seq} 的 N/M 非有限或缺测；端点不移位"
        ]
    notes = [f"参考 seq {'最小' if side == 'start' else '最大'}端点 seq={p.seq}"]
    if p.quality == "uncertain":
        notes.append(f"参考端点质量 uncertain（seq={p.seq}），来源保留，差值需谨慎")
    return True, notes


def _peak_description(all_points: list[Point], usable: list[Point],
                      kind: str) -> tuple[Optional[Point], bool, list[str]]:
    """返回 ``(可见最大点, 峰区是否完整可定为峰值, 说明)``。

    若组内存在失效/缺测点或 seq 断点，可见最大值可能并非全局峰值：
    此时只报告“可见点最大值”，不把它当作确定峰值（调用方据此留空差值）。
    """
    if not usable:
        return None, False, [
            ("计算" if kind == "calc" else "参考") + "峰：无可用点"
        ]

    m_max = max(p.m_knm for p in usable)
    peaks = [p for p in usable if p.m_knm == m_max]
    chosen = min(peaks, key=lambda p: (p.seq, p.source_row))
    notes: list[str] = []
    if len(peaks) == 1:
        notes.append(f"可见最大 M 点 seq={chosen.seq}")
    else:
        notes.append(
            f"可见峰值平台共{len(peaks)}点，顶点只计一次，取 seq 最小 seq={chosen.seq}"
        )

    incomplete_reasons: list[str] = []
    if not _seq_is_continuous(all_points):
        incomplete_reasons.append("存在 seq 缺口/断点")
    if kind == "calc":
        bad = [p for p in all_points if not _calc_point_usable(p)]
        if bad:
            seqs = ",".join(str(p.seq) for p in bad)
            incomplete_reasons.append(f"存在非 OK/非有限计算点(seq={seqs})")
    else:
        bad = [p for p in all_points if not _ref_point_usable(p)]
        if bad:
            seqs = ",".join(str(p.seq) for p in bad)
            incomplete_reasons.append(f"存在 missing/非有限参考点(seq={seqs})")

    if incomplete_reasons:
        notes.append(
            "峰区可能不完整（" + "；".join(incomplete_reasons) +
            "），仅为可见点最大值，不能确定为全局峰值，峰值差留空"
        )
        complete = False
    else:
        notes.append("峰区序号连续且无缺测，作为确定峰值")
        complete = True

    if kind == "ref" and chosen.quality == "uncertain":
        notes.append(f"参考峰值点质量 uncertain（seq={chosen.seq}），来源保留")

    return chosen, complete, notes


def keypoint_diffs(calc_points: list[Point],
                   ref_points: list[Point]) -> list[dict[str, str]]:
    """分别报告各组峰值与首末端点的 N、M 差。

    定位顺序（审核 C02-02）：**先按原始组 seq 确定端点/峰位，再验证该点是否
    可用**。端点缺测或失效时保留原始 seq、差值留空并说明，绝不移位到相邻
    内点；峰区不完整时只报告可见最大值且峰值差留空。差值为计算特征点减参考
    特征点，不做同 N 插值。
    """
    calc_groups = group_series(calc_points)
    ref_groups = group_series(ref_points)
    out: list[dict[str, str]] = []

    for key in sorted(set(calc_groups) | set(ref_groups)):
        series_id, branch, segment = key
        c_all = calc_groups.get(key, [])
        r_all = ref_groups.get(key, [])
        c_usable = [p for p in c_all if _calc_point_usable(p)]
        r_usable = [p for p in r_all if _ref_point_usable(p)]

        c_peak, c_peak_ok, c_peak_notes = _peak_description(c_all, c_usable, "calc")
        r_peak, r_peak_ok, r_peak_notes = _peak_description(r_all, r_usable, "ref")

        feature_specs = [
            ("peak", c_peak, r_peak, c_peak_ok, r_peak_ok,
             c_peak_notes, r_peak_notes),
        ]
        for side in ("start", "end"):
            cp_raw = _raw_endpoint(c_all, side)
            rp_raw = _raw_endpoint(r_all, side)
            c_ok, c_notes = _endpoint_description(cp_raw, side, "calc")
            r_ok, r_notes = _endpoint_description(rp_raw, side, "ref")
            feature_specs.append((
                f"endpoint_{side}", cp_raw, rp_raw, c_ok, r_ok, c_notes, r_notes
            ))

        for ptype, cp, rp, c_ok, r_ok, c_notes, r_notes in feature_specs:
            row = {
                "series_id": series_id, "branch": branch, "segment": segment,
                "point_type": ptype,
                "calc_seq": str(cp.seq) if cp is not None else "",
                "calc_n_kn": _fmt(cp.n_kn) if cp is not None else "",
                "calc_m_knm": _fmt(cp.m_knm) if cp is not None else "",
                "ref_seq": str(rp.seq) if rp is not None else "",
                "ref_n_kn": _fmt(rp.n_kn) if rp is not None else "",
                "ref_m_knm": _fmt(rp.m_knm) if rp is not None else "",
                "n_diff_kn": "", "m_diff_knm": "", "reason": "",
            }
            notes: list[str] = []
            for x in list(c_notes) + list(r_notes):
                if x and x not in notes:
                    notes.append(x)

            if c_ok and r_ok and cp is not None and rp is not None:
                row["n_diff_kn"] = _fmt(cp.n_kn - rp.n_kn)
                row["m_diff_knm"] = _fmt(cp.m_knm - rp.m_knm)
            else:
                notes.append("特征点缺失/失效或峰区不完整，差值留空，不以相邻点替代或插值")
            row["reason"] = "；".join(notes)
            out.append(row)
    return out


def _raw_endpoint(points: list[Point], which: str) -> Optional[Point]:
    """原始组（含失效/缺测点）按 seq 排序后的首/末点；不做可用性过滤。"""
    if not points:
        return None
    return points[0] if which == "start" else points[-1]


def _fmt(value: float) -> str:
    """稳定的 CSV 数值格式：去尾零但保留精度；非有限值不静默输出。"""
    if value is None or not math.isfinite(value):
        return ""
    if _coincide(value, round(value)):
        return str(int(round(value)))
    return f"{value:.12g}"


def write_csv(path: str | Path, fieldnames: list[str],
              rows: list[dict[str, str]]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(calc_path: str | Path, ref_path: str | Path,
        diff_out: str | Path, keypoint_out: Optional[str | Path] = None) -> int:
    """命令行入口：生成差值 CSV 与可选的峰值/端点 CSV。返回 0。"""
    calc_points = read_points(calc_path, kind="calc")
    ref_points = read_points(ref_path, kind="ref")
    diff_rows = compare_groups(calc_points, ref_points)
    write_csv(diff_out, DIFF_FIELDS, diff_rows)
    if keypoint_out is not None:
        kp_rows = keypoint_diffs(calc_points, ref_points)
        write_csv(keypoint_out, KEYPOINT_FIELDS, kp_rows)
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="PHC N-M 同 N 曲线对比（只报差异，不设阈值）")
    parser.add_argument("calc_csv", help="计算点 CSV（含 status，仅 OK 参与）")
    parser.add_argument("ref_csv", help="参考/读图点 CSV（含 quality）")
    parser.add_argument("diff_csv", help="输出：逐点差值 CSV")
    parser.add_argument("--keypoints", help="输出：峰值与端点 N/M 差 CSV（可选）")
    args = parser.parse_args(argv)
    return run(args.calc_csv, args.ref_csv, args.diff_csv, args.keypoints)


if __name__ == "__main__":
    raise SystemExit(main())
