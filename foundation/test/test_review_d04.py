"""D04 主审复核：覆盖、坐标回算、误差预算和固定样本。"""
import unittest

from foundation.validation import review_d04 as review


class D04ReviewTests(unittest.TestCase):
    def test_summary(self):
        value = review.summary()
        self.assertEqual((value["total_points"], value["total_normal"],
                          value["total_uncertain"]), (166, 102, 64))
        self.assertTrue(all(c["budget_bad"] == 0 and c["budgets_ok"]
                            and c["max_roundtrip"] < 0.01 for c in value["samples"]))

    def test_fixed_samples_and_counts(self):
        got = {c["sample"]: (c["points"], c["normal"], c["uncertain"])
               for c in review.summary()["samples"]}
        self.assertEqual(got, {"S01": (26, 12, 14), "S02": (48, 31, 17),
                               "S03": (42, 33, 9), "S04": (50, 26, 24)})


if __name__ == "__main__":
    unittest.main()
