# -*- coding: utf-8 -*-
"""C02 compare.py 独立测试。

数据来源：除 PHC-G2.1《点列协议》给定的合成 demo 点外，其余用例均为
本文件内构造的合成数据，不来自真实工程、图集曲线或程序输出。
运行（Python 3.12，项目根或本目录均可）：

    py -3.12 -m unittest test_compare -v
"""

from __future__ import annotations

import csv
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import compare as cmp  # noqa: E402


def P(series: str, branch: str, segment: str, seq: int,
      n: float, m: float, row: int | None = None,
      status: str = "OK", quality: str = "clear") -> cmp.Point:
    return cmp.Point(series, branch, segment, seq, n, m,
                     source_row=row if row is not None else seq + 1,
                     status=status, quality=quality)


def by_key(rows: list[dict], seq: str, segment: str = "C") -> dict:
    hit = [r for r in rows if r["ref_seq"] == str(seq)
           and r["segment"] == segment]
    assert len(hit) == 1, f"期望唯一行 seq={seq}/{segment}，实得 {len(hit)}"
    return hit[0]


class ProtocolDemoTest(unittest.TestCase):
    """PHC-G2.1 协议第 9～24 行给定的合成计算/参考点。"""

    def setUp(self) -> None:
        self.calc = [
            P("demo", "tension", "T", 1, -5, 0),
            P("demo", "tension", "T", 2, 0, 6),
            P("demo", "compression", "C", 1, 0, 6),
            P("demo", "compression", "C", 2, 4, 10),
            P("demo", "compression", "C", 3, 8, 7),
        ]
        self.ref = [
            P("demo", "tension", "T", 1, -5, 0),
            P("demo", "compression", "C", 1, 2, 7),
            P("demo", "compression", "C", 2, 4, 10),
            P("demo", "compression", "C", 3, 9, 6),
        ]
        self.rows = cmp.compare_groups(self.calc, self.ref)

    def test_interpolation_at_n2(self) -> None:
        # N=2 位于 (0,6)-(4,10)：M=8；计算-参考=+1，绝对1，相对1/7。
        r = by_key(self.rows, 1)  # 参考 C seq=1, N=2
        self.assertEqual(r["status"], cmp.ST_MATCHED)
        self.assertAlmostEqual(float(r["calc_m_knm"]), 8.0)
        self.assertAlmostEqual(float(r["signed_diff_knm"]), 1.0)
        self.assertAlmostEqual(float(r["abs_diff_knm"]), 1.0)
        self.assertAlmostEqual(float(r["rel_diff"]), 1.0 / 7.0, places=12)

    def test_peak_vertex_counted_once(self) -> None:
        # N=4 是峰值，被左右两段同时命中，M 相同，只计一次且为精确点。
        r = by_key(self.rows, 2)
        self.assertEqual(r["status"], cmp.ST_EXACT)
        self.assertAlmostEqual(float(r["calc_m_knm"]), 10.0)
        self.assertEqual(float(r["abs_diff_knm"]), 0.0)
        self.assertIn("只计一次", r["reason"])

    def test_out_of_range_not_extrapolated(self) -> None:
        # N=9 超过最大 N=8，禁止外推，保留为未匹配且无数值差。
        r = by_key(self.rows, 3)
        self.assertEqual(r["status"], cmp.ST_OUT_OF_RANGE)
        self.assertEqual(r["calc_m_knm"], "")
        self.assertEqual(r["signed_diff_knm"], "")

    def test_tension_endpoint(self) -> None:
        r = [x for x in self.rows if x["branch"] == "tension"][0]
        self.assertEqual(r["status"], cmp.ST_EXACT)
        self.assertEqual(float(r["calc_m_knm"]), 0.0)
        self.assertEqual(float(r["abs_diff_knm"]), 0.0)

    def test_keypoint_diffs(self) -> None:
        kp = cmp.keypoint_diffs(self.calc, self.ref)
        c_peak = [x for x in kp if x["point_type"] == "peak"
                  and x["segment"] == "C"][0]
        self.assertEqual(float(c_peak["n_diff_kn"]), 0.0)
        self.assertEqual(float(c_peak["m_diff_knm"]), 0.0)

        c_start = [x for x in kp if x["point_type"] == "endpoint_start"
                   and x["segment"] == "C"][0]
        # 计算首点 (0,6)，参考首点 (2,7)：N 差 -2，M 差 -1。
        self.assertAlmostEqual(float(c_start["n_diff_kn"]), -2.0)
        self.assertAlmostEqual(float(c_start["m_diff_knm"]), -1.0)

        c_end = [x for x in kp if x["point_type"] == "endpoint_end"
                 and x["segment"] == "C"][0]
        # 计算末点 (8,7)，参考末点 (9,6)：N 差 -1，M 差 +1。
        self.assertAlmostEqual(float(c_end["n_diff_kn"]), -1.0)
        self.assertAlmostEqual(float(c_end["m_diff_knm"]), 1.0)


