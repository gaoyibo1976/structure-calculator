"""主审诊断。仅处理已签发的双样本，不得作为 C01 的标定输入。"""
import argparse
import csv
import json
from pathlib import Path

from foundation.main.service import interaction_curve, capacity_at_n

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/inputs/inputs.json"
KEYS = ("PHC400AB95/7x10.7", "PHC400AB95/10x9.0")
# 第 30 页局部渲染的手读像素，按网格取值，未借用程序坐标。
GRID = [(760, 143), (689, 202), (434, 303), (176, 173)]
COLORS = ("#075985", "#b45309")


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf8", newline="") as f:
        prefix = ["series_id", "branch", "segment", "seq", "n_kn", "m_knm", "status"]
        order = prefix if all(k in rows[0] for k in prefix) else []
        w = csv.DictWriter(f, fieldnames=order + [k for k in rows[0] if k not in order],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _plot(curves: list[dict], observations: list[dict] | None = None) -> str:
    # 各配筋单独成图，保留轴向平台。只画 M 非负的半边。
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="735" viewBox="0 0 1100 735">',
             '<rect width="1100" height="735" fill="#f8fafc"/>',
             '<g font-family="Microsoft YaHei, sans-serif" fill="#172554" font-size="15">',
             '<text x="45" y="44" font-size="24" font-weight="bold">PHC400AB95  ·  N–M 候选包络</text>',
             '<text x="45" y="74">轴力 N（kN），压正拉负　｜　外矩幅值 M（kN·m）　｜　图集复现，G3 未签发</text>']

    def y(n):
        return 536 - n * 0.15

    for panel, key in enumerate(KEYS):
        left = 85 + 535 * panel

        def x(m):
            return left + m * 2.45

        lines.append(f'<text x="{left}" y="112" font-size="19">{key}</text>')
        for n in range(-500, 2501, 500):
            color = "#64748b" if n == 0 else "#cbd5e1"
            lines.append(f'<path d="M{left} {y(n)}h392" stroke="{color}"/>')
            lines.append(f'<text x="{left-10}" y="{y(n)+5}" text-anchor="end">{n}</text>')
        for m in range(0, 161, 40):
            lines.append(f'<path d="M{x(m)} 146v480" stroke="#cbd5e1"/>')
            lines.append(f'<text x="{x(m)}" y="648" text-anchor="middle">{m}</text>')
        hammer, top = curves[panel*2:panel*2+2]
        for data, color in ((top, COLORS[1]), (hammer, COLORS[0])):
            pts = data["points"]
            coords = " ".join(f'{x(p["m_knm"]):.2f},{y(p["n_kn"]):.2f}' for p in pts)
            lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{coords}"/>')
            for cap in data["platforms"]:
                lines.append(f'<path d="M{left} {y(cap["n_kn"])}h{cap["m_max_knm"]*2.45}" '
                             f'stroke="{color}" stroke-width="3"/>')
        peak = hammer["peak"]
        lines.append(f'<circle cx="{x(peak["m_knm"])}" cy="{y(peak["n_kn"])}" r="5" fill="#075985"/>')
        lines.append(f'<text x="{left+25}" y="390">峰值 M = {peak["m_knm"]:.3f} kN·m</text>')
        lines.append(f'<text x="{left+25}" y="416">对应 N = {peak["n_kn"]:.3f} kN</text>')
        if observations:
            for r in observations:
                cx, cy = x(float(r["m_knm"])), y(float(r["n_kn"]))
                dx, dy = float(r["dm_knm"]) * 2.45, float(r["dn_kn"]) * 0.15
                lines.append(f'<path d="M{cx-dx} {cy}h{2*dx} M{cx} {cy-dy}v{2*dy}" '
                             'stroke="#bd1851" stroke-opacity=".48"/>')
                lines.append(f'<circle cx="{cx}" cy="{cy}" r="3.6" stroke="#bd1851" '
                             'stroke-width="2" fill="white"/>')
    if observations:
        lines.append('<text x="648" y="44" fill="#bd1851">红圈为同一组 19 个读图点，十字表示估读半宽</text>')
    lines += ['<text x="70" y="688" fill="#075985">蓝色　锤击 / 抱压边界（弧段与顶压重合）</text>',
              '<text x="607" y="688" fill="#b45309">橙色　顶压延伸段</text>',
              '<text x="70" y="718">受压已扣 20 mm 附加偏心，η = 1。水平线表示轴力限值处的外矩区间。未计压屈。</text>',
              '</g></svg>']
    return "\n".join(lines) + "\n"


def export(directory: Path) -> None:
    """输出 G2.1 CSV、边界摘要和示意图。求解失败则中止，不跳过样本。"""
    curves, checks = [], []
    for key in KEYS:
        for process in ("hammer", "top_press"):
            data = interaction_curve(INPUT, key, process)
            if data["status"] != "OK":
                raise RuntimeError(data)
            curves.append(data)
            for py, px in GRID:
                n = ((689 - py) * 1000 / 255 if py >= 434
                     else 1000 + (434 - py) * 1000 / 258)
                point = capacity_at_n(INPUT, key, process, n)
                if point["status"] != "OK":
                    raise RuntimeError(point)
                read = (px - 54) * 150 / 260
                checks.append(dict(key=key, process=process, n_kn=n, x_px=px, y_px=py, read_knm=read,
                                   m_knm=point["m_knm"], delta_knm=point["m_knm"] - read,
                                   internal_knm=point["internal_knm"],
                                   uncorrected_delta_knm=point["internal_knm"] - read))
    directory.mkdir(parents=True, exist_ok=True)
    _write_csv(directory / "points.csv", [p for c in curves for p in c["points"]])
    _write_csv(directory / "diagnostic.csv", checks)
    (directory / "curves.svg").write_text(_plot(curves), encoding="utf8")
    summary = []
    for c in curves:
        pts = c.pop("points")
        c.update(count=len(pts), max_abs_residual_n=max(abs(p["residual_n"]) for p in pts),
                 max_abs_residual_nmm=max(abs(p["residual_nmm"]) for p in pts))
        summary.append(c)
    (directory / "bounds.json").write_text(json.dumps(summary, ensure_ascii=False,
                                                       allow_nan=False, indent=2) + "\n",
                                           encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="R3 主审复核，指定独立输出目录")
    parser.add_argument("directory", type=Path)
    export(parser.parse_args().directory)
