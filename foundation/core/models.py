"""G1.1 材料、G3 两候选与 G4 全库签发的配筋范围。"""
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

# 23G409 第 24～28 页 PHC 表的公称单根钢筋面积，mm²（D01 notes 第 115 行核对 NT）。
# 不得由直径的外接圆面积反推；G4 全库装载与面积一致性校验共用。
NOMINAL_BAR_AREA_MM2 = {"7.1": 40, "9.0": 64, "10.7": 90, "12.6": 125, "14.0": 154}
