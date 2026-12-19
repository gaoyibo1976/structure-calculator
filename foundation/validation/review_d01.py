"""D01 主审独立复核：PHC 全库原表录入、样本回比和公式诊断。

只读 foundation/incoming/D01 与 G1/A01 已核样本，不运行交付自检脚本。
"""
import csv
import math
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "incoming/D01"
G1 = ROOT / "协作/签发/G1"
INPUT = ROOT / "incoming/A01/raw.csv"

HEADER = ["source", "pdf_page", "printed_page", "table_id", "row_no", "variant",
          "field", "raw_value", "unit", "span", "quality", "note"]
FIELDS = [
    "外径 D（mm）", "壁厚 t（mm）", "型号", "纵向预应力钢筋", "螺旋箍筋规格",
    "纵筋重心所在圆的直径 Dp（mm）", "混凝土有效预压应力 σpc（N/mm²）",
    "受弯承载力设计值 MR（kN·m）", "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级",
    "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级", "受剪承载力设计值 VR（kN）",
    "轴心受拉承载力设计值 NT（kN）", "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级",
    "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级",
    "轴心受压承载力设计值 NR（kN）／抱压式、锤击式", "轴心受压承载力设计值 NR（kN）／顶压式",
    "两端钩吊最大长度（m）",
]
PAGES = {"24": ("17", "1-1", 15), "25": ("18", "1-2", 15), "26": ("19", "1-3", 16),
         "27": ("20", "1-4", 16), "28": ("21", "1-5", 7)}
UNITS = {
    "外径 D（mm）": "mm", "壁厚 t（mm）": "mm", "型号": "", "纵向预应力钢筋": "",
    "螺旋箍筋规格": "", "纵筋重心所在圆的直径 Dp（mm）": "mm",
    "混凝土有效预压应力 σpc（N/mm²）": "N/mm²", "受弯承载力设计值 MR（kN·m）": "kN·m",
    "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级": "kN·m",
    "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级": "kN·m",
    "受剪承载力设计值 VR（kN）": "kN", "轴心受拉承载力设计值 NT（kN）": "kN",
    "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级": "kN",
    "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级": "kN",
    "轴心受压承载力设计值 NR（kN）／抱压式、锤击式": "kN",
    "轴心受压承载力设计值 NR（kN）／顶压式": "kN", "两端钩吊最大长度（m）": "m",
}


def read_raw() -> list[dict]:
    with (DATA / "raw.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream, strict=True))
    if list(rows[0]) != HEADER:
        raise ValueError("raw.csv 表头不符")
    return rows


def structure() -> dict:
    """核对唯一键、页覆盖、字段顺序、变体、单位、合并范围和质量计数。"""
    rows = read_raw()
    if len(rows) != 1173 or any(None in r.values() for r in rows):
        raise ValueError("行数或列数不符")
    if len({(r["pdf_page"], r["row_no"], r["field"]) for r in rows}) != 1173:
        raise ValueError("唯一键重复")
    by_page = defaultdict(list)
    for r in rows:
        by_page[r["pdf_page"]].append(r)
    if set(by_page) != set(PAGES):
        raise ValueError("页覆盖不符")
    for page, (printed, table_id, n) in PAGES.items():
        page_rows = by_page[page]
        if len(page_rows) != n * 17 or {r["printed_page"] for r in page_rows} != {printed}:
            raise ValueError(f"页 {page} 行数或印刷页不符")
        if {r["table_id"] for r in page_rows} != {table_id}:
            raise ValueError(f"页 {page} 图号不符")
        for no in range(1, n + 1):
            group = [r for r in page_rows if r["row_no"] == str(no)]
            if [r["field"] for r in group] != FIELDS or len({r["variant"] for r in group}) != 1:
                raise ValueError(f"页 {page} 行 {no} 字段顺序或变体不符")
            for r in group:
                if r["unit"] != UNITS[r["field"]] or not r["raw_value"].strip():
                    raise ValueError(f"单位或空值：{r}")
                if r["field"] == "纵向预应力钢筋":
                    cleaned = r["raw_value"].replace("（", "").replace("）", "")
                    bars, diameter = cleaned.split("φ")
                    if r["variant"] != bars + "x" + diameter.lstrip("^D"):
                        raise ValueError(f"变体不一致：{r['variant']} / {cleaned}")
                if r["quality"] == "clear" and r["span"] != "R" + r["row_no"]:
                    raise ValueError(f"clear span 不符：{r}")
                if r["quality"] == "shared":
                    if not ("共享格" in r["note"] and "锚定" in r["note"]):
                        raise ValueError(f"shared 说明缺失：{r}")
    # shared 组：范围长度、连续行号、同值、锚定首行
    groups = defaultdict(list)
    for r in rows:
        if r["quality"] == "shared":
            spans = r["span"].split("-")
            if len(spans) != 2 or not (spans[0].startswith("R") and spans[1].startswith("R")):
                raise ValueError(f"shared span 形式：{r['span']}")
            start, end = int(spans[0][1:]), int(spans[1][1:])
            groups[(r["pdf_page"], r["field"], start, end)].append(r)
            if f"第{start}行" not in r["note"].replace(" ", ""):
                raise ValueError(f"锚定行不符：{r['note'][:30]}")
    for (page, field, start, end), group in groups.items():
        if (len(group) != end - start + 1 or
                sorted(int(r["row_no"]) for r in group) != list(range(start, end + 1)) or
                len({r["raw_value"] for r in group}) != 1):
            raise ValueError(f"shared 组不符：{page} {field} R{start}-R{end}")
    quality = Counter(r["quality"] for r in rows)
    return dict(rows=len(rows), pages=len(by_page), rows_per_page={p: PAGES[p][2] for p in PAGES},
                variants=len({(r["pdf_page"], r["row_no"]) for r in rows}),
                quality=dict(quality), shared_groups=len(groups))


def _by_row(rows: list[dict]) -> dict[tuple[str, str], dict[str, str]]:
    out: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)
    for r in rows:
        out[(r["pdf_page"], r["row_no"])][r["field"]] = r["raw_value"]
    return out