class BranchAndEdgeTest(unittest.TestCase):

    def test_branches_not_mixed(self) -> None:
        # 拉、压在 N=0 都有 M=6，分组后各自匹配，不串值。
        calc = [P("s", "tension", "T", 1, -5, 0),
                P("s", "tension", "T", 2, 0, 6),
                P("s", "compression", "C", 1, 0, 6),
                P("s", "compression", "C", 2, 4, 10)]
        ref = [P("s", "tension", "T", 1, 0, 6),
               P("s", "compression", "C", 1, 0, 6)]
        rows = cmp.compare_groups(calc, ref)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["status"] == cmp.ST_EXACT for r in rows))

    def test_zero_reference_rel_blank(self) -> None:
        calc = [P("s", "C", "C", 1, 0, 6), P("s", "C", "C", 2, 4, 10)]
        ref = [P("s", "C", "C", 1, 0, 0)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(float(r["abs_diff_knm"]), 6.0)
        self.assertEqual(r["rel_diff"], "")
        self.assertIn("相对差留空", r["reason"])

    def test_signed_difference_negative(self) -> None:
        calc = [P("s", "C", "C", 1, 0, 0), P("s", "C", "C", 2, 4, 8)]
        ref = [P("s", "C", "C", 1, 2, 9)]  # 插值 4，calc-ref=-5
        r = cmp.compare_groups(calc, ref)[0]
        self.assertAlmostEqual(float(r["signed_diff_knm"]), -5.0)
        self.assertAlmostEqual(float(r["abs_diff_knm"]), 5.0)

    def test_no_extrapolation_negative_side(self) -> None:
        calc = [P("s", "T", "T", 1, -5, 0), P("s", "T", "T", 2, 0, 6)]
        ref = [P("s", "T", "T", 1, -10, 1)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_OUT_OF_RANGE)
        self.assertEqual(r["calc_m_knm"], "")

    def test_foldback_multiple_values_ambiguous(self) -> None:
        # N 非单调折返：N=2 同时落在上升段(0,0)-(4,8) 与回折段(4,8)-(2,6)，
        # 两个 M 候选不同，必须 AMBIGUOUS，不自动挑最接近的根。
        calc = [P("s", "C", "C", 1, 0, 0),
                P("s", "C", "C", 2, 4, 8),
                P("s", "C", "C", 3, 2, 6)]
        ref = [P("s", "C", "C", 1, 2, 5)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_AMBIGUOUS)
        self.assertEqual(r["calc_m_knm"], "")

    def test_vertical_segment_is_ambiguous(self) -> None:
        # 同 N 竖直段 (4,0)-(4,10) 为多值，不得借相邻斜线段自动选端点。
        calc = [P("s", "C", "C", 1, 4, 0),
                P("s", "C", "C", 2, 4, 10),
                P("s", "C", "C", 3, 8, 7)]
        ref = [P("s", "C", "C", 1, 4, 9)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_AMBIGUOUS)

    def test_missing_status_breaks_segment(self) -> None:
        # seq2 非 OK：seq1-seq2、seq2-seq3 均不得连接，N=2 不能跨缺口插值。
        calc = [P("s", "C", "C", 1, 0, 0),
                P("s", "C", "C", 2, 4, 99, status="FAIL"),
                P("s", "C", "C", 3, 8, 10)]
        ref = [P("s", "C", "C", 1, 2, 5)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_GAP)
        self.assertEqual(r["calc_m_knm"], "")

    def test_seq_gap_breaks_segment(self) -> None:
        # seq 不连续（中间缺 seq2），即使两端都 OK 也不跨断点连线。
        calc = [P("s", "C", "C", 1, 0, 0),
                P("s", "C", "C", 3, 8, 8)]
        ref = [P("s", "C", "C", 1, 4, 4)]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_GAP)

    def test_missing_reference_kept(self) -> None:
        calc = [P("s", "C", "C", 1, 0, 0), P("s", "C", "C", 2, 4, 8)]
        ref = [P("s", "C", "C", 1, 2, 4, quality="missing")]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_MISSING_REF)
        self.assertEqual(r["ref_quality"], "missing")
        self.assertEqual(r["calc_m_knm"], "")

    def test_uncertain_reference_still_compared(self) -> None:
        calc = [P("s", "C", "C", 1, 0, 0), P("s", "C", "C", 2, 4, 8)]
        ref = [P("s", "C", "C", 1, 2, 4, quality="uncertain")]
        r = cmp.compare_groups(calc, ref)[0]
        self.assertEqual(r["status"], cmp.ST_MATCHED)
        self.assertEqual(r["ref_quality"], "uncertain")
        self.assertEqual(float(r["abs_diff_knm"]), 0.0)

    def test_non_finite_input_reported(self) -> None:
        bad = cmp.Point("s", "C", "C", 1, math.nan, 4, source_row=2)
        ref = [P("s", "C", "C", 1, 2, 4)]
        rows = cmp.compare_groups([bad], ref)
        # 无可用线段 -> 参考 N=2 落入 BROKEN；非法计算点本身不导致崩溃。
        self.assertEqual(rows[0]["status"], cmp.ST_GAP)


