# -*- coding: utf-8 -*-
"""D03 候选自检测试：桩库严格装载、按变体选桩、批处理、参考比较与分组统计。

测试数据来源：
- 已签发样例：foundation/协作/签发/G1/inputs.json 与 reference.csv（只读）；
  不使用 foundation/incoming/D01/ 或任何未最终核定的回包；
- 其余全部为测试内构造的合成样本（配筋/数值均为虚构，不表示图集真实数据）；
- 所有写操作只发生在临时目录，不修改正式代码、数据或公共记录。

运行（项目根目录）：
    python -B -m unittest discover -s foundation/incoming/D03 -p "test_*.py" -v
或直接：
    python -B foundation/incoming/D03/test_catalog.py
"""
from __future__ import annotations

import contextlib
import copy
import csv
import io
import json
import sys
import tempfile
import unittest
from dataclasses import replace as dc_replace
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[2]
for _path in (str(_ROOT), str(_HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import batch  # noqa: E402
import catalog as cat  # noqa: E402

G1_DIR = _ROOT / "foundation" / "协作" / "签发" / "G1"
SIGNED_INPUTS = G1_DIR / "inputs.json"
SIGNED_REFERENCE = G1_DIR / "reference.csv"
KEY_A = "PHC400AB95/7x10.7"
KEY_B = "PHC400AB95/10x9.0"

SYN_A = "TST500AB100/4x9.0"
SYN_B = "TST500AB100/6x9.0"
SYN_C = "TST600B110/8x10.7"
REF_HEADER = ["key", "pdf_page", "source_row", *cat.METRICS, "vr_kn", "lift_limit_m"]


def _signed_template() -> dict:
    return json.loads(SIGNED_INPUTS.read_text(encoding="utf-8-sig"))


def _synthetic_inputs() -> dict:
    """合成桩库：结构仿 PHC-G1.1，配筋与尺寸均为虚构（非图集数据）。"""
    data = _signed_template()
    data["piles"] = [
        {"key": SYN_A, "series": "TST", "kind": "AB", "d_mm": 500, "t_mm": 100,
         "dp_mm": 390, "bars": 4, "diam_mm": "9.0", "bar_area_mm2": 64, "as_mm2": 0},
        {"key": SYN_B, "series": "TST", "kind": "AB", "d_mm": 500, "t_mm": 100,
         "dp_mm": 390, "bars": 6, "diam_mm": "9.0", "bar_area_mm2": 64, "as_mm2": 0},
        {"key": SYN_C, "series": "TST", "kind": "B", "d_mm": 600, "t_mm": 110,
         "dp_mm": 460, "bars": 8, "diam_mm": "10.7", "bar_area_mm2": 90, "as_mm2": 0},
    ]
    return data


def _synth_values(seed: int) -> dict[str, float]:
    """合成求解值（为可预测的显示值而设计）。"""
    return {
        "sigma_pc_mpa": 5.0 + seed / 100.0, "mr_knm": 80.0 + seed,
        "mcr1_knm": 30.0 + seed, "mcr2_knm": 60.0 + seed,
        "nt_kn": 500.0 + seed, "ncr1_kn": 510.0 + seed, "ncr2_kn": 800.0 + seed,
        "nr_side_hammer_kn": 2000.0 + seed, "nr_top_kn": 2300.0 + seed,
    }


def _display(values: dict[str, float], rename: dict[str, str] | None = None) -> dict[str, str]:
    """按 G1 Q14 显示精度（sigma_pc 两位小数，其余整数，半入）输出参考文本。"""
    rename = rename or {}
    out: dict[str, str] = {}
    for field in cat.METRICS:
        step = Decimal("0.01" if field == "sigma_pc_mpa" else "1")
        shown = str(Decimal(str(values[field])).quantize(step, rounding=ROUND_HALF_UP))
        out[rename.get(field, field)] = shown
    return out


def _write_reference(path: Path, shown_by_key: dict[str, dict[str, str]],
                     header: list[str] | None = None) -> Path:
    cols = list(header) if header is not None else list(REF_HEADER)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=cols)
        writer.writeheader()
        for key, shown in shown_by_key.items():
            row = {"key": key, "pdf_page": "1", "source_row": "1",
                   "vr_kn": "0", "lift_limit_m": "0"}
            row.update(shown)
            writer.writerow({col: row.get(col, "") for col in cols})
    return path


def _stub_solver(values_by_key: dict[str, dict[str, float]],
                 failures: dict[str, tuple[str, str]] | None = None):
    """合成求解器：按 key 返回预置值或预置失败状态。"""
    failures = failures or {}

    def solver(path: Path, key: str) -> dict:
        if key in failures:
            status, reason = failures[key]
            return {"key": key, "status": status, "method": cat.METHOD,
                    "values": {}, "warnings": [], "reason": reason}
        return {"key": key, "status": "OK", "method": cat.METHOD,
                "values": dict(values_by_key[key]), "warnings": ["SYNTHETIC"]}

    return solver


class _TempDirCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write_json(self, name: str, data: dict) -> Path:
        path = self.tmp / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path


class CatalogLoadTests(_TempDirCase):
    def test_signed_catalog_loads_and_selects(self) -> None:
        loaded = cat.load_catalog(SIGNED_INPUTS)
        self.assertEqual(loaded.keys, (KEY_A, KEY_B))
        self.assertEqual(dict(loaded.rejected), {})
        self.assertEqual(loaded.issues, ())
        self.assertEqual(loaded.material.grade, "C80")
        self.assertEqual(loaded.pile_types(), {"PHC400AB95": (KEY_A, KEY_B)})
        selection = cat.select_pile(loaded, KEY_A, seq=1)
        self.assertEqual(selection.status, cat.ST_OK)
        self.assertEqual(selection.key, KEY_A)
        self.assertEqual(selection.pile.bars, 7)
        self.assertEqual(selection.pile.diam_mm, "10.7")

    def test_type_only_is_ambiguous_and_never_defaults(self) -> None:
        loaded = cat.load_catalog(SIGNED_INPUTS)
        selection = cat.select_pile(loaded, "PHC400AB95")
        self.assertEqual(selection.status, cat.ST_AMBIGUOUS)
        self.assertIsNone(selection.pile)
        self.assertEqual(selection.candidates, (KEY_A, KEY_B))
        self.assertIn("须指定配筋变体", selection.reason)
        selections = cat.select_many(loaded, [KEY_A, "PHC400AB95", KEY_A])
        self.assertEqual([s.seq for s in selections], [1, 2, 3])
        self.assertEqual([s.status for s in selections],
                         [cat.ST_OK, cat.ST_AMBIGUOUS, cat.ST_OK])
        self.assertEqual(selections[0].key, selections[2].key)

    def test_unknown_and_malformed_queries_invalid(self) -> None:
        loaded = cat.load_catalog(SIGNED_INPUTS)
        for query in ("PHC400AB95/8x9.0", "PHC800AB95/7x9.0", "PHC400AB95/7x10.70",
                      "PHC400AB95/7x", "abc", "PHC400AB95/07x9.0", ""):
            with self.subTest(query=query):
                selection = cat.select_pile(loaded, query)
                self.assertEqual(selection.status, cat.ST_INVALID)
                self.assertIsNone(selection.pile)
                self.assertTrue(selection.reason)
        self.assertEqual(cat.select_pile(loaded, 123).status, cat.ST_INVALID)  # type: ignore[arg-type]

    def test_duplicate_pile_key_all_rejected(self) -> None:
        data = _synthetic_inputs()
        data["piles"].append(copy.deepcopy(data["piles"][0]))
        loaded = cat.load_catalog(self.write_json("dup_piles.json", data))
        self.assertNotIn(SYN_A, loaded.piles)
        self.assertIn(SYN_A, loaded.rejected)
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_DUPLICATE)
        self.assertIn("禁止默认取第一行", loaded.rejected[SYN_A].reason)
        self.assertEqual(set(loaded.piles), {SYN_B, SYN_C})
        selection = cat.select_pile(loaded, SYN_A)
        self.assertEqual(selection.status, cat.ST_DUPLICATE)
        self.assertIsNone(selection.pile)
        ambiguous = cat.select_pile(loaded, "TST500AB100")
        self.assertEqual(ambiguous.status, cat.ST_AMBIGUOUS)
        self.assertEqual(ambiguous.candidates, (SYN_A, SYN_B))

    def test_duplicate_json_field_rejected(self) -> None:
        text = SIGNED_INPUTS.read_text(encoding="utf-8-sig")
        broken = text.replace('"bars": 7,', '"bars": 7,\n      "bars": 7,', 1)
        path = self.tmp / "dup_field.json"
        path.write_text(broken, encoding="utf-8")
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_INVALID)
        self.assertIn("重复字段 bars", str(ctx.exception))

    def test_material_missing_or_wrong_unit(self) -> None:
        data = _signed_template()
        data["material"]["fc"] = data["material"].pop("fc_mpa")
        path = self.write_json("missing_unit.json", data)
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_MISSING_UNIT)
        self.assertIn("fc", str(ctx.exception))
        self.assertIn("fc_mpa", str(ctx.exception))

        data = _signed_template()
        data["material"]["fc_kn"] = data["material"].pop("fc_mpa")
        path = self.write_json("wrong_unit.json", data)
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_UNIT_MISMATCH)
        self.assertIn("fc_mpa", str(ctx.exception))

    def test_pile_missing_unit_rejected_per_record(self) -> None:
        data = _synthetic_inputs()
        data["piles"][0]["d"] = data["piles"][0].pop("d_mm")
        loaded = cat.load_catalog(self.write_json("pile_no_unit.json", data))
        self.assertNotIn(SYN_A, loaded.piles)
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_MISSING_UNIT)
        self.assertIn("d_mm", loaded.rejected[SYN_A].reason)
        self.assertEqual(set(loaded.piles), {SYN_B, SYN_C})
        self.assertTrue(any(issue.status == cat.ST_MISSING_UNIT for issue in loaded.issues))

    def test_missing_release_basis_is_unverified(self) -> None:
        data = _signed_template()
        data["material"].pop("release_basis")
        path = self.write_json("no_basis.json", data)
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_UNVERIFIED)
        self.assertIn("禁止自动代入代理值", str(ctx.exception))

        data = _signed_template()
        data["material"]["ec_release_mpa"] = ""
        path = self.write_json("empty_basis.json", data)
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_UNVERIFIED)

    def test_key_field_mismatch_and_invalid_values_rejected(self) -> None:
        data = _synthetic_inputs()
        data["piles"][0]["bars"] = 5  # 键仍写 4x9.0，字段不一致
        loaded = cat.load_catalog(self.write_json("mismatch.json", data))
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_INVALID)
        self.assertIn("键与字段不一致", loaded.rejected[SYN_A].reason)
        self.assertIn("TST500AB100/5x9.0", loaded.rejected[SYN_A].reason)

        data = _synthetic_inputs()
        bad = data["piles"][0]
        bad["dp_mm"] = 120  # D−2t=300，不满足 D−2t<Dp<D
        loaded = cat.load_catalog(self.write_json("bad_geom.json", data))
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_INVALID)
        self.assertIn("几何域非法", loaded.rejected[SYN_A].reason)

        data = _synthetic_inputs()
        data["piles"][0]["bars"] = True
        loaded = cat.load_catalog(self.write_json("bool_bars.json", data))
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_INVALID)

        data = _synthetic_inputs()
        data["piles"][0]["diam_mm"] = 9.0  # 数值而非十进制字符串
        loaded = cat.load_catalog(self.write_json("num_diam.json", data))
        self.assertEqual(loaded.rejected[SYN_A].status, cat.ST_INVALID)
        self.assertIn("十进制字符串", loaded.rejected[SYN_A].reason)

    def test_json_nan_rejected(self) -> None:
        text = SIGNED_INPUTS.read_text(encoding="utf-8-sig")
        broken = text.replace('"d_mm": 400,', '"d_mm": NaN,', 1)
        path = self.tmp / "nan.json"
        path.write_text(broken, encoding="utf-8")
        with self.assertRaises(cat.CatalogError) as ctx:
            cat.load_catalog(path)
        self.assertEqual(ctx.exception.status, cat.ST_INVALID)
        self.assertIn("NaN", str(ctx.exception))

    def test_field_unit_helpers(self) -> None:
        self.assertEqual(cat.split_unit("bar_area_mm2"), ("bar_area", "mm²"))
        self.assertEqual(cat.split_unit("d_mm"), ("d", "mm"))
        self.assertEqual(cat.split_unit("shrinkage"), ("shrinkage", None))
        self.assertEqual(cat.classify_unknown_field("mr", cat.METRICS),
                         (cat.ST_MISSING_UNIT, "mr_knm"))
        self.assertEqual(cat.classify_unknown_field("mr_kn", cat.METRICS),
                         (cat.ST_UNIT_MISMATCH, "mr_knm"))
        self.assertEqual(cat.classify_unknown_field("foo", cat.METRICS),
                         (cat.ST_UNKNOWN_FIELD, ""))


