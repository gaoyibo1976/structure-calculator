"""G4 全库复核回归：69 键范围、621 表值、207 条曲线和 alpha 边界修复。"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from foundation.core.interaction import Envelope
from foundation.core.models import SIGNED, Material
from foundation.core.phc_full import G4_SIGNED
from foundation.main.atlas_catalog import CatalogError, load_catalog, parse_key
from foundation.main.service import capacity_at_n, interaction_curve
from foundation.validation import review_r4
from foundation.validation.build_full_library import INPUT_PATH, REFERENCE_PATH, build

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "协作/签发/G1"


class G4FullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = review_r4.summary()

    def test_scope_inputs_and_reference(self):
        inputs, reference = build()
        self.assertEqual(json.loads(INPUT_PATH.read_text(encoding="utf8")), inputs)
        self.assertEqual(len(reference), 69)
        self.assertEqual([p["key"] for p in inputs["piles"]], [p.key for p in G4_SIGNED])
        self.assertEqual(len(G4_SIGNED), 69)
        self.assertEqual(len({p.key for p in G4_SIGNED}), 69)
        self.assertTrue(all(p in G4_SIGNED for p in SIGNED))
        self.assertEqual(self.summary["inputs"], {
            "keys": 69, "pile_types": 47, "rejected": 0, "issues": 0,
            "reference_rows": 69, "signed_g4": 69, "signed_g3_is_subset": True,
        })

    def test_all_table_cells_match(self):
        table = self.summary["table"]
        self.assertEqual(table["solve_status"], {"OK": 69})
        self.assertEqual(table["cell_status"], {"MATCH": 621})
        self.assertEqual(len(table["max_abs_delta"]), 9)
        self.assertAlmostEqual(table["max_abs_delta"]["sigma_pc_mpa"], 0.0049985153, places=9)
        self.assertAlmostEqual(table["max_abs_delta"]["nt_kn"], 0.5, places=12)
        self.assertEqual(self.summary["batch"]["exit_code"], 0)
        self.assertEqual(self.summary["batch"]["metric_status_counts"], {"MATCH": 621})
        self.assertTrue(self.summary["batch"]["conservation"]["ok"])

    def test_all_curves_and_clamped_alpha_cap(self):
        curves = self.summary["curves"]
        self.assertEqual(curves["total"], 207)
        self.assertEqual(curves["ok"], 207)
        self.assertEqual(curves["points"], 27117)
        self.assertEqual(curves["alpha_cap_over_one"], 20)
        self.assertLessEqual(curves["max_alpha"], 1.0)
        self.assertLess(curves["max_abs_residual_n"], 1e-6)
        key = "PHC1000C130/32x14.0"
        model = Envelope.build(next(p for p in G4_SIGNED if p.key == key), Material(), "top_press")
        self.assertGreater(model.alpha(model.axial_cap_kn), 1.0)
        curve = interaction_curve(INPUT_PATH, key, "top_press", 64)
        self.assertEqual(curve["status"], "OK")
        self.assertEqual(curve["upper_control"], "ZERO_MOMENT")
        self.assertLess(curve["upper_kn"], curve["axial_cap_kn"])
        self.assertAlmostEqual(curve["upper_kn"], 9215.4, delta=0.2)
        self.assertEqual(capacity_at_n(INPUT_PATH, key, "top_press",
                                       curve["upper_kn"] + 1.0)["status"], "OUT_OF_DOMAIN")

    def test_summary_evidence_and_d04_exceptions(self):
        g4 = ROOT / "协作/签发/G4"
        self.assertEqual(json.loads((g4 / "summary.json").read_text(encoding="utf8")),
                         self.summary)
        import csv
        with (g4 / "table_comparison.csv").open(encoding="utf8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 621)
        self.assertEqual({row["status"] for row in rows}, {"MATCH"})
        self.assertEqual(self.summary["d04"]["points"], 166)
        self.assertEqual(self.summary["d04"]["platform_not_compared"], 29)
        self.assertEqual(self.summary["d04"]["compared"], 137)
        self.assertEqual(self.summary["d04"]["within_dm_knm"], 131)
        self.assertEqual(len(self.summary["d04"]["exceed"]), 6)
        self.assertEqual(self.summary["d04"]["outside_domain"], 0)

    def test_canonical_diameter_and_nominal_area_regressions(self):
        raw = json.loads((G1 / "inputs.json").read_text(encoding="utf8"))
        self.assertIsNone(parse_key("PHC400AB95/7x10.70"))
        self.assertIsNone(parse_key("PHC400AB95/10x9.00"))
        bad = copy.deepcopy(raw)
        bad["piles"][0]["key"] = "PHC400AB95/7x10.70"
        bad["piles"][0]["diam_mm"] = "10.70"
        area = copy.deepcopy(raw)
        area["piles"][0]["bar_area_mm2"] = 1
        with tempfile.TemporaryDirectory() as temp:
            for name, data, rejected in (("diam", bad, "PHC400AB95/7x10.70"),
                                         ("area", area, "PHC400AB95/7x10.7")):
                path = Path(temp) / f"{name}.json"
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
                loaded = load_catalog(path)
                self.assertEqual(list(loaded.keys), ["PHC400AB95/10x9.0"])
                self.assertEqual(loaded.rejected[rejected].status, "INVALID_INPUT")
                self.assertEqual(loaded.rejected[rejected].field,
                                 "diam_mm" if name == "diam" else "bar_area_mm2")

    def test_unknown_top_field_status_is_unknown_field(self):
        raw = json.loads((G1 / "inputs.json").read_text(encoding="utf8"))
        raw["extra"] = 1
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "extra.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf8")
            with self.assertRaises(CatalogError) as caught:
                load_catalog(path)
            self.assertEqual(caught.exception.status, "UNKNOWN_FIELD")


if __name__ == "__main__":
    unittest.main()
