"""G1.1 唯一签发的材料和配筋范围。"""
from dataclasses import dataclass

METHOD = "PHC-23G409-R1"


@dataclass(frozen=True)
class Material:
    grade: str = "C80"
    fc_mpa: float = 35.9
    ftk_mpa: float = 3.11
    ec_mpa: float = 38000
    ec_release_mpa: float = 33500
    release_basis: str = "C45_PROXY"
    ep_mpa: float = 200000
    fptk_mpa: float = 1420
    fpy_mpa: float = 1000
    fpy_comp_mpa: float = 400
    alpha_1: float = 0.94
    gamma_cr: float = 1.9
    control_ratio: float = 0.7
    creep_factor: float = 2
    shrinkage: float = 0.0002
    relaxation_ratio: float = 0.035
    tension_factor: float = 0.85


@dataclass(frozen=True)
class PileSpec:
    bars: int
    diam_mm: str
    bar_area_mm2: float
    series: str = "PHC"
    kind: str = "AB"
    d_mm: float = 400
    t_mm: float = 95
    dp_mm: float = 308
    as_mm2: float = 0

    @property
    def key(self) -> str:
        return f"{self.series}{self.d_mm:g}{self.kind}{self.t_mm:g}/{self.bars}x{self.diam_mm}"


SIGNED = (PileSpec(7, "10.7", 90), PileSpec(10, "9.0", 64))
