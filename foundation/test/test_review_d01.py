"""D01 主审独立复核的结构、样本和公式检查。"""
import unittest

from foundation.validation import review_d01 as rev


class D01ReviewTests(unittest.TestCase):
    def test_structure(self):
        s = rev.structure()
        self.assertEqual(s["rows"], 1173)
        self.assertEqual(s["variants"], 69)
        self.assertEqual(s["quality"], {"clear": 716, "shared": 457})
        self.assertEqual(s["shared_groups"], 94)
        self.assertEqual(list(s["rows_per_page"].values()), [15, 15, 16, 16, 7])

    def test_samples(self):
        self.assertEqual(rev.compare_samples(),
                         {"page_samples": 30, "reference_cells": 22, "a01_cells": 34})

    def test_formula(self):
        f = rev.formula_check()
        self.assertEqual(f["nt_ok"], 69)
        self.assertEqual(f["nr_ok"], 69)
        self.assertEqual(f["within_1"], 66)
        self.assertEqual(len(f["deviations"]), 4)
        self.assertEqual(f["max_abs"], 3)
        self.assertEqual({(d[0], d[1], d[2]) for d in f["deviations"]},
                         {("26", "16", "Ncr2"), ("28", "2", "Ncr1"),
                          ("28", "5", "Ncr1"), ("28", "5", "Ncr2")})

    def test_drawing_crosscheck_matches_raw(self):
        import csv
        rows = rev.read_raw()
        raw = {(r["table_id"], r["row_no"], r["variant"])
               for r in rows if r["field"] == "纵向预应力钢筋"}
        with (rev.DATA / "drawing_crosscheck.csv").open(encoding="utf8", newline="") as stream:
            pairs = set()
            for item in csv.DictReader(stream):
                nos = item["table_row_nos"].split(";")
                if item["main_variant"]:
                    pairs.add((item["table_id"], nos[0], item["main_variant"]))
                if item["alt_variant"]:
                    pairs.add((item["table_id"], nos[1], item["alt_variant"]))
        self.assertEqual(pairs, raw)


if __name__ == "__main__":
    unittest.main()
