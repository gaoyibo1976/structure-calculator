"""R4 全库复核的主审定稿脚本。

读已核 D01 生成的 full_phc 输入/参考，跑生产入口的 69 项表值、69×3 候选曲线及
D03 集成批处理统计。只读参考用于比较，不返回参考给求解器。
"""
from __future__ import annotations

import json
from collections import Counter
from csv import DictReader
from pathlib import Path

from foundation.core.interaction import PROCESSES, Envelope
from foundation.core.models import SIGNED, Material
from foundation.core.phc_full import G4_SIGNED
from foundation.main import atlas_batch, atlas_catalog
from foundation.main.service import interaction_curve, solve_many
from foundation.validation.build_full_library import INPUT_PATH, REFERENCE_PATH, build
from foundation.validation.compare import compare_one

D04_DIR = Path(__file__).resolve().parents[1] / "incoming/D04"
D04_SAMPLES = {"S01": "PHC500AB120/12x10.7", "S02": "PHC600B130/16x12.6",
               "S03": "PHC1000C130/32x14.0", "S04": "PHC1200AB150/30x12.6"}


def summary() -> dict:
    inputs, reference = build()
    keys = [pile["key"] for pile in inputs["piles"]]
    catalog = atlas_catalog.load_catalog(INPUT_PATH)
    results = solve_many(INPUT_PATH, keys)
    statuses = Counter(result["status"] for result in results)
    cells = Counter()
    max_abs = {name: 0.0 for name in reference[0] if name not in ("key", "pdf_page", "source_row")}
    for result in results:
        compared = compare_one(result, REFERENCE_PATH)
        for name, cell in compared["items"].items():
            cells[cell["status"]] += 1
            if isinstance(cell["delta"], (int, float)):
                max_abs[name] = max(max_abs[name], abs(cell["delta"]))

    controls: dict[str, Counter] = {name: Counter() for name in PROCESSES}
    clipped: list[str] = []
    point_total = 0
    max_residual = 0.0
    max_alpha = 0.0
    curve_ok = 0
    for pile in G4_SIGNED:
        for process in PROCESSES:
            model = Envelope.build(pile, Material(), process)
            if model.alpha(model.axial_cap_kn) > 1.0:
                clipped.append(f"{pile.key}@{process}")
            curve = interaction_curve(INPUT_PATH, pile.key, process, 64)
            controls[process][curve["upper_control"]] += 1
            if curve["status"] == "OK":
                curve_ok += 1
                point_total += len(curve["points"])
                max_residual = max(max_residual,
                                   max(abs(p["residual_n"]) for p in curve["points"]))
                max_alpha = max(max_alpha, max(p["alpha"] for p in curve["points"]))

    report = atlas_batch.run_batch(INPUT_PATH, keys, REFERENCE_PATH)
    d04 = d04_crosscheck(catalog)
    return {
        "inputs": {"keys": len(catalog.keys), "pile_types": len(catalog.pile_types()),
                   "rejected": len(catalog.rejected), "issues": len(catalog.issues),
                   "reference_rows": len(reference), "signed_g4": len(G4_SIGNED),
                   "signed_g3_is_subset": all(pile in G4_SIGNED for pile in SIGNED)},
        "table": {"solve_status": dict(statuses), "cell_status": dict(cells),
                  "max_abs_delta": max_abs},
        "curves": {"processes": len(PROCESSES), "total": len(G4_SIGNED) * len(PROCESSES),
                   "ok": curve_ok, "points": point_total,
                   "max_abs_residual_n": max_residual,
                   "max_alpha": max_alpha,
                   "upper_control": {k: dict(v) for k, v in controls.items()},
                   "alpha_cap_over_one": len(clipped)},
        "batch": {"exit_code": report.exit_code, "requests_total": report.summary["requests_total"],
                  "item_status_counts": report.summary["item_status_counts"],
                  "metric_status_counts": report.summary["metric_status_counts"],
                  "conservation": report.summary["conservation"]},
        "d04": d04,
    }


def d04_crosscheck(catalog=None) -> dict:
    """D04 166 点的读图-候选诊断；平台/角点没有单值 M(N)，另列不外推。"""
    catalog = catalog or atlas_catalog.load_catalog(INPUT_PATH)
    piles = {pile.key: pile for pile in catalog.piles.values()}
    total = compared = within = platform = outside = 0
    exceed = []
    for sample, key in D04_SAMPLES.items():
        with (D04_DIR / sample / "points.csv").open(encoding="utf-8", newline="") as stream:
            points = list(DictReader(stream))
        total += len(points)
        model = Envelope.build(piles[key], Material(), "hammer")
        upper = interaction_curve(INPUT_PATH, key, "hammer", 64)["upper_kn"]
        for point in points:
            if "plateau" in point["segment"]:
                platform += 1
                continue
            n_kn, m_knm, dm_knm = float(point["n_kn"]), float(point["m_knm"]), float(point["dm_knm"])
            if not model.lower_kn <= n_kn <= upper:
                outside += 1
                continue
            compared += 1
            delta = abs(m_knm - model.external(n_kn))
            if delta <= dm_knm:
                within += 1
            else:
                exceed.append({"sample": sample, "key": key, "n_kn": n_kn, "m_read_knm": m_knm,
                               "abs_delta_knm": round(delta, 3), "dm_knm": dm_knm,
                               "ratio": round(delta / dm_knm, 3), "segment": point["segment"],
                               "quality": point["quality"]})
    return {"points": total, "platform_not_compared": platform, "compared": compared,
            "within_dm_knm": within, "outside_domain": outside, "exceed": exceed}


if __name__ == "__main__":
    print(json.dumps(summary(), ensure_ascii=False, indent=2))
