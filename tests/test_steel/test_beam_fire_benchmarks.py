"""钢梁防火独立基准，条号按 GB 51249—2017。仅在内存中计算。

从项目根目录运行 python -B -m unittest discover -s tests/test_steel -p "test_beam_fire*.py"
已知缺陷用 expectedFailure 标注，修复对应问题时移除标注，保留断言。
"""
import re
import unittest
from unittest.mock import mock_open, patch

from steel.beam_fire import main as cli

from steel.beam_fire.beam_report import format_report
from steel.beam_fire.gui_beam import build_case
from steel.core.fire import beam


def case(**changes):
    # 固定截面和荷载，避免软件默认值变化改变基准。
    data = dict(section=dict(h=400, b=200, tw=8, tf=12), grade='Q355B',
                span_m=6, fire_rating_min=60, dt=5, exposure='three',
                lateral=dict(mode='restrained'), loads=dict(dead=10, live=10,
                self_weight=False), steel_type='structural', fire_type='fiber')
    data.update(changes)
    return data


def b17():
    return beam.verify_beam(case(
        lateral=dict(mode='braced', l1_m=6, load='uniform_top'),
        loads=dict(dead=22, self_weight=False)))


class StabilityBenchmark(unittest.TestCase):
    def test_b17_preserves_stability_ratio(self):
        # 式 7.2.3-2。两块翼缘移轴，加腹板自身惯性矩。
        wx = (2 * (200 * 12**3 / 12 + 2400 * 194**2) + 8 * 376**3 / 12) / 200
        r = b17()
        self.assertAlmostEqual(r['M_fire'], 99)
        self.assertAlmostEqual(r['phi_b'], 0.512071, places=6)
        self.assertAlmostEqual(r['R_prime'], 99e6 / (0.512071 * wx * 305), places=6)
        self.assertTrue(r['normal']['ok'])

    def test_bf01_b17_stable_at_start(self):
        # 20℃时 99e6/(0.512071×1080743.253) = 178.89 MPa < 305 MPa。
        # 裸钢持续受火后仍应失稳，防止通过关闭稳定分支规避检查。
        curve = b17()['curves']['standard']
        self.assertIsNotNone(curve['t_stability'])
        self.assertGreater(curve['t_stability'], 0)

    def test_bf01_b17_first_unstable_sample(self):
        # 固定钢温，隔离受火周长和积分步长的影响。式7.1.4-1：
        # M/W=91.60 MPa，550℃和600℃的 φbT·fT 分别为99.31和77.86 MPa。
        history = ([0, 10, 15], [20, 550, 600], [20, 680, 740])
        with patch.object(beam, 'temperature_history', return_value=history):
            curve = b17()['curves']['standard']
        self.assertEqual(curve['t_stability'], 15)
        self.assertEqual(curve['t_capacity'], 15)
        self.assertTrue(curve['pass_strength'])
        self.assertFalse(curve['pass_stability'])

    def test_bf01_overloaded_beam_can_fail_at_zero(self):
        # 20℃时 M/W=180e6/1080743.253=166.55 MPa > 0.512071×305。
        r = beam.verify_beam(case(
            lateral=dict(mode='braced', l1_m=6, load='uniform_top'),
            loads=dict(dead=40, self_weight=False)))
        self.assertEqual(r['curves']['standard']['t_stability'], 0)

    @unittest.expectedFailure
    def test_bf02_normal_failure_blocks_overall_pass(self):
        r = beam.verify_beam(case(
            section=dict(h=400, b=200, tw=8, tf=8), span_m=11.4,
            loads=dict(dead=2.1, live=10, self_weight=True),
            fire_rating_min=90, protection=dict(kind='alpha', alpha=3)))
        self.assertFalse(r['normal']['ok'])
        self.assertTrue(r['curves']['standard']['pass'])
        self.assertFalse(r['overall_pass'])

    @unittest.expectedFailure
    def test_bf08_equality_passes_clause_326(self):
        # 只隔离温度时程，避免用数值积分凑出浮点相等。
        data = case(loads=dict(dead=1, self_weight=False))
        td = beam.verify_beam(data)['Td']
        with patch.object(beam, 'temperature_history',
                          return_value=([0, 60], [20, td], [20, 950])):
            self.assertTrue(beam.verify_beam(data)['curves']['standard']['pass_critical'])