class CsvAndCliTest(unittest.TestCase):

    def test_read_csv_bom_and_run_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cp = os.path.join(td, "calc.csv")
            rp = os.path.join(td, "ref.csv")
            out = os.path.join(td, "diffs.csv")
            kp = os.path.join(td, "kp.csv")
            with open(cp, "w", encoding="utf-8-sig", newline="") as f:
                f.write("series_id,branch,segment,seq,n_kn,m_knm,status\n")
                f.write("demo,C,C,1,0,6,OK\n")
                f.write("demo,C,C,2,4,10,OK\n")
            with open(rp, "w", encoding="utf-8", newline="") as f:
                f.write("series_id,branch,segment,seq,n_kn,m_knm,quality\n")
                f.write("demo,C,C,1,2,7,clear\n")
            rc = cmp.run(cp, rp, out, kp)
            self.assertEqual(rc, 0)
            with open(out, encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["calc_m_knm"], "8")
            self.assertTrue(os.path.getsize(kp) > 0)

    def test_missing_required_column_raises(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "bad.csv")
            with open(p, "w", encoding="utf-8") as f:
                f.write("series_id,branch\n")
            with self.assertRaises(ValueError):
                cmp.read_points(p, kind="calc")


def write_csv_file(path: str, header: list[str], rows: list[list[str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


CALC_HEADER = ["series_id", "branch", "segment", "seq", "n_kn", "m_knm", "status"]
REF_HEADER = ["series_id", "branch", "segment", "seq", "n_kn", "m_knm", "quality"]


class C02ReviewStrictInputTest(unittest.TestCase):
    """审核 C02-01：严格整数 seq、显式 status/quality、同组序号唯一。"""

    def _path(self, td: str, name: str) -> str:
        return os.path.join(td, name)

    def test_decimal_seq_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "1.9", "0", "4", "OK"],
            ])
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="calc")
            self.assertIn("seq", str(ctx.exception))

    def test_text_seq_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "x", "0", "4", "OK"],
            ])
            with self.assertRaises(ValueError):
                cmp.read_points(p, kind="calc")

    def test_duplicate_seq_same_group_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "1", "0", "4", "OK"],
                ["s", "C", "C", "1", "1", "5", "OK"],
            ])
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="calc")
            self.assertIn("重复", str(ctx.exception))

    def test_duplicate_seq_different_segment_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "1", "0", "4", "OK"],
                ["s", "T", "T", "1", "-5", "0", "OK"],
            ])
            pts = cmp.read_points(p, kind="calc")
            self.assertEqual(len(pts), 2)

    def test_empty_calc_status_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "1", "0", "4", ""],
            ])
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="calc")
            self.assertIn("status", str(ctx.exception))

    def test_missing_status_column_rejected_with_name(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(
                p,
                ["series_id", "branch", "segment", "seq", "n_kn", "m_knm"],
                [["s", "C", "C", "1", "0", "4"]],
            )
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="calc")
            self.assertIn("status", str(ctx.exception))

    def test_empty_ref_quality_rejected_not_upgraded(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "ref.csv")
            write_csv_file(p, REF_HEADER, [
                ["s", "C", "C", "1", "0", "4", ""],
            ])
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="ref")
            self.assertIn("quality", str(ctx.exception))

    def test_missing_quality_column_rejected_with_name(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "ref.csv")
            write_csv_file(
                p,
                ["series_id", "branch", "segment", "seq", "n_kn", "m_knm"],
                [["s", "C", "C", "1", "0", "4"]],
            )
            with self.assertRaises(ValueError) as ctx:
                cmp.read_points(p, kind="ref")
            self.assertIn("quality", str(ctx.exception))

    def test_valid_integer_and_gap_still_read(self) -> None:
        # 合法整数序号可解析；序号缺口不报错（由线段逻辑断开）。
        with tempfile.TemporaryDirectory() as td:
            p = self._path(td, "calc.csv")
            write_csv_file(p, CALC_HEADER, [
                ["s", "C", "C", "1", "0", "4", "OK"],
                ["s", "C", "C", "3", "2", "6", "OK"],
            ])
            pts = cmp.read_points(p, kind="calc")
            self.assertEqual([q.seq for q in pts], [1, 3])


