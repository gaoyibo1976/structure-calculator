"""G3 补充复核：官方电子书库第 30 页预览图的受拉端点、轴压平台和候选残差。

只读取已保存在 data/reference/R3v3 的标定和派生读数，不随仓库分发预览原图。
读数用于确认图集曲线的端点与工艺形态；配筋归属不得按残差最小选择。
"""
import argparse
import csv
import json
from pathlib import Path

from foundation.core.interaction import Envelope
from foundation.main.catalog import load_catalog

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/reference/R3v3"
INPUT = ROOT / "data/inputs/inputs.json"
KEYS = ("PHC400AB95/7x10.7", "PHC400AB95/10x9.0")


def calibration() -> dict:
    """返回官方预览图的网格标定、来源和哈希。单位 kN、kN·m、px。"""
    return json.loads((DATA / "clean_calibration.json").read_text(encoding="utf8"))


def plateaus() -> dict:
    """返回上端平台、受拉平台的重心读数及候选端点的对照。"""
    return json.loads((DATA / "clean_plateaus.json").read_text(encoding="utf8"))


def observations() -> list[dict]:
    """读取受拉段中心线逐行读数和存储的候选残差。单位 kN、kN·m、px。"""
    with (DATA / "clean_tension_trace.csv").open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def to_nm(x_px: float, y_px: float) -> tuple[float, float]:
    """将官方预览图像素换算为轴力 N（kN）和外矩 M（kN·m）。"""
    cal = calibration()
    x, y = cal["x"], cal["y"]
    return ((y_px - y["intercept_px"]) / y["slope_px_per_unit"],
            (x_px - x["intercept_px"]) / x["slope_px_per_unit"])


def models() -> dict[str, Envelope]:
    """仅构建本复核需要的锤击/抱压候选；锤击与抱压同曲线。"""
    material, catalog = load_catalog(INPUT)
    return {key: Envelope.build(catalog[key], material, "hammer") for key in KEYS}


def residuals() -> list[dict]:
    """按像素重算 N、M，并对照两套配筋候选；不修改读数和归属。"""
    env = models()
    rows = []
    for raw in observations():
        n, m = to_nm(float(raw["x_center_px"]), float(raw["y_px"]))
        used = raw["use_in_residual"] == "yes"
        row = dict(y_px=int(raw["y_px"]), n_kn=n, m_knm=m, used=used,
                   dm7=None, dm10=None)
        if used:
            row["dm7"] = m - env[KEYS[0]].external(n)
            row["dm10"] = m - env[KEYS[1]].external(n)
        rows.append(row)
    return rows


def summary() -> dict:
    """复核读数的统计对照。配筋归属保持未定，不生成选择结论。"""
    env = models()
    rows = residuals()
    used = [r for r in rows if r["used"]]
    d7 = [r["dm7"] for r in used]
    d10 = [r["dm10"] for r in used]
    plateau = plateaus()
    upper = plateau["upper_plateau"]["n_kn_mean"]
    lower = plateau["tension_plateau"]["n_kn_mean"]
    top_end = plateau["upper_plateau"]["candidate_top_press_envelope_end_kn"]
    return {
        "trace_rows": len(rows),
        "residual_rows": len(used),
        "y_px_range": [rows[0]["y_px"], rows[-1]["y_px"]],
        "dm7_mean_knm": round(sum(d7) / len(d7), 3),
        "dm7_rms_knm": round((sum(x * x for x in d7) / len(d7)) ** 0.5, 3),
        "dm10_mean_knm": round(sum(d10) / len(d10), 3),
        "dm10_rms_knm": round((sum(x * x for x in d10) / len(d10)) ** 0.5, 3),
        "upper_plateau_n_kn": upper,
        "upper_plateau_minus_hammer_kn": round(upper - env[KEYS[0]].axial_cap_kn, 3),
        "upper_plateau_minus_top_press_end_kn": {
            "7x10.7": round(upper - top_end["7x10.7"], 3),
            "10x9.0": round(upper - top_end["10x9.0"], 3),
        },
        "tension_plateau_n_kn": lower,
        "candidate_lower_kn": {
            "7x10.7": env[KEYS[0]].lower_kn,
            "10x9.0": env[KEYS[1]].lower_kn,
        },
        "attribution": "undetermined",
        "note": "中心线残差、平台读数和端点只作核源；配筋归属无文字证据，禁止按误差最小选定。",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="G3 官方预览图补充复核（不判配筋归属）")
    parser.add_argument("--out", type=Path, default=None, help="可选：写入汇总 JSON 的目录")
    args = parser.parse_args()
    result = summary()
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "clean_summary.json").write_text(
            json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
            encoding="utf8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
