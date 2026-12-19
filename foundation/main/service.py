"""图集模式单桩与批量入口。不访问参考表。"""
from dataclasses import asdict
from pathlib import Path
from collections.abc import Iterable

from foundation.core.models import METHOD
from foundation.core.interaction import Envelope, PROCESSES
from foundation.core.checks import CalculationOptions, LoadCase, check_load as _check_load
from foundation.core.units import to_n
from foundation.core.section import solve_section
from .catalog import MissingBasis, load_catalog


def _failure(key: str, status: str, reason: str) -> dict:
    return dict(key=key, method=METHOD, status=status, values={}, warnings=[], reason=reason)


def _type_candidates(catalog, query) -> list[str]:
    """完整键之外只接受桩型查询；返回同桩型的全部配筋键（含单候选），不默认选第一行。"""
    if not isinstance(query, str) or "/" in query:
        return []
    return [key for key in catalog if key.partition("/")[0] == query]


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
        candidates = _type_candidates(catalog, key)
        if candidates:
            item = _failure(key, "AMBIGUOUS", "须指定配筋变体")
            item["candidates"] = candidates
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


def _interaction(path: Path, key: str, process: str, *, steps: int | None,
                 n_kn: float | None) -> dict:
    if process not in PROCESSES:
        return _failure(key, "INVALID_INPUT", "请指定 hammer、side_press 或 top_press")
    try:
        material, catalog = load_catalog(path)
        candidates = _type_candidates(catalog, key)
        if candidates:
            item = _failure(key, "AMBIGUOUS", "请指定配筋变体")
            item["candidates"] = candidates
            return item
        if not isinstance(key, str) or key not in catalog:
            return _failure(key, "INVALID_INPUT", "未找到配筋键")
        if steps is None:
            to_n(n_kn)  # 与单位接口共用数值边界
        elif type(steps) is not int or not 2 <= steps <= 10000:
            return _failure(key, "INVALID_INPUT", "每段采样数须为 2 至 10000 的整数")
        model = Envelope.build(catalog[key], material, process)
        peak, end, kind = model.bounds()
        result = dict(key=key, process=process, method=METHOD, status="OK",
                      warnings=[material.release_basis, "ATLAS_ONLY", "P0_LOSS_ASSUMPTION",
                                "G4_LIMITED_CANDIDATE", "NO_BUCKLING"],
                      eta=1.0, compression_ea_mm=model.ea_mm, moment_basis="external",
                      axial_cap_kn=model.axial_cap_kn, lower_kn=model.lower_kn,
                      upper_kn=end.n_kn, upper_control=kind)
        if steps is None:
            point = model.point(float(n_kn), end, kind)
            result.update(point)
            return result
        result.update(points=model.scan(steps, peak, end, kind),
                      peak=model.point(peak.n_kn, end, kind),
                      peak_search=asdict(peak), end_search=asdict(end))
        # 平台具有相同 N 和多个 M，独立保存，不能并入单值插值段。
        caps = [result["points"][0]]
        if kind == "AXIAL_CAP":
            caps.append(result["points"][-1])
        result["platforms"] = [dict(n_kn=p["n_kn"], m_min_knm=0.0,
                                    m_max_knm=p["m_knm"], branch=p["branch"]) for p in caps]
        return result
    except MissingBasis as exc:
        return _failure(key, "UNVERIFIED", str(exc))
    except (TypeError, ValueError) as exc:
        return _failure(key, "INVALID_INPUT", str(exc))
    except ArithmeticError as exc:
        return _failure(key, "NON_CONVERGED", str(exc))


def capacity_at_n(inputs_path: Path, key: str, process: str, n_kn: float) -> dict:
    """G1 Q12 指定轴力 kN（压正拉负）的外矩幅值 kN·m。缺文件抛 FileNotFoundError。"""
    return _interaction(inputs_path, key, process, steps=None, n_kn=n_kn)


def interaction_curve(inputs_path: Path, key: str, process: str, steps: int = 64) -> dict:
    """G2.1 分段候选点与平台，单位 kN、kN·m。缺文件抛 FileNotFoundError。"""
    return _interaction(inputs_path, key, process, steps=steps, n_kn=None)


def _check_failure(key: str, status: str, reason: str, process: str = "") -> dict:
    return {"key": key, "method": METHOD, "mode": "atlas", "process": process, "environment": None,
            "status": status, "conclusion": "UNDETERMINED", "checks": [],
            "missing": [], "diagnostics": {}, "warnings": [], "reason": reason}


def check_load(inputs_path: Path, key: str, options: CalculationOptions, *,
               design: LoadCase | None = None, standard: LoadCase | None = None,
               quasi_permanent: LoadCase | None = None) -> dict:
    """R5 受限图集工况组合判定；返回与本模块其余入口一致的 JSON 可序列化字典。"""
    try:
        material, catalog = load_catalog(inputs_path)
    except MissingBasis as exc:
        return _check_failure(key, "UNVERIFIED", str(exc))
    except ValueError as exc:
        return _check_failure(key, "INVALID_INPUT", str(exc))
    candidates = _type_candidates(catalog, key)
    if candidates:
        result = _check_failure(key, "AMBIGUOUS", "请指定配筋变体")
        result["candidates"] = candidates
        return result
    if not isinstance(key, str) or key not in catalog:
        return _check_failure(key, "INVALID_INPUT", "未找到配筋键")
    try:
        return _check_load(catalog[key], material, options, design=design,
                           standard=standard, quasi_permanent=quasi_permanent)
    except (TypeError, ValueError) as exc:
        return _check_failure(key, "INVALID_INPUT", str(exc), getattr(options, "process", ""))
    except ArithmeticError as exc:
        return _check_failure(key, "NON_CONVERGED", str(exc), getattr(options, "process", ""))
