"""23G409 §7.6，按 G1 Q12～Q15 复现图集候选边界，非设计验算。"""
from collections.abc import Callable
from dataclasses import dataclass
from math import cos, isfinite, pi, sin

from .models import Material, PileSpec
from .section import solve_section
from .units import to_kn, to_knm, to_n
from .phc_full import G4_SIGNED

PROCESSES = ("hammer", "side_press", "top_press")


@dataclass(frozen=True)
class Root:
    n_kn: float
    iterations: int
    width_kn: float
    residual: float


def _root(f: Callable[[float], float], left: float, right: float, *,
          limit: int = 80, width: float = 1e-10) -> Root:
    """有界二分，方向由端点符号决定，不能用迭代上限代替收敛。"""
    a, b = f(left), f(right)
    if not (left <= right and isfinite(a) and isfinite(b)):
        raise ArithmeticError("无效求根区间")
    if a == 0 or b == 0:
        return Root(left if a == 0 else right, 0, 0, 0)
    if (a > 0) == (b > 0):
        raise ArithmeticError("区间未夹住根")
    for i in range(1, limit + 1):
        x = (left + right) / 2
        y = f(x)
        if not isfinite(y):
            raise ArithmeticError("残差非有限")
        if y == 0:
            return Root(x, i, 0, y)
        if right - left <= width:
            # 保留非负侧，避免把外矩零点以外的负值纳入可行区。
            return Root(left if a > 0 else right, i, right - left, a if a > 0 else b)
        if (a > 0) == (y > 0):
            left, a = x, y
        else:
            right = x
    raise ArithmeticError("二分未收敛")


