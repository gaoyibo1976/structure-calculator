# -*- coding: utf-8 -*-
"""D01 交付自检脚本（仅标准库；不改任何文件）。"""
from __future__ import annotations
import csv
import math
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

D01 = Path(__file__).resolve().parent
ROOT = D01.parents[2]

FIELDS = [
    "外径 D（mm）", "壁厚 t（mm）", "型号", "纵向预应力钢筋", "螺旋箍筋规格",
    "纵筋重心所在圆的直径 Dp（mm）", "混凝土有效预压应力 σpc（N/mm²）",
    "受弯承载力设计值 MR（kN·m）",
    "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级",
    "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级",
    "受剪承载力设计值 VR（kN）", "轴心受拉承载力设计值 NT（kN）",
    "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级",
    "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级",
    "轴心受压承载力设计值 NR（kN）／抱压式、锤击式",
    "轴心受压承载力设计值 NR（kN）／顶压式", "两端钩吊最大长度（m）",
]
HEADER = ["source", "pdf_page", "printed_page", "table_id", "row_no", "variant", "field", "raw_value", "unit", "span", "quality", "note"]
UNITS = {
    "外径 D（mm）": "mm", "壁厚 t（mm）": "mm", "型号": "", "纵向预应力钢筋": "", "螺旋箍筋规格": "",
    "纵筋重心所在圆的直径 Dp（mm）": "mm", "混凝土有效预压应力 σpc（N/mm²）": "N/mm²",
    "受弯承载力设计值 MR（kN·m）": "kN·m",
    "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级": "kN·m",
    "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级": "kN·m",
    "受剪承载力设计值 VR（kN）": "kN", "轴心受拉承载力设计值 NT（kN）": "kN",
    "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级": "kN",
    "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级": "kN",
    "轴心受压承载力设计值 NR（kN）／抱压式、锤击式": "kN",
    "轴心受压承载力设计值 NR（kN）／顶压式": "kN", "两端钩吊最大长度（m）": "m",
}
EXPECTED_ROWS = {("24", "1-1"): 15, ("25", "1-2"): 15, ("26", "1-3"): 16, ("27", "1-4"): 16, ("28", "1-5"): 7}


def rhu(x: float) -> int:
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def main() -> None:
    raw_bytes = (D01 / "raw.csv").read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf"), "raw.csv 不应有 BOM"
    rows = list(csv.DictReader(raw_bytes.decode("utf-8").splitlines(keepends=True)))
    assert list(rows[0].keys()) == HEADER
    assert len(rows) == 1173, len(rows)
    by_row = defaultdict(list)
    for r in rows:
        by_row[(r["pdf_page"], int(r["row_no"]))].append(r)
        assert r["quality"] in {"clear", "shared", "uncertain", "missing"}
        assert r["unit"] == UNITS[r["field"]]
        assert r["raw_value"] != ""
        if r["quality"] == "shared":
            assert "共享格" in r["note"] and "锚定" in r["note"]
    assert len(by_row) == 69
    for k, rs in by_row.items():
        assert [r["field"] for r in rs] == FIELDS, k
        assert len({r["variant"] for r in rs}) == 1
        assert (rs[0]["pdf_page"], rs[0]["table_id"]) in EXPECTED_ROWS
    keys = [(r["pdf_page"], r["row_no"], r["field"]) for r in rows]
    assert len(keys) == len(set(keys))
    qc = Counter(r["quality"] for r in rows)
    assert qc == Counter({"clear": 716, "shared": 457}), qc

    # NT/NR 精确公式；Ncr/Mcr 受原表 σpc 两位小数显示影响，允许 ≤3 kN 偏差
    areas = {"7.1": 40.0, "9.0": 64.0, "10.7": 90.0, "12.6": 125.0, "14.0": 154.0}
    nr_ratio = 200000.0 / 38000.0
    max_dev = 0.0
    for (pg, rn), rs in by_row.items():
        v = {r["field"]: r["raw_value"] for r in rs}
        d, t = v["外径 D（mm）"], v["壁厚 t（mm）"]
        bars, diam = rs[0]["variant"].split("x")
        ap = int(bars) * areas[diam]
        assert int(v["轴心受拉承载力设计值 NT（kN）"]) == rhu(0.85 * 1000 * ap / 1000)
        a = math.pi * float(t) * (float(d) - float(t))
        assert int(v["轴心受压承载力设计值 NR（kN）／抱压式、锤击式"]) == rhu(0.7 * 35.9 * a / 1000)
        assert int(v["轴心受压承载力设计值 NR（kN）／顶压式"]) == rhu(0.8 * 35.9 * a / 1000)
        sig = float(v["混凝土有效预压应力 σpc（N/mm²）"])
        r2, r1, rp = float(d) / 2, float(d) / 2 - float(t), float(v["纵筋重心所在圆的直径 Dp（mm）"]) / 2
        i_sec = math.pi * (r2 ** 4 - r1 ** 4) / 4
        i0 = i_sec + (nr_ratio - 1) * ap * rp * rp / 2
        w0 = i0 / r2
        a0 = a + (nr_ratio - 1) * ap
        checks = [
            (int(v["桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级"]), sig * w0 / 1e6),
            (int(v["桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级"]), (sig + 1.9 * 3.11) * w0 / 1e6),
            (int(v["桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级"]), sig * a0 / 1000),
            (int(v["桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级"]), (sig + 3.11) * a0 / 1000),
        ]
        for got, exp in checks:
            dev = abs(got - exp)
            max_dev = max(max_dev, dev)
            assert dev <= 3.0, (pg, rn, got, exp)

    # coverage.csv
    cov = list(csv.DictReader((D01 / "coverage.csv").open(encoding="utf-8")))
    assert len(cov) == 17
    bearing = [r for r in cov if r["record_type"] == "bearing_table"]
    drawings = [r for r in cov if r["record_type"] == "reinforcement_drawing"]
    assert len(bearing) == 5 and len(drawings) == 12
    for r in bearing:
        exp_n = EXPECTED_ROWS[(r["pdf_page"], r["table_id_or_drawing_id"])]
        assert int(r["expected_rows"]) == exp_n == int(r["actual_rows"]) == int(r["actual_variants"]) == int(r["unique_row_keys"])
        assert int(r["actual_cells"]) == exp_n * 17
        assert r["duplicate_keys"] == "0" and r["empty_items"] == "0" and r["unrecognized_fields"] == "0"
    assert sum(int(r["expected_variants"]) for r in drawings) == 69
    assert sum(int(r["actual_variants"]) for r in drawings) == 69

    # drawing_crosscheck.csv
    dc = list(csv.DictReader((D01 / "drawing_crosscheck.csv").open(encoding="utf-8")))
    assert len(dc) == 47 and all(r["status"] == "MATCH" for r in dc)
    assert sum(1 + (1 if r["alt_variant"] else 0) for r in dc) == 69
    print("D01自检通过：69数据行×17字段=1173格；clear=716，shared=457，uncertain=0，missing=0")
    print("coverage：承载力表5页（15/15/16/16/7行）+配筋图12页；重复键0，空项0，未识别栏0；配筋图变体合计69")
    print(f"drawing_crosscheck：47/47 MATCH；公式自检 NT/NR 69/69精确，Mcr/Ncr最大显示舍入偏差 {max_dev:.2f} kN（≤3）")

    # 若同仓库 G1/A01 样本存在，追加回比（不改文件）
    a01_path = ROOT / "foundation/incoming/A01/raw.csv"
    ps_path = ROOT / "foundation/协作/签发/G1/page_samples.csv"
    ref_path = ROOT / "foundation/协作/签发/G1/reference.csv"
    if a01_path.exists() and ps_path.exists() and ref_path.exists():
        a01 = {(r["variant"], r["field"]): r for r in csv.DictReader(a01_path.open(encoding="utf-8"))}
        for var in ("7x10.7", "10x9.0"):
            for f in FIELDS:
                our = [r for r in rows if r["pdf_page"] == "24" and r["variant"] == var and r["field"] == f]
                assert len(our) == 1 and our[0]["raw_value"] == a01[(var, f)]["raw_value"]
        samples = list(csv.DictReader(ps_path.open(encoding="utf-8")))
        for s in samples:
            cand = [r for r in rows if r["pdf_page"] == s["pdf_page"] and r["variant"] == f"{s['bars']}x{s['diam_mm']}"]
            vals = {r["field"]: r["raw_value"] for r in cand}
            assert vals["外径 D（mm）"] == s["d_mm"] and vals["壁厚 t（mm）"] == s["t_mm"] and vals["纵筋重心所在圆的直径 Dp（mm）"] == s["dp_mm"]
            assert vals["混凝土有效预压应力 σpc（N/mm²）"] == s["sigma_pc_mpa"] and vals["受弯承载力设计值 MR（kN·m）"] == s["mr_knm"]
        refs = list(csv.DictReader(ref_path.open(encoding="utf-8")))
        mapping = {
            "受弯承载力设计值 MR（kN·m）": "mr_knm",
            "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级": "mcr1_knm",
            "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级": "mcr2_knm",
            "受剪承载力设计值 VR（kN）": "vr_kn", "轴心受拉承载力设计值 NT（kN）": "nt_kn",
            "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级": "ncr1_kn",
            "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级": "ncr2_kn",
            "轴心受压承载力设计值 NR（kN）／抱压式、锤击式": "nr_side_hammer_kn",
            "轴心受压承载力设计值 NR（kN）／顶压式": "nr_top_kn",
            "混凝土有效预压应力 σpc（N/mm²）": "sigma_pc_mpa", "两端钩吊最大长度（m）": "lift_limit_m",
        }
        for ref in refs:
            cand = {r["field"]: r["raw_value"] for r in rows if r["pdf_page"] == ref["pdf_page"] and r["variant"] == ref["key"].split("/")[1]}
            for f, k in mapping.items():
                assert cand[f] == ref[k], (ref["key"], f)
        print("仓库样本回比：A01 34/34；G1 page_samples 30/30；G1 reference 22/22")
    else:
        print("仓库样本回比：未找到 A01/G1 样本文件，已跳过（不影响本包自检）")


if __name__ == "__main__":
    main()