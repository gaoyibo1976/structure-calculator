"""D02 主审独立复核：D02 结构与 coverage 重算、D01/D02 逐格对账及篡改检出。"""
import copy
import unittest

from foundation.validation import review_d02 as rev


class D02ReviewTests(unittest.TestCase):
    def test_structure_and_coverage(self):
        s = rev.structure()
        self.assertEqual(s["records"], 1173)
        self.assertEqual(s["pages"], 5)
        self.assertEqual(s["rows_per_page"], {"24": 15, "25": 15, "26": 16, "27": 16, "28": 7})
        self.assertEqual(s["variants"], 69)
        self.assertEqual(s["quality"], {"clear": 810, "shared": 363})
        self.assertEqual(s["merged_blocks"], 94)
        self.assertEqual(s["merged_records"], 457)
        self.assertEqual(s["alt_rebar_rows"], 22)
        self.assertEqual(s["watermark_note_cells"], 13)
        self.assertEqual(s["coverage_rows_verified"], 5)
        self.assertEqual(s["stirrup_notation"], ["φᵇ4", "φᵇ5", "φᵇ6", "φᵇ8"])
        expect = {"24": (180, 75, 21), "25": (180, 75, 21), "26": (180, 92, 20),
                  "27": (180, 92, 20), "28": (90, 29, 12)}
        self.assertEqual({p: (v["clear"], v["shared"], v["merged_blocks"]) for p, v in s["per_page"].items()}, expect)

    def test_reconcile_all_cells(self):
        r = rev.reconcile()
        st = r["stats"]
        self.assertEqual(st["cells"], 1173)
        self.assertEqual(st["identical_raw"], 1035)
        self.assertEqual(st["notation_only"], 138)
        self.assertEqual(st["value_conflicts"], 0)
        self.assertEqual(st["merged_blocks"], 94)
        self.assertEqual(st["merged_records"], 457)
        self.assertTrue(st["blocks_identical"])
        for k in ("unit_conflicts", "variant_conflicts", "metadata_conflicts", "span_conflicts",
                  "quality_convention_conflicts"):
            self.assertEqual(st[k], 0, k)
        self.assertEqual(r["value_conflicts"], [])
        self.assertEqual(r["notation_by_field"], {"纵向预应力钢筋": 69, "螺旋箍筋规格": 69})
        self.assertEqual(r["quality_pairs_d01_d02"], {"clear/clear": 716, "shared/clear": 94, "shared/shared": 363})

    def test_tampered_value_is_detected(self):
        rows = copy.deepcopy(rev.read_d02())
        target = next(r for r in rows if r["pdf_page"] == "24" and r["row_no"] == "1"
                      and r["field"] == rev.D02_FIELDS[6])
        self.assertEqual(target["raw_value"], "4.07")
        target["raw_value"] = "4.08"
        r = rev.reconcile(d02_rows=rows)
        self.assertEqual(r["stats"]["value_conflicts"], 1)
        self.assertEqual(r["stats"]["notation_only"], 138)
        self.assertEqual(r["value_conflicts"][0]["d01"], "4.07")
        self.assertEqual(r["value_conflicts"][0]["d02"], "4.08")

    def test_tampered_rebar_digit_is_not_notation(self):
        rows = copy.deepcopy(rev.read_d02())
        target = next(r for r in rows if r["pdf_page"] == "28" and r["row_no"] == "4"
                      and r["field"] == rev.D02_FIELDS[3])
        self.assertEqual(target["raw_value"], "32φᴰ14.0")
        target["raw_value"] = "32φᴰ14.1"
        r = rev.reconcile(d02_rows=rows)
        self.assertEqual(r["stats"]["value_conflicts"], 1)
        self.assertEqual(r["value_conflicts"][0]["pdf_page"], "28")
        self.assertEqual(r["value_conflicts"][0]["row_no"], "4")


if __name__ == "__main__":
    unittest.main()