class BatchTests(_TempDirCase):
    def test_signed_batch_all_match_exit_zero(self) -> None:
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A, KEY_B], SIGNED_REFERENCE)
        self.assertEqual(report.exit_code, 0)
        self.assertEqual([item.status for item in report.items], ["OK", "OK"])
        self.assertEqual([item.compare_status for item in report.items], ["MATCH", "MATCH"])
        self.assertEqual(report.summary["metric_status_counts"], {"MATCH": 18})
        self.assertTrue(report.summary["conservation"]["ok"])
        self.assertEqual(len(report.summary["item_groups"]), 2)
        self.assertEqual(len(report.summary["metric_groups"]), 18)
        self.assertTrue(all(row["count"] == 1 for row in report.summary["metric_groups"]))

    def test_synthetic_batch_groups_duplicates_and_conservation(self) -> None:
        inputs = self.write_json("syn.json", _synthetic_inputs())
        values = {SYN_A: _synth_values(1), SYN_B: _synth_values(2), SYN_C: _synth_values(3)}
        reference = _write_reference(
            self.tmp / "syn_ref.csv",
            {key: _display(vals) for key, vals in values.items()})
        report = batch.run_batch(
            inputs, [SYN_A, SYN_B, SYN_A, SYN_C], reference,
            solver=_stub_solver(values))
        self.assertEqual(report.exit_code, 0)
        self.assertEqual([item.seq for item in report.items], [1, 2, 3, 4])
        self.assertEqual(report.summary["metric_status_counts"], {"MATCH": 36})
        conservation = report.summary["conservation"]
        self.assertEqual(conservation["metric_cells_expected"], 36)
        self.assertEqual(conservation["metric_groups_total"], 36)
        self.assertTrue(conservation["ok"])
        item_groups = {(r["pile_type"], r["variant"], r["status"]): (r["count"], r["seqs"])
                       for r in report.summary["item_groups"]}
        self.assertEqual(item_groups[("TST500AB100", "4x9.0", "OK")], (2, [1, 3]))
        self.assertEqual(item_groups[("TST500AB100", "6x9.0", "OK")], (1, [2]))
        self.assertEqual(item_groups[("TST600B110", "8x10.7", "OK")], (1, [4]))
        metric_groups = {(r["pile_type"], r["variant"], r["metric"], r["status"]):
                         (r["count"], r["seqs"]) for r in report.summary["metric_groups"]}
        self.assertEqual(metric_groups[("TST500AB100", "4x9.0", "mr_knm", "MATCH")],
                         (2, [1, 3]))
        self.assertEqual(len(metric_groups), 3 * len(cat.METRICS))

    def test_ambiguous_and_invalid_requests_retained(self) -> None:
        report = batch.run_batch(
            SIGNED_INPUTS, [KEY_A, "PHC400AB95", "PHC400AB95/8x9.0"], SIGNED_REFERENCE)
        self.assertEqual(report.exit_code, 1)
        self.assertEqual([item.status for item in report.items],
                         ["OK", "AMBIGUOUS", "INVALID_INPUT"])
        self.assertEqual([item.stage for item in report.items], ["", "select", "select"])
        for name in cat.METRICS:
            self.assertEqual(report.items[1].metrics[name]["status"], "AMBIGUOUS")
            self.assertEqual(report.items[2].metrics[name]["status"], "INVALID_INPUT")
            self.assertIsNone(report.items[1].metrics[name]["computed"])
        self.assertEqual(report.summary["metric_status_counts"],
                         {"AMBIGUOUS": 9, "INVALID_INPUT": 9, "MATCH": 9})
        conservation = report.summary["conservation"]
        self.assertEqual(conservation["requests"], 3)
        self.assertEqual(conservation["metric_cells_expected"], 27)
        self.assertEqual(conservation["metric_groups_total"], 27)
        self.assertEqual((conservation["item_ok"], conservation["item_failed"]), (1, 2))
        self.assertTrue(conservation["ok"])

    def test_single_row_failure_keeps_others(self) -> None:
        inputs = self.write_json("syn_fail.json", _synthetic_inputs())
        values = {SYN_A: _synth_values(1), SYN_C: _synth_values(3)}
        failures = {SYN_B: ("NON_CONVERGED", "合成不收敛")}
        reference = _write_reference(
            self.tmp / "syn_fail_ref.csv",
            {key: _display(vals) for key, vals in values.items()})
        report = batch.run_batch(
            inputs, [SYN_A, SYN_B, SYN_C], reference,
            solver=_stub_solver(values, failures))
        self.assertEqual(report.exit_code, 1)
        self.assertEqual([item.status for item in report.items],
                         ["OK", "NON_CONVERGED", "OK"])
        failed = report.items[1]
        self.assertEqual(failed.stage, "solve")
        self.assertEqual(failed.reason, "合成不收敛")
        self.assertTrue(all(failed.metrics[name]["status"] == "NON_CONVERGED"
                            for name in cat.METRICS))
        self.assertEqual(report.summary["metric_status_counts"],
                         {"MATCH": 18, "NON_CONVERGED": 9})
        self.assertEqual(report.summary["item_status_counts"],
                         {"NON_CONVERGED": 1, "OK": 2})
        self.assertTrue(report.summary["conservation"]["ok"])

    def test_missing_reference_file_and_missing_row(self) -> None:
        absent = batch.run_batch(SIGNED_INPUTS, [KEY_A, KEY_B], self.tmp / "absent.csv")
        self.assertEqual(absent.exit_code, 1)
        self.assertEqual(absent.summary["metric_status_counts"], {"NO_REFERENCE": 18})
        for item in absent.items:
            self.assertEqual(item.status, "OK")
            self.assertEqual(item.compare_status, "NO_REFERENCE")
        self.assertTrue(absent.summary["conservation"]["ok"])

        values = {KEY_A: _synth_values(1), KEY_B: _synth_values(2)}
        partial = _write_reference(
            self.tmp / "partial.csv", {KEY_A: _display(values[KEY_A])})
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A, KEY_B], partial,
                                 solver=_stub_solver(values))
        self.assertEqual(report.exit_code, 1)
        self.assertEqual(report.items[0].compare_status, "MATCH")
        self.assertEqual(report.items[1].compare_status, "NO_REFERENCE")
        self.assertTrue(all(report.items[1].metrics[m]["status"] == "NO_REFERENCE"
                            for m in cat.METRICS))
        self.assertEqual(report.summary["metric_status_counts"],
                         {"MATCH": 9, "NO_REFERENCE": 9})

    def test_reference_missing_or_wrong_unit_column(self) -> None:
        values = {KEY_A: _synth_values(1)}
        missing_col = _write_reference(
            self.tmp / "missing_unit_ref.csv",
            {KEY_A: _display(values[KEY_A], rename={"mr_knm": "mr"})},
            header=["key", "pdf_page", "source_row", "sigma_pc_mpa", "mr",
                    "mcr1_knm", "mcr2_knm", "nt_kn", "ncr1_kn", "ncr2_kn",
                    "nr_side_hammer_kn", "nr_top_kn", "vr_kn", "lift_limit_m"])
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A], missing_col,
                                 solver=_stub_solver(values))
        self.assertEqual(report.exit_code, 1)
        item = report.items[0]
        self.assertEqual(item.metrics["mr_knm"]["status"], "MISSING_UNIT")
        self.assertIn("缺单位后缀", item.metrics["mr_knm"]["reason"])
        self.assertEqual(item.compare_status, "MISSING_UNIT")
        for name in cat.METRICS:
            if name != "mr_knm":
                self.assertEqual(item.metrics[name]["status"], "MATCH")
        self.assertEqual(report.summary["metric_status_counts"],
                         {"MATCH": 8, "MISSING_UNIT": 1})

        wrong_col = _write_reference(
            self.tmp / "wrong_unit_ref.csv",
            {KEY_A: _display(values[KEY_A], rename={"mr_knm": "mr_kn"})},
            header=["key", "pdf_page", "source_row", "sigma_pc_mpa", "mr_kn",
                    "mcr1_knm", "mcr2_knm", "nt_kn", "ncr1_kn", "ncr2_kn",
                    "nr_side_hammer_kn", "nr_top_kn", "vr_kn", "lift_limit_m"])
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A], wrong_col,
                                 solver=_stub_solver(values))
        self.assertEqual(report.items[0].metrics["mr_knm"]["status"], "UNIT_MISMATCH")
        self.assertEqual(report.items[0].compare_status, "UNIT_MISMATCH")
        self.assertEqual(report.exit_code, 1)

    def test_difference_is_reported_not_batch_failure(self) -> None:
        values = {KEY_A: _synth_values(1)}
        shown = _display(values[KEY_A])
        shown["mr_knm"] = str(Decimal(shown["mr_knm"]) + 10)
        reference = _write_reference(self.tmp / "diff_ref.csv", {KEY_A: shown})
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A], reference,
                                 solver=_stub_solver(values))
        item = report.items[0]
        self.assertEqual(item.metrics["mr_knm"]["status"], "DIFFERENCE")
        self.assertAlmostEqual(item.metrics["mr_knm"]["delta"], -10.0, places=9)
        self.assertEqual(item.compare_status, "DIFFERENCE")
        others = [item.metrics[m]["status"] for m in cat.METRICS if m != "mr_knm"]
        self.assertEqual(others, ["MATCH"] * 8)
        self.assertEqual(report.exit_code, 0)  # 比对已完成，差异是结果不是批次失败
        self.assertEqual(report.summary["metric_status_counts"],
                         {"DIFFERENCE": 1, "MATCH": 8})

    def test_solver_contract_violation_raises(self) -> None:
        inputs = self.write_json("syn_contract.json", _synthetic_inputs())
        bad_values = _synth_values(1)
        bad_values.pop("mr_knm")
        with self.assertRaises(ValueError) as ctx:
            batch.solve_batch(inputs, [SYN_A], solver=_stub_solver({SYN_A: bad_values}))
        self.assertIn("缺少指标 mr_knm", str(ctx.exception))

        with self.assertRaises(ValueError) as ctx:
            batch.solve_batch(inputs, [SYN_A], solver=lambda path, key: {
                "key": "WRONG", "status": "OK", "values": _synth_values(1)})
        self.assertIn("不一致", str(ctx.exception))

        nan_values = _synth_values(1)
        nan_values["mr_knm"] = float("nan")
        with self.assertRaises(ValueError) as ctx:
            batch.solve_batch(inputs, [SYN_A], solver=_stub_solver({SYN_A: nan_values}))
        self.assertIn("有限实数", str(ctx.exception))

        with self.assertRaises(TypeError):
            batch.solve_batch(inputs, [SYN_A], solver=lambda path, key: None)

    def test_input_loading_separated_from_reference_and_no_shared_state(self) -> None:
        inputs = self.write_json("syn_iso.json", _synthetic_inputs())
        values = {SYN_A: _synth_values(1)}
        solved = batch.solve_batch(inputs, [SYN_A, SYN_A], solver=_stub_solver(values))
        for item in solved:
            self.assertEqual(item.status, "OK")
            self.assertEqual(item.compare_status, "")
            self.assertTrue(all(item.metrics[m]["status"] == "PENDING" for m in cat.METRICS))
            self.assertIsNone(item.metrics["mr_knm"]["reference"])
        self.assertIsNot(solved[0].metrics, solved[1].metrics)
        self.assertIsNot(solved[0].metrics["mr_knm"], solved[1].metrics["mr_knm"])

        reference = _write_reference(
            self.tmp / "iso_ref.csv", {SYN_A: _display(values[SYN_A])})
        compared = batch.compare_batch(solved, reference)
        self.assertEqual(compared[0].compare_status, "MATCH")
        self.assertEqual(solved[0].metrics["mr_knm"]["status"], "PENDING")  # 原对象未被改写
        self.assertIsNot(compared[0].metrics, compared[1].metrics)
        self.assertIsNot(compared[0].metrics["mr_knm"], compared[1].metrics["mr_knm"])

    def test_load_failure_propagates_to_every_request(self) -> None:
        data = _signed_template()
        data["material"].pop("release_basis")
        inputs = self.write_json("unverified.json", data)
        report = batch.run_batch(inputs, [KEY_A, KEY_B], SIGNED_REFERENCE)
        self.assertEqual(report.exit_code, 1)
        for item in report.items:
            self.assertEqual(item.status, "UNVERIFIED")
            self.assertEqual(item.stage, "load")
            self.assertEqual(item.solve_status, "UNVERIFIED")
            self.assertTrue(all(item.metrics[m]["status"] == "UNVERIFIED"
                                for m in cat.METRICS))
        self.assertEqual(report.summary["metric_status_counts"], {"UNVERIFIED": 18})
        self.assertTrue(report.summary["conservation"]["ok"])

    def test_exit_code_helper_checks_completion_and_conservation(self) -> None:
        report = batch.run_batch(SIGNED_INPUTS, [KEY_A], SIGNED_REFERENCE)
        item = report.items[0]
        self.assertEqual(batch.batch_exit_code([item], {"ok": True}), 0)
        self.assertEqual(batch.batch_exit_code([item], {"ok": False}), 1)
        pending = dc_replace(item, metrics={
            m: {"computed": 1.0, "reference": None, "delta": None,
                "display_delta": None, "status": "PENDING", "reason": ""}
            for m in cat.METRICS})
        self.assertEqual(batch.batch_exit_code([pending], {"ok": True}), 1)


