# -*- coding: utf-8 -*-
"""已停用的冷弯探索接口应明确拒绝，而不是因签名错配产生误导结果。"""
import unittest

from steel.core.c_section_stress import calculate_web_buckling_range


class DeprecatedColdFormedExperimentTest(unittest.TestCase):

    def test_web_buckling_range_is_explicitly_disabled(self):
        with self.assertRaises(NotImplementedError) as ctx:
            calculate_web_buckling_range(-50, 100, 300, 70, 20, 1.5, 80, 60)
        self.assertIn('已停用', str(ctx.exception))

    def test_main_purlin_stress_function_still_imports(self):
        from steel.core.c_section_stress import calculate_c_section_stress
        self.assertTrue(callable(calculate_c_section_stress))


if __name__ == '__main__':
    unittest.main()
