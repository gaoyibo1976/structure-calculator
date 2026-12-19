# -*- coding: utf-8 -*-
"""D04 墨线宽度实测：沿目标曲线局部法向作双线性灰度剖面。

沿用 C01 v2 方法：
  1. 在较直且避开网格/文字/邻线的局部线段上取若干站点；
  2. 沿线段法向以 0.1 px 步长双线性采样灰度剖面；
  3. 记录 gray<180 连续暗核宽度（threshold_core）与半高全宽 FWHM；
输出每样本 line_width.json，供 calibrate.py 取阈值核半宽最大值写入误差预算。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from d04_config import D04_DIR, LINE_WIDTH_SEGMENTS, PAGE_CONFIG, PDF_PATH, SAMPLES
from detect_grid import render_gray

CORE_THRESHOLD = 180
PROFILE_HALF_PX = 18.0
PROFILE_STEP_PX = 0.1
STATIONS = (0.2, 0.35, 0.5, 0.65, 0.8)


def bilinear(gray: np.ndarray, x: float, y: float) -> float:
    """在 600DPI 灰度图上按像素中心坐标双线性取值；越界报错。"""
    h, w = gray.shape
    if not (0.0 <= x <= w - 1.0 and 0.0 <= y <= h - 1.0):
        raise ValueError(f"取样越界: ({x},{y})")
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1)
    fx, fy = x - x0, y - y0
    g00, g10 = float(gray[y0, x0]), float(gray[y0, x1])
    g01, g11 = float(gray[y1, x0]), float(gray[y1, x1])
    return (g00 * (1 - fx) * (1 - fy) + g10 * fx * (1 - fy)
            + g01 * (1 - fx) * fy + g11 * fx * fy)


def profile_at(gray: np.ndarray, p0: tuple[float, float],
               p1: tuple[float, float], t: float) -> tuple[np.ndarray, np.ndarray]:
    """在线段参数 t 处沿法向采样，返回 (s_px, gray)。"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    norm = math.hypot(dx, dy)
    if norm < 1e-6:
        raise ValueError("线宽取样段长度为 0")
    cx, cy = p0[0] + t * dx, p0[1] + t * dy
    nx, ny = -dy / norm, dx / norm
    n = int(round(2 * PROFILE_HALF_PX / PROFILE_STEP_PX)) + 1
    s = np.linspace(-PROFILE_HALF_PX, PROFILE_HALF_PX, n)
    vals = np.array([bilinear(gray, cx + si * nx, cy + si * ny) for si in s])
    return s, vals


def half_width_from_profile(s: np.ndarray, vals: np.ndarray) -> dict[str, float]:
    """由剖面求 gray<180 连续核半宽与 FWHM 半宽。"""
    i_min = int(np.argmin(vals))
    min_gray = float(vals[i_min])
    if min_gray >= CORE_THRESHOLD:
        raise ValueError(f"剖面谷值 {min_gray:.1f} 未低于阈值 {CORE_THRESHOLD}")
    # gray<180 连续核：从谷底向两侧扩张
    lo = i_min
    while lo > 0 and vals[lo - 1] < CORE_THRESHOLD:
        lo -= 1
    hi = i_min
    while hi < len(vals) - 1 and vals[hi + 1] < CORE_THRESHOLD:
        hi += 1
    core_half = (s[hi] - s[lo]) / 2.0
    # FWHM：半高位置在谷底两侧线性插值
    level = min_gray + (255.0 - min_gray) * 0.5

    def crossing(step: int) -> float:
        i = i_min
        while 0 < i < len(vals) - 1:
            j = i + step
            if vals[j] >= level:
                g0, g1 = vals[i], vals[j]
                frac = (level - g0) / (g1 - g0)
                return float(s[i] + frac * (s[j] - s[i]))
            i = j
        raise ValueError("FWHM 半高点未落在剖面窗口内")

    left, right = crossing(-1), crossing(1)
    return {
        "min_gray": round(min_gray, 1),
        "threshold_core_width_px": round(float(s[hi] - s[lo]), 2),
        "threshold_core_half_px": round(core_half, 2),
        "fwhm_px": round(right - left, 2),
        "fwhm_half_px": round((right - left) / 2.0, 2),
    }


def measure_segment(gray: np.ndarray, name: str, p0: tuple[float, float],
                    p1: tuple[float, float]) -> dict[str, Any]:
    stations = []
    for t in STATIONS:
        s, vals = profile_at(gray, p0, p1, t)
        rec = half_width_from_profile(s, vals)
        rec["t"] = t
        stations.append(rec)
    core_halfs = sorted(st["threshold_core_half_px"] for st in stations)
    fwhm_halfs = sorted(st["fwhm_half_px"] for st in stations)
    mid = len(stations) // 2
    return {
        "segment": name,
        "p0_px": [round(p0[0], 2), round(p0[1], 2)],
        "p1_px": [round(p1[0], 2), round(p1[1], 2)],
        "station_count": len(stations),
        "threshold_core_half_px": round(core_halfs[mid], 2),
        "threshold_core_half_min_px": core_halfs[0],
        "threshold_core_half_max_px": core_halfs[-1],
        "fwhm_half_px": round(fwhm_halfs[mid], 2),
        "fwhm_half_min_px": fwhm_halfs[0],
        "fwhm_half_max_px": fwhm_halfs[-1],
        "stations": stations,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", type=Path, default=PDF_PATH)
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    sample = SAMPLES[args.sample]
    page = sample["figure_pdf_page"]
    gray = render_gray(args.pdf, page - 1)
    expected = tuple(PAGE_CONFIG[page]["image_size_px"])
    if (gray.shape[1], gray.shape[0]) != expected:
        raise ValueError("渲染尺寸与标定页不一致")
    segs = LINE_WIDTH_SEGMENTS[args.sample]
    measurements = [measure_segment(gray, name, p0, p1) for name, p0, p1 in segs]
    out = args.out or (D04_DIR / args.sample / "line_width.json")
    result = {
        "sample_id": args.sample,
        "chart_label": sample["chart_label"],
        "physical_page_1based": page,
        "method": "沿曲线局部法向 0.1px 步长双线性灰度剖面；gray<180 连续暗核宽度与 FWHM；每段取5站点中位数",
        "profile_half_px": PROFILE_HALF_PX,
        "profile_step_px": PROFILE_STEP_PX,
        "core_threshold_gray": CORE_THRESHOLD,
        "measurements": measurements,
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for m in measurements:
        print(f"[{args.sample}] {m['segment']:12s} core_half={m['threshold_core_half_px']}px "
              f"(范围 {m['threshold_core_half_min_px']}~{m['threshold_core_half_max_px']}) "
              f"FWHM_half={m['fwhm_half_px']}px")
    print(f"[{args.sample}] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