class CliTests(_TempDirCase):
    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = batch.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_success_failure_and_file_error(self) -> None:
        code, out, _ = self.run_cli([
            "--inputs", str(SIGNED_INPUTS), "--reference", str(SIGNED_REFERENCE),
            KEY_A, KEY_B])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["requests_total"], 2)
        self.assertTrue(data["conservation"]["ok"])
        self.assertEqual(len(data["items"]), 2)

        code, out, _ = self.run_cli([
            "--inputs", str(SIGNED_INPUTS), "--reference", str(SIGNED_REFERENCE),
            KEY_A, "PHC400AB95"])
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual([i["status"] for i in data["items"]], ["OK", "AMBIGUOUS"])

        code, out, _ = self.run_cli(["--inputs", str(SIGNED_INPUTS), KEY_A])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["metric_status_counts"], {"NO_REFERENCE": 9})

        code, out, err = self.run_cli([
            "--inputs", str(self.tmp / "absent.json"), KEY_A])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("文件错误", err)

    def test_cli_malformed_inputs_reports_failure(self) -> None:
        path = self.tmp / "bad.json"
        path.write_text("{not json", encoding="utf-8")
        code, out, _ = self.run_cli(["--inputs", str(path), KEY_A])
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data["items"][0]["status"], "INVALID_INPUT")
        self.assertEqual(data["items"][0]["stage"], "load")
        self.assertTrue(data["conservation"]["ok"])

    def test_cli_isolated_output_directory(self) -> None:
        out_dir = self.tmp / "out"
        code, out, _ = self.run_cli([
            "--inputs", str(SIGNED_INPUTS), "--reference", str(SIGNED_REFERENCE),
            "--out-dir", str(out_dir), KEY_A, KEY_B])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["exit_code"], 0)
        self.assertEqual(sorted(p.name for p in out_dir.iterdir()),
                         ["items.csv", "metric_groups.csv", "summary.json"])
        summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertTrue(summary["conservation"]["ok"])
        with (out_dir / "items.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["key"] for r in rows], [KEY_A, KEY_B])
        self.assertEqual([r["compare_status"] for r in rows], ["MATCH", "MATCH"])
        with (out_dir / "metric_groups.csv").open(encoding="utf-8", newline="") as handle:
            metric_rows = list(csv.DictReader(handle))
        self.assertEqual(sum(int(r["count"]) for r in metric_rows), 18)
        self.assertEqual(len(metric_rows), 18)


if __name__ == "__main__":
    unittest.main(verbosity=2)