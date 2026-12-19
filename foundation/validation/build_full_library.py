"""从已核 D01 原表重建 D03 结构的 PHC 全库输入与九项参考。

只把 23G409 第 24～28 页 PHC 原表作为来源：6 个输入列映射到 PileSpec，
9 个计算列写入参考 CSV；VR、钩吊长度仅存档，不伪造为已实现指标。
运行：python -B -m foundation.validation.build_full_library
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from foundation.core.models import NOMINAL_BAR_AREA_MM2

ROOT = Path(__file__).resolve().parents[1]
D01_RAW = ROOT / "incoming/D01/raw.csv"
G1_INPUTS = ROOT / "协作/签发/G1/inputs.json"
INPUT_PATH = ROOT / "data/inputs/full_phc.json"
REFERENCE_PATH = ROOT / "data/reference/full_phc.csv"

REFERENCE_COLUMNS = {
    "sigma_pc_mpa": "混凝土有效预压应力 σpc（N/mm²）",
    "mr_knm": "受弯承载力设计值 MR（kN·m）",
    "mcr1_knm": "桩身抗裂弯矩 Mcr（kN·m）／一级裂缝控制等级",
    "mcr2_knm": "桩身抗裂弯矩 Mcr（kN·m）／二级裂缝控制等级",
    "nt_kn": "轴心受拉承载力设计值 NT（kN）",
    "ncr1_kn": "桩身抗裂拉力 Ncr（kN）／一级裂缝控制等级",
    "ncr2_kn": "桩身抗裂拉力 Ncr（kN）／二级裂缝控制等级",
    "nr_side_hammer_kn": "轴心受压承载力设计值 NR（kN）／抱压式、锤击式",
    "nr_top_kn": "轴心受压承载力设计值 NR（kN）／顶压式",
}
REFERENCE_FIELDS = ["key", "pdf_page", "source_row", *REFERENCE_COLUMNS]


def _rows() -> list[dict[str, str]]:
    with D01_RAW.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def build() -> tuple[dict, list[dict[str, str]]]:
    rows = _rows()
    cells: dict[tuple[int, int], dict[str, str]] = {}
    for row in rows:
        page, number = int(row["pdf_page"]), int(row["row_no"])
        cells.setdefault((page, number), {})[row["field"]] = row["raw_value"]
    seed = json.loads(G1_INPUTS.read_text(encoding="utf-8-sig"))
    piles, reference = [], []
    for (page, number), values in sorted(cells.items()):
        matches = [r for r in rows if int(r["pdf_page"]) == page
                   and int(r["row_no"]) == number and r["field"] == "纵向预应力钢筋"]
        if len(matches) != 1:
            raise ValueError(f"第 {page}/{number} 行纵筋记录不唯一")
        variant = matches[0]["variant"]
        bars, diameter = variant.split("x")
        if diameter not in NOMINAL_BAR_AREA_MM2:
            raise ValueError(f"未登记公称面积的直径 {diameter}")
        d_mm, t_mm = int(values["外径 D（mm）"]), int(values["壁厚 t（mm）"])
        dp_mm = int(values["纵筋重心所在圆的直径 Dp（mm）"])
        key = f"PHC{d_mm}{values['型号']}{t_mm}/{variant}"
        piles.append({
            "key": key, "series": "PHC", "kind": values["型号"], "d_mm": d_mm,
            "t_mm": t_mm, "dp_mm": dp_mm, "bars": int(bars), "diam_mm": diameter,
            "bar_area_mm2": NOMINAL_BAR_AREA_MM2[diameter], "as_mm2": 0,
        })
        reference.append({"key": key, "pdf_page": str(page), "source_row": str(number),
                          **{name: values[field] for name, field in REFERENCE_COLUMNS.items()}})
    if len(cells) != 69 or len(piles) != 69 or len({p["key"] for p in piles}) != 69:
        raise ValueError("D01 全库应为 69 行、69 个唯一配筋键")
    keys = ("schema", "mode", "method", "material", "processes")
    inputs = {name: seed[name] for name in keys}
    inputs = {"schema": inputs["schema"], "mode": inputs["mode"], "method": inputs["method"],
              "material": inputs["material"], "piles": piles, "processes": inputs["processes"]}
    return inputs, reference


def write() -> None:
    inputs, reference = build()
    INPUT_PATH.write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with REFERENCE_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=REFERENCE_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(reference)


if __name__ == "__main__":
    write()
    print(f"inputs: {INPUT_PATH.relative_to(ROOT)}; reference: {REFERENCE_PATH.relative_to(ROOT)}")
