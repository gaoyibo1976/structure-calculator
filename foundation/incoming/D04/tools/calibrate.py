# -*- coding: utf-8 -*-
"""D04 逐样本标定复算（仅标准库）。

读取：
  grid_observations.csv  detect_grid.py 实测的 M/N 网格线像素；
  line_width.json        measure_width.py 实测的墨线宽度（可选）。
写出：
  calibration.json       仿射系数、训练/留出交点残差、局部尺度、原点偏差、
                         统一的读图误差预算（dn/dm）。

拟合数据是实测网格交点：x 取自实测 M 竖线中心，y 取自实测 N 横线中心；
训练/留出交点按轴值预先划分，留出点不参与最小二乘；未用拟合预测反推检测点。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from d04_config import (PAGE_CONFIG, PDF_BYTES, PDF_PATH, PDF_SHA256,
                        PICK_HALF_PX, SAMPLES)

DEFAULT_LINE_HALF_PX = 5.0


def load_observations(path: Path | str):
    """读取 grid_observations.csv -> (M dict, N dict)。"""
    m: dict[float, dict] = {}
    n: dict[float, dict] = {}
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            axis = row["axis"].strip()
            value = float(row["value"])
            rec = {"px": float(row["px"]), "strength": int(row["strength"]),
                   "run_width_px": int(row["run_width_px"]),
                   "window": row.get("window", "")}
            if axis == "M":
                m[value] = rec
            elif axis == "N":
                n[value] = rec
            else:
                raise ValueError(f"未知轴 {axis}")
    return m, n


def least_squares(xs, ys):
    """y = a + b*x；返回 (a, b, rmse, max_abs, residuals)。"""
    k = len(xs)
    mx = sum(xs) / k
    my = sum(ys) / k
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx == 0:
        raise ValueError("自变量全相同，无法拟合")
    b = sxy / sxx
    a = my - b * mx
    resid = [y - (a + b * x) for x, y in zip(xs, ys)]
    rmse = math.sqrt(sum(r * r for r in resid) / k)
    return a, b, rmse, max(abs(r) for r in resid), resid


def spacing_stats(obs: dict, step: float, target_local: tuple[float, float],
                  target_note: str):
    vals = sorted(obs)
    gaps = []
    local = []
    for a, b in zip(vals, vals[1:]):
        if abs((b - a) - step) < 1e-6:
            d = obs[b]["px"] - obs[a]["px"]
            gaps.append(d)
            if target_local[0] <= a <= target_local[1]:
                local.append({"from": a, "to": b, "px": round(d, 2)})
    return {
        "step_value": step,
        "adjacent_gap_px_mean": round(sum(gaps) / len(gaps), 3),
        "adjacent_gap_px_min": round(min(gaps), 3),
        "adjacent_gap_px_max": round(max(gaps), 3),
        "adjacent_gap_count": len(gaps),
        "target_local_range": list(target_local),
        "target_local_note": target_note,
        "target_local_gaps": local,
    }


def build_intersections(pairs, m_obs, n_obs):
    out = []
    for m_val, n_val in pairs:
        if float(m_val) not in m_obs or float(n_val) not in n_obs:
            raise KeyError(f"缺少网格观测 M={m_val} 或 N={n_val}")
        out.append({
            "M_kNm": m_val, "N_kN": n_val,
            "x_px": m_obs[float(m_val)]["px"],
            "y_px": n_obs[float(n_val)]["px"],
            "x_strength": m_obs[float(m_val)]["strength"],
            "y_strength": n_obs[float(n_val)]["strength"],
        })
    return out


def evaluate(intersections, a_m, b_m, a_n, b_n):
    rows = []
    for p in intersections:
        px_pred = a_m + b_m * p["M_kNm"]
        py_pred = a_n + b_n * p["N_kN"]
        rows.append({**p,
                     "x_pred_px": round(px_pred, 2),
                     "y_pred_px": round(py_pred, 2),
                     "x_residual_px": round(p["x_px"] - px_pred, 2),
                     "y_residual_px": round(p["y_px"] - py_pred, 2)})
    rx = [r["x_residual_px"] for r in rows]
    ry = [r["y_residual_px"] for r in rows]
    return {
        "points": rows,
        "x_rmse_px": round(math.sqrt(sum(v * v for v in rx) / len(rx)), 3),
        "y_rmse_px": round(math.sqrt(sum(v * v for v in ry) / len(ry)), 3),
        "x_max_abs_px": round(max(abs(v) for v in rx), 3),
        "y_max_abs_px": round(max(abs(v) for v in ry), 3),
    }


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--dir", type=Path, default=None,
                    help="样本输出目录，默认 ../<sample>")
    ap.add_argument("--observations", type=Path, default=None)
    ap.add_argument("--line-width", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    sample_dir = args.dir or (here.parent / args.sample)
    observations = args.observations or (sample_dir / "grid_observations.csv")
    line_width = args.line_width or (sample_dir / "line_width.json")
    out = args.out or (sample_dir / "calibration.json")

    sample = SAMPLES[args.sample]
    page = sample["figure_pdf_page"]
    cfg = PAGE_CONFIG[page]

    m_obs, n_obs = load_observations(observations)
    if len(m_obs) != len(cfg["m"]["values"]) or len(n_obs) != len(cfg["n"]["values"]):
        raise ValueError("网格观测数量与页面配置不一致")
    train = build_intersections(cfg["train"], m_obs, n_obs)
    holdout = build_intersections(cfg["holdout"], m_obs, n_obs)

    a_m, b_m, m_rmse, _, _ = least_squares(
        [p["M_kNm"] for p in train], [p["x_px"] for p in train])
    a_n, b_n, n_rmse, _, _ = least_squares(
        [p["N_kN"] for p in train], [p["y_px"] for p in train])

    train_eval = evaluate(train, a_m, b_m, a_n, b_n)
    hold_eval = evaluate(holdout, a_m, b_m, a_n, b_n)
    cal_m = hold_eval["x_max_abs_px"]
    cal_n = hold_eval["y_max_abs_px"]

    line_half = DEFAULT_LINE_HALF_PX
    lw_info = None
    if line_width.exists():
        lw = json.loads(line_width.read_text(encoding="utf-8"))
        halves = [x["threshold_core_half_px"] for x in lw["measurements"]]
        line_half = round(max(halves), 1)
        lw_info = {"file": line_width.name, "core_halves_px": halves,
                   "adopted_half_px": line_half}

    def budget(pick_px: float) -> dict:
        uy = cal_n + line_half + pick_px
        ux = cal_m + line_half + pick_px
        return {
            "pick_half_px": pick_px,
            "n_total_half_px": round(uy, 1),
            "m_total_half_px": round(ux, 1),
            "dn_kN": round(uy / abs(b_n), 1),
            "dm_kNm": round(ux / b_m, 1),
        }

    result = {
        "task": "D04",
        "sample_id": args.sample,
        "source": {
            "pdf": str(PDF_PATH),
            "pdf_bytes": PDF_BYTES,
            "pdf_sha256": PDF_SHA256,
            "physical_page_1based": page,
            "page_index0": page - 1,
            "printed_footer_page": cfg["printed_page"],
            "drawing_number": cfg["figure_id"],
            "drawing_title": cfg["drawing_title"],
            "chart_label": sample["chart_label"],
            "atlas_number": "23G409",
            "render": "PyMuPDF get_pixmap(dpi=600, colorspace=csGRAY), 左上角原点, 最近整数像素",
            "image_width_px": cfg["image_size_px"][0],
            "image_height_px": cfg["image_size_px"][1],
        },
        "mapping": {
            "x_px": {"intercept": round(a_m, 4), "slope_per_kNm": round(b_m, 6),
                      "formula": f"x_px = {a_m:.4f} + {b_m:.6f} * M_kNm"},
            "y_px": {"intercept": round(a_n, 4), "slope_per_kN": round(b_n, 6),
                      "formula": f"y_px = {a_n:.4f} + ({b_n:.6f}) * N_kN"},
            "inverse": {"M_kNm": "(x_px - a_m) / b_m", "N_kN": "(y_px - a_n) / b_n"},
            "px_per_150_kNm": round(150 * b_m, 2),
            "px_per_1000_kN": round(1000 * abs(b_n), 2),
        },
        "fit_method": {
            "data": "实测网格交点（整段平台强度加权质心）；普通最小二乘",
            "train_intersections": cfg["train"],
            "holdout_intersections": cfg["holdout"],
            "note": "交点像素来自 grid_observations.csv 的独立投影检测；未用拟合预测点反证。",
        },
        "train_evaluation": train_eval,
        "holdout_evaluation": hold_eval,
        "scale_check": {
            "M_spacing_per_150": spacing_stats(m_obs, 150, (0, 600),
                                               "目标曲线常用 M 局部区段"),
            "N_spacing_per_1000": spacing_stats(n_obs, 1000, (-1000, 3000),
                                                "目标曲线常用 N 局部区段"),
            "origin_deviation": {
                "M0_observed_x": m_obs[0.0]["px"],
                "M0_fitted_x": round(a_m, 2),
                "M0_minus_fit_px": round(m_obs[0.0]["px"] - a_m, 2),
                "N0_observed_y": n_obs[0.0]["px"],
                "N0_fitted_y": round(a_n, 2),
                "N0_minus_fit_px": round(n_obs[0.0]["px"] - a_n, 2),
            },
        },
        "uncertainty_budget": {
            "calibration_holdout_max_N_px": cal_n,
            "calibration_holdout_max_M_px": cal_m,
            "line_width": lw_info,
            "manual_pick_half_px": PICK_HALF_PX,
            "combination": "绝对值包络：总半宽=留出最大残差+实测线宽半宽+人工选点半宽；"
                           "再除以轴尺度。属读图包络，不是统计置信区间。",
            "normal": budget(PICK_HALF_PX["normal"]),
            "heavy_overlap": budget(PICK_HALF_PX["heavy_overlap"]),
            "magnification": "主标定 600DPI；峰区/零轴遮挡处另用局部放大判读，坐标折算回 600DPI。",
            "sources": "网格虚线/粗坐标轴、斜排配筋文字压盖、相邻曲线、水印/扫描灰阶；"
                       "三页 600DPI 渲染均来自约 150DPI 嵌图的 4×4 像素块。",
        },
        "unit_convention": {"N": "kN，受压正、受拉负", "M": "kN·m，非负幅值"},
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[{args.sample}] M: x={a_m:.3f}+{b_m:.5f}M  trainRMSE={m_rmse:.2f} "
          f"holdRMSE={hold_eval['x_rmse_px']:.2f} holdMax={cal_m}")
    print(f"[{args.sample}] N: y={a_n:.3f}+({b_n:.5f})N trainRMSE={n_rmse:.2f} "
          f"holdRMSE={hold_eval['y_rmse_px']:.2f} holdMax={cal_n}")
    print(f"[{args.sample}] line_half={line_half} normal={result['uncertainty_budget']['normal']}")
    print(f"[{args.sample}] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())