@dataclass(frozen=True)
class Envelope:
    """仅从已签发样本构造。力 N，长度 mm，输入输出边界使用 kN、kN·m。"""
    key: str
    process: str
    compression: float
    initial: float
    tension: float
    compression_moment: float
    tension_moment: float
    ea_mm: float
    lower_kn: float
    axial_cap_kn: float
    pure_knm: float

    @classmethod
    def build(cls, pile: PileSpec, material: Material, process: str) -> "Envelope":
        """图集模式，不允许修改压屈、二阶系数或借用其他桩型。"""
        if process not in PROCESSES or pile not in G4_SIGNED or material != Material():
            raise ValueError("工艺或截面不在签发范围")
        v = solve_section(pile, material)
        concrete = material.alpha_1 * material.fc_mpa * v["area_mm2"]
        steel = material.fpy_comp_mpa * v["ap_mm2"]
        initial = v["p0_mpa"] * v["ap_mm2"]
        tension = (material.fpy_mpa - v["p0_mpa"]) * v["ap_mm2"]
        radius = (v["r_outer_mm"] + v["r_inner_mm"]) / 2
        cap = "nr_top_kn" if process == "top_press" else "nr_side_hammer_kn"
        model = cls(pile.key, process, concrete + steel, initial, tension,
                    concrete * radius + steel * v["rp_mm"], tension * v["rp_mm"],
                    max(pile.d_mm / 30, 20), -v["nt_kn"], v[cap], v["mr_knm"])
        # Q15 的 alpha 几何域为 [0,1]。当 NR 对应 alpha>1（高配筋 C 型顶压）时，
        # 轴压上限先与 alpha<=1 求交，再由外矩非负性截断；不得把 alpha>1 当曲线外推。
        if not (tension > 0 and model.slope_n > 0
                and 0 <= model.alpha(model.lower_kn) < 1
                and model.axial_cap_kn > model.lower_kn
                and model.force(1) > to_n(model.lower_kn)):
            raise ArithmeticError("截面参数或单调域异常")
        if abs(model.external(0) - model.pure_knm) > 1e-9 + 1e-10 * model.pure_knm:
            raise ArithmeticError("零轴力与独立纯弯式不符")
        return model

    @property
    def slope_n(self) -> float:
        return self.compression + 0.45 * self.tension

    def alpha(self, n_kn: float) -> float:
        """由给定轴力 kN 求显式候选。"""
        return (to_n(n_kn) + self.initial + 0.45 * self.tension) / self.slope_n

    def force(self, x: float) -> float:
        """按原式从 α 正向求轴力 N。"""
        return x * self.compression - 0.45 * (1 - x) * self.tension - self.initial

    def internal(self, x: float) -> float:
        """弧段合矩 B，单位 kN·m。"""
        return to_knm((self.compression_moment * sin(pi * x)
                       + self.tension_moment * sin(pi * 0.45 * (1 - x))) / pi)

    def external(self, n_kn: float) -> float:
        """未截断外矩，负值表示无可行点，不能据此判定通过。"""
        return self.internal(self.alpha(n_kn)) - max(n_kn, 0) * self.ea_mm / 1000

    def gradient(self, n_kn: float) -> float:
        """受压段 dM/dN，单位 m。在零点取右导数。"""
        x = self.alpha(n_kn)
        return ((self.compression_moment * cos(pi * x)
                 - 0.45 * self.tension_moment * cos(pi * 0.45 * (1 - x)))
                / self.slope_n - self.ea_mm) / 1000

    def bounds(self) -> tuple[Root, Root, str]:
        """受拉段递增，受压段严格凹。定位峰值和下降段零点或轴压平台。"""
        # 轴压表值可能对应 alpha>1；实际包络只能搜索到 alpha=1 的物理端点。
        search_cap = min(self.axial_cap_kn, to_kn(self.force(1)))
        if self.gradient(0) <= 0 or self.gradient(search_cap) >= 0:
            raise ArithmeticError("峰值不在单调域内")
        peak = _root(self.gradient, 0, search_cap)
        if abs(peak.residual) > 1e-10:
            raise ArithmeticError("峰值斜率未收敛")
        if self.external(search_cap) >= 0:
            return peak, Root(search_cap, 0, 0, 0), "AXIAL_CAP"
        end = _root(self.external, peak.n_kn, search_cap)
        if abs(end.residual) > 1e-9:
            raise ArithmeticError("外矩零点未收敛")
        return peak, end, "ZERO_MOMENT"

    def point(self, n_kn: float, end: Root, kind: str, *, forward: float | None = None) -> dict:
        """轴力超域不返回承载力。仅在已定位的零点舍去二分残差。"""
        if not self.lower_kn <= n_kn <= end.n_kn:
            return dict(status="OUT_OF_DOMAIN", n_kn=n_kn, reason="轴力超出候选包络")
        x = self.alpha(n_kn)
        residual = self.force(x) - to_n(n_kn)
        internal = self.internal(x)
        eccentric = max(n_kn, 0) * self.ea_mm / 1000
        m = internal - eccentric
        if kind == "ZERO_MOMENT" and n_kn == end.n_kn:
            m = 0.0
        if m < 0:
            return dict(status="OUT_OF_DOMAIN", n_kn=n_kn, reason="外矩限值为负")
        moment_error = internal - (m + eccentric)
        if (not 0 <= x <= 1 or abs(residual) > 1e-6 + 1e-10 * max(self.initial, abs(to_n(n_kn)))
                or abs(moment_error) > 1e-9 + 1e-10 * internal):
            raise ArithmeticError("内力回代失败")
        if forward is not None:
            if abs(forward - x) > 1e-12 or abs(self.internal(forward) - internal) > 1e-9:
                raise ArithmeticError("正向扫描与指定轴力解不一致")
        return dict(status="OK", n_kn=n_kn, m_knm=m, internal_knm=internal,
                    eccentric_knm=eccentric, alpha=x, alpha_t=0.45 * (1 - x),
                    branch="tension" if n_kn < 0 else "compression",
                    residual_n=residual, residual_nmm=moment_error * 1e6)

    def scan(self, steps: int, peak: Root, end: Root, kind: str) -> list[dict]:
        """α 正向扫描，拉压分段均保留零轴力，共享点不跨段插值。"""
        points = []
        spans = (("tension", "T", self.lower_kn, 0.0),
                 ("compression", "C", 0.0, end.n_kn))
        for branch, segment, lo, hi in spans:
            start, stop = self.alpha(lo), self.alpha(hi)
            samples = {lo: start, hi: stop}
            if branch == "compression":
                samples[peak.n_kn] = self.alpha(peak.n_kn)
            for i in range(1, steps):
                x = start + (stop - start) * i / steps
                samples[to_kn(self.force(x))] = x
            for seq, (n, x) in enumerate(sorted(samples.items()), 1):
                item = self.point(n, end, kind, forward=x)
                if item["status"] != "OK":
                    raise ArithmeticError("扫描点落在可行域外")
                item.update(series_id=f"{self.key}@{self.process}", branch=branch,
                            segment=segment, seq=seq)
                points.append(item)
        return points
