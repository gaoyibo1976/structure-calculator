# -*- coding: utf-8 -*-
"""D04 逐样本选点取心（辅助脚本，依赖 PyMuPDF + numpy）。

人工先在原页放大图上选定读点位置（以数据坐标给出：横切取 x→M 或纵切取 y→N），
本脚本按该样本 calibration.json 转为 600DPI 最近整数像素扫描线，在扫描线上
只取“距给定初始猜测最近的连续暗段（默认 gray<150，spec 可给 threshold 覆盖）”，
用 (255-gray) 强度加权质心给出线中心像素。每个点独立读取，不引用其他样本或程序曲线。

输入 spec JSON（每条）：
  {"segment": "upper_arc", "axis": "row", "at": 8500, "guess": 325,
   "halfwin_px": 60, "quality": "normal", "note": "...",
   "threshold": 150}   # threshold 可选，默认 150；第30页蓝水印区用 105
  - axis="row": 取 y=round(a_n+b_n*at)，at 是 N(kN)，guess 是 M(kNm)；
  - axis="col": 取 x=round(a_m+b_m*at)，at 是 M(kNm)，guess 是 N(kN)。
输出 raw_points_px.csv（按 y_px 升序）。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from d04_config import PAGE_CONFIG, SAMPLES, PDF_PATH
from detect_grid import render_gray

FIELDS = ["seq", "segment", "axis", "at_value", "x_px", "y_px", "run_width_px",
          "min_gray", "halfwin_px", "quality", "note"]


def run_centroid(line: np.ndarray, origin: int, threshold: int = 150) -> list[dict]:
    """给定一维扫描线，返回全部连续暗段 [(x0..x1)] 的中心与宽度。"""
    mask = line < threshold
    runs: list[dict] = []
    i, n = 0, len(line)
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i
        while j < n and mask[j]:
            j += 1
        seg = line[i:j].astype(float)
        w = 255.0 - seg
        center = origin + i + float((np.arange(j - i) * w).sum() / w.sum())
        runs.append({"center": center, "width": int(j - i),
                     "min_gray": int(seg.min())})
        i = j
    return runs


def sample_pick(gray: np.ndarray, cal: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    m_map = cal["mapping"]["x_px"]
    n_map = cal["mapping"]["y_px"]
    a_m, b_m = float(m_map["intercept"]), float(m_map["slope_per_kNm"])
    a_n, b_n = float(n_map["intercept"]), float(n_map["slope_per_kN"])
    halfwin = int(spec["halfwin_px"])
    threshold = int(spec.get("threshold", 150))
    axis = spec["axis"]
    if axis == "row":
        y = int(round(a_n + b_n * float(spec["at"])))
        guess_x = a_m + b_m * float(spec["guess"])
        x0, x1 = max(0, int(guess_x) - halfwin), min(gray.shape[1], int(guess_x) + halfwin + 1)
        runs = run_centroid(gray[y, x0:x1], x0, threshold)
        if not runs:
            raise ValueError(f"行扫描 y={y} 在窗口 [{x0},{x1}) 无暗段: {spec}")
        chosen = min(runs, key=lambda r: abs(r["center"] - guess_x))
        x_px, y_px = chosen["center"], float(y)
    elif axis == "col":
        x = int(round(a_m + b_m * float(spec["at"])))
        guess_y = a_n + b_n * float(spec["guess"])
        y0, y1 = max(0, int(guess_y) - halfwin), min(gray.shape[0], int(guess_y) + halfwin + 1)
        runs = run_centroid(gray[y0:y1, x], y0, threshold)
        if not runs:
            raise ValueError(f"列扫描 x={x} 在窗口 [{y0},{y1}) 无暗段: {spec}")
        chosen = min(runs, key=lambda r: abs(r["center"] - guess_y))
        x_px, y_px = float(x), chosen["center"]
    else:
        raise ValueError(f"未知 axis: {axis}")
    return {
        "segment": spec["segment"],
        "axis": axis,
        "at_value": spec["at"],
        "x_px": round(x_px, 2),
        "y_px": round(y_px, 2),
        "run_width_px": chosen["width"],
        "min_gray": chosen["min_gray"],
        "halfwin_px": halfwin,
        "quality": spec["quality"],
        "note": spec.get("note", ""),
    }


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", type=Path, default=PDF_PATH)
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    sample_dir = here.parent / args.sample
    cal_path = sample_dir / "calibration.json"
    if not cal_path.exists():
        raise FileNotFoundError(cal_path)
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    specs = json.loads(args.spec.read_text(encoding="utf-8"))
    page = SAMPLES[args.sample]["figure_pdf_page"]
    gray = render_gray(args.pdf, page - 1)
    expected = tuple(PAGE_CONFIG[page]["image_size_px"])
    if (gray.shape[1], gray.shape[0]) != expected:
        raise ValueError("渲染尺寸与标定页不一致")

    rows = [sample_pick(gray, cal, s) for s in specs]
    rows.sort(key=lambda r: (r["y_px"], r["x_px"]))
    for i, r in enumerate(rows, 1):
        r["seq"] = i
    out = args.out or (sample_dir / "raw_points_px.csv")
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"[{args.sample}] {len(rows)} pts -> {out}")
    for r in rows:
        print(f"  {r['seq']:2d} {r['segment']:14s} {r['axis']}@{r['at_value']:>7} "
              f"-> ({r['x_px']:.2f},{r['y_px']:.2f}) w={r['run_width_px']} "
              f"min={r['min_gray']} {r['quality']} {r['note']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())