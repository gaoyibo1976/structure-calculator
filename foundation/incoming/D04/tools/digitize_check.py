# -*- coding: utf-8 -*-
"""D04 描点自检：暗核灰度核查 + 叠图输出（依赖 PyMuPDF + numpy + Pillow）。

对 raw_points_px.csv 每一点：
  1. 在 600DPI 页图以 (x_px,y_px) 为中心 7x7 邻域搜索最暗像素；
  2. 要求最暗灰度 <150 且最暗像素距描点中心 <=5.0px（线宽约8~12px，4px块量化下允许落在暗带内）（避开网格线/空白误点）；
  3. 校核 points.csv 反算坐标与 raw 像素一致；
输出到样本目录：
  selfcheck.csv   逐点灰度/偏移核查；
  overlay.jpg     半幅叠图（红=normal，橙=uncertain）。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from d04_config import D04_DIR, PAGE_CONFIG, PDF_PATH, SAMPLES
from detect_grid import render_gray


def check_sample(sample: str, pdf: Path, outdir: Path) -> int:
    sdir = D04_DIR / sample
    raw = list(csv.DictReader((sdir / "raw_points_px.csv").open(encoding="utf-8")))
    pts = list(csv.DictReader((sdir / "points.csv").open(encoding="utf-8")))
    cal = json.loads((sdir / "calibration.json").read_text(encoding="utf-8"))
    if len(raw) != len(pts):
        raise ValueError(f"{sample}: raw 与 points 点数不一致")
    page = SAMPLES[sample]["figure_pdf_page"]
    gray = render_gray(pdf, page - 1)
    h, w = gray.shape
    if (w, h) != tuple(PAGE_CONFIG[page]["image_size_px"]):
        raise ValueError("页图尺寸与标定不一致")
    a_m = cal["mapping"]["x_px"]["intercept"]
    b_m = cal["mapping"]["x_px"]["slope_per_kNm"]
    a_n = cal["mapping"]["y_px"]["intercept"]
    b_n = cal["mapping"]["y_px"]["slope_per_kN"]
    rows = []
    fail = 0
    for i, r in enumerate(raw, 1):
        x, y = float(r["x_px"]), float(r["y_px"])
        xi, yi = int(round(x)), int(round(y))
        if not (3 <= xi < w - 3 and 3 <= yi < h - 3):
            raise ValueError(f"{sample} #{i} 坐标越界 ({x},{y})")
        patch = gray[yi - 3:yi + 4, xi - 3:xi + 4]
        dy, dx = np.unravel_index(int(np.argmin(patch)), patch.shape)
        min_g = int(patch[dy, dx])
        off = float(np.hypot(dx - 3 + (xi - x), dy - 3 + (yi - y)))
        ok = (min_g < 150) and (off <= 5.0)
        if not ok:
            fail += 1
        # 反算一致性（raw 像素 -> 数据坐标 vs points.csv）
        n_ref = round((y - a_n) / b_n, 2)
        m_ref = round((x - a_m) / b_m, 2)
        p = pts[i - 1]
        if abs(float(p["n_kn"]) - n_ref) > 0.011 or abs(float(p["m_knm"]) - m_ref) > 0.011:
            raise ValueError(f"{sample} #{i} points.csv 与 raw 反算不一致")
        rows.append({"seq": i, "segment": r["segment"], "x_px": x, "y_px": y,
                     "local_min_gray": min_g, "dark_offset_px": round(off, 2),
                     "run_width_px": r["run_width_px"], "quality": r["quality"],
                     "status": "ok" if ok else "CHECK"})
    with (outdir / "selfcheck.csv").open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    # 叠图（半幅）
    im = Image.fromarray(gray).convert("RGB")
    d = ImageDraw.Draw(im)
    for r, rec in zip(raw, rows):
        x, y = float(r["x_px"]), float(r["y_px"])
        col = (255, 0, 0) if r["quality"] == "normal" else (255, 140, 0)
        d.ellipse([x - 10, y - 10, x + 10, y + 10], outline=col, width=3)
        d.text((x + 12, y - 6), str(rec["seq"]), fill=(0, 0, 255))
    im.resize((w // 2, h // 2), Image.LANCZOS).save(outdir / "overlay.jpg", quality=85)
    print(f"[{sample}] {len(raw)} pts checked, fail={fail}; local_min_gray "
          f"max={max(x['local_min_gray'] for x in rows)}, max_offset="
          f"{max(x['dark_offset_px'] for x in rows):.2f}px -> {outdir}")
    return 0 if fail == 0 else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--pdf", type=Path, default=PDF_PATH)
    ap.add_argument("--outdir", type=Path, default=None)
    args = ap.parse_args(argv)
    return check_sample(args.sample, args.pdf, args.outdir or (D04_DIR / args.sample))


if __name__ == "__main__":
    raise SystemExit(main())

