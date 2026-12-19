"""合成简支 C 型檩条 OUT，覆盖导入、回填、内核和报告。"""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from steel.purlin_fire import gui, verify


OUT = """简支檩条设计
檩条跨度 (m): 6
檩条间距 (m): 1.5
屋面坡度(度): 0
净截面系数: 1.000
最大轴力设计值为(kN): N=1.25
檩条形式: 卷边槽钢
h=200 b=70 c=20 t=2.5
A=0.0009 Ix=0.0000054 Iy=0.0000006
Wx1=0.000054 Wx2=0.000054 Wy1=0.000012 Wy2=0.000028
钢材钢号: Q235
强度设计值 f=215
拉条设置: 设置一道拉条
屋面自重标准值(kN/m2): 0.5
活荷载标准值(kN/m2): 0.5
使用阶段
| 1.3恒载+1.5活载组合 |
Mx=10 My=0 σ=180 φb=0.9 全截面有效。
"""


class RelayTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        output = patch.object(gui, 'OUT_DIR', folder.name)
        self.addCleanup(output.stop)
        output.start()
        geo = dict(A=900, Ix=5400000, Iy=600000, Wx1=54000, Wx2=54000,
                   Wy1=12000, Wy2=28000)
        stub = patch.object(verify.sb, '_section_fast', return_value=geo)
        self.addCleanup(verify.sb._cached_geometry.cache_clear)
        self.addCleanup(stub.stop)
        stub.start()
        verify.sb._cached_geometry.cache_clear()

    def imported(self, text=OUT):
        return json.loads(json.dumps(gui.do_pkpm(text.encode('gbk'), 'sample.OUT')))

    def run_case(self, case):
        return verify.verify_purlin(**gui.build_case(case))

    def test_empty_and_unrecognized_normal_results(self):
        for text in [OUT.split('|')[0], OUT.replace('σ=180', '未知')]:
            result = self.imported(text)
            self.assertFalse(result['parsed']['normal']['pass'])
            with self.assertRaises(ValueError):
                self.run_case(result['case'])

    def test_failed_normal_check_blocks_export(self):
        case = self.imported(OUT.replace('σ=180', 'σ=230'))['case']
        with patch.object(gui.os, 'makedirs') as write:
            with self.assertRaisesRegex(ValueError, '常温'):
                gui.do_export({'case': case})
            write.assert_not_called()

    def test_missing_and_failed_effective_evidence(self):
        for text, expected in [(OUT.replace('全截面有效。', ''), None),
                               (OUT.replace('σ=180', 'σ=40'), False)]:
            with self.subTest(expected=expected):
                result = self.imported(text)
                self.assertIs(result['parsed']['load_ratio']['full_effective'], expected)
                with self.assertRaisesRegex(ValueError, '有效截面'):
                    self.run_case(result['case'])

    def test_self_and_manual_ignore_foreign_details(self):
        for source, ratio in [('self', None), ('manual', .42)]:
            data = dict(R_source=source, R_override=ratio, sec_pkpm={'A': 1},
                        R_detail=dict(R_prime=.85, phi_b=.6))
            for result in (self.run_case(data), verify.verify_purlin(**data)):
                self.assertIsNone(result['Td_stability'])
                self.assertIsNone(result['input']['sec_pkpm'])
                self.assertNotIn('R_legacy', verify.format_report(result))

    def test_two_imports_do_not_share_data(self):
        first = self.imported()['case']
        second = self.imported(OUT.replace('φb=0.9', 'φb=0.8'))['case']
        self.assertEqual(self.run_case(first)['R_breakdown']['phi_b'], .9)
        self.assertEqual(self.run_case(second)['R_breakdown']['phi_b'], .8)
        for changes in [dict(R_detail=None), dict(R_override=.1), dict(span_m=9),
                        dict(N_axial=0), dict(grade='Q355')]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.run_case(dict(first, **changes))

    def test_axial_units_and_report(self):
        case = self.imported()['case']
        self.assertEqual(case['N_axial'], 1250)
        result = self.run_case(case)
        self.assertEqual(result['input']['R_detail']['N_fire'], 1250)
        self.assertAlmostEqual(result['R_breakdown']['sigma_R'], 1250/900 + 1.125*4.5e6/54000)
        self.assertIn('1250', verify.format_report(result))

    def test_missing_axial_is_not_zero(self):
        case = self.imported(OUT.replace('N=1.25', '未知'))['case']
        with self.assertRaisesRegex(ValueError, '轴力'):
            self.run_case(case)

    def test_zero_axial_export_roundtrip(self):
        case = self.imported(OUT.replace('N=1.25', 'N=0'))['case']
        with patch.object(gui, 'plot_b64', return_value='data:image/png;base64,AA=='):
            gui.do_export({'case': case})
        folder = Path(gui.OUT_DIR)
        saved = json.loads((folder / 'case.json').read_text(encoding='utf8'))
        self.assertEqual(self.run_case(saved)['input']['N_axial'], 0)
        self.assertIn('N/An', (folder / '计算书.txt').read_text(encoding='utf8'))

    def test_preview_only(self):
        for old, new in [('全截面有效。', '非全截面有效。'), ('f=215', ''),
                         ('σ=180', 'σ=215.1'), ('N=1.25', 'N=-1'),
                         ('净截面系数: 1.000', '净截面系数: 0')]:
            with self.subTest(old=old):
                data = self.imported(OUT.replace(old, new))
                self.assertTrue(data['parsed']['relay_issues'])
                with self.assertRaises(ValueError):
                    self.run_case(data['case'])

    def test_changed_detail_rejected_by_kernel(self):
        case = self.imported()['case']
        case['R_detail']['R_prime'] = .01
        with self.assertRaisesRegex(ValueError, '明细'):
            verify.verify_purlin(**case)

    def test_no_stability_evidence(self):
        case = self.imported(OUT.replace('φb=0.9', ''))['case']
        result = self.run_case(case)
        self.assertIsNone(result['Td_stability'])
        self.assertIn('未验算整体稳定', verify.format_report(result))
