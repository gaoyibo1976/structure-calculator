"""D04 主审独立复核：四样本计数、误差预算与像素→数据坐标回算。"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D04 = ROOT / "incoming/D04"
SAMPLES = ("S01", "S02", "S03", "S04")
POINT_FIELDS = ["x_px", "y_px", "n_kn", "m_knm", "dn_kn", "dm_knm", "segment", "quality"]


def _csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def sample_check(sample: str) -> dict:
    """逐样本回算并核对覆盖、误差与预算。返回值只作复核摘要。"""
    base = D04 / sample
    points = _csv(base / "points.csv")
    raw = _csv(base / "raw_points_px.csv")
    cal = json.loads((base / "calibration.json").read_text(encoding="utf8"))
    width = json.loads((base / "line_width.json").read_text(encoding="utf8"))
    map_x, map_y = cal["mapping"]["x_px"], cal["mapping"]["y_px"]
    budget = cal["uncertainty_budget"]
    if len(points) != len(raw) or not points:
        raise ValueError(f"{sample} 点数或原始点数不一致")
    if list(points[0]) != POINT_FIELDS:
        raise ValueError(f"{sample} points 列不符")
    quality_count = {"normal": 0, "uncertain": 0}
    max_roundtrip = 0.0
    budget_bad = 0
    for raw_row, point in zip(raw, points):
        quality = point["quality"]
        quality_count[quality] += 1
        m = (float(point["x_px"]) - map_x["intercept"]) / map_x["slope_per_kNm"]
        n = (float(point["y_px"]) - map_y["intercept"]) / map_y["slope_per_kN"]
        max_roundtrip = max(max_roundtrip, abs(m - float(point["m_knm"])),
                            abs(n - float(point["n_kn"])))
        key = "normal" if quality == "normal" else "heavy_overlap"
        if (abs(float(point["dn_kn"]) - budget[key]["dn_kN"]) > 1e-9 or
                abs(float(point["dm_knm"]) - budget[key]["dm_kNm"]) > 1e-9):
            budget_bad += 1
        if point["segment"] != raw_row["segment"] or quality != raw_row["quality"]:
            raise ValueError(f"{sample} 原始点与 points 不一致")

    # 误差包络 = 留出最大残差 + 线宽半宽 + 人工选点半宽；逐档核对.
    measured_max = max(m["threshold_core_half_px"] for m in width["measurements"])
    adopted = budget["line_width"]["adopted_half_px"]
    budgets_ok = measured_max <= adopted + 1e-9 and adopted - measured_max < 0.06
    for q, pick_key in (("normal", "normal"), ("heavy_overlap", "heavy_overlap")):
        expected_n = round((budget["calibration_holdout_max_N_px"] + adopted
                            + budget["manual_pick_half_px"][pick_key]) / abs(map_y["slope_per_kN"]), 1)
        expected_m = round((budget["calibration_holdout_max_M_px"] + adopted
                            + budget["manual_pick_half_px"][pick_key]) / map_x["slope_per_kNm"], 1)
        budgets_ok &= (abs(expected_n - budget[q]["dn_kN"]) < 0.06 and
                       abs(expected_m - budget[q]["dm_kNm"]) < 0.06)
    return {
        "sample": sample, "points": len(points), "normal": quality_count["normal"],
        "uncertain": quality_count["uncertain"], "max_roundtrip": round(max_roundtrip, 4),
        "budget_bad": budget_bad, "adopted_half_px": adopted, "budgets_ok": bool(budgets_ok),
        "holdout_x_max_abs_px": cal["holdout_evaluation"]["x_max_abs_px"],
        "holdout_y_max_abs_px": cal["holdout_evaluation"]["y_max_abs_px"],
    }


def summary() -> dict:
    """全部四样本汇总；coverage.csv 的计数和极值与 points 独立重算一致。"""
    rows = {r["sample_id"]: r for r in _csv(D04 / "coverage.csv")}
    checks = [sample_check(s) for s in SAMPLES]
    for check in checks:
        row = rows[check["sample"]]
        values = _csv(D04 / check["sample"] / "points.csv")
        ns = [float(p["n_kn"]) for p in values]
        ms = [float(p["m_knm"]) for p in values]
        ok = (int(row["point_count"]) == check["points"]
              and int(row["normal_count"]) == check["normal"]
              and int(row["uncertain_count"]) == check["uncertain"]
              and abs(float(row["n_min_kn"]) - min(ns)) <= 0.051
              and abs(float(row["n_max_kn"]) - max(ns)) <= 0.051
              and abs(float(row["m_min_knm"]) - min(ms)) <= 0.051
              and abs(float(row["m_max_knm"]) - max(ms)) <= 0.051)
        if not ok:
            raise ValueError(f"{check['sample']} coverage 与 points 不一致")
    return {"samples": checks, "total_points": sum(c["points"] for c in checks),
            "total_normal": sum(c["normal"] for c in checks),
            "total_uncertain": sum(c["uncertain"] for c in checks)}


if __name__ == "__main__":
    print(json.dumps(summary(), ensure_ascii=False, indent=2))