def compare_samples() -> dict:
    """与 G1 的 30 行、2 条参考以及 A01 的 34 格独立回比。"""
    rows = read_raw()
    byrow = _by_row(rows)
    variant = {(r["pdf_page"], r["row_no"]): r["variant"] for r in rows
               if r["field"] == FIELDS[3]}
    count = 0
    with (G1 / "page_samples.csv").open(encoding="utf8", newline="") as stream:
        for s in csv.DictReader(stream):
            hit = [v for (page, no), v in byrow.items()
                   if page == s["pdf_page"]
                   and variant[(page, no)] == f"{s['bars']}x{s['diam_mm']}"]
            if len(hit) != 1:
                raise ValueError("page_sample 无法唯一匹配")
            v = hit[0]
            for col, field in (("d_mm", FIELDS[0]), ("t_mm", FIELDS[1]), ("dp_mm", FIELDS[5]),
                               ("sigma_pc_mpa", FIELDS[6]), ("mr_knm", FIELDS[7])):
                if v[field] != s[col]:
                    raise ValueError(f"page_sample 差异：{s['pdf_page']} {s['bars']}x{s['diam_mm']} {field}")
            count += 1
    ref_keys = ("sigma_pc_mpa", "mr_knm", "mcr1_knm", "mcr2_knm", "vr_kn", "nt_kn",
                "ncr1_kn", "ncr2_kn", "nr_side_hammer_kn", "nr_top_kn", "lift_limit_m")
    ref_fields = (FIELDS[6], FIELDS[7], FIELDS[8], FIELDS[9], FIELDS[10], FIELDS[11],
                  FIELDS[12], FIELDS[13], FIELDS[14], FIELDS[15], FIELDS[16])
    with (G1 / "reference.csv").open(encoding="utf8", newline="") as stream:
        for ref in csv.DictReader(stream):
            v = byrow[(ref["pdf_page"], ref["source_row"])]
            if variant[(ref["pdf_page"], ref["source_row"])] != ref["key"].split("/")[1]:
                raise ValueError("reference 变体不符")
            if any(v[f] != ref[k] for k, f in zip(ref_keys, ref_fields)):
                raise ValueError("reference 数值差异")
    with INPUT.open(encoding="utf8", newline="") as stream:
        for a in csv.DictReader(stream):
            if a["pdf_page"] != "24":
                continue
            hit = [r for r in rows if r["pdf_page"] == "24"
                   and r["variant"] == a["variant"] and r["field"] == a["field"]]
            if len(hit) != 1 or hit[0]["raw_value"] != a["raw_value"]:
                raise ValueError("A01 差异")
    return dict(page_samples=count, reference_cells=2 * len(ref_keys), a01_cells=34)


def formula_check() -> dict:
    """以 G1 字典复算 NT/NR；Mcr/Ncr 以两位小数 σpc 诊断显示舍入。"""
    rows = read_raw()
    byrow = _by_row(rows)
    area = {"7.1": 40.0, "9.0": 64.0, "10.7": 90.0, "12.6": 125.0, "14.0": 154.0}
    nt_bad = nr_bad = 0
    deviations = []
    for (page, no), v in byrow.items():
        d, t = float(v[FIELDS[0]]), float(v[FIELDS[1]])
        bars, diameter = next(r["variant"] for r in rows if r["pdf_page"] == page
                              and r["row_no"] == no and r["field"] == FIELDS[3]).split("x")
        ap = int(bars) * area[diameter]
        a = math.pi * t * (d - t)
        rhu = lambda x: int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if int(v[FIELDS[11]]) != rhu(0.85 * 1000 * ap / 1000):
            nt_bad += 1
        if (int(v[FIELDS[14]]) != rhu(0.7 * 35.9 * a / 1000) or
                int(v[FIELDS[15]]) != rhu(0.8 * 35.9 * a / 1000)):
            nr_bad += 1
        sig, dp = float(v[FIELDS[6]]), float(v[FIELDS[5]])
        r2, r1, rp = d / 2, d / 2 - t, dp / 2
        i0 = math.pi * (r2 ** 4 - r1 ** 4) / 4 + (200000 / 38000 - 1) * ap * rp * rp / 2
        w0, a0 = i0 / r2, a + (200000 / 38000 - 1) * ap
        expected = (sig * w0 / 1e6, (sig + 1.9 * 3.11) * w0 / 1e6,
                    sig * a0 / 1000, (sig + 3.11) * a0 / 1000)
        got = tuple(int(v[FIELDS[i]]) for i in (8, 9, 12, 13))
        for name, g, e in zip(("Mcr1", "Mcr2", "Ncr1", "Ncr2"), got, expected):
            if abs(g - round(e)) > 1:
                deviations.append((page, no, name, g, round(e, 2), g - round(e)))
    bad_rows = {d[0:2] for d in deviations}
    return dict(nt_ok=len(byrow) - nt_bad, nr_ok=len(byrow) - nr_bad,
                within_1=len(byrow) - len(bad_rows), rows=len(byrow),
                deviations=deviations, max_abs=round(max(abs(d[-1]) for d in deviations), 2))


if __name__ == "__main__":
    import json
    print(json.dumps({"structure": structure(), "samples": compare_samples(),
                      "formula": formula_check()}, ensure_ascii=False, indent=2))
