# -*- coding: utf-8 -*-
"""D04 坐标换算（仅标准库）：raw_points_px.csv + calibration.json -> points.csv。

points.csv 表头沿用 C01 v2：
  x_px,y_px,n_kn,m_knm,dn_kn,dm_knm,segment,quality
反算：N=(y_px-a_n)/b_n，M=(x_px-a_m)/b_m；
误差半宽 dn/dm 直接取 calibration.json 的 uncertainty_budget：
  quality=normal -> normal 档；quality=uncertain -> heavy_overlap 档（保守口径）。
输出按 y_px 升序（与 C01 相同，受压上端在前）。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from d04_config import D04_DIR, SAMPLES

FIELDS = ["x_px", "y_px", "n_kn", "m_knm", "dn_kn", "dm_knm", "segment", "quality"]


def convert_points(raw_rows: list[dict], cal: dict) -> list[dict]:
    xmap = cal["mapping"]["x_px"]
    ymap = cal["mapping"]["y_px"]
    a_m, b_m = float(xmap["intercept"]), float(xmap["slope_per_kNm"])
    a_n, b_n = float(ymap["intercept"]), float(ymap["slope_per_kN"])
    if b_m <= 0 or b_n >= 0:
        raise ValueError("标定系数符号异常")
    budget = cal["uncertainty_budget"]
    out: list[dict] = []
    for r in raw_rows:
        x = float(r["x_px"])
        y = float(r["y_px"])
        q = r["quality"].strip()
        if q == "normal":
            b = budget["normal"]
        elif q == "uncertain":
            b = budget["heavy_overlap"]
        else:
            raise ValueError(f"未知 quality: {q}")
        out.append({
            "x_px": round(x, 2),
            "y_px": round(y, 2),
            "n_kn": round((y - a_n) / b_n, 2),
            "m_knm": round((x - a_m) / b_m, 2),
            "dn_kn": b["dn_kN"],
            "dm_knm": b["dm_kNm"],
            "segment": r["segment"].strip(),
            "quality": q,
        })
    out.sort(key=lambda d: (d["y_px"], d["x_px"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    ap.add_argument("--dir", type=Path, default=None)
    args = ap.parse_args(argv)
    sdir = args.dir or (D04_DIR / args.sample)
    raw = sdir / "raw_points_px.csv"
    cal_path = sdir / "calibration.json"
    with raw.open("r", encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))
    if not raw_rows:
        raise ValueError("raw_points_px.csv 为空")
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    rows = convert_points(raw_rows, cal)
    out_path = sdir / "points.csv"
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    n_normal = sum(1 for d in rows if d["quality"] == "normal")
    print(f"[{args.sample}] {len(rows)} pts ({n_normal} normal, {len(rows)-n_normal} uncertain) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