class SectionBenchmark(unittest.TestCase):
    # 条文说明表9、表11。A=2×200×12+376×8=7808 mm²。
    def check_perimeter(self, exposure, mode, mm):
        protection = dict(kind='non_expanding', di=0.02, lam_i=0.1) if mode == 'box' else None
        r = beam.verify_beam(case(exposure=exposure, fv_mode=mode, protection=protection))
        self.assertAlmostEqual(r['F_V'], mm * 1000 / 7808, places=8)

    def test_bf10_three(self):
        self.check_perimeter('three', 'three', 1384)

    def test_bf10_four(self):
        self.check_perimeter('four', 'four', 1584)

    def test_bf10_box_three(self):
        self.check_perimeter('three', 'box', 1000)

    def test_box_four(self):
        self.check_perimeter('four', 'box', 1200)

    def test_reject_box_without_protection(self):
        for protection in (None, {'kind': 'none'}):
            with self.subTest(protection=protection), self.assertRaisesRegex(ValueError, '盒式'):
                beam.verify_beam(case(fv_mode='box', protection=protection))

    def test_protected_section_and_report(self):
        # H500×250×10×16，净腹板高468，截面积12680 mm²。
        for exp, mode, perimeter, formula in [
                ('three', 'three', 1730, '(2h+3b-2tw)/A'),
                ('four', 'four', 1980, '(2h+4b-2tw)/A'),
                ('three', 'box', 1250, '(2h+b)/A'),
                ('four', 'box', 1500, '2(h+b)/A')]:
            with self.subTest(exp=exp, mode=mode):
                r = beam.verify_beam(case(section=dict(h=500, b=250, tw=10, tf=16),
                    exposure=exp, fv_mode=mode, protection=dict(kind='non_expanding', di=.02, lam_i=.1)))
                self.assertAlmostEqual(r['F_V'], perimeter * 1000 / 12680)
                self.assertIn(formula, format_report(r))

    def test_four_sided_partial_inputs(self):
        self.assertEqual(build_case({'exposure': 'four'})['fv_mode'], 'four')
        with patch('builtins.open', mock_open(read_data='{"exposure":"four"}')), patch.object(cli, 'run') as run:
            cli.main(['case.json', '--quiet'])
        self.assertEqual(run.call_args[0][0]['fv_mode'], 'four')

    def test_manual_value_report(self):
        r = beam.verify_beam(build_case(case(fv_mode='override', fv_override=222)))
        self.assertEqual(r['F_V'], 222)
        self.assertIn('采用人工指定值', format_report(r))


class LoadBenchmark(unittest.TestCase):
    # 式 3.2.2，假定同向线荷载。第一组15，第二组13+0.4w。
    def check_wind(self, wind, expected):
        r = beam.verify_beam(case(loads=dict(dead=10, live=10, wind=wind,
            self_weight=False, psi_f=0.5, psi_q=0.3, psi_w=0.4)))
        self.assertAlmostEqual(r['loads']['q_fire'], expected)
        self.assertAlmostEqual(r['M_fire'], expected * 4.5)

    def test_no_wind(self):
        self.check_wind(0, 15)

    @unittest.expectedFailure
    def test_bf26_first_controls(self):
        self.check_wind(2, 15)

    @unittest.expectedFailure
    def test_bf26_tie(self):
        self.check_wind(5, 15)

    @unittest.expectedFailure
    def test_bf26_second_controls(self):
        self.check_wind(10, 17)


class InputAndReportBenchmark(unittest.TestCase):
    @unittest.expectedFailure
    def test_bf03_reported_resistance_survives_reentry(self):
        data = case(section=dict(h=400, b=200, tw=8, tf=8), span_m=11.4,
                    loads=dict(dead=2.1, live=3, self_weight=True),
                    protection=dict(kind='design_expanding'))
        r = beam.verify_beam(data)
        self.assertAlmostEqual(r['Td'], 663)
        self.assertTrue(r['overall_pass'])
        match = re.search(r'膨胀型防火涂料（轻质），Ri=([0-9.]+)', format_report(r))
        self.assertIsNotNone(match)
        data['protection'] = dict(kind='expanding', Ri=float(match.group(1)))
        replay = beam.verify_beam(data)
        self.assertLessEqual(replay['overall_Tm'], replay['Td'])

    @unittest.expectedFailure
    def test_bf04_reject_empty_select_converted_to_zero(self):
        # 表单空选项经 Number('') 转为 0，后端不得静默套用最近高度。
        with self.assertRaises(ValueError):
            beam.verify_beam(build_case(case(large_space=dict(
                enabled=True, area=3000, space_height=12, z=0))))

    @unittest.expectedFailure
    def test_bf05_zero_net_factor(self):
        with self.assertRaises(ValueError):
            beam.verify_beam(case(net_factor=0))

    @unittest.expectedFailure
    def test_bf05_zero_net_factor_from_form(self):
        with self.assertRaises(ValueError):
            beam.verify_beam(build_case(case(net_factor=0)))

    def test_valid_measurement_heights_from_form(self):
        for z, tz in [(9, 110), (12, 140)]:
            with self.subTest(z=z):
                data = build_case(case(large_space=dict(
                    enabled=True, area=3000, space_height=12, z=z,
                    power_type='medium', growth_rate='fast')))
                ap = beam.verify_beam(data)['appendix_d']
                self.assertEqual(ap['z_used'], z)
                self.assertEqual(ap['Tz'], tz)
