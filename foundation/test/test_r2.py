"""独立手算路径、图集留出样本与输入边界。禁止动态刷新期望。"""
import json
import math
import tempfile
import unittest
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

from foundation.core.models import Material, PileSpec
from foundation.core.section import solve_section
from foundation.main.service import solve_one, solve_many
from foundation.validation.compare import FIELDS, compare_one

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/inputs/inputs.json"
REF = ROOT / "data/reference/reference.csv"
KEYS = ["PHC400AB95/7x10.7", "PHC400AB95/10x9.0"]


def independent(ap):
    # 直径四次方求惯性矩。分别解放张兼容方程及长期平衡，不调用生产公式。
    pi = D("3.141592653589793238462643383279502884197")
    area = pi * (400**2 - 210**2) / 4
    inertia = pi * (400**4 - 210**4) / 64
    net = area - ap
    pt = 994 * net / (net + D(400) / 67 * ap)
    loss = (200 * pt * ap + 760 * net) / (19 * net + 200 * ap)
    relax = (pt - 2 * loss) * 7 / 200
    p0 = 994 - loss - relax
    pc = (pt - loss - relax) * ap / net
    a0 = net + D(100) * ap / 19
    w0 = (inertia + D(81) * ap * 308**2 / 152) / 200
    # 轴力按受压混凝土、受压钢筋、受拉钢筋分项求和，二分求根。
    lo, hi = D(0), D(1)
    fc = D("33.746") * area
    for _ in range(120):
        x = (lo + hi) / 2
        y = (1 - x) * 9 / 20
        force = x * fc + ap * (400 * x - 1000 * y - (1 - y) * p0)
        if force < 0:
            lo = x
        else:
            hi = x
    # 圆弧合力乘形心距，独立于显式平衡解。
    def arm(ratio, radius):
        angle = float(pi * ratio)
        return radius * math.sin(angle) / angle
    moment = (float(fc * x) * arm(x, 152.5) + float(400 * ap * x) * arm(x, 154)
              + float((1000 - p0) * ap * y) * arm(y, 154))
    return dict(pt_mpa=pt, creep_mpa=loss, relax_mpa=relax, p0_mpa=p0,
                p0_compat_mpa=pc * (net / ap + D(100) / 19), alpha=x, alpha_t=y,
                a0_mm2=a0, w0_mm3=w0, sigma_pc_mpa=pc, mr_knm=moment / 1e6,
                mcr1_knm=pc * w0 / 10**6, mcr2_knm=(pc + D("5.909")) * w0 / 10**6,
                nt_kn=D("0.85") * ap, ncr1_kn=pc * a0 / 1000,
                ncr2_kn=(pc + D("3.11")) * a0 / 1000,
                nr_side_hammer_kn=D("0.02513") * area, nr_top_kn=D("0.02872") * area)


class R2Tests(unittest.TestCase):
    def test_signed_files(self):
        for f in (INPUT, REF):
            original = ROOT / "协作/签发/G1" / f.name
            self.assertEqual(f.read_text(encoding="utf8"), original.read_text(encoding="utf8"))

    def test_independent_balance(self):
        with localcontext() as ctx:
            ctx.prec = 42
            for key, ap in zip(KEYS, (630, 640)):
                v = solve_one(INPUT, key)["values"]
                for field, expected in independent(ap).items():
                    with self.subTest(key=key, field=field):
                        self.assertTrue(math.isclose(v[field], float(expected), rel_tol=1e-12))
                self.assertLess(abs(v["residual_n"]), 1e-6)
                self.assertAlmostEqual(v["pe_mpa"] + v["release_loss_mpa"], v["p0_mpa"])

    def test_real_table(self):
        for result in solve_many(INPUT, KEYS):
            report = compare_one(result, REF)
            self.assertEqual(report["status"], "MATCH")
            self.assertEqual(len(report["items"]), 9)
            for item in report["items"].values():
                self.assertEqual(item["display_delta"], 0)
                self.assertLessEqual(abs(item["delta"]), item["precision"] / 2)

    def test_page26_holdout(self):
        # PDF 26，700×110 AB 两行。仅低层算法检验，不能进入正式桩库。
        for bars, diam, area, expected in [
            (24, "9.0", 64, ("6.21", 408, 168, 328, 1306, 1306, 1961, 5124, 5856)),
            (18, "10.7", 90, ("6.51", 427, 176, 336, 1377, 1372, 2027, 5124, 5856)),
        ]:
            spec = PileSpec(bars, diam, area, d_mm=700, t_mm=110, dp_mm=590)
            v = solve_section(spec, Material())
            for field, target in zip(FIELDS, expected, strict=True):
                self.assertEqual(D(str(v[field])).quantize(D(target), rounding=ROUND_HALF_UP),
                                 D(target), field)
            self.assertEqual(solve_one(INPUT, spec.key)["status"], "INVALID_INPUT")

    def test_reject_outside_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder) / "invalid.json"
            raw = INPUT.read_text(encoding="utf8")
            for old, new in [(' "atlas"', ' "design"'), ('"C45_PROXY"', '"C60"'),
                             ('"bars": 7', '"bars": 7.0'), ('"as_mm2": 0', '"as_mm2": false'),
                             ('"material":', '"material": {}, "material":'),
                             ('"alpha_1": 0.94', '"alpha_1": 1e400')]:
                self.assertIn(old, raw)
                tmp.write_text(raw.replace(old, new), encoding="utf8")
                self.assertEqual(solve_one(tmp, KEYS[0])["status"], "INVALID_INPUT")

    def test_uncertain_reference(self):
        result = solve_one(INPUT, KEYS[0])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ref.csv"
            raw = REF.read_text(encoding="utf8")
            for bad in (raw + raw.splitlines()[1], raw.replace("5.75", "NaN")):
                path.write_text(bad, encoding="utf8")
                report = compare_one(result, path)
                self.assertEqual(report["status"], "UNCERTAIN")
                json.dumps(report, allow_nan=False)

    def test_failure_does_not_abort_batch(self):
        items = solve_many(INPUT, [KEYS[0], "PHC-300-C-70", KEYS[1]])
        self.assertEqual([x["status"] for x in items], ["OK", "INVALID_INPUT", "OK"])
        self.assertEqual(compare_one(items[1], REF)["status"], "NO_REFERENCE")
