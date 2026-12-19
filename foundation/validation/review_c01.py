"""C01 v2 对 R3 四种候选的诊断。保留原始读数、缺口和歧义，不作配筋判定。"""
import csv
from pathlib import Path

from foundation.main.service import capacity_at_n, interaction_curve
from .curve_compare import Point, compare_groups
from .r3_review import INPUT, KEYS, ROOT, _plot, _write_csv

DATA = ROOT / "data/reference/C01"


def _rows(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def review() -> tuple[list[dict], list[dict]]:
    """返回同 N 对照与特征点差。单位 kN、kN·m，差值为计算减读图。"""
    pairs = list(zip(_rows("raw_points_px.csv"), _rows("points.csv"), strict=True))
    comparisons, features = [], []
    for key in KEYS:
        for process in ("hammer", "top_press"):
            curve = interaction_curve(INPUT, key, process)
            if curve["status"] != "OK":
                raise ValueError(curve)
            series = f"{key}@{process}"
            calc = [Point(series, p["branch"], p["segment"], p["seq"], p["n_kn"],
                          p["m_knm"], line, status=p["status"])
                    for line, p in enumerate(curve["points"], 2)]
            for line, (raw, obs) in enumerate(pairs, 2):
                branch = obs["segment"]
                if (branch != raw["branch"] or branch not in ("tension", "compression")
                        or any(raw[k] != obs[k] for k in ("quality", "x_px", "y_px"))):
                    raise ValueError(f"像素或分段不一致：{line}")
                n, m = float(obs["n_kn"]), float(obs["m_knm"])
                ref = Point(series, branch, "C" if branch == "compression" else "T",
                            int(raw["seq"]), n, m, line, quality=obs["quality"])
                row, = compare_groups(calc, [ref])
                row.update(point_id=raw["point_id"], dn_kn=obs["dn_kn"], dm_knm=obs["dm_knm"],
                           direct_knm="", interpolation_delta_knm="")
                if row["calc_m_knm"]:
                    direct = capacity_at_n(INPUT, key, process, n)
                    if direct["status"] != "OK" or direct["branch"] != branch:
                        raise ValueError("同 N 复验超域或跨分支")
                    row.update(direct_knm=direct["m_knm"],
                               interpolation_delta_knm=float(row["calc_m_knm"]) - direct["m_knm"])
                comparisons.append(row)

                # 仅用人工标记的特征点，不把最后一个可见点冒充端点。
                if raw["feature"] == "peak":
                    point = curve["peak"]
                elif raw["feature"] == "corner":
                    point = curve["points"][-1]
                elif raw["feature"] == "zero_crossing":
                    point = capacity_at_n(INPUT, key, process, 0)
                else:
                    continue
                features.append(dict(series_id=series, feature=raw["feature"],
                                     control=curve["upper_control"] if raw["feature"] == "corner" else "",
                                     point_id=raw["point_id"], quality=ref.quality,
                                     n_read_kn=n, m_read_knm=m, dn_kn=obs["dn_kn"], dm_knm=obs["dm_knm"],
                                     n_calc_kn=point["n_kn"], m_calc_knm=point["m_knm"],
                                     delta_n_kn=point["n_kn"] - n, delta_m_knm=point["m_knm"] - m))
            features.append(dict(series_id=series, feature="tension_end", control="AXIAL_CAP",
                                 point_id="", quality="missing", n_read_kn="", m_read_knm="",
                                 dn_kn="", dm_knm="", n_calc_kn=curve["lower_kn"],
                                 m_calc_knm=curve["points"][0]["m_knm"], delta_n_kn="", delta_m_knm=""))
    return comparisons, features


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="C01 可见点对照，不自动选择归属")
    parser.add_argument("output", type=Path)
    dest = parser.parse_args().output
    diffs, corners = review()
    dest.mkdir(parents=True, exist_ok=True)
    _write_csv(dest / "visible.csv", diffs)
    _write_csv(dest / "features.csv", corners)
    curves = [interaction_curve(INPUT, key, proc) for key in KEYS for proc in ("hammer", "top_press")]
    (dest / "comparison.svg").write_text(_plot(curves, _rows("points.csv")), encoding="utf8")
