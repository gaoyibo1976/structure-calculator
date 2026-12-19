"""D02 主审独立复核：全库独立重录的结构核对及 D01/D02 逐格对账。

只读 foundation/incoming/D01/raw.csv 与 foundation/incoming/D02 的 CSV；
不导入、不运行 D02 交付的 build_raw.py。原页目视复核见审核记录 D02.md。
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D01_RAW = ROOT / "incoming/D01/raw.csv"
D02_DIR = ROOT / "incoming/D02"

HEADER = ["source", "pdf_page", "printed_page", "table_id", "row_no", "variant",
          "field", "raw_value", "unit", "span", "quality", "note"]
# D01 已归档口径（全角斜杠分隔子标题、φ^D/φ^b 写法、R 行号范围）。
D01_FIELDS = [
    "外径 D（mm）", "壁厚 t（mm）", "型号", "纵向预应力钢筋", "螺旋箍筋规格",
    "纵筋重心所在圆的直径 Dp（mm）", "混凝土有效预压应力 σpc（N/mm²）",
    "受弯承载力设计值 MR（kN·m）", "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级",
    "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级", "受剪承载力设计值 VR（kN）",
    "轴心受拉承载力设计值 NT（kN）", "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级",
    "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级",
    "轴心受压承载力设计值 NR（kN）／抱压式、锤击式", "轴心受压承载力设计值 NR（kN）／顶压式",
    "两端钩吊最大长度（m）",
]
# D02 交付口径（空格连接子标题、Unicode 上标 φᴰ/φᵇ）。
D02_FIELDS = [
    "外径 D（mm）", "壁厚 t（mm）", "型号", "纵向预应力钢筋", "螺旋箍筋规格",
    "纵筋重心所在圆的直径 Dp（mm）", "混凝土有效预压应力 σpc（N/mm²）",
    "受弯承载力设计值 MR（kN·m）", "桩身抗裂弯矩 Mcr（kN·m） 一级裂缝控制等级",
    "桩身抗裂弯矩 Mcr（kN·m） 二级裂缝控制等级", "受剪承载力设计值 VR（kN）",
    "轴心受拉承载力设计值 NT（kN）", "桩身抗裂拉力 Ncr（kN） 一级裂缝控制等级",
    "桩身抗裂拉力 Ncr（kN） 二级裂缝控制等级",
    "轴心受压承载力设计值 NR（kN） 抱压式锤击式", "轴心受压承载力设计值 NR（kN） 顶压式",
    "两端钩吊最大长度（m）",
]
PAGES = {"24": ("17", "1-1", 15), "25": ("18", "1-2", 15), "26": ("19", "1-3", 16),
         "27": ("20", "1-4", 16), "28": ("21", "1-5", 7)}
D02_GROUPS = {"24": 3, "25": 3, "26": 2, "27": 2, "28": 2}
D02_UNITS = [u for _, u in [
    ("D", "mm"), ("t", "mm"), ("model", ""), ("rebar", ""), ("stirrup", ""),
    ("Dp", "mm"), ("spc", "N/mm²"), ("MR", "kN·m"), ("Mcr1", "kN·m"), ("Mcr2", "kN·m"),
    ("VR", "kN"), ("NT", "kN"), ("Ncr1", "kN"), ("Ncr2", "kN"), ("NR_side", "kN"),
    ("NR_top", "kN"), ("lift", "m")]]
D02_COV_COLS = ["pdf_page", "printed_page", "table_id", "title", "groups", "data_rows",
                "row_range", "fields", "expected_cells", "recorded_cells", "clear",
                "shared", "uncertain", "missing", "unique_keys", "duplicate_keys",
                "variant_duplicate_keys", "merge_blocks", "note"]
REBAR = re.compile(r"^(\(?)(\d+)φᴰ(\d+(?:\.\d+)?)(\)?)$")
STIRRUP = re.compile(r"^φᵇ[4568]$")
INT = re.compile(r"^\d+$")
SPC = re.compile(r"^\d+\.\d{2}$")
LIFT = re.compile(r"^\d+\.\d$")


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream, strict=True))
    if not rows or list(rows[0]) != HEADER or any(None in r.values() for r in rows):
        raise ValueError(f"表头或列数不符：{path.name}")
    return rows


def read_d02() -> list[dict]:
    return _read(D02_DIR / "raw.csv")


def read_d01() -> list[dict]:
    return _read(D01_RAW)


def _check_cell_format(r: dict) -> None:
    """按列核 D02 raw_value 的原表书写形态（数值列不容许混入文字或空值）。"""
    field = r["field"]
    idx = D02_FIELDS.index(field)
    v = r["raw_value"]
    if not v or v != v.strip():
        raise ValueError(f"空值或首尾空白：{r['pdf_page']} R{r['row_no']} {field}")
    if idx in (0, 1, 5):
        if not INT.match(v):
            raise ValueError(f"整数形态不符：{r}")
    elif idx == 2:
        if v not in ("A", "AB", "B", "C"):
            raise ValueError(f"型号异常：{r}")
    elif idx == 3:
        if not REBAR.match(v):
            raise ValueError(f"纵向预应力钢筋写法异常：{r}")
    elif idx == 4:
        if not STIRRUP.match(v):
            raise ValueError(f"螺旋箍筋规格写法异常：{r}")
    elif idx == 6:
        if not SPC.match(v):
            raise ValueError(f"σpc 两位小数形态不符：{r}")
    elif idx == 16:
        if not LIFT.match(v):
            raise ValueError(f"吊长一位小数形态不符：{r}")
    elif not INT.match(v):
        raise ValueError(f"整数承载力形态不符：{r}")


def structure() -> dict:
    """从 D02 CSV 独立重算结构、合并块、质量计数并核对 coverage.csv。"""
    rows = read_d02()
    if len(rows) != 1173:
        raise ValueError(f"D02 记录数 {len(rows)} != 1173")
    if len({(r["pdf_page"], r["row_no"], r["field"]) for r in rows}) != 1173:
        raise ValueError("D02 (pdf_page,row_no,field) 有重复")
    if len({(r["pdf_page"], r["variant"], r["field"]) for r in rows}) != 1173:
        raise ValueError("D02 (pdf_page,variant,field) 有重复")
    for r in rows:
        if r["source"] != "23G409":
            raise ValueError(f"source 来源标识异常：{r['source']!r}")
        if r["quality"] not in ("clear", "shared"):
            raise ValueError(f"quality 异常：{r['quality']}")
    by_page = defaultdict(list)
    for r in rows:
        by_page[r["pdf_page"]].append(r)
    if set(by_page) != set(PAGES):
        raise ValueError(f"D02 页覆盖异常：{sorted(by_page)}")

    per_page = {}
    blocks = defaultdict(list)
    variants = set()
    alt_rows = 0
    watermark_cells = 0
    for page in sorted(PAGES):
        printed, table_id, n = PAGES[page]
        page_rows = by_page[page]
        if len(page_rows) != n * 17:
            raise ValueError(f"p{page} 记录数 {len(page_rows)} != {n * 17}")
        if {r["printed_page"] for r in page_rows} != {printed} or {r["table_id"] for r in page_rows} != {table_id}:
            raise ValueError(f"p{page} 印刷页或图号不符")
        expected = [(str(no), f) for no in range(1, n + 1) for f in D02_FIELDS]
        if [(r["row_no"], r["field"]) for r in page_rows] != expected:
            raise ValueError(f"p{page} 行序或 17 字段顺序不符")
        for no in range(1, n + 1):
            group = [r for r in page_rows if r["row_no"] == str(no)]
            if len({r["variant"] for r in group}) != 1:
                raise ValueError(f"p{page} R{no} variant 不一致")
        for r in page_rows:
            idx = D02_FIELDS.index(r["field"])
            if r["unit"] != D02_UNITS[idx]:
                raise ValueError(f"p{page} R{r['row_no']} {r['field']} 单位异常 {r['unit']!r}")
            _check_cell_format(r)
            if idx == 3:
                m = REBAR.match(r["raw_value"])
                alt = bool(m.group(1) or m.group(4))
                if bool(m.group(1)) != bool(m.group(4)):
                    raise ValueError(f"括号不配对：{r}")
                if r["variant"] != f"{m.group(2)}x{m.group(3)}":
                    raise ValueError(f"variant 与钢筋原值不符：{r['pdf_page']} R{r['row_no']} {r['variant']} / {r['raw_value']}")
                if alt:
                    alt_rows += 1
                    if "原表带括号，为备选配筋规格（见注1）" not in r["note"]:
                        raise ValueError(f"备选配筋注缺失：p{page} R{r['row_no']}")
                elif "原表带括号" in r["note"]:
                    raise ValueError(f"主配筋行误标括号：p{page} R{r['row_no']}")
            if "蓝色水印叠加，字迹可辨" in r["note"]:
                watermark_cells += 1
            if r["span"] == "1":
                if r["quality"] != "clear":
                    raise ValueError(f"独立格 quality 非 clear：p{page} R{r['row_no']} {r['field']}")
            else:
                m = re.fullmatch(r"(\d+)-(\d+)", r["span"])
                if not m or not (int(m.group(1)) < int(m.group(2))):
                    raise ValueError(f"合并范围形式异常：{r['span']}")
                a, b = int(m.group(1)), int(m.group(2))
                if not a <= int(r["row_no"]) <= b:
                    raise ValueError(f"行号不在声明合并范围内：p{page} R{r['row_no']} {r['span']}")
                blocks[(page, idx, a, b)].append(r)
        # 几何合理性：D>2t>0 且 D-2t<Dp<D（G1 数据字典约束）
        for no in range(1, n + 1):
            g = {r["field"]: r["raw_value"] for r in page_rows if r["row_no"] == str(no)}
            d, t, dp = int(g[D02_FIELDS[0]]), int(g[D02_FIELDS[1]]), int(g[D02_FIELDS[5]])
            if not (d > 2 * t > 0 and d - 2 * t < dp < d):
                raise ValueError(f"p{page} R{no} 几何不合理 D={d} t={t} Dp={dp}")
    for (page, idx, a, b), group in blocks.items():
        if sorted(int(r["row_no"]) for r in group) != list(range(a, b + 1)):
            raise ValueError(f"合并块行号不连续：p{page} {D02_FIELDS[idx]} {a}-{b}")
        if len({r["raw_value"] for r in group}) != 1 or len({r["unit"] for r in group}) != 1:
            raise ValueError(f"合并块不同值或不同单位：p{page} {D02_FIELDS[idx]} {a}-{b}")
        for r in group:
            if int(r["row_no"]) == a:
                if r["quality"] != "clear" or f"合并单元格跨行{a}-{b}（首行）" not in r["note"]:
                    raise ValueError(f"合并块首行标记不符：p{page} R{a} {r['field']}")
            else:
                if r["quality"] != "shared" or f"合并单元格跨行{a}-{b}，共享自第{a}行" not in r["note"]:
                    raise ValueError(f"合并块共享行标记不符：p{page} R{r['row_no']} {r['field']}")
    for r in rows:
        if r["span"] == "1" and "合并单元格跨行" in r["note"]:
            raise ValueError(f"独立格误带合并注：p{r['pdf_page']} R{r['row_no']} {r['field']}")

    # coverage.csv 与从 raw.csv 重算值逐项核对
    with (D02_DIR / "coverage.csv").open(encoding="utf8", newline="") as stream:
        cov_rows = list(csv.DictReader(stream, strict=True))
    if not cov_rows or list(cov_rows[0]) != D02_COV_COLS:
        raise ValueError("D02 coverage.csv 表头不符")
    if [c["pdf_page"] for c in cov_rows] != sorted(PAGES):
        raise ValueError("D02 coverage.csv 页序或页覆盖不符")
    for c in cov_rows:
        p = c["pdf_page"]
        printed, table_id, n = PAGES[p]
        prs = by_page[p]
        q = Counter(r["quality"] for r in prs)
        nb = sum(1 for (pp, idx, a, b) in blocks if pp == p)
        expected_cov = {
            "printed_page": printed, "table_id": table_id,
            "title": "PHC桩桩身承载力表" + ("" if p == "24" else "（续）"),
            "groups": str(D02_GROUPS[p]), "data_rows": str(n), "row_range": f"1-{n}",
            "fields": "17", "expected_cells": str(n * 17), "recorded_cells": str(len(prs)),
            "clear": str(q["clear"]), "shared": str(q["shared"]), "uncertain": "0", "missing": "0",
            "unique_keys": str(len({(r["row_no"], r["field"]) for r in prs})),
            "duplicate_keys": "0", "variant_duplicate_keys": "0", "merge_blocks": str(nb),
        }
        for key, want in expected_cov.items():
            if c[key] != want:
                raise ValueError(f"coverage.csv p{p} {key}={c[key]!r}，重算 {want!r}")
        if not c["note"].strip():
            raise ValueError(f"coverage.csv p{p} note 为空")
        per_page[p] = {"rows": n, "clear": q["clear"], "shared": q["shared"], "merged_blocks": nb,
                       "merged_records": sum(b - a + 1 for (pp, idx, a, b) in blocks if pp == p)}

    quality = Counter(r["quality"] for r in rows)
    summary = {
        "records": len(rows), "pages": len(by_page), "rows_per_page": {p: PAGES[p][2] for p in sorted(PAGES)},
        "variants": len({(r["pdf_page"], r["row_no"]) for r in rows}),
        "distinct_variants": len({r["variant"] for r in rows}),
        "quality": dict(quality), "merged_blocks": len(blocks),
        "merged_records": sum(len(g) for g in blocks.values()),
        "alt_rebar_rows": alt_rows, "watermark_note_cells": watermark_cells,
        "coverage_rows_verified": len(cov_rows), "per_page": per_page,
        "stirrup_notation": sorted({r["raw_value"] for r in rows if r["field"] == D02_FIELDS[4]}),
    }
    return summary


def canon_value(value: str) -> str:
    """把两包的排版差异归一到同一写法：Unicode 上标→^D/^b，全角括号→ASCII 括号。"""
    return (value.replace("ᴰ", "^D").replace("ᵇ", "^b")
            .replace("（", "(").replace("）", ")"))


def canon_span_d01(span: str) -> str:
    m = re.fullmatch(r"R(\d+)(?:-R(\d+))?", span)
    if not m:
        raise ValueError(f"D01 span 形式异常：{span}")
    return "1" if m.group(2) is None else f"{m.group(1)}-{m.group(2)}"


def _indexed(rows: list[dict], fields: list[str]) -> dict:
    out = {}
    for r in rows:
        key = (r["pdf_page"], r["row_no"], r["field"])
        if key in out:
            raise ValueError(f"重复键：{key}")
        if r["field"] not in fields:
            raise ValueError(f"字段名不在约定清单：{r['field']!r}")
        out[key] = r
    return out


def reconcile(d01_rows: list[dict] | None = None, d02_rows: list[dict] | None = None) -> dict:
    """D01/D02 按 (页,行,字段序号) 逐格对账；排版差异与实质数值冲突分开计数。"""
    d01 = read_d01() if d01_rows is None else d01_rows
    d02 = read_d02() if d02_rows is None else d02_rows
    if [r["field"] for r in d01[:17]] != D01_FIELDS or [r["field"] for r in d02[:17]] != D02_FIELDS:
        raise ValueError("字段顺序与归档口径不符")
    Araw = _indexed(d01, D01_FIELDS)
    Braw = _indexed(d02, D02_FIELDS)
    # 两包子标题分隔符不同，按原表从左到右的字段序号对齐 (页,行,字段)
    pos01 = {f: i for i, f in enumerate(D01_FIELDS)}
    pos02 = {f: i for i, f in enumerate(D02_FIELDS)}
    A = {(p, r, pos01[f]): row for (p, r, f), row in Araw.items()}
    B = {(p, r, pos02[f]): row for (p, r, f), row in Braw.items()}
    if len(d01) != 1173 or len(d02) != 1173 or set(A) != set(B):
        raise ValueError("两包键集合不一致")

    stats = Counter()
    conflicts = []
    notation_by_field = Counter()
    unit_conflicts, variant_conflicts, meta_conflicts, span_conflicts, quality_conflicts = [], [], [], [], []
    quality_pairs = Counter()
    source_relation = Counter()
    blocks_d01 = defaultdict(list)
    blocks_d02 = defaultdict(list)
    for key in sorted(A, key=lambda k: (int(k[0]), int(k[1]), k[2])):
        page, row_no, idx = key
        ra, rb = A[key], B[key]
        stats["cells"] += 1
        va, vb = ra["raw_value"], rb["raw_value"]
        if va == vb:
            stats["identical_raw"] += 1
        elif canon_value(va) == canon_value(vb):
            stats["notation_only"] += 1
            notation_by_field[D02_FIELDS[idx]] += 1
        else:
            stats["value_conflicts"] += 1
            conflicts.append({"pdf_page": page, "row_no": row_no, "field": D02_FIELDS[idx],
                              "d01": va, "d02": vb})
        if ra["unit"] != rb["unit"]:
            unit_conflicts.append((key, ra["unit"], rb["unit"]))
        if ra["variant"] != rb["variant"]:
            variant_conflicts.append((key, ra["variant"], rb["variant"]))
        if (ra["printed_page"], ra["table_id"]) != (rb["printed_page"], rb["table_id"]):
            meta_conflicts.append(key)
        # source: D01 为原 PDF 文件名，D02 为图集号前缀
        if ra["source"].startswith(rb["source"]) and rb["source"] == "23G409":
            source_relation["D01文件名以D02图集号开头"] += 1
        else:
            source_relation["异常"] += 1
        sa = canon_span_d01(ra["span"])
        if sa != rb["span"]:
            span_conflicts.append((key, ra["span"], rb["span"]))
        # quality 口径：D01 合并块覆盖的每一行（含首行）都记 shared；D02 首行 clear、其余 shared
        if sa == "1":
            exp_pair = ("clear", "clear")
        else:
            a = int(sa.split("-")[0])
            exp_pair = ("shared", "clear" if int(row_no) == a else "shared")
            blocks_d01[(page, idx, sa)].append(int(row_no))
            b = int(sa.split("-")[1])
            blocks_d02[(page, idx, rb["span"])].append(int(row_no))
        quality_pairs[(ra["quality"], rb["quality"])] += 1
        if (ra["quality"], rb["quality"]) != exp_pair:
            quality_conflicts.append((key, ra["quality"], rb["quality"], exp_pair))
    # 合并块集合与行覆盖
    if blocks_d01 != blocks_d02:
        span_conflicts.append(("merged-block-sets-differ", len(blocks_d01), len(blocks_d02)))
    for (page, idx, span), rns in blocks_d02.items():
        a, b = map(int, span.split("-"))
        if rns != list(range(a, b + 1)):
            span_conflicts.append(("block-not-contiguous", page, D02_FIELDS[idx], span))
    stats["value_conflicts"] = len(conflicts)
    stats["merged_blocks"] = len(blocks_d02)
    stats["merged_records"] = sum(len(v) for v in blocks_d02.values())
    stats["blocks_identical"] = blocks_d01 == blocks_d02
    stats["unit_conflicts"] = len(unit_conflicts)
    stats["variant_conflicts"] = len(variant_conflicts)
    stats["metadata_conflicts"] = len(meta_conflicts)
    stats["span_conflicts"] = len(span_conflicts)
    stats["quality_convention_conflicts"] = len(quality_conflicts)
    return {
        "stats": dict(stats),
        "notation_by_field": dict(notation_by_field),
        "value_conflicts": conflicts,
        "quality_pairs_d01_d02": {f"{a}/{b}": n for (a, b), n in sorted(quality_pairs.items())},
        "source_relation": dict(source_relation),
        "span_conflicts": span_conflicts[:20],
        "quality_conflicts": quality_conflicts[:20],
    }


if __name__ == "__main__":
    result = {"structure": structure(), "reconcile": reconcile()}
    print(json.dumps(result, ensure_ascii=False, indent=2))
