"""G1 Q14，仅在求解后比对九项显示值。"""
import csv
import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

FIELDS = ("sigma_pc_mpa", "mr_knm", "mcr1_knm", "mcr2_knm", "nt_kn",
          "ncr1_kn", "ncr2_kn", "nr_side_hammer_kn", "nr_top_kn")


def _reference(path: Path, key: str) -> tuple[str, dict]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            header = reader.fieldnames or []
            if "key" not in header or len(header) != len(set(header)):
                return "UNCERTAIN", {}
            rows = [r for r in reader if r["key"] == key]
    except FileNotFoundError:
        return "NO_REFERENCE", {}
    except (csv.Error, UnicodeError):
        return "UNCERTAIN", {}
    if not rows:
        return "NO_REFERENCE", {}
    if len(rows) != 1 or None in rows[0]:
        return "UNCERTAIN", {}
    return "MATCH", rows[0]


def compare_one(result: dict, reference_path: Path) -> dict:
    """原值差为计算减参考，显示按十进制半入。缺参考与不确定分开报告。"""
    key = result["key"]
    state, row = _reference(reference_path, key)
    items = {}
    for field in FIELDS:
        value = result["values"].get(field)
        step = Decimal("0.01" if field == "sigma_pc_mpa" else "1")
        item = dict(computed=value, reference=None, delta=None, display_delta=None,
                    precision=float(step), status=state)
        items[field] = item
        if state != "MATCH":
            continue
        try:
            ref = Decimal(row[field])
            if (not ref.is_finite() or not math.isfinite(float(ref)) or
                    result["status"] != "OK" or type(value) not in (float, int)
                    or not math.isfinite(value)):
                raise ValueError
            shown = Decimal(str(value)).quantize(step, rounding=ROUND_HALF_UP)
            item.update(reference=float(ref), delta=value - float(ref), displayed=float(shown),
                        display_delta=float(shown - ref),
                        status="MATCH" if shown == ref else "DIFFERENCE")
        except (InvalidOperation, KeyError, TypeError, ValueError, OverflowError):
            item["status"] = "UNCERTAIN"
    states = {item["status"] for item in items.values()}
    overall = next(s for s in ("DIFFERENCE", "UNCERTAIN", "NO_REFERENCE", "MATCH") if s in states)
    return dict(key=key, status=overall, items=items)