class C02ReviewKeypointTest(unittest.TestCase):
    """审核 C02-02：缺测端点按原始 seq 定位，不移位；峰区缺测降级表述。"""

    def _line3_calc(self, status2: str = "OK", status3: str = "OK"):
        return [
            P("s", "compression", "C", 1, 0, 4, status="OK"),
            P("s", "compression", "C", 2, 1, 5, status=status2),
            P("s", "compression", "C", 3, 2, 6, status=status3),
        ]

    def _line3_ref(self, q1: str = "clear", q3: str = "clear"):
        return [
            P("s", "compression", "C", 1, 0, 4, quality=q1),
            P("s", "compression", "C", 2, 1, 5, quality="clear"),
            P("s", "compression", "C", 3, 2, 6, quality=q3),
        ]

    def _kp(self, kp, point_type):
        hit = [r for r in kp if r["point_type"] == point_type]
        self.assertEqual(len(hit), 1, point_type)
        return hit[0]

    def test_ref_missing_start_not_replaced_by_seq2(self) -> None:
        calc = self._line3_calc()
        ref = self._line3_ref(q1="missing")
        kp = cmp.keypoint_diffs(calc, ref)
        row = self._kp(kp, "endpoint_start")
        self.assertEqual(row["ref_seq"], "1")
        self.assertEqual(row["n_diff_kn"], "")
        self.assertEqual(row["m_diff_knm"], "")
        self.assertIn("missing", row["reason"])
        self.assertIn("不移位", row["reason"])
        # 绝不能输出 seq2 相对计算的差值（审核反例为 -1/-1）。
        self.assertNotEqual(row["ref_seq"], "2")

    def test_calc_invalid_start_not_replaced_by_seq2(self) -> None:
        calc = self._line3_calc(status2="OK")
        calc[0] = P("s", "compression", "C", 1, 0, 4, status="NON_CONVERGED")
        ref = self._line3_ref()
        kp = cmp.keypoint_diffs(calc, ref)
        row = self._kp(kp, "endpoint_start")
        self.assertEqual(row["calc_seq"], "1")
        self.assertEqual(row["n_diff_kn"], "")
        self.assertEqual(row["m_diff_knm"], "")
        self.assertIn("NON_CONVERGED", row["reason"])
        self.assertIn("不移位", row["reason"])

    def test_missing_end_sides_not_shifted(self) -> None:
        # 参考末点 missing。
        kp = cmp.keypoint_diffs(self._line3_calc(), self._line3_ref(q3="missing"))
        end_ref = self._kp(kp, "endpoint_end")
        self.assertEqual(end_ref["ref_seq"], "3")
        self.assertEqual(end_ref["n_diff_kn"], "")
        self.assertIn("missing", end_ref["reason"])

        # 计算末点失效。
        calc = self._line3_calc(status3="FAIL")
        kp2 = cmp.keypoint_diffs(calc, self._line3_ref())
        end_calc = self._kp(kp2, "endpoint_end")
        self.assertEqual(end_calc["calc_seq"], "3")
        self.assertEqual(end_calc["n_diff_kn"], "")
        self.assertIn("FAIL", end_calc["reason"])

    def test_incomplete_peak_only_visible_max_no_diff(self) -> None:
        # 首点失效，上升支可能存在未覆盖峰值：只能报可见最大，峰值差留空。
        calc = self._line3_calc()
        calc[0] = P("s", "compression", "C", 1, 0, 4, status="NON_CONVERGED")
        ref = self._line3_ref()
        kp = cmp.keypoint_diffs(calc, ref)
        peak = self._kp(kp, "peak")
        self.assertEqual(peak["calc_seq"], "3")  # 可见最大 M=6
        self.assertEqual(peak["n_diff_kn"], "")
        self.assertEqual(peak["m_diff_knm"], "")
        self.assertIn("可见点最大值", peak["reason"])
        self.assertIn("不能确定为全局峰值", peak["reason"])

    def test_uncertain_peak_source_kept_when_complete(self) -> None:
        calc = self._line3_calc()
        ref = [
            P("s", "compression", "C", 1, 0, 4, quality="clear"),
            P("s", "compression", "C", 2, 1, 5, quality="clear"),
            P("s", "compression", "C", 3, 2, 6, quality="uncertain"),
        ]
        kp = cmp.keypoint_diffs(calc, ref)
        peak = self._kp(kp, "peak")
        self.assertEqual(peak["m_diff_knm"], "0")
        self.assertIn("uncertain", peak["reason"])


