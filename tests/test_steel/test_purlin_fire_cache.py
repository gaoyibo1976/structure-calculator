"""PF-01：同一截面切换受火口径，计算不得依赖请求顺序。"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from steel.purlin_fire import gui, verify


class PurlinCacheTest(unittest.TestCase):
    def setUp(self):
        # 使用 verify 实际绑定的适配层，避免包导入和平铺导入产生不同缓存。
        self.sb = verify.sb
        self.sb._cached_geometry.cache_clear()
        self.addCleanup(self.sb._cached_geometry.cache_clear)
        geometry = dict(A=900., Ix=5400000., Iy=560000., Wx1=54000.,
                        Wx2=54000., Wy1=11200., Wy2=28000.)
        stub = patch.object(self.sb, '_section_fast', side_effect=lambda *args: geometry.copy())
        self.solve = stub.start()
        self.addCleanup(stub.stop)

    def section(self, mode='code4', value=None, radius=7.5):
        return self.sb.purlin_section(200, 70, 20, 2.5, r_out=radius,
                                      fv_mode=mode, fv_override=value)

    def test_modes_share_geometry_only(self):
        for mode, override, expected in [
                ('code4', None, 755000/900), ('code3', None, 685000/900),
                ('override', 200, 200), ('override', 350, 350),
                ('box', None, 600), ('code4', None, 755000/900)]:
            with self.subTest(mode=mode, override=override):
                s = self.section(mode, override)
                self.assertEqual(s['F_V_mode'], mode)
                self.assertAlmostEqual(s['F_V'], expected)
        self.assertEqual(self.solve.call_count, 1)
        self.section(radius=5)
        self.assertEqual(self.solve.call_count, 2)

    def test_package_defaults_ignore_unrelated_main(self):
        with patch.dict('sys.modules', {'main': None}):
            self.assertEqual(gui.build_case({})['fv_mode'], 'code4')

    def test_nested_results_are_private(self):
        first = self.section()
        first['raw']['A'] = 1
        first['F_V_options']['code4'] = 1
        second = self.section()
        self.assertEqual(second['raw']['A'], 900)
        self.assertAlmostEqual(second['F_V_options']['code4'], 755000/900)

    def test_warm_cache_still_validates_request(self):
        self.section()
        for bad in [None, 0, -1, float('nan'), float('inf'), True]:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                self.section('override', bad)
            with self.subTest(form=bad), self.assertRaises(ValueError):
                gui.build_case(dict(fv_mode='override', fv_override=bad))
        with self.assertRaises(ValueError):
            self.section('unknown')

    def test_parallel_requests(self):
        self.section()
        values = list(range(200, 264))
        with ThreadPoolExecutor(max_workers=8) as pool:
            actual = list(pool.map(lambda v: self.section('override', v)['F_V'], values))
        self.assertEqual(actual, values)

    def test_export_recomputes_requested_case_after_switch(self):
        data = dict(fv_mode='override', fv_override=200,
                    protection=dict(kind='expanding', Ri=0.20))
        with TemporaryDirectory() as folder, patch.object(gui, 'OUT_DIR', folder), \
                patch.object(gui, 'plot_b64', return_value='data:image/png;base64,AA=='):
            before = gui.do_calc(data)
            other = gui.do_calc(dict(data, fv_mode='code4', fv_override=None))
            gui.do_export({'case': before['case']})
            saved = json.loads(Path(folder, 'result.json').read_text(encoding='utf8'))
            self.assertNotEqual(before['summary']['F_V'], other['summary']['F_V'])
            self.assertEqual(saved['summary']['F_V'], 200)
            for curve in ('standard', 'large_space'):
                self.assertEqual(saved['summary'][curve], before['summary'][curve])
            self.assertEqual(Path(folder, '计算书.txt').read_text(encoding='utf8'), before['report'])
