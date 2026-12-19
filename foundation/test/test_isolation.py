"""B02 v2 黑盒隔离与防串值测试（PHC-G1.1）。

v2 按首审返修：
1. inputs.json 副本改为字节级复制（shutil.copyfile），避免 Windows 文本模式 LF→CRLF；
   注册 addClassCleanup 保证初始化异常时仍核对基准哈希并清理临时目录；
   默认路径从本文件逐级向上定位项目根下的 foundation/协作/签发/G1，保留 PHC_G1_DIR 优先。
2. 显示值舍入统一用 Decimal(str(value)).quantize(..., ROUND_HALF_UP)：88.5→89、5.125→5.13；
   只对临时参考值舍入，computed / delta 保持求解全精度。
3. 一致样本九项必须全部 MATCH；MR+10 后仅 mr_knm 为 DIFFERENCE，其余八项仍为 MATCH
   且 computed/reference/delta/status 与修改前逐项一致。
4. 每个测试独立临时目录，inputs.json 与 reference.csv 同目录，分别在无文件、合成一致、
   篡改、删除后求解并对比不可变快照；补查 AMBIGUOUS 的空 values 与非空 reason。

生产接口尚未实现（R2 由主审负责）。本文件把生产模块导入延迟到 _ProductionBase.setUpClass，
因此无生产模块时仍可独立运行辅助测试：

    python -m unittest -v test_isolation.TestCopyHelpers test_isolation.TestPathHelpers \
        test_isolation.TestDisplayHelpers

这些辅助测试只验证复制、路径定位与舍入助手，不验证求解或比较契约。
全部生产契约断言（TestSelectionAndSingle 等）在集成前不得标记为通过。
联调命令（正式集成后，项目根目录执行）：
    python -m unittest discover -s foundation/test -p "test_*.py" -v
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import math
import os
import re
import shutil
import tempfile
import unittest
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable
from unittest import mock

KEY_A = "PHC400AB95/7x10.7"
KEY_B = "PHC400AB95/10x9.0"
METHOD = "PHC-23G409-R1"

# reference.csv 表头（PHC-G1.1 签发）
REF_HEADER = [
    "key",
    "pdf_page",
    "source_row",
    "sigma_pc_mpa",
    "mr_knm",
    "mcr1_knm",
    "mcr2_knm",
    "vr_kn",
    "nt_kn",
    "ncr1_kn",
    "ncr2_kn",
    "nr_side_hammer_kn",
    "nr_top_kn",
    "lift_limit_m",
]

# 九项对照字段（vr_kn、lift_limit_m 仅存档，不参与比较）
COMPARABLE_FIELDS = (
    "sigma_pc_mpa",
    "mr_knm",
    "mcr1_knm",
    "mcr2_knm",
    "nt_kn",
    "ncr1_kn",
    "ncr2_kn",
    "nr_side_hammer_kn",
    "nr_top_kn",
)

# solve_one 的 values 至少包含的字段（九项对照 + 三个过程量）
REQUIRED_VALUE_KEYS = COMPARABLE_FIELDS + ("ap_mm2", "p0_mpa", "p0_compat_mpa")

ALLOWED_ITEM_STATUS = {"MATCH", "DIFFERENCE", "NO_REFERENCE", "UNCERTAIN"}

# G1 Q14 显示精度：σpc 保留两位小数，其余对照量取整数（四舍五入）
_QUANTUM_SIGMA_PC = Decimal("0.01")
_QUANTUM_INTEGER = Decimal("1")


# ---------------------------------------------------------------------------
# 辅助函数（无生产依赖，可直接单测）
# ---------------------------------------------------------------------------


def find_g1_dir(start: Path | str | None = None) -> Path:
    """定位签发 G1 目录（含 inputs.json）。

    优先级：环境变量 PHC_G1_DIR > 从 start（缺省为 __file__）逐级向上查找
    <项目根>/foundation/协作/签发/G1/inputs.json。回包目录（B02/、B02/v2/）与正式
    foundation/test/ 下均可定位到同一项目根；找不到时抛 FileNotFoundError。
    """
    env = os.environ.get("PHC_G1_DIR")
    if env:
        return Path(env)
    here = Path(start).resolve() if start is not None else Path(__file__).resolve()
    dirs = [here, *here.parents] if here.is_dir() else [*here.parents]
    for base in dirs:
        cand = base / "foundation" / "协作" / "签发" / "G1"
        if (cand / "inputs.json").is_file():
            return cand
    raise FileNotFoundError(
        "未定位到 foundation/协作/签发/G1/inputs.json；请设置环境变量 PHC_G1_DIR"
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_inputs_exact(src: Path, dst: Path) -> None:
    """字节级复制（shutil.copyfile），不做换行转换；源文件只读不修改。"""
    shutil.copyfile(src, dst)


def write_text_utf8(path: Path, text: str) -> None:
    """以 UTF-8 字节写入文本，不做换行转换（测试变体生成用）。"""
    path.write_bytes(text.encode("utf-8"))


def display_half_up(value: float, quantum: Decimal) -> Decimal:
    """按 G1 Q14 显示精度四舍五入（ROUND_HALF_UP），基于十进制字符串表示。"""
    return Decimal(str(float(value))).quantize(quantum, rounding=ROUND_HALF_UP)


def display_sigma_pc_mpa(value: float) -> str:
    """σpc 显示值：保留两位小数，四舍五入（如 5.125→5.13）。"""
    return format(display_half_up(value, _QUANTUM_SIGMA_PC), "f")


def display_integer(value: float) -> str:
    """其余对照量显示值：取整数，四舍五入（如 88.5→89）。"""
    return format(display_half_up(value, _QUANTUM_INTEGER), "f")


def display_reference_row(
    values: dict[str, Any],
    *,
    key: str = KEY_A,
    pdf_page: str = "24",
    source_row: str = "6",
    mr_offset: int = 0,
) -> list[str]:
    """由求解结果 values 的显示值构造参考 CSV 行（顺序严格按 REF_HEADER）。

    仅用于合成临时参考值；不改写 values，computed/delta 仍用求解全精度。
    mr_offset 在 MR 的显示值上加减整数（如 +10）。
    """
    mr_display = display_half_up(values["mr_knm"], _QUANTUM_INTEGER) + Decimal(mr_offset)
    return [
        key,
        pdf_page,
        source_row,
        display_sigma_pc_mpa(values["sigma_pc_mpa"]),
        format(mr_display, "f"),
        display_integer(values["mcr1_knm"]),
        display_integer(values["mcr2_knm"]),
        "0",  # vr_kn 仅存档，占位，不参与比较
        display_integer(values["nt_kn"]),
        display_integer(values["ncr1_kn"]),
        display_integer(values["ncr2_kn"]),
        display_integer(values["nr_side_hammer_kn"]),
        display_integer(values["nr_top_kn"]),
        "0.0",  # lift_limit_m 仅存档，占位，不参与比较
    ]


def write_reference_csv(path: Path, rows: list[list[Any]]) -> None:
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(REF_HEADER)
    w.writerows(rows)
    write_text_utf8(path, buf.getvalue())


def _items_by_field(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """兼容 items 为 {字段: {...}} 或 [{'field': 字段, ...}] 两种形态。"""
    items = report["items"]
    if isinstance(items, dict):
        return items
    if isinstance(items, list):
        out: dict[str, dict[str, Any]] = {}
        for it in items:
            self_field = it.get("field") if isinstance(it, dict) else None
            if not isinstance(self_field, str):
                raise AssertionError(f"items 列表项缺少 field 字段: {it!r}")
            out[self_field] = it
        return out
    raise AssertionError(f"未预期的 items 类型: {type(items).__name__}")


def load_production() -> SimpleNamespace:
    """延迟导入生产接口（只在 _ProductionBase 初始化时调用；不模拟、不替代）。"""
    from foundation.core.units import to_kn, to_knm, to_n, to_nmm
    from foundation.main.service import solve_many, solve_one
    from foundation.validation.compare import compare_one

    return SimpleNamespace(
        solve_one=solve_one,
        solve_many=solve_many,
        to_n=to_n,
        to_nmm=to_nmm,
        to_kn=to_kn,
        to_knm=to_knm,
        compare_one=compare_one,
    )


# ---------------------------------------------------------------------------
# 辅助测试（不依赖生产模块，可独立运行且必须实际通过）
# ---------------------------------------------------------------------------


class TestCopyHelpers(unittest.TestCase):
    """文件复制助手：LF / CRLF 字节级一致，不发生换行转换。"""

    def test_copy_lf_exact(self) -> None:
        with tempfile.TemporaryDirectory(prefix="phc_b02_copy_") as td:
            src = Path(td) / "src_lf.json"
            dst = Path(td) / "dst_lf.json"
            payload = b'{\n  "schema": "PHC-G1.1",\n  "n": 1\n}\n'
            self.assertNotIn(b"\r\n", payload)
            src.write_bytes(payload)
            copy_inputs_exact(src, dst)
            self.assertEqual(dst.read_bytes(), payload)
            self.assertEqual(dst.stat().st_size, len(payload))
            self.assertEqual(sha256_file(dst), sha256_file(src))
            self.assertEqual(src.read_bytes(), payload)  # 源文件未改

    def test_copy_crlf_exact(self) -> None:
        with tempfile.TemporaryDirectory(prefix="phc_b02_copy_") as td:
            src = Path(td) / "src_crlf.json"
            dst = Path(td) / "dst_crlf.json"
            payload = b'{\r\n  "schema": "PHC-G1.1",\r\n  "n": 1\r\n}\r\n'
            self.assertIn(b"\r\n", payload)
            src.write_bytes(payload)
            copy_inputs_exact(src, dst)
            self.assertEqual(dst.read_bytes(), payload)
            self.assertEqual(dst.stat().st_size, len(payload))
            self.assertEqual(sha256_file(dst), sha256_file(src))

    def test_copy_actual_inputs_byte_identical(self) -> None:
        # 对真实签发 inputs.json 做字节复制：副本与原文件大小及 SHA-256 必须一致（不受 LF/CRLF 影响）
        g1 = find_g1_dir()
        src = g1 / "inputs.json"
        with tempfile.TemporaryDirectory(prefix="phc_b02_copy_") as td:
            dst = Path(td) / "inputs.json"
            before = src.read_bytes()
            copy_inputs_exact(src, dst)
            after_bytes = dst.read_bytes()
            self.assertEqual(after_bytes, before)
            self.assertEqual(dst.stat().st_size, src.stat().st_size)
            self.assertEqual(sha256_file(dst), sha256_file(src))
            self.assertEqual(src.read_bytes(), before)  # 基准未被改写

    def test_text_write_helper_no_newline_translation(self) -> None:
        # 变体生成助手同样不做换行转换
        with tempfile.TemporaryDirectory(prefix="phc_b02_copy_") as td:
            p = Path(td) / "variant.json"
            text = '{"a": 1}\n{"b": 2}\n'
            write_text_utf8(p, text)
            self.assertEqual(p.read_bytes(), text.encode("utf-8"))
            self.assertNotIn(b"\r\n", p.read_bytes())


class TestPathHelpers(unittest.TestCase):
    """路径定位助手：环境变量优先；回包目录、v2 与正式目录均能从项目根定位。"""

    def test_env_override_has_priority(self) -> None:
        with tempfile.TemporaryDirectory(prefix="phc_b02_path_") as td:
            with mock.patch.dict(os.environ, {"PHC_G1_DIR": td}):
                self.assertEqual(find_g1_dir(), Path(td))
                self.assertEqual(find_g1_dir(__file__), Path(td))

    def test_default_resolves_from_file_location(self) -> None:
        with mock.patch.dict(os.environ, {"PHC_G1_DIR": ""}):
            found = find_g1_dir(__file__)
        # 必须落在某个 foundation/协作/签发/G1 且包含 inputs.json
        self.assertEqual(found.parts[-4:], ("foundation", "协作", "签发", "G1"))
        self.assertTrue((found / "inputs.json").is_file())
        self.assertTrue((found / "reference.csv").is_file())

    def test_default_resolves_from_reply_v2_and_formal_paths(self) -> None:
        with mock.patch.dict(os.environ, {"PHC_G1_DIR": ""}):
            expected = find_g1_dir(__file__)
            root = expected.parents[2]  # <项目根>/foundation/协作/签发/G1 → 上三级为 foundation
            project_root = expected.parents[3]
            # 模拟 v2、原回包 B02、正式 foundation/test 三处文件位置
            for fake in (
                project_root / "foundation" / "incoming" / "B02" / "v2" / "test_isolation.py",
                project_root / "foundation" / "incoming" / "B02" / "test_isolation.py",
                project_root / "foundation" / "test" / "test_isolation.py",
            ):
                with self.subTest(fake=str(fake)):
                    self.assertEqual(find_g1_dir(fake), expected)
            # 目录形式起点同样可定位
            self.assertEqual(find_g1_dir(expected.parents[3]), expected)

    def test_missing_marker_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory(prefix="phc_b02_path_") as td:
            with mock.patch.dict(os.environ, {"PHC_G1_DIR": ""}):
                with self.assertRaises(FileNotFoundError):
                    find_g1_dir(Path(td) / "no_marker.py")


class TestDisplayHelpers(unittest.TestCase):
    """舍入助手：Decimal ROUND_HALF_UP，只用于参考显示值。"""

    def test_integer_half_up(self) -> None:
        self.assertEqual(display_integer(88.5), "89")  # 内置 round(88.5)==88，不得使用
        self.assertEqual(display_integer(87.545732), "88")
        self.assertEqual(display_integer(2.5), "3")
        self.assertEqual(display_integer(69.5), "70")
        self.assertEqual(display_integer(2614.314026), "2614")
        self.assertEqual(display_integer(-2.5), "-3")
        self.assertNotEqual(display_integer(88.5), str(round(88.5)))

    def test_sigma_pc_two_decimals_half_up(self) -> None:
        self.assertEqual(display_sigma_pc_mpa(5.125), "5.13")
        self.assertEqual(display_sigma_pc_mpa(5.753637), "5.75")
        self.assertEqual(display_sigma_pc_mpa(5.835607), "5.84")
        self.assertEqual(display_sigma_pc_mpa(5.845), "5.85")
        self.assertEqual(display_sigma_pc_mpa(4.0), "4.00")

    def test_display_functions_do_not_mutate_input(self) -> None:
        values = {"sigma_pc_mpa": 5.125, "mr_knm": 88.5}
        snapshot = copy.deepcopy(values)
        display_reference_row(
            {
                "sigma_pc_mpa": 5.125,
                "mr_knm": 88.5,
                "mcr1_knm": 34.4,
                "mcr2_knm": 70.0,
                "nt_kn": 535.5,
                "ncr1_kn": 539.193129,
                "ncr2_kn": 830.641917,
                "nr_side_hammer_kn": 2287.524773,
                "nr_top_kn": 2614.314026,
            }
        )
        self.assertEqual(values, snapshot)

    def test_reference_row_layout_and_half_up(self) -> None:
        values = {
            "sigma_pc_mpa": 5.125,
            "mr_knm": 88.5,
            "mcr1_knm": 34.4,
            "mcr2_knm": 69.5,
            "nt_kn": 535.5,
            "ncr1_kn": 539.193129,
            "ncr2_kn": 830.641917,
            "nr_side_hammer_kn": 2287.524773,
            "nr_top_kn": 2614.314026,
        }
        row = display_reference_row(values)
        self.assertEqual(len(row), len(REF_HEADER))
        self.assertEqual(row[REF_HEADER.index("sigma_pc_mpa")], "5.13")
        self.assertEqual(row[REF_HEADER.index("mr_knm")], "89")
        self.assertEqual(row[REF_HEADER.index("mcr2_knm")], "70")
        self.assertEqual(row[REF_HEADER.index("nt_kn")], "536")
        self.assertEqual(row[REF_HEADER.index("ncr2_kn")], "831")
        # MR +10 在显示值上加 10
        row2 = display_reference_row(values, mr_offset=10)
        self.assertEqual(row2[REF_HEADER.index("mr_knm")], "99")
        for idx, name in enumerate(REF_HEADER):
            if name != "mr_knm":
                self.assertEqual(row2[idx], row[idx])
        # 999 与 88.5 在关键位不同，确保偏移未作用到别的列
        self.assertEqual(row[REF_HEADER.index("key")], KEY_A)


# ---------------------------------------------------------------------------
# 生产契约测试（延迟导入生产接口；集成前不可标记通过）
# ---------------------------------------------------------------------------


class _ProductionBase(unittest.TestCase):
    """公共夹具：生产接口延迟导入；每测试独立临时目录；基准哈希前后核对。"""

    prod: SimpleNamespace
    g1_dir: Path
    baseline_inputs_sha: str
    baseline_reference_sha: str | None

    @classmethod
    def setUpClass(cls) -> None:
        cls.prod = load_production()
        cls.g1_dir = find_g1_dir(__file__)
        inputs_file = cls.g1_dir / "inputs.json"
        if not inputs_file.is_file():
            raise FileNotFoundError(f"未找到 inputs.json：{inputs_file}；可设置 PHC_G1_DIR")
        cls.baseline_inputs_sha = sha256_file(inputs_file)
        ref_file = cls.g1_dir / "reference.csv"
        cls.baseline_reference_sha = sha256_file(ref_file) if ref_file.is_file() else None

        # 先注册清理/核对，即使后续初始化抛异常也会执行
        def _verify_and_cleanup() -> None:
            assert sha256_file(inputs_file) == cls.baseline_inputs_sha, "基准 inputs.json 被修改"
            if cls.baseline_reference_sha is None:
                assert not ref_file.exists(), "基准目录被新增 reference.csv"
            else:
                assert (
                    ref_file.is_file() and sha256_file(ref_file) == cls.baseline_reference_sha
                ), "基准 reference.csv 被修改"

        cls.addClassCleanup(_verify_and_cleanup)

    def _new_workdir(self) -> Path:
        """每个测试独立的临时目录，内置字节级复制的 inputs.json。"""
        td = tempfile.TemporaryDirectory(prefix="phc_b02_case_")
        self.addCleanup(td.cleanup)
        root = Path(td.name)
        copy_inputs_exact(self.g1_dir / "inputs.json", root / "inputs.json")
        if sha256_file(root / "inputs.json") != self.baseline_inputs_sha:
            raise AssertionError("临时副本 inputs.json 与基准哈希不一致")
        return root

    def setUp(self) -> None:
        self.work = self._new_workdir()
        self.inputs_copy = self.work / "inputs.json"

    def _base_data(self) -> dict[str, Any]:
        return json.loads(self.inputs_copy.read_bytes().decode("utf-8"))

    def _write_variant(
        self,
        name: str,
        mutate: Callable[[dict[str, Any]], None] | None = None,
        raw_transform: Callable[[str], str] | None = None,
    ) -> Path:
        """在临时目录生成 inputs.json 变体；不触碰基准。"""
        data = self._base_data()
        if mutate is not None:
            mutate(data)
        text = json.dumps(data, ensure_ascii=False, indent=2)
        if raw_transform is not None:
            text = raw_transform(text)
        path = self.work / f"{name}.json"
        write_text_utf8(path, text)
        return path

    def assert_invalid(self, result: dict[str, Any], label: str) -> None:
        self.assertIsInstance(result, dict, label)
        self.assertEqual(result.get("status"), "INVALID_INPUT", label)
        self.assertEqual(result.get("values"), {}, label)
        self.assertTrue(
            isinstance(result.get("reason"), str) and result["reason"].strip(),
            f"{label}: 失败时必须给出非空 reason",
        )


class TestSelectionAndSingle(_ProductionBase):
    """单次求解契约与两种配筋区分。"""

    def test_single_contract(self) -> None:
        a = self.prod.solve_one(self.inputs_copy, KEY_A)
        self.assertIsInstance(a, dict)
        for k in ("key", "status", "method", "values", "warnings"):
            self.assertIn(k, a)
        self.assertEqual(a["key"], KEY_A)
        self.assertEqual(a["status"], "OK")
        self.assertEqual(a["method"], METHOD)
        self.assertIsInstance(a["warnings"], list)
        self.assertTrue(all(isinstance(w, str) for w in a["warnings"]))
        self.assertIn("C45_PROXY", a["warnings"])
        self.assertIn("ATLAS_ONLY", a["warnings"])
        self.assertIsInstance(a["values"], dict)
        for k in REQUIRED_VALUE_KEYS:
            self.assertIn(k, a["values"], f"values 缺少 {k}")
            self.assertIsInstance(a["values"][k], (int, float))
            self.assertNotIsInstance(a["values"][k], bool)
            self.assertTrue(math.isfinite(a["values"][k]), f"{k} 非有限")
        # 不得包含参考值或 PASS 判定
        self.assertNotIn("reference", a)
        self.assertNotIn(a["status"], ("PASS", "FAIL", "MATCH"))

    def test_two_variants_ap_and_key(self) -> None:
        a = self.prod.solve_one(self.inputs_copy, KEY_A)
        b = self.prod.solve_one(self.inputs_copy, KEY_B)
        self.assertEqual(a["key"], KEY_A)
        self.assertEqual(b["key"], KEY_B)
        self.assertEqual(a["status"], "OK")
        self.assertEqual(b["status"], "OK")
        self.assertAlmostEqual(a["values"]["ap_mm2"], 630.0, delta=1e-9)
        self.assertAlmostEqual(b["values"]["ap_mm2"], 640.0, delta=1e-9)
        diff_fields = [k for k in COMPARABLE_FIELDS if a["values"][k] != b["values"][k]]
        self.assertTrue(diff_fields, "两种配筋的可比字段不应全部相同")
        self.assertAlmostEqual(
            a["values"]["nr_side_hammer_kn"],
            b["values"]["nr_side_hammer_kn"],
            delta=1e-9,
        )

    def test_a_b_a_single_isolation(self) -> None:
        a1 = self.prod.solve_one(self.inputs_copy, KEY_A)
        b1 = self.prod.solve_one(self.inputs_copy, KEY_B)
        a2 = self.prod.solve_one(self.inputs_copy, KEY_A)
        self.assertEqual(a1["values"], a2["values"])
        self.assertNotEqual(a1["values"], b1["values"])
        self.assertEqual(a1["warnings"], a2["warnings"])
        a1["values"]["ap_mm2"] = -1.0
        a1["warnings"].append("MUTATED")
        a3 = self.prod.solve_one(self.inputs_copy, KEY_A)
        self.assertAlmostEqual(a3["values"]["ap_mm2"], 630.0, delta=1e-9)
        self.assertNotIn("MUTATED", a3["warnings"])
        self.assertEqual(a3["values"], a2["values"])


class TestBatch(_ProductionBase):
    """批量接口与单次一致、顺序/重复保留、失败项不丢、容器不共享。"""

    def test_batch_order_duplicates_and_independent_containers(self) -> None:
        batch = self.prod.solve_many(self.inputs_copy, [KEY_A, KEY_B, KEY_A])
        self.assertIsInstance(batch, list)
        self.assertEqual(len(batch), 3)
        self.assertEqual([r["key"] for r in batch], [KEY_A, KEY_B, KEY_A])
        self.assertEqual(batch[0]["status"], "OK")
        self.assertEqual(batch[1]["status"], "OK")
        self.assertEqual(batch[2]["status"], "OK")
        self.assertEqual(batch[0]["values"], batch[2]["values"])
        self.assertNotEqual(batch[0]["values"], batch[1]["values"])
        self.assertIsNot(batch[0]["values"], batch[2]["values"])
        self.assertIsNot(batch[0]["warnings"], batch[2]["warnings"])
        batch[0]["values"]["ap_mm2"] = -1.0
        batch[0]["warnings"].append("MUTATED")
        self.assertAlmostEqual(batch[2]["values"]["ap_mm2"], 630.0, delta=1e-9)
        self.assertNotIn("MUTATED", batch[2]["warnings"])
        self.assertAlmostEqual(batch[1]["values"]["ap_mm2"], 640.0, delta=1e-9)

    def test_batch_equals_single(self) -> None:
        batch = self.prod.solve_many(self.inputs_copy, [KEY_A, KEY_B, KEY_A])
        single_a = self.prod.solve_one(self.inputs_copy, KEY_A)
        single_b = self.prod.solve_one(self.inputs_copy, KEY_B)
        self.assertEqual(batch[0], single_a)
        self.assertEqual(batch[1], single_b)
        self.assertEqual(batch[2], single_a)

    def test_batch_keeps_failure_in_order(self) -> None:
        unknown = "PHC400AB95/NOPE"
        batch = self.prod.solve_many(self.inputs_copy, [KEY_A, unknown, KEY_B])
        self.assertEqual([r["key"] for r in batch], [KEY_A, unknown, KEY_B])
        self.assertEqual(batch[0]["status"], "OK")
        self.assertEqual(batch[2]["status"], "OK")
        self.assertEqual(batch[1]["status"], "INVALID_INPUT")
        self.assertEqual(batch[1]["values"], {})
        self.assertTrue(
            isinstance(batch[1].get("reason"), str) and batch[1]["reason"].strip()
        )


class TestUnits(_ProductionBase):
    """单位换算：kN↔N、kN·m↔N·mm，保留负号与零，非法类型/非有限值按 B01 规则。"""

    def test_linear_factors(self) -> None:
        p = self.prod
        self.assertAlmostEqual(p.to_n(1.0), 1000.0, delta=1e-12)
        self.assertAlmostEqual(p.to_n(2.5), 2500.0, delta=2.5e-9)
        self.assertAlmostEqual(p.to_n(-2.5), -2500.0, delta=2.5e-9)
        self.assertEqual(p.to_n(0.0), 0.0)
        self.assertEqual(p.to_n(0), 0.0)

        self.assertAlmostEqual(p.to_nmm(1.0), 1.0e6, delta=1e-12)
        self.assertAlmostEqual(p.to_nmm(1.5), 1.5e6, delta=1.5e-9)
        self.assertAlmostEqual(p.to_nmm(-0.25), -250000.0, delta=1e-6)
        self.assertEqual(p.to_nmm(0.0), 0.0)

        self.assertAlmostEqual(p.to_kn(1000.0), 1.0, delta=1e-12)
        self.assertAlmostEqual(p.to_kn(-2500.0), -2.5, delta=1e-12)
        self.assertEqual(p.to_kn(0.0), 0.0)

        self.assertAlmostEqual(p.to_knm(1.0e6), 1.0, delta=1e-12)
        self.assertAlmostEqual(p.to_knm(-1.5e6), -1.5, delta=1e-12)
        self.assertEqual(p.to_knm(0.0), 0.0)

    def test_round_trip(self) -> None:
        p = self.prod
        for fwd, back in ((p.to_n, p.to_kn), (p.to_nmm, p.to_knm)):
            for x in (1.25, -3.75, 0.0, 12.5):
                self.assertAlmostEqual(back(fwd(x)), x, delta=abs(x) * 1e-12 + 1e-15)

    def test_type_and_non_finite(self) -> None:
        p = self.prod
        for fn in (p.to_n, p.to_nmm, p.to_kn, p.to_knm):
            for bad_type in (True, False, "1.0", None):
                with self.subTest(fn=fn.__name__, bad=bad_type):
                    with self.assertRaises(TypeError):
                        fn(bad_type)  # type: ignore[arg-type]
            for bad_value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(fn=fn.__name__, bad=bad_value):
                    with self.assertRaises(ValueError):
                        fn(bad_value)


class TestInvalidInputs(_ProductionBase):
    """非法输入返回 INVALID_INPUT：values={} 且有 reason。"""

    def test_unknown_key(self) -> None:
        r = self.prod.solve_one(self.inputs_copy, "PHC400AB95/NOPE")
        self.assert_invalid(r, "unknown key")

    def test_ambiguous_key_only_pile_model(self) -> None:
        # 只给型号不足以选桩：必须返回 AMBIGUOUS，values 为空，reason 非空
        r = self.prod.solve_one(self.inputs_copy, "PHC400AB95")
        self.assertEqual(r["status"], "AMBIGUOUS")
        self.assertNotEqual(r["status"], "OK")
        self.assertEqual(r.get("values"), {})
        self.assertTrue(
            isinstance(r.get("reason"), str) and r["reason"].strip(),
            "AMBIGUOUS 必须给出非空 reason",
        )

    def test_duplicate_library_key(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            d["piles"].append(copy.deepcopy(d["piles"][0]))

        p = self._write_variant("dup_key", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "duplicate key")

    def test_missing_required_field(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            del d["piles"][0]["t_mm"]

        p = self._write_variant("missing_field", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "missing field")

    def test_non_finite_number(self) -> None:
        def raw(text: str) -> str:
            new, n = re.subn(r'"dp_mm"\s*:\s*308(\.0)?', '"dp_mm": 1e999', text, count=1)
            if n != 1:
                raise AssertionError("未替换 dp_mm")
            return new

        p = self._write_variant("non_finite", raw_transform=raw)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "non-finite number")

    def test_string_as_dimension(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            d["piles"][0]["d_mm"] = "400"

        p = self._write_variant("string_dim", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "string dimension")

    def test_bar_area_mismatch_with_nominal(self) -> None:
        # 7×10.7 公称面积应为 90 mm²；改为 100 后与公称规格不符
        def mutate(d: dict[str, Any]) -> None:
            d["piles"][0]["bar_area_mm2"] = 100

        p = self._write_variant("area_mismatch", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "bar_area mismatch")

    def test_unknown_unit_field(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            d["piles"][0]["d_mm_unit"] = "cm"

        p = self._write_variant("unknown_unit_field", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "unknown unit field")

    def test_illegal_dimension(self) -> None:
        # D=400, t=250 → D ≤ 2t
        def mutate(d: dict[str, Any]) -> None:
            d["piles"][0]["t_mm"] = 250

        p = self._write_variant("illegal_dimension", mutate)
        self.assert_invalid(self.prod.solve_one(p, KEY_A), "illegal dimension")


class TestUnverifiedAndMissing(_ProductionBase):
    """缺放张参数返回 UNVERIFIED；输入文件缺失抛 FileNotFoundError。"""

    def test_missing_ec_release(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            del d["material"]["ec_release_mpa"]

        p = self._write_variant("missing_ec_release", mutate)
        for key in (KEY_A, KEY_B):
            r = self.prod.solve_one(p, key)
            self.assertEqual(r["status"], "UNVERIFIED", key)
            self.assertEqual(r["values"], {}, key)
            self.assertTrue(isinstance(r.get("reason"), str) and r["reason"].strip())

    def test_missing_release_basis(self) -> None:
        def mutate(d: dict[str, Any]) -> None:
            del d["material"]["release_basis"]

        p = self._write_variant("missing_release_basis", mutate)
        r = self.prod.solve_one(p, KEY_A)
        self.assertEqual(r["status"], "UNVERIFIED")
        self.assertEqual(r["values"], {})
        self.assertTrue(isinstance(r.get("reason"), str) and r["reason"].strip())

    def test_missing_input_file_raises(self) -> None:
        missing = self.work / "not_exists_inputs.json"
        with self.assertRaises(FileNotFoundError):
            self.prod.solve_one(missing, KEY_A)
        with self.assertRaises(FileNotFoundError):
            self.prod.solve_many(missing, [KEY_A])


class TestReferenceIsolation(_ProductionBase):
    """参考答案隔离：每测试独立目录，inputs.json 与 reference.csv 同目录。"""

    ABSURD_ROW = [
        KEY_A, "24", "6",
        "999.99", "99999", "99999", "99999", "0",
        "99999", "99999", "99999", "99999", "99999", "0.0",
    ]

    def test_reference_lifecycle_with_immutable_snapshot(self) -> None:
        p = self.prod
        inputs = self.inputs_copy
        ref_path = self.work / "reference.csv"
        self.assertFalse(ref_path.exists())

        # (0) 无参考文件：可求解；比较报告 NO_REFERENCE
        a0 = p.solve_one(inputs, KEY_A)
        self.assertEqual(a0["status"], "OK")
        snapshot = copy.deepcopy(a0)
        rep0 = p.compare_one(a0, ref_path)
        self.assertEqual(rep0["status"], "NO_REFERENCE")
        self.assertEqual(_items_by_field(rep0)["mr_knm"]["status"], "NO_REFERENCE")
        self.assertEqual(a0, snapshot)

        # (1) 同目录合成一致参考：九项全部 MATCH；computed 保持求解全精度
        write_reference_csv(ref_path, [display_reference_row(snapshot["values"])])
        rep1 = p.compare_one(a0, ref_path)
        self.assertEqual(rep1["key"], KEY_A)
        self.assertEqual(rep1["status"], "MATCH")
        items1 = _items_by_field(rep1)
        for field in COMPARABLE_FIELDS:
            self.assertIn(field, items1, f"items 缺少可比字段 {field}")
            self.assertEqual(items1[field]["status"], "MATCH", field)
            for k in ("computed", "reference", "delta", "status"):
                self.assertIn(k, items1[field], f"{field} 缺少 {k}")
        self.assertAlmostEqual(
            float(items1["mr_knm"]["computed"]),
            float(snapshot["values"]["mr_knm"]),
            delta=1e-12,
        )
        # 求解结果不变
        self.assertEqual(p.solve_one(inputs, KEY_A), snapshot)
        self.assertEqual(a0, snapshot)

        # (2) 同目录参考仅 MR +10：整体 DIFFERENCE；仅 mr_knm 为 DIFFERENCE，
        #     其余八项仍 MATCH 且 computed/reference/delta/status 与修改前逐项一致
        write_reference_csv(
            ref_path, [display_reference_row(snapshot["values"], mr_offset=10)]
        )
        rep2 = p.compare_one(a0, ref_path)
        self.assertEqual(rep2["status"], "DIFFERENCE")
        items2 = _items_by_field(rep2)
        self.assertEqual(items2["mr_knm"]["status"], "DIFFERENCE")
        for field in COMPARABLE_FIELDS:
            if field == "mr_knm":
                continue
            self.assertEqual(items2[field]["status"], "MATCH", field)
            for k in ("computed", "reference", "delta", "status"):
                self.assertEqual(items2[field][k], items1[field][k], f"{field}.{k}")
        # 全精度检查：computed 为求解全精度，reference 为显示值+10，delta=computed-reference
        computed_mr = float(items2["mr_knm"]["computed"])
        reference_mr = float(items2["mr_knm"]["reference"])
        expected_reference_mr = float(
            display_half_up(snapshot["values"]["mr_knm"], _QUANTUM_INTEGER) + 10
        )
        self.assertAlmostEqual(computed_mr, float(snapshot["values"]["mr_knm"]), delta=1e-12)
        self.assertAlmostEqual(reference_mr, expected_reference_mr, delta=1e-12)
        self.assertAlmostEqual(
            float(items2["mr_knm"]["delta"]), computed_mr - reference_mr, delta=1e-6
        )
        self.assertEqual(p.solve_one(inputs, KEY_A), snapshot)
        self.assertEqual(a0, snapshot)

        # (3) 同目录参考被篡改为荒谬值：求解结果不受影响
        write_reference_csv(ref_path, [self.ABSURD_ROW])
        self.assertEqual(p.solve_one(inputs, KEY_A), snapshot)
        a_tampered = p.solve_one(inputs, KEY_A)
        self.assertEqual(a_tampered, snapshot)
        rep_tampered = p.compare_one(a_tampered, ref_path)
        self.assertEqual(rep_tampered["status"], "DIFFERENCE")

        # (4) 删除同目录参考：仍可求解，结果与快照一致；比较报告 NO_REFERENCE
        ref_path.unlink()
        self.assertFalse(ref_path.exists())
        a_deleted = p.solve_one(inputs, KEY_A)
        self.assertEqual(a_deleted, snapshot)
        self.assertEqual(a_deleted["status"], "OK")
        rep4 = p.compare_one(a_deleted, ref_path)
        self.assertEqual(rep4["status"], "NO_REFERENCE")
        items4 = _items_by_field(rep4)
        for field in COMPARABLE_FIELDS:
            self.assertIn(field, items4)
            self.assertEqual(items4[field]["status"], "NO_REFERENCE", field)
        self.assertEqual(a0, snapshot)

    def test_sibling_reference_not_read_by_solver(self) -> None:
        # 干净目录先取求解快照，再在另一个含同目录篡改 reference.csv 的目录求解，结果必须一致
        clean = self._new_workdir()
        snapshot = self.prod.solve_one(clean / "inputs.json", KEY_A)
        self.assertEqual(snapshot["status"], "OK")

        dirty = self._new_workdir()
        write_reference_csv(dirty / "reference.csv", [self.ABSURD_ROW])
        polluted = self.prod.solve_one(dirty / "inputs.json", KEY_A)
        self.assertEqual(polluted, snapshot)

    def test_reference_missing_key_reports_no_reference(self) -> None:
        ref_path = self.work / "reference.csv"
        a = self.prod.solve_one(self.inputs_copy, KEY_A)
        write_reference_csv(ref_path, [display_reference_row(a["values"])])
        b = self.prod.solve_one(self.inputs_copy, KEY_B)
        report = self.prod.compare_one(b, ref_path)
        self.assertEqual(report["key"], KEY_B)
        self.assertEqual(report["status"], "NO_REFERENCE")
        items = _items_by_field(report)
        for field in COMPARABLE_FIELDS:
            self.assertIn(field, items)
            self.assertEqual(items[field]["status"], "NO_REFERENCE", field)

    def test_reference_not_affecting_other_variant(self) -> None:
        ref_path = self.work / "reference.csv"
        a = self.prod.solve_one(self.inputs_copy, KEY_A)
        b_before = self.prod.solve_one(self.inputs_copy, KEY_B)
        write_reference_csv(ref_path, [display_reference_row(a["values"])])
        self.prod.compare_one(a, ref_path)
        b_after = self.prod.solve_one(self.inputs_copy, KEY_B)
        self.assertEqual(b_before, b_after)

    def test_each_test_gets_distinct_temp_dir(self) -> None:
        other = self._new_workdir()
        self.assertNotEqual(other, self.work)
        self.assertEqual(sha256_file(other / "inputs.json"), self.baseline_inputs_sha)


if __name__ == "__main__":
    unittest.main()