"""D03 候选主审复核：哈希、D01 全库冒烟、已记录严格性缺口。"""
import unittest

from foundation.validation import review_d03 as review


class D03ReviewTests(unittest.TestCase):
    def test_hashes(self):
        self.assertTrue(all(review.hashes_match().values()))

    def test_full_library_smoke(self):
        value = review.full_library_smoke()
        self.assertEqual(value, {"piles": 69, "unique_keys": 69, "loaded_keys": 69,
                                 "rejected": 0, "issues": 0, "pile_types": 47,
                                 "selected_ok": 69})

    def test_strictness_gaps_are_reproducible(self):
        probe = review.strictness_probes()
        self.assertTrue(probe["parse_key_trailing_zero"])
        self.assertIn("PHC400AB95/7x10.70", probe["trailing_zero"]["keys"])
        self.assertIn("PHC400AB95/10x9.00", probe["dual_decimal"]["keys"])
        self.assertEqual(probe["wrong_bar_area"]["rejected"], [])


if __name__ == "__main__":
    unittest.main()
