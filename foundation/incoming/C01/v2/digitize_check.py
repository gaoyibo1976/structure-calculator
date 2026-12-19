# -*- coding: utf-8 -*-
"""C01 v2 取点自检与叠图（辅助，依赖 numpy + PyMuPDF）。

- 报告每个 raw 像素点的灰度与最近暗核距离，验证点落在墨线而非空白；
- 在原页相同 600DPI 像素坐标系叠加空心圆与点号，输出局部 PNG 供人工逐点复核。
不修改原 PDF，不自动平移/吸附点（避免跳到文字或网格）；坐标以 raw_points_px.csv 为准。
"""
import argparse, csv, math, sys, os

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--page", type=int, default=29)
    ap.add_argument("--raw", default="raw_points_px.csv")
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()

    import numpy as np
    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf

    S = 600 / 72.0
    doc = pymupdf.open(args.pdf)
    page = doc[args.page]
    pix = page.get_pixmap(dpi=600, colorspace=pymupdf.csGRAY)
    H, W = pix.height, pix.width
    g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(H, W).astype(float)

    def bilin(x, y):
        x0, y0 = int(math.floor(x)), int(math.floor(y))
        fx, fy = x - x0, y - y0
        if not (0 <= x0 < W - 1 and 0 <= y0 < H - 1):
            return float("nan")
        return ((1-fx)*(1-fy)*g[y0,x0] + fx*(1-fy)*g[y0,x0+1]
                + (1-fx)*fy*g[y0+1,x0] + fx*fy*g[y0+1,x0+1])

    rows = list(csv.DictReader(open(args.raw, encoding="utf-8-sig")))
    print(f"{'id':4s} {'x':>7s} {'y':>7s} {'gray':>5s} {'min11':>5s} {'dDark':>5s} feature")
    for r in rows:
        x, y = float(r["x_px"]), float(r["y_px"])
        xi, yi = int(round(x)), int(round(y))
        gray = bilin(x, y)
        x0,x1=max(0,xi-11),min(W,xi+12); y0,y1=max(0,yi-11),min(H,yi+12)
        win = g[y0:y1, x0:x1]
        minv = win.min()
        ys, xs = np.where(win < 150)
        if len(xs):
            d = min(math.hypot((x0+cx)-x, (y0+cy)-y) for cx, cy in zip(xs, ys))
        else:
            d = float("inf")
        flag = "OK" if (gray < 170 or d <= 5.5) else "CHECK-BLANK"
        print(f"{r['point_id']:4s} {x:7.1f} {y:7.1f} {gray:5.0f} {minv:5.0f} "
              f"{d:5.1f} {r['feature']:16s} {flag}")

    clips = {
        "overlay_compression.png": (920, 2280, 1210, 2745),
        "overlay_zero_below.png": (930, 2700, 1110, 2820),
    }
    for name, (a,b,c,d) in clips.items():
        sh = page.new_shape()
        for r in rows:
            x, y = float(r["x_px"])/S, float(r["y_px"])/S
            if not (a/S <= x <= c/S and b/S <= y <= d/S):
                continue
            rad = 7.0/S
            sh.draw_circle(pymupdf.Point(x, y), rad)
            sh.finish(color=(1,0,0), width=0.5)
            sh.insert_text(pymupdf.Point(x+8/S, y-6/S), r["point_id"],
                           fontsize=5.0, color=(0.85,0,0))
        sh.commit()
        clip = pymupdf.Rect(a/S,b/S,c/S,d/S)
        page.get_pixmap(dpi=900, clip=clip).save(os.path.join(args.outdir, name))
        print("saved", name)

if __name__ == "__main__":
    main()
