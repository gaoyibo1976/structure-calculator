# -*- coding: utf-8 -*-
"""D04 逐样本/逐页网格线实测检测（辅助脚本，依赖 PyMuPDF + numpy）。

沿用 C01 v2 已审核方法：整页 600 DPI 灰度（colorspace=csGRAY），左上角原点，
在指定条带统计灰度<180 的像素数，检测 M（竖线）/N（横线）主网格线。

与首版 C01 的差异仅在峰位求法：本机三页嵌图在 600 DPI 下均为约 150 DPI
扫描的 4×4 等值像素块，故按“超过阈值的整段连续平台”的强度加权质心取线中心，
避免取平台首个像素造成的系统偏移。名义刻度值由放大刻度文字人工核对并按
等距顺序赋值，不用拟合预测位置反推检测点。

用法：
    py -3.12 detect_grid.py --pdf "<23G409.pdf>" --sample S01 --outdir ../S01
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

from d04_config import PAGE_CONFIG, SAMPLES

FIELDS = ["axis", "value", "px", "strength", "run_width_px", "window"]


def line_centers(profile: np.ndarray, threshold: int, origin: int = 0,
                 min_dist: int = 80) -> list[dict]:
    """返回 profile 中 >= threshold 的连续平台；中心为平台内强度加权质心。

    相邻候选中心距离 < min_dist 时只保留强度更大的一个（主网格间距约 177～190 px，
    同一网格线偶因与曲线/文字叠加分裂出旁瓣，如 1128.5 与 1140.6）。
    """
    mask = profile >= threshold
    runs: list[dict] = []
    i, n = 0, len(profile)
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i
        while j < n and mask[j]:
            j += 1
        w = profile[i:j].astype(float)
        center = float((np.arange(i, j) * w).sum() / w.sum())
        runs.append({
            "px": round(origin + center, 2),
            "strength": int(profile[i:j].max()),
            "run_width_px": int(j - i),
        })
        i = j
    merged: list[dict] = []
    for rec in runs:
        if merged and rec["px"] - merged[-1]["px"] < min_dist:
            if rec["strength"] > merged[-1]["strength"]:
                merged[-1] = rec
        else:
            merged.append(rec)
    return merged


def detect_page(gray: np.ndarray, page: int) -> list[dict]:
    cfg = PAGE_CONFIG[page]
    height, width = gray.shape
    if (width, height) != tuple(cfg["image_size_px"]):
        raise ValueError(
            f"第 {page} 页渲染尺寸 {(width, height)} 与配置 {cfg['image_size_px']} 不一致")

    # M 竖线：在 plot 的 y 条带内按列计数。
    ya, yb = cfg["m"]["band_y"]
    xa, xb = cfg["m"]["scan_x"]
    col = (gray[ya:yb, xa:xb] < 180).sum(axis=0)
    m_runs = line_centers(col, cfg["m"]["threshold"], origin=xa)
    if len(m_runs) != len(cfg["m"]["values"]):
        raise ValueError(
            f"第 {page} 页 M 线检测到 {len(m_runs)} 条，预期 {len(cfg['m']['values'])} 条："
            f"{[r['px'] for r in m_runs]}")

    # N 横线：在 plot 的 x 条带内按行计数。
    xa2, xb2 = cfg["n"]["band_x"]
    ya2, yb2 = cfg["n"]["scan_y"]
    row = (gray[ya2:yb2, xa2:xb2] < 180).sum(axis=1)
    n_runs = line_centers(row, cfg["n"]["threshold"], origin=ya2)
    if len(n_runs) != len(cfg["n"]["values"]):
        raise ValueError(
            f"第 {page} 页 N 线检测到 {len(n_runs)} 条，预期 {len(cfg['n']['values'])} 条："
            f"{[r['px'] for r in n_runs]}")

    out: list[dict] = []
    for value, rec in zip(cfg["m"]["values"], m_runs):
        out.append({"axis": "M", "value": value, **rec, "window": cfg["m"]["window"]})
    for value, rec in zip(cfg["n"]["values"], n_runs):
        out.append({"axis": "N", "value": value, **rec, "window": cfg["n"]["window"]})
    return out


def render_gray(pdf_path: Path, page_index0: int) -> np.ndarray:
    try:
        import pymupdf
    except ImportError:  # pragma: no cover
        import fitz as pymupdf  # type: ignore
    doc = pymupdf.open(str(pdf_path))
    try:
        page = doc[page_index0]
        pix = page.get_pixmap(dpi=600, colorspace=pymupdf.csGRAY)
        h, w = pix.height, pix.width
        return np.frombuffer(pix.samples, dtype=np.uint8).reshape(h, w)
    finally:
        doc.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", type=Path, required=True)
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--outdir", type=Path, required=True)
    args = ap.parse_args(argv)

    sample = SAMPLES[args.sample]
    page = sample["figure_pdf_page"]
    gray = render_gray(args.pdf, page - 1)
    obs = detect_page(gray, page)
    args.outdir.mkdir(parents=True, exist_ok=True)
    out = args.outdir / "grid_observations.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(obs)
    print(f"[{args.sample}] page {page} {gray.shape[1]}x{gray.shape[0]} @600DPI; "
          f"M {sum(o['axis']=='M' for o in obs)} 条, N {sum(o['axis']=='N' for o in obs)} 条 -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())