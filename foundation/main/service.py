"""图集模式单桩与批量入口。不访问参考表。"""
from pathlib import Path
from collections.abc import Iterable

from foundation.core.models import METHOD
from foundation.core.section import solve_section
from .catalog import MissingBasis, load_catalog


def _failure(key: str, status: str, reason: str) -> dict:
    return dict(key=key, method=METHOD, status=status, values={}, warnings=[], reason=reason)


def solve_many(inputs_path: Path, keys: Iterable[str]) -> list[dict]:
    """同序返回 G1 截面量（MPa、kN、kN·m）。文件不存在抛 FileNotFoundError。"""
    try:
        material, catalog = load_catalog(inputs_path)
    except MissingBasis as exc:
        return [_failure(k, "UNVERIFIED", str(exc)) for k in keys]
    except ValueError as exc:
        return [_failure(k, "INVALID_INPUT", str(exc)) for k in keys]
    results = []
    for key in keys:
        if key == "PHC400AB95":
            item = _failure(key, "AMBIGUOUS", "须指定配筋变体")
            item["candidates"] = list(catalog)
        elif not isinstance(key, str) or key not in catalog:
            item = _failure(key, "INVALID_INPUT", "未找到配筋键")
        else:
            try:
                values = solve_section(catalog[key], material)
            except ArithmeticError as exc:
                item = _failure(key, "NON_CONVERGED", str(exc))
            else:
                item = dict(key=key, method=METHOD, status="OK", values=values,
                            warnings=[material.release_basis, "ATLAS_ONLY", "P0_LOSS_ASSUMPTION"],
                            branch="pure_bending", iterations=0, source="23G409/G1.1")
        results.append(item)
    return results


def solve_one(inputs_path: Path, key: str) -> dict:
    """按完整配筋键求解，单位及异常同 solve_many。"""
    return solve_many(inputs_path, [key])[0]
