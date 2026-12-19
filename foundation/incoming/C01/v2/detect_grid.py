# -*- coding: utf-8 -*-
"""C01 v2 网格线实测检测（辅助脚本，依赖 PyMuPDF + numpy）。

按首审 C01-01 指定方式：整页 600 DPI 灰度（colorspace=csGRAY），左上角原点，
在指定条带内统计灰度 < 阈值的像素数，检测 N/M 主网格长线的像素位置。

刻度名义值已通过放大底部/左侧刻度文字人工核对：
- M 轴：0,150,...,2850 kN·m（步长 150），M=0 为 N 轴竖线；
- N 轴：12000,11000,...,-4000 kN（步长 1000），N=0 为 M 轴横线。

本脚本只做“投影峰实测 + 按已确认顺序赋名义值”，不用任何拟合预测位置
反推检测点；拟合与留出验证在 calibrate.py 中基于本脚本输出进行。

用法（本机临时依赖示例，主审可按自身环境提供 pymupdf/numpy）：
    py -3.12 detect_grid.py --pdf "E:\\...\\23G409....pdf" --page 29 \
        --out grid_observations.csv
"""
from __future__ import annotations

import argparse
import csv
import sys

try:  # 检测脚本才需要 numpy；标定/换算/测试仅用标准库。
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore


def _peaks(prof, min_dist, thresh):
    """一维投影局部峰，峰位按 ±2 窗强度加权质心；返回 [(pos, strength)]。"""
    out = []
    n = len(prof)
    i = 1
    while i < n - 1:
        if prof[i] >= thresh and prof[i] >= prof[i - 1] and prof[i] >= prof[i + 1]:
            lo, hi = max(0, i - 2), min(n, i + 3)
            w = prof[lo:hi].astype(float)
            cen = (np.arange(lo, hi) * w).sum() / max(1e-9, w.sum())
            out.append((round(float(cen), 2), int(prof[i])))
            i += min_dist
        else:
            i += 1
    return out


def detect(pdf_path: str, page_index0: int):
    import numpy as np  # 延迟导入，使 calibrate/测试不依赖第三方

    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf  # type: ignore

    doc = pymupdf.open(pdf_path)
    page = doc[page_index0]
    pix = page.get_pixmap(dpi=600, colorspace=pymupdf.csGRAY)
    w, h = pix.width, pix.height
    gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(h, w)

    # M 竖线：取绘图主体纵向条带 y∈[500,3400)，避开底部刻度文字与脚注。
    m_band = gray[500:3400, :]
    col = (m_band < 180).sum(axis=0)
    col[:900] = 0
    col[4400:] = 0
    m_peaks = _peaks(col, min_dist=120, thresh=int(2900 * 0.35))
    # 已核对应为 20 条：M=0..2850。
    if len(m_peaks) != 20:
        print(f"[WARN] M 峰数={len(m_peaks)}，预期 20；请人工核对条带/阈值: {m_peaks}",
              file=sys.stderr)

    # N 横线：取 x∈[1000,5200)，避开 N 轴刻度数字与右侧图名。
    n_band = gray[:, 1000:5200]
    row = (n_band < 180).sum(axis=1)
    row[:560] = 0
    row[3450:] = 0
    n_peaks = _peaks(row, min_dist=120, thresh=int(4200 * 0.30))
    if len(n_peaks) != 17:
        print(f"[WARN] N 峰数={len(n_peaks)}，预期 17；请人工核对条带/阈值: {n_peaks}",
              file=sys.stderr)

    obs = []
    for idx, (px, strength) in enumerate(m_peaks):
        obs.append({
            "axis": "M", "value": idx * 150, "px": px, "strength": strength,
            "window": "y[500,3400),x[900,4400),gray<180",
        })
    for idx, (py, strength) in enumerate(n_peaks):
        obs.append({
            "axis": "N", "value": 12000 - idx * 1000, "px": py,
            "strength": strength,
            "window": "x[1000,5200),y[560,3450),gray<180",
        })
    meta = {"width": w, "height": h, "dpi": 600,
            "page_index0": page_index0,
            "page_size_pt": [round(page.rect.width, 3), round(page.rect.height, 3)]}
    return obs, meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--page", type=int, default=29, help="0 基页索引，物理第30页=29")
    ap.add_argument("--out", default="grid_observations.csv")
    args = ap.parse_args(argv)

    obs, meta = detect(args.pdf, args.page)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(
            f, fieldnames=["axis", "value", "px", "strength", "window"],
            lineterminator="\n")
        wr.writeheader()
        wr.writerows(obs)
    print(f"页面 {meta['width']}x{meta['height']} @600DPI；写出 {len(obs)} 条网格观测 -> {args.out}")
    for o in obs:
        print(o["axis"], o["value"], o["px"], o["strength"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
