"""PHC-G1.1 严格输入边界，拒绝超出签发范围的参数。"""
import json
from dataclasses import asdict
from pathlib import Path

from foundation.core.models import METHOD, Material, PileSpec
from foundation.core.phc_full import G4_SIGNED


class MissingBasis(ValueError):
    """未提供放张条件。"""


def _unique(pairs: list[tuple]) -> dict:
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"重复字段 {key}")
        data[key] = value
    return data


def _reject(token: str) -> None:
    raise ValueError(f"非法数字 {token}")


def _verify(actual: dict, expected: dict) -> None:
    if actual.keys() != expected.keys():
        raise ValueError(f"缺少或未知字段 {sorted(actual.keys() ^ expected.keys())}")
    for name, value in expected.items():
        if isinstance(actual[name], bool) or actual[name] != value:
            raise ValueError(f"{name} 不符合 PHC-G1.1")


def load_catalog(path: Path) -> tuple[Material, dict[str, PileSpec]]:
    """读取独立输入。文件缺失透传，非法数据抛 ValueError，放张缺项抛 MissingBasis。"""
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=_reject)
    if not isinstance(data, dict):
        raise ValueError("输入须为对象")
    material = data.pop("material", None)
    piles = data.pop("piles", None)
    _verify(data, dict(schema="PHC-G1.1", mode="atlas", method=METHOD,
                       processes=["hammer", "side_press", "top_press"]))
    if not isinstance(material, dict) or not isinstance(piles, list) or not piles:
        raise ValueError("material 或 piles 非法")
    for name in ("ec_release_mpa", "release_basis"):
        if material.get(name) in (None, ""):
            raise MissingBasis(f"缺少 {name}")
    _verify(material, asdict(Material()))
    allowed = {p.key: p for p in G4_SIGNED}
    result = {}
    for row in piles:
        if not isinstance(row, dict) or type(row.get("bars")) is not int:
            raise ValueError("配筋记录或根数非法")
        key = row.pop("key", None)
        if not isinstance(key, str) or key not in allowed or key in result:
            raise ValueError("未签发或重复的配筋键")
        _verify(row, asdict(allowed[key]))
        result[key] = PileSpec(**row)
    return Material(**material), result
