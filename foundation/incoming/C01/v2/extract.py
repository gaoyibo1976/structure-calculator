#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C01 v2 像素点 -> N/M 点列（仅标准库）。

读取：
  calibration.json     calibrate.py 生成的仿射系数与统一误差预算；
  raw_points_px.csv    人工/横截面取定的 600DPI 像素点（含 pick_class）。
输出：
  points.csv           规定 8 列：
    x_px,y_px,n_kn,m_knm,dn_kn,dm_knm,segment,quality

误差 dn/dm 直接采用 calibration.json 中按 pick_class 计算的预算值，
本脚本不另行手算或放宽，确保 JSON/CSV/说明口径一致。
不做插值、平滑、外推、跨缺口连接或自动挑根。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

FIELDS = ["x_px", "y_px", "n_kn", "m_knm",
          "dn_kn", "dm_knm", "segment", "quality"]
VALID_SEGMENT = {"compression", "tension"}
VALID_QUALITY = {"clear", "uncertain", "missing", "gap"}


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibration", type=Path, default=here / "calibration.json")
    ap.add_argument("--raw", type=Path, default=here / "raw_points_px.csv")
    ap.add_argument("--out", type=Path, default=here / "points.csv")
    args = ap.parse_args(argv)

    cal = json.loads(args.calibration.read_text(encoding="utf-8"))
    mx = cal["mapping"]["x_px"]
    my = cal["mapping"]["y_px"]
    a_m, b_m = mx["intercept"], mx["slope_per_kNm"]
    a_n, b_n = my["intercept"], my["slope_per_kN"]
    budgets = cal["uncertainty_budget"]

    with args.raw.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise SystemExit("[C01-v2][ERROR] raw 无数据行；缺口应写入 gaps.csv。")

    seqs = []
    out_rows = []
    for i, r in enumerate(rows, start=2):
        try:
            seq = int(str(r["seq"]).strip())
            x = float(r["x_px"]); y = float(r["y_px"])
        except (TypeError, ValueError) as e:
            raise SystemExit(f"raw 第{i}行 seq/x/y 非法: {e}")
        segment = r["branch"].strip()
        quality = r["quality"].strip()
        pick = r.get("pick_class", "normal").strip() or "normal"

        if segment not in VALID_SEGMENT:
            raise SystemExit(f"raw 第{i}行 segment={segment!r} 非法")
        if quality not in VALID_QUALITY:
            raise SystemExit(f"raw 第{i}行 quality={quality!r} 非法")
        if pick not in budgets:
            raise SystemExit(
                f"raw 第{i}行 pick_class={pick!r} 在 calibration 预算中缺失；"
                f"可选 {[k for k in budgets if isinstance(budgets[k], dict)]}")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise SystemExit(f"raw 第{i}行像素非有限")

        n_kn = (y - a_n) / b_n
        m_knm = (x - a_m) / b_m
        bud = budgets[pick]

        seqs.append(seq)
        out_rows.append({
            "x_px": f"{x:.1f}", "y_px": f"{y:.1f}",
            "n_kn": f"{n_kn:.1f}", "m_knm": f"{m_knm:.1f}",
            "dn_kn": f"{bud['dn_kN']:.1f}", "dm_knm": f"{bud['dm_kNm']:.1f}",
            "segment": segment, "quality": quality,
        })

    if len(set(seqs)) != len(seqs):
        raise SystemExit("raw seq 存在重复。")
    out_rows.sort(key=lambda d: float(d["y_px"]))  # 沿 N 递减（y 递增）顺序输出

    with args.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)

    n_vals = [float(r["n_kn"]) for r in out_rows]
    m_vals = [float(r["m_knm"]) for r in out_rows]
    seg_count = {s: sum(r["segment"] == s for r in out_rows) for s in VALID_SEGMENT}
    print("[C01-v2] points.csv 写出", len(out_rows), "点 ->", args.out)
    print("  segment:", {k: v for k, v in seg_count.items() if v})
    print(f"  N {min(n_vals):.1f}..{max(n_vals):.1f} kN; "
          f"M {min(m_vals):.1f}..{max(m_vals):.1f} kN·m")
    print("  quality:", sorted({r["quality"] for r in out_rows}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
