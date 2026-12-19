# -*- coding: utf-8 -*-
"""C01 v2 标定复算（仅标准库）。

输入：
  grid_observations.csv  detect_grid.py 实测的 N/M 网格线像素；
  line_width.json        measure_width.py 实测墨线宽度（可选）。
输出：
  calibration.json       仿射系数、训练/留出交点残差、局部尺度、原点偏差、
                         统一的读图误差预算（dn/dm）。

拟合数据是**实测网格交点**（由两条独立实测网格线在该轴值处的像素坐标组成），
不是由拟合预测反推的点。训练/留出交点按轴值预先划分，留出点不参与最小二乘。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

# 6 个分散训练交点 (M_kNm, N_kN)，覆盖全图与两端。
TRAIN_INTERSECTIONS = [
    (0, 12000),
    (450, 8000),
    (900, 4000),
    (1500, 0),
    (2250, -3000),
    (2850, -4000),
]
# 4 个独立留出交点；前两个位于 PHC400 目标曲线附近（小 M、N≈2000/-1000）。
HOLDOUT_INTERSECTIONS = [
    (150, 2000),
    (300, -1000),
    (1050, 6000),
    (1800, -2000),
]

# 人工选点半宽（600DPI 像素，包络估计，非统计置信区间）。
PICK_HALF_PX = {"normal": 8.0, "heavy_overlap": 13.0}
DEFAULT_LINE_HALF_PX = 5.0


def load_observations(path: Path | str):
    path = Path(path)
    m: dict[float, dict] = {}
    n: dict[float, dict] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            axis = row["axis"].strip()
            value = float(row["value"])
            rec = {"px": float(row["px"]), "strength": int(row["strength"]),
                   "window": row.get("window", "")}
            if axis == "M":
                m[value] = rec
            elif axis == "N":
                n[value] = rec
            else:
                raise ValueError(f"未知轴 {axis}")
    return m, n


def least_squares(xs, ys):
    """y = a + b*x；返回 (a,b,rmse,max_abs,residuals)。"""
    k = len(xs)
    mx = sum(xs) / k
    my = sum(ys) / k
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = my - b * mx
    resid = [y - (a + b * x) for x, y in zip(xs, ys)]
    rmse = math.sqrt(sum(r * r for r in resid) / k)
    return a, b, rmse, max(abs(r) for r in resid), resid


def spacing_stats(values_to_px: dict, step: float):
    vals = sorted(values_to_px)
    gaps = []
    local = []
    for a, b in zip(vals, vals[1:]):
        if abs((b - a) - step) < 1e-6:
            d = values_to_px[b]["px"] - values_to_px[a]["px"]
            gaps.append(d)
            # 目标附近：M 0..300；N -1000..2000
            if step == 150 and 0 <= a <= 300:
                local.append({"from": a, "to": b, "px": round(d, 2)})
            if step == 1000 and -1000 <= a <= 2000:
                local.append({"from": a, "to": b, "px": round(d, 2)})
    return {
        "step_value": step,
        "adjacent_gap_px_mean": round(sum(gaps) / len(gaps), 3),
        "adjacent_gap_px_min": round(min(gaps), 3),
        "adjacent_gap_px_max": round(max(gaps), 3),
        "adjacent_gap_count": len(gaps),
        "target_local_gaps": local,
    }


def build_intersections(pairs, m_obs, n_obs):
    out = []
    for m_val, n_val in pairs:
        if m_val not in m_obs or n_val not in n_obs:
            raise KeyError(f"缺少网格观测 M={m_val} 或 N={n_val}")
        out.append({
            "M_kNm": m_val, "N_kN": n_val,
            "x_px": m_obs[m_val]["px"], "y_px": n_obs[n_val]["px"],
            "x_strength": m_obs[m_val]["strength"],
            "y_strength": n_obs[n_val]["strength"],
        })
    return out


def evaluate(intersections, a_m, b_m, a_n, b_n):
    rows = []
    for p in intersections:
        px_pred = a_m + b_m * p["M_kNm"]
        py_pred = a_n + b_n * p["N_kN"]
        rx = p["x_px"] - px_pred
        ry = p["y_px"] - py_pred
        rows.append({**p,
                     "x_pred_px": round(px_pred, 2),
                     "y_pred_px": round(py_pred, 2),
                     "x_residual_px": round(rx, 2),
                     "y_residual_px": round(ry, 2)})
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
    ap.add_argument("--observations", type=Path, default=here / "grid_observations.csv")
    ap.add_argument("--line-width", type=Path, default=here / "line_width.json")
    ap.add_argument("--out", type=Path, default=here / "calibration.json")
    args = ap.parse_args(argv)

    m_obs, n_obs = load_observations(args.observations)
    train = build_intersections(TRAIN_INTERSECTIONS, m_obs, n_obs)
    holdout = build_intersections(HOLDOUT_INTERSECTIONS, m_obs, n_obs)

    a_m, b_m, m_rmse, m_max, _ = least_squares(
        [p["M_kNm"] for p in train], [p["x_px"] for p in train])
    a_n, b_n, n_rmse, n_max, _ = least_squares(
        [p["N_kN"] for p in train], [p["y_px"] for p in train])

    train_eval = evaluate(train, a_m, b_m, a_n, b_n)
    hold_eval = evaluate(holdout, a_m, b_m, a_n, b_n)

    # 留出最大绝对残差用于误差预算（独立于训练）。
    cal_m = hold_eval["x_max_abs_px"]
    cal_n = hold_eval["y_max_abs_px"]

    line_half = DEFAULT_LINE_HALF_PX
    lw_info = None
    if args.line_width.exists():
        lw = json.loads(args.line_width.read_text(encoding="utf-8"))
        halves = [x["threshold_core_half_px"] for x in lw["measurements"]]
        line_half = round(max(halves), 1)  # 取实测最大半宽，保守。
        lw_info = {"file": args.line_width.name, "core_halves_px": halves,
                   "adopted_half_px": line_half}

    def budget(pick_px):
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
        "task": "C01",
        "version": "v2",
        "source": {
            "pdf": r"E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf",
            "physical_page_1based": 30,
            "page_index0": 29,
            "printed_footer_page": "23",
            "drawing_number": "1-7",
            "drawing_title": "PHC桩 N-M曲线（AB型桩）",
            "atlas_number": "23G409",
            "render": "PyMuPDF get_pixmap(dpi=600, colorspace=csGRAY), 左上角原点, 最近整数像素",
            "image_width_px": 5975,
            "image_height_px": 4230,
        },
        "mapping": {
            "x_px": {"intercept": round(a_m, 4), "slope_per_kNm": round(b_m, 6),
                      "formula": f"x_px = {a_m:.4f} + {b_m:.6f} * M_kNm"},
            "y_px": {"intercept": round(a_n, 4), "slope_per_kN": round(b_n, 6),
                      "formula": f"y_px = {a_n:.4f} + ({b_n:.6f}) * N_kN"},
            "inverse": {
                "M_kNm": "(x_px - a_m) / b_m",
                "N_kN": "(y_px - a_n) / b_n",
            },
            "px_per_150_kNm": round(150 * b_m, 2),
            "px_per_1000_kN": round(1000 * abs(b_n), 2),
        },
        "fit_method": {
            "data": "6 个分散实测网格交点（M/N 网格线投影峰配对），普通最小二乘",
            "train_intersections": TRAIN_INTERSECTIONS,
            "holdout_intersections": HOLDOUT_INTERSECTIONS,
            "note": "交点像素来自 grid_observations.csv 的独立投影检测；未用拟合预测点反证。",
        },
        "train_evaluation": train_eval,
        "holdout_evaluation": hold_eval,
        "scale_check": {
            "M_spacing_per_150": spacing_stats(m_obs, 150),
            "N_spacing_per_1000": spacing_stats(n_obs, 1000),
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
            "magnification": "主标定 600DPI；峰区/零轴另用 900DPI 局部放大判读，坐标折算回 600DPI。",
            "sources": "网格虚线/粗坐标轴、配筋斜排文字压盖、相邻线束、左下蓝色水印、扫描灰度与抗锯齿。",
        },
        "unit_convention": {
            "N": "kN，受压正、受拉负",
            "M": "kN·m，非负幅值",
        },
    }
    args.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[C01-v2] M: x={a_m:.3f}+{b_m:.5f}M  trainRMSE={m_rmse:.2f} "
          f"holdRMSE={hold_eval['x_rmse_px']:.2f} holdMax={cal_m}")
    print(f"[C01-v2] N: y={a_n:.3f}+({b_n:.5f})N trainRMSE={n_rmse:.2f} "
          f"holdRMSE={hold_eval['y_rmse_px']:.2f} holdMax={cal_n}")
    print(f"[C01-v2] line_half={line_half} normal={result['uncertainty_budget']['normal']}")
    print(f"[C01-v2] wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
