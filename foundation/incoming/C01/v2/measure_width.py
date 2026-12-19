# -*- coding: utf-8 -*-
"""C01 v2 墨线宽度实测（辅助，依赖 numpy + PyMuPDF）。

在目标曲线较直且避开网格/文字的小段，沿局部法向做双线性灰度剖面，
报告阈值墨核宽度与相对局部背景的半高宽（FWHM），输出 line_width.json。
所有坐标为 600 DPI 整页像素，左上角原点。
"""
import sys, os, json, argparse, math

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--page", type=int, default=29)
    ap.add_argument("--out", default="line_width.json")
    args = ap.parse_args()

    sys.path.insert(0, os.environ.get("NUMPY_LIB", ""))
    import numpy as np
    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf

    doc = pymupdf.open(args.pdf)
    pix = doc[args.page].get_pixmap(dpi=600, colorspace=pymupdf.csGRAY)
    H, W = pix.height, pix.width
    g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(H, W).astype(float)

    def sample(x, y):
        x0, y0 = int(math.floor(x)), int(math.floor(y))
        fx, fy = x - x0, y - y0
        x1, y1 = x0 + 1, y0 + 1
        if not (0 <= x0 < W - 1 and 0 <= y0 < H - 1):
            return float("nan")
        return ((1 - fx) * (1 - fy) * g[y0, x0] + fx * (1 - fy) * g[y0, x1]
                + (1 - fx) * fy * g[y1, x0] + fx * fy * g[y1, x1])

    def normal_profile(p_mid, tangent, half=16):
        tx, ty = tangent
        n = math.hypot(tx, ty)
        tx, ty = tx / n, ty / n
        nx, ny = -ty, tx  # 法向
        vals, offs = [], []
        for k in range(-half, half + 1):
            offs.append(k)
            vals.append(sample(p_mid[0] + nx * k, p_mid[1] + ny * k))
        return offs, vals, (nx, ny)

    def measure(name, a, b, thr=180):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        tangent = (b[0] - a[0], b[1] - a[1])
        offs, vals, nvec = normal_profile((mx, my), tangent)
        bg = (np.mean(vals[:5]) + np.mean(vals[-5:])) / 2
        vmin = min(vals)
        # 阈值墨核：灰度 < thr 的连续区间（以最低点为中心）
        dark = [k for k, v in zip(offs, vals) if v < thr]
        if dark:
            # 取包含中心最近暗点的连续段
            c0 = min(dark, key=lambda k: abs(k))
            lo = hi = c0
            while lo - 1 in dark: lo -= 1
            while hi + 1 in dark: hi += 1
            thr_w = hi - lo + 1
        else:
            lo = hi = None; thr_w = 0
        # 半高宽：阈值 = bg - (bg-vmin)/2
        half_level = bg - (bg - vmin) / 2
        below = [k for k, v in zip(offs, vals) if v < half_level]
        fwhm = (max(below) - min(below) + 1) if below else 0
        res = {
            "name": name, "segment_px": [a, b], "mid_px": [round(mx, 1), round(my, 1)],
            "normal_unit": [round(nvec[0], 3), round(nvec[1], 3)],
            "background_gray": round(bg, 1), "min_gray": round(vmin, 1),
            "threshold": thr, "threshold_core_width_px": thr_w,
            "threshold_core_half_px": round(thr_w / 2, 1),
            "fwhm_px": fwhm, "fwhm_half_px": round(fwhm / 2, 1),
            "profile_offset_px": offs,
            "profile_gray": [round(v, 1) for v in vals],
        }
        print(f"[{name}] mid=({mx:.0f},{my:.0f}) bg={bg:.0f} min={vmin:.0f} "
              f"thr<{thr} 核宽={thr_w}px(半{thr_w/2:.1f}) FWHM={fwhm}px(半{fwhm/2:.1f})")
        return res

    results = [
        measure("compression_lower_arc", (1113, 2632), (1076, 2704)),
        measure("near_zero_left_arc", (1040, 2750), (997, 2795)),
    ]
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"dpi": 600, "note": "法向灰度剖面实测；半宽取阈值核宽/2（偏保守）",
                   "measurements": results}, f, ensure_ascii=False, indent=2)
    print("saved", args.out)

if __name__ == "__main__":
    main()