class C02ReviewStrictDomainTest(unittest.TestCase):
    """审核 C02-03：闭区间外严格不外推；精确顶点用原值；反向段/共享顶点。"""

    def _seg(self, n1=0.0, m1=4.0, n2=1.0, m2=5.0):
        a = P("s", "C", "C", 1, n1, m1)
        b = P("s", "C", "C", 2, n2, m2)
        return [(a, b)]

    def test_tiny_negative_query_is_out_of_range(self) -> None:
        m, status, _ = cmp.interpolate_m(-1e-12, self._seg())
        self.assertIsNone(m)
        self.assertEqual(status, cmp.ST_OUT_OF_RANGE)

    def test_tiny_beyond_right_query_is_out_of_range(self) -> None:
        m, status, _ = cmp.interpolate_m(1.0 + 1e-12, self._seg())
        self.assertIsNone(m)
        self.assertEqual(status, cmp.ST_OUT_OF_RANGE)

    def test_exact_endpoints_use_raw_values(self) -> None:
        m0, st0, _ = cmp.interpolate_m(0.0, self._seg())
        self.assertEqual(st0, cmp.ST_EXACT)
        self.assertEqual(m0, 4.0)  # 不得是 3.999999999999

        m1, st1, _ = cmp.interpolate_m(1.0, self._seg())
        self.assertEqual(st1, cmp.ST_EXACT)
        self.assertEqual(m1, 5.0)

    def test_open_interval_interpolates(self) -> None:
        m, status, _ = cmp.interpolate_m(0.5, self._seg())
        self.assertEqual(status, cmp.ST_MATCHED)
        self.assertAlmostEqual(m, 4.5)

    def test_reversed_segment_strict_domain(self) -> None:
        seg = self._seg(n1=1.0, m1=5.0, n2=0.0, m2=4.0)  # N 递减
        self.assertEqual(cmp.interpolate_m(1.0 + 1e-12, seg)[1],
                         cmp.ST_OUT_OF_RANGE)
        self.assertEqual(cmp.interpolate_m(-1e-12, seg)[1],
                         cmp.ST_OUT_OF_RANGE)
        m, st, _ = cmp.interpolate_m(1.0, seg)
        self.assertEqual(st, cmp.ST_EXACT)
        self.assertEqual(m, 5.0)
        self.assertAlmostEqual(cmp.interpolate_m(0.5, seg)[0], 4.5)

    def test_shared_vertex_counted_once_with_raw_value(self) -> None:
        p1 = P("s", "C", "C", 1, 0, 4)
        p2 = P("s", "C", "C", 2, 1, 5)
        p3 = P("s", "C", "C", 3, 2, 6)
        segs = [(p1, p2), (p2, p3)]
        m, status, detail = cmp.interpolate_m(1.0, segs)
        self.assertEqual(status, cmp.ST_EXACT)
        self.assertEqual(m, 5.0)
        self.assertIn("只计一次", detail)


if __name__ == "__main__":
    unittest.main(verbosity=2)
