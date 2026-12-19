"""D03 候选主审独立复核：收件哈希、D01 全库冒烟与严格校验反例。

只读 D03 与已核 D01 原表，在临时目录写测试用全库 JSON，不修改正式输入。
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import tempfile
from collections import defaultdict
from pathlib import Path

from foundation.incoming.D03 import batch as d03batch
from foundation.incoming.D03 import catalog as d03cat

ROOT = Path(__file__).resolve().parents[1]
D03 = ROOT / "incoming/D03"
D01_RAW = ROOT / "incoming/D01/raw.csv"
G1_INPUTS = ROOT / "协作/签发/G1/inputs.json"
G1_REFERENCE = ROOT / "协作/签发/G1/reference.csv"
NOMINAL_AREA_MM2 = {"7.1": 40, "9.0": 64, "10.7": 90, "12.6": 125, "14.0": 154}
HASHES = {
    "catalog.py": "83a1dc3db909aa46d83656eb95cfd8b6e122c2a96d9cfa40f69280dbeb4081d1",
    "batch.py": "164cbf77f3b1d70fd846591131b74c68e10a2ef67d7ba22a686ef99244c9d9dd",
    "test_catalog.py": "3307585c8d980eb081a71cfcffeb7f321f6aa8a227f5bad492d345a91f5e5baa",
    "README.md": "54430262c77f835111d9a65c683a9e6490e827b1c37e39e0aff762019190ecbd",
}


def hashes_match() -> dict[str, bool]:
    """复验版本与 D03 README 所列哈希一致；README 自身哈希由主审记录。"""
    return {name: hashlib.sha256((D03 / name).read_bytes()).hexdigest() == digest
            for name, digest in HASHES.items()}


def full_library_dict() -> dict:
    """用已核 D01 原表重建 69 键 PHC-G1.1 结构，仅供 D03 全库冒烟。"""
    rows = list(csv.DictReader(D01_RAW.open(encoding="utf8", newline="")))
    by_row = defaultdict(dict)
    for row in rows:
        by_row[(row["pdf_page"], row["row_no"])][row["field"]] = row["raw_value"]
    seed = json.loads(G1_INPUTS.read_text(encoding="utf-8-sig"))
    piles = []
    for (page, no), values in by_row.items():
        variant_row, = [r for r in rows if r["pdf_page"] == page
                        and r["row_no"] == no and r["field"] == "纵向预应力钢筋"]
        variant = variant_row["variant"]
        bars, diameter = variant.split("x")
        d_mm, t_mm = int(values["外径 D（mm）"]), int(values["壁厚 t（mm）"])
        piles.append({
            "key": f"PHC{d_mm}{values['型号']}{t_mm}/{variant}",
            "series": "PHC", "kind": values["型号"], "d_mm": d_mm, "t_mm": t_mm,
            "dp_mm": int(values["纵筋重心所在圆的直径 Dp（mm）"]), "bars": int(bars),
            "diam_mm": diameter, "bar_area_mm2": NOMINAL_AREA_MM2[diameter], "as_mm2": 0,
        })
    return {**{k: seed[k] for k in ("schema", "mode", "method", "material", "processes")},
            "piles": piles}


def full_library_smoke() -> dict:
    """D01 69 行 -> 临时全库 JSON -> D03 严格装载并逐键选桩。"""
    data = full_library_dict()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "full.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
        loaded = d03cat.load_catalog(path)
        selections = d03cat.select_many(loaded, [p["key"] for p in data["piles"]])
        return {
            "piles": len(data["piles"]),
            "unique_keys": len({p["key"] for p in data["piles"]}),
            "loaded_keys": len(loaded.keys),
            "rejected": len(loaded.rejected),
            "issues": len(loaded.issues),
            "pile_types": len(loaded.pile_types()),
            "selected_ok": sum(s.status == "OK" for s in selections),
        }


def strictness_probes() -> dict:
    """记录主审在候选 D03 上复现的严格性缺口；集成前须补。"""
    raw = json.loads(G1_INPUTS.read_text(encoding="utf-8-sig"))
    # 1) 带尾随零的直径文本被 parse_key 接受，并能带着新键装入
    parsed = d03cat.parse_key("PHC400AB95/7x10.70")
    d1 = copy.deepcopy(raw)
    d1["piles"][0]["key"] = "PHC400AB95/7x10.70"
    d1["piles"][0]["diam_mm"] = "10.70"
    # 2) 同一物理变体 9.0 与 9.00 可并存，重复检查按字面键不报
    d2 = copy.deepcopy(raw)
    d2["piles"][1]["key"] = "PHC400AB95/10x9.00"
    d2["piles"][1]["diam_mm"] = "9.00"
    # 3) bar_area_mm2 只检正数，不与公称面积核对
    d3 = copy.deepcopy(raw)
    d3["piles"][0]["bar_area_mm2"] = 1
    out = {"parse_key_trailing_zero": parsed is not None}
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in (("trailing_zero", d1), ("dual_decimal", d2), ("wrong_bar_area", d3)):
            path = Path(tmp) / f"{name}.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
            loaded = d03cat.load_catalog(path)
            out[name] = {"keys": list(loaded.keys), "rejected": list(loaded.rejected)}
    return out


if __name__ == "__main__":
    print(json.dumps({"hashes": hashes_match(), "full_library": full_library_smoke(),
                      "strictness_probes": strictness_probes()},
                     ensure_ascii=False, indent=2))
