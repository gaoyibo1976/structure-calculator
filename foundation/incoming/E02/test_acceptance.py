# -*- coding: utf-8 -*-
"""E02 独立验收测试：PHC 管桩命令行候选发布版（develop abb25ba / E01 集成 5c39a0c）。

测试方式：只通过真实子进程调用 ``python -B -m foundation.main.cli`` 并读取 stdout、stderr、
退出码与导出文件；不导入、不修改被测生产代码，不重算承载力，不替主审下工程结论。

测试数据来源：
- ``foundation/data/inputs/full_phc.json``：G4 已签发的 69 键全库（随项目提供，非合成）；
- ``foundation/data/reference/full_phc.csv``：D01/D02 逐格核对后的 69 行九项表值（随项目提供，
  仅用于半格交叉核对，不进入求解）；
- 临时目录内的坏 JSON、缺 ``release_basis`` 副本、输出文件与桩库副本：测试合成或派生的数据，
  测试结束自动清理，不写入项目正式目录。

数值依据：
- R5 审核记录（2026-12-19）发布的示例原值：设计组合 N=800 kN 时容量 142.3350219958294 kN·m、
  ``二b`` 标准组合 ``mcr2`` 69.56876977912925 kN·m、``ncr2`` 830.6419166692415 kN；
- D01/D02 原表显示值（半格 0.5 kN 或 kN·m，σpc 两位小数半格 0.005 MPa）。

运行（项目根目录，Python 3.12）：
  python -B -m unittest discover -s foundation/incoming/E02 -p "test_acceptance.py" -v
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

_CLI_MODULE = "foundation.main.cli"
_TIMEOUT_S = 180.0

KEY = "PHC400AB95/7x10.7"
ALT_KEY = "PHC400AB95/10x9.0"
PILE_TYPE = "PHC400AB95"
SINGLE_CANDIDATE_TYPE = "PHC300A70"

PASS_LOADS: tuple[str, ...] = ("--design", "800", "100", "--standard", "-300", "60")

# R5 审核记录发布的三项示例原值（2026-12-19）。
R5_DESIGN_CAPACITY_AT_N800_KNM = 142.3350219958294
R5_MCR2_KNM = 69.56876977912925
R5_NCR2_KN = 830.6419166692415

# 原表显示精度半格（G4：kN、kN·m 半格 0.5；σpc 两位小数半格 0.005）。
HALF_GRID_KN = 0.5
HALF_GRID_SIGMA_MPA = 0.005
# 报告文本显示舍入带来的最大附加误差（力/弯矩 3 位小数，应力 4 位）。
DISPLAY_MARGIN_KN = 0.0006
DISPLAY_MARGIN_SIGMA_MPA = 0.0002

CURVE_COLUMNS: tuple[str, ...] = (
    "series_id", "branch", "segment", "seq", "status",
    "n_kn", "m_knm", "internal_knm", "eccentric_knm",
    "alpha", "alpha_t", "residual_n", "residual_nmm",
)
CHECK_FIELDS: tuple[str, ...] = (
    "n_kn", "m_knm", "internal_knm", "eccentric_knm",
    "alpha", "alpha_t", "residual_n", "residual_nmm",
)


def find_project_root(start: Path) -> Path:
    """从 start 向上查找含 foundation/data/inputs/full_phc.json 的项目根目录。"""
    for base in (start, *start.parents):
        if (base / "foundation" / "data" / "inputs" / "full_phc.json").is_file():
            return base
    raise RuntimeError("未找到项目根目录（缺少 foundation/data/inputs/full_phc.json）")


ROOT = find_project_root(Path(__file__).resolve().parent)
FULL_INPUTS = ROOT / "foundation" / "data" / "inputs" / "full_phc.json"
REFERENCE_CSV = ROOT / "foundation" / "data" / "reference" / "full_phc.csv"


def run_cli(*args: str, timeout_s: float = _TIMEOUT_S) -> subprocess.CompletedProcess[str]:
    """以真实子进程从项目根目录执行 CLI，按 UTF-8 读取输出（纯函数，无全局状态修改）。"""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run(
        [sys.executable, "-B", "-m", _CLI_MODULE, *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
        check=False,
    )


def gate_args(*, process: str = "hammer", environment: str = "二b") -> list[str]:
    """返回 check 的受支持工况门槛参数（一阶、未放大、不计压屈、充分传力桩身）。"""
    return [
        "--process", process,
        "--environment", environment,
        "--section-region", "pile_body",
        "--needs-buckling", "false",
        "--eta", "1.0",
        "--eta-source", "E02独立验收-未放大一阶组合",
        "--moment-basis", "first_order_untreated",
    ]


def load_reference_row(key: str) -> dict[str, float]:
    """读取 full_phc.csv 指定键的九项参考显示值（只读，不修改）。"""
    numeric_fields = (
        "sigma_pc_mpa", "mr_knm", "mcr1_knm", "mcr2_knm", "nt_kn",
        "ncr1_kn", "ncr2_kn", "nr_side_hammer_kn", "nr_top_kn",
    )
    with REFERENCE_CSV.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["key"] == key:
                result: dict[str, float] = {}
                for name in numeric_fields:
                    result[name] = float(row[name])
                return result
    raise AssertionError(f"参考表缺少桩键 {key}")


@dataclass(frozen=True)
class CheckReport:
    """check 文本报告的结构化摘要（仅解析已显示文本，不重算任何数值）。"""

    status: str
    conclusion: str
    checks: Mapping[str, str]
    blocks: Mapping[str, str]
    missing: tuple[str, ...]
    raw: str


_CHECK_LINE = re.compile(r"^  \d+\) (?P<id>[a-z_]+)｜状态 (?P<status>[A-Z_]+)｜")
_STATUS_LINE = re.compile(r"结果状态（status）：([A-Z_]+)")
_CONCLUSION_LINE = re.compile(r"综合结论（conclusion）：([A-Z_]+)")
_MISSING_BLOCK = re.compile(r"【四、缺失输入（missing）】\n  ([^\n]+)")


def parse_check_report(text: str) -> CheckReport:
    """把 check 报告文本解析成状态、结论、各子项状态、子项段落与 missing 列表。"""
    status_match = _STATUS_LINE.search(text)
    conclusion_match = _CONCLUSION_LINE.search(text)
    if status_match is None or conclusion_match is None:
        raise AssertionError("报告缺少 status 或 conclusion 行")
    statuses: dict[str, str] = {}
    lines_by_id: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = _CHECK_LINE.match(line)
        if match:
            current = match.group("id")
            statuses[current] = match.group("status")
            lines_by_id[current] = [line]
            continue
        if current is None:
            continue
        if not line.strip() or line.startswith("【") or not line.startswith(" "):
            current = None
            continue
        lines_by_id[current].append(line)
    missing_match = _MISSING_BLOCK.search(text)
    if missing_match is None:
        raise AssertionError("报告缺少缺失输入（missing）段")
    missing_text = missing_match.group(1).strip()
    if missing_text == "（无）":
        missing: tuple[str, ...] = ()
    else:
        missing = tuple(part.strip() for part in missing_text.split("、") if part.strip())
    return CheckReport(
        status=status_match.group(1),
        conclusion=conclusion_match.group(1),
        checks=statuses,
        blocks={key: "\n".join(value) for key, value in lines_by_id.items()},
        missing=missing,
        raw=text,
    )


def extract_field(text: str, field_name: str) -> str:
    """从文本中提取 ``field_name=值`` 的值（到分号或行尾），找不到即失败。"""
    match = re.search(rf"(?<![A-Za-z0-9_]){re.escape(field_name)}=([^\n；]+)", text)
    if match is None:
        raise AssertionError(f"未找到字段 {field_name}")
    return match.group(1).strip()


def extract_number(text: str, field_name: str) -> float:
    """提取带单位字段的数值部分，如 ``capacity_m_knm=142.335 kN·m`` -> 142.335。"""
    raw = extract_field(text, field_name)
    try:
        return float(raw.split()[0])
    except (IndexError, ValueError) as exc:
        raise AssertionError(f"字段 {field_name} 不是可解析数值：{raw!r}") from exc


def extract_diagnostics(text: str, name: str) -> dict[str, str]:
    """提取【三、诊断量】中指定诊断项的键值对。"""
    lines = text.splitlines()
    start_index: int | None = None
    for index, line in enumerate(lines):
        if line.startswith(f"  {name}｜"):
            start_index = index + 1
            break
    if start_index is None:
        raise AssertionError(f"未找到诊断项 {name}")
    result: dict[str, str] = {}
    for line in lines[start_index:]:
        if not line.startswith("     "):
            break
        key, separator, value = line.strip().partition("=")
        if separator:
            result[key] = value
    return result


class TempDirTestCase(unittest.TestCase):
    """为每个测试提供自动清理的临时目录（合成/派生数据只写这里）。"""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory(prefix="E02_accept_")
        self.addCleanup(self._temp.cleanup)
        self.temp_dir = Path(self._temp.name)


class TestHelpAndBasics(unittest.TestCase):
    def test_top_and_subcommand_help_exit_0(self) -> None:
        top = run_cli("--help")
        self.assertEqual(top.returncode, 0, top.stderr)
        for token in ("select", "check", "curve"):
            self.assertIn(token, top.stdout)
        for sub_command in ("select", "check", "curve"):
            proc = run_cli(sub_command, "--help")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("usage:", proc.stdout)
        for script in (run_cli("check", "--help").stdout, run_cli("curve", "--help").stdout):
            for process in ("hammer", "side_press", "top_press"):
                self.assertIn(process, script)
        check_help = run_cli("check", "--help").stdout
        for option in (
            "--process", "--environment", "--section-region", "--needs-buckling",
            "--eta", "--eta-source", "--moment-basis", "--design", "--standard",
            "--quasi-permanent", "--out", "--overwrite", "--inputs",
        ):
            self.assertIn(option, check_help)
        curve_help = run_cli("curve", "--help").stdout
        for option in ("--steps", "--out", "--format", "--overwrite", "--inputs"):
            self.assertIn(option, curve_help)

    def test_no_arguments_is_usage_error_exit_2(self) -> None:
        proc = run_cli()
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertIn("keys", proc.stderr)


class TestSelectAcceptance(unittest.TestCase):
    def test_select_complete_key_ok(self) -> None:
        proc = run_cli("select", KEY)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertIn("有效配筋键：69    被拒绝键：0", out)
        self.assertIn(f"查询 {KEY} -> 状态 OK", out)
        self.assertIn("外径 D=400 mm，壁厚 t=95 mm，纵筋重心圆直径 Dp=308 mm", out)
        self.assertIn("配筋 7×10.7（单根公称面积 90 mm²），普通纵筋 as=0 mm²", out)

    def test_select_pile_type_is_ambiguous_with_two_same_type_candidates(self) -> None:
        proc = run_cli("select", PILE_TYPE)
        self.assertEqual(proc.returncode, 1)
        out = proc.stdout
        self.assertIn(f"查询 {PILE_TYPE} -> 状态 AMBIGUOUS", out)
        self.assertIn("候选（2 项，未默认选择）", out)
        self.assertIn(f"{KEY}｜", out)
        self.assertIn(f"{ALT_KEY}｜", out)
        self.assertNotIn("PHC300A70", out)

    def test_select_single_candidate_type_still_ambiguous(self) -> None:
        """仅桩型查询即使只有一个候选也不自动选中（E01 已接受口径）。"""
        proc = run_cli("select", SINGLE_CANDIDATE_TYPE)
        self.assertEqual(proc.returncode, 1)
        self.assertIn(f"查询 {SINGLE_CANDIDATE_TYPE} -> 状态 AMBIGUOUS", proc.stdout)
        self.assertIn("候选（1 项，未默认选择）", proc.stdout)
        self.assertIn("PHC300A70/6x7.1｜", proc.stdout)

    def test_select_unknown_key_is_invalid_input_exit_1(self) -> None:
        for bad_key in ("PHC999", "PHC400AB95/99x9.9"):
            proc = run_cli("select", bad_key)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(f"查询 {bad_key} -> 状态 INVALID_INPUT", proc.stdout)
            self.assertIn("说明：", proc.stdout)

    def test_select_without_query_lists_all_69_keys(self) -> None:
        proc = run_cli("select")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("全部配筋键列表（69 项，含被拒绝项）", proc.stdout)
        self.assertEqual(proc.stdout.count("状态 OK\n    配筋与几何："), 69)

    def test_select_json_output(self) -> None:
        proc = run_cli("select", "--json", PILE_TYPE)
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertEqual(len(payload), 1)
        item = payload[0]
        self.assertEqual(item["query"], PILE_TYPE)
        self.assertEqual(item["status"], "AMBIGUOUS")
        self.assertEqual([candidate["key"] for candidate in item["candidates"]], [KEY, ALT_KEY])
        self.assertEqual(item["candidates"][0]["pile"]["bars"], 7)
        full = run_cli("select", KEY, "--json")
        self.assertEqual(full.returncode, 0, full.stderr)
        full_item = json.loads(full.stdout)[0]
        self.assertEqual(full_item["status"], "OK")
        self.assertEqual(full_item["key"], KEY)

    def test_select_missing_inputs_file_exit_2(self) -> None:
        proc = run_cli("select", KEY, "--inputs", str(Path(tempfile.gettempdir()) / "E02_无此文件.json"))
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertIn("文件错误", proc.stderr)


class TestCheckNormalAcceptance(unittest.TestCase):
    def test_pass_example_exit_0_and_reported_values(self) -> None:
        proc = run_cli("check", KEY, *gate_args(), *PASS_LOADS)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "PASS")
        self.assertEqual(
            dict(report.checks),
            {"design_bearing": "PASS", "service_bending": "PASS", "service_axial_tension": "PASS"},
        )
        self.assertEqual(report.missing, ())
        self.assertIn("environment=二b", proc.stdout)
        self.assertIn("section_region=pile_body；needs_buckling=false；eta=1.0", proc.stdout)
        self.assertIn("moment_basis=first_order_untreated", proc.stdout)
        self.assertIn("设计组合（design 输入）：N=800.000 kN，M=100.000 kN·m", proc.stdout)
        self.assertIn("标准组合（standard 输入）：N=-300.000 kN，M=60.000 kN·m", proc.stdout)
        self.assertIn("准永久组合（quasi_permanent 输入）：未提供", proc.stdout)

        design = report.blocks["design_bearing"]
        self.assertIn("条款：23G409 7.6 / G1 Q12", design)
        self.assertEqual(extract_number(design, "demand_m_abs_knm"), 100.0)
        self.assertEqual(extract_number(design, "capacity_m_knm"), 142.335)
        self.assertEqual(extract_number(design, "margin_knm"), 42.335)
        self.assertEqual(extract_number(design, "lower_kn"), -535.5)
        self.assertEqual(extract_number(design, "upper_kn"), 2287.525)
        self.assertIn("upper_control=AXIAL_CAP", design)

        bending = report.blocks["service_bending"]
        self.assertIn("条款：23G409 7.7", bending)
        self.assertEqual(extract_field(bending, "control_level"), "2")
        self.assertEqual(extract_field(bending, "environment"), "二b")
        self.assertEqual(extract_number(bending, "capacity_mcr_knm"), 69.569)
        self.assertEqual(extract_number(bending, "margin_knm"), 9.569)

        axial = report.blocks["service_axial_tension"]
        self.assertIn("条款：23G409 7.8", axial)
        self.assertEqual(extract_number(axial, "demand_tension_kn"), 300.0)
        self.assertEqual(extract_number(axial, "capacity_ncr_kn"), 830.642)
        self.assertEqual(extract_number(axial, "margin_kn"), 530.642)

        diagnostic = extract_diagnostics(proc.stdout, "standard_eccentric_stress")
        self.assertEqual(diagnostic["tension_positive_mpa"], "True")
        self.assertEqual(diagnostic["edge_plus_m_mpa"], "13.2598 MPa")
        self.assertEqual(diagnostic["edge_minus_m_mpa"], "-6.8573 MPa")
        self.assertEqual(diagnostic["max_edge_load_tension_mpa"], "13.2598 MPa")
        self.assertEqual(diagnostic["after_sigma_pc_mpa"], "7.5061 MPa")
        self.assertEqual(diagnostic["control_edge"], "+M_edge")
        self.assertEqual(diagnostic["axial_tension_demand_kn"], "300.000 kN")
        for warning in ("ATLAS_ONLY", "G4_LIMITED_CANDIDATE", "NOT_DESIGN_APPROVAL"):
            self.assertIn(warning, proc.stdout)

    def test_reported_capacities_match_reference_table_within_half_grid(self) -> None:
        reference = load_reference_row(KEY)
        proc = run_cli("check", KEY, *gate_args(), *PASS_LOADS)
        report = parse_check_report(proc.stdout)
        design = report.blocks["design_bearing"]
        bending = report.blocks["service_bending"]
        axial = report.blocks["service_axial_tension"]

        self.assertLessEqual(
            abs(extract_number(bending, "capacity_mcr_knm") - reference["mcr2_knm"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        self.assertLessEqual(
            abs(extract_number(axial, "capacity_ncr_kn") - reference["ncr2_kn"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        self.assertLessEqual(
            abs(abs(extract_number(design, "lower_kn")) - reference["nt_kn"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        self.assertLessEqual(
            abs(extract_number(design, "upper_kn") - reference["nr_side_hammer_kn"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        # Q17 诊断：扣减的 sigma_pc = 最大边拉应力 - 扣减后值，应与原表 σpc 同精度一致。
        diagnostic = extract_diagnostics(proc.stdout, "standard_eccentric_stress")
        edge_plus = float(diagnostic["edge_plus_m_mpa"].split()[0])
        after_pc = float(diagnostic["after_sigma_pc_mpa"].split()[0])
        self.assertLessEqual(
            abs((edge_plus - after_pc) - reference["sigma_pc_mpa"]),
            HALF_GRID_SIGMA_MPA + DISPLAY_MARGIN_SIGMA_MPA,
        )

    def test_negative_moments_use_absolute_value(self) -> None:
        positive = run_cli("check", KEY, *gate_args(), "--design", "800", "100", "--standard", "-300", "60")
        negative = run_cli("check", KEY, *gate_args(), "--design", "800", "-100", "--standard", "-300", "-60")
        self.assertEqual(positive.returncode, 0, positive.stderr)
        self.assertEqual(negative.returncode, 0, negative.stderr)
        self.assertEqual(parse_check_report(positive.stdout).conclusion, "PASS")
        report = parse_check_report(negative.stdout)
        self.assertEqual(report.conclusion, "PASS")
        self.assertIn("m_knm=-100.000 kN·m", report.blocks["design_bearing"])
        self.assertEqual(extract_number(report.blocks["design_bearing"], "demand_m_abs_knm"), 100.0)
        self.assertEqual(extract_number(report.blocks["design_bearing"], "capacity_m_knm"), 142.335)
        self.assertEqual(extract_number(report.blocks["design_bearing"], "margin_knm"), 42.335)
        self.assertEqual(extract_number(report.blocks["service_bending"], "demand_m_abs_knm"), 60.0)
        self.assertEqual(extract_number(report.blocks["service_bending"], "capacity_mcr_knm"), 69.569)

    def test_missing_standard_or_design_is_undetermined(self) -> None:
        design_only = run_cli("check", KEY, *gate_args(), "--design", "800", "100")
        self.assertEqual(design_only.returncode, 1)
        report = parse_check_report(design_only.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks["design_bearing"], "PASS")
        self.assertEqual(report.checks["service_standard"], "UNVERIFIED")
        self.assertIn("缺少标准组合", report.blocks["service_standard"])
        self.assertEqual(report.missing, ("standard",))

        standard_only = run_cli("check", KEY, *gate_args(), "--standard", "-300", "60")
        self.assertEqual(standard_only.returncode, 1)
        report = parse_check_report(standard_only.stdout)
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks["design_bearing"], "UNVERIFIED")
        self.assertIn("缺少设计组合", report.blocks["design_bearing"])
        self.assertEqual(report.checks["service_bending"], "PASS")
        self.assertEqual(report.missing, ("design",))

    def test_missing_gates_are_not_silently_defaulted(self) -> None:
        proc = run_cli(
            "check", KEY, "--process", "hammer", "--environment", "二b",
            "--design", "800", "100", "--standard", "-300", "60",
        )
        self.assertEqual(proc.returncode, 1)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks["design_bearing"], "UNVERIFIED")
        self.assertEqual(
            report.missing,
            ("eta", "eta_source", "moment_basis", "needs_buckling", "section_region"),
        )
        design_block = report.blocks["design_bearing"]
        for text in ("缺少 section_region", "缺少 needs_buckling", "缺少 eta",
                     "缺少 eta_source", "缺少 moment_basis"):
            self.assertIn(text, design_block)
        self.assertEqual(report.checks["service_bending"], "PASS")
        self.assertEqual(report.checks["service_axial_tension"], "PASS")

    def test_environment_first_grade_uses_mcr1_ncr1_and_fails(self) -> None:
        reference = load_reference_row(KEY)
        proc = run_cli("check", KEY, *gate_args(environment="三类"), *PASS_LOADS)
        self.assertEqual(proc.returncode, 1)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "FAIL")
        self.assertEqual(report.checks["design_bearing"], "PASS")
        self.assertEqual(report.checks["service_bending"], "FAIL")
        self.assertEqual(report.checks["service_axial_tension"], "PASS")
        bending = report.blocks["service_bending"]
        self.assertEqual(extract_field(bending, "control_level"), "1")
        self.assertEqual(extract_field(bending, "environment"), "三类")
        self.assertEqual(extract_number(bending, "capacity_mcr_knm"), 34.321)
        self.assertEqual(extract_number(bending, "margin_knm"), -25.679)
        self.assertLessEqual(
            abs(extract_number(bending, "capacity_mcr_knm") - reference["mcr1_knm"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        axial = report.blocks["service_axial_tension"]
        self.assertEqual(extract_number(axial, "capacity_ncr_kn"), 539.193)
        self.assertLessEqual(
            abs(extract_number(axial, "capacity_ncr_kn") - reference["ncr1_kn"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )
        # 三a 同样按一级；标准组合 M=50 超过 mcr1 -> FAIL。
        proc_3a = run_cli(
            "check", KEY, *gate_args(environment="三a"),
            "--design", "800", "100", "--standard", "-300", "50",
        )
        self.assertEqual(proc_3a.returncode, 1)
        report_3a = parse_check_report(proc_3a.stdout)
        self.assertEqual(report_3a.conclusion, "FAIL")
        self.assertEqual(report_3a.checks["service_bending"], "FAIL")

    def test_environment_two_a_never_outputs_pass(self) -> None:
        reference = load_reference_row(KEY)
        proc = run_cli("check", KEY, *gate_args(environment="二a"), *PASS_LOADS)
        self.assertEqual(proc.returncode, 1)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks["design_bearing"], "PASS")
        self.assertEqual(report.checks["service_bending"], "PASS")
        self.assertEqual(report.checks["service_axial_tension"], "PASS")
        self.assertEqual(report.checks["quasi_permanent_tensile_stress"], "UNVERIFIED")
        self.assertEqual(report.checks["general_crack_width"], "UNVERIFIED")
        self.assertIn("尚未实现", report.blocks["quasi_permanent_tensile_stress"])
        self.assertEqual(report.missing, ("quasi_permanent",))
        self.assertEqual(report.checks["service_bending"], "PASS")

        with_quasi = run_cli(
            "check", KEY, *gate_args(environment="二a"), *PASS_LOADS,
            "--quasi-permanent", "-200", "40",
        )
        self.assertEqual(with_quasi.returncode, 1)
        report_with = parse_check_report(with_quasi.stdout)
        self.assertEqual(report_with.conclusion, "UNDETERMINED")
        self.assertEqual(report_with.missing, ())
        quasi_diag = extract_diagnostics(with_quasi.stdout, "quasi_permanent_eccentric_stress")
        self.assertEqual(quasi_diag["axial_tension_demand_kn"], "200.000 kN")

        # “二类”未细分：两项图集抗裂均 UNVERIFIED，不猜控制等级。
        ambiguous_env = run_cli("check", KEY, *gate_args(environment="二类"), *PASS_LOADS)
        self.assertEqual(ambiguous_env.returncode, 1)
        report_amb = parse_check_report(ambiguous_env.stdout)
        self.assertEqual(report_amb.conclusion, "UNDETERMINED")
        self.assertEqual(report_amb.checks["service_bending"], "UNVERIFIED")
        self.assertEqual(report_amb.checks["service_axial_tension"], "UNVERIFIED")
        self.assertIn("未覆盖或未细分", report_amb.blocks["service_bending"])
        self.assertLessEqual(
            abs(extract_number(report.blocks["service_bending"], "capacity_mcr_knm") - reference["mcr2_knm"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )


class TestCheckCriticalAndOverLimit(unittest.TestCase):
    def test_design_bending_exact_capacity_boundary(self) -> None:
        capacity = R5_DESIGN_CAPACITY_AT_N800_KNM
        at_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", repr(capacity), "--standard", "-300", "60",
        )
        self.assertEqual(at_limit.returncode, 0, at_limit.stderr)
        self.assertEqual(parse_check_report(at_limit.stdout).conclusion, "PASS")

        over_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", repr(capacity + 1e-6), "--standard", "-300", "60",
        )
        self.assertEqual(over_limit.returncode, 1)
        report = parse_check_report(over_limit.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "FAIL")
        self.assertEqual(report.checks["design_bearing"], "FAIL")
        self.assertEqual(report.checks["service_bending"], "PASS")

        neg_at = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", repr(-capacity), "--standard", "-300", "60",
        )
        self.assertEqual(neg_at.returncode, 0, neg_at.stderr)
        self.assertEqual(parse_check_report(neg_at.stdout).conclusion, "PASS")
        neg_over = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", repr(-capacity - 1e-6), "--standard", "-300", "60",
        )
        self.assertEqual(neg_over.returncode, 1)
        self.assertEqual(parse_check_report(neg_over.stdout).conclusion, "FAIL")

    def test_service_bending_exact_mcr2_boundary(self) -> None:
        at_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", "100", "--standard", "-300", repr(R5_MCR2_KNM),
        )
        self.assertEqual(at_limit.returncode, 0, at_limit.stderr)
        self.assertEqual(parse_check_report(at_limit.stdout).conclusion, "PASS")
        over_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", "100", "--standard", "-300", repr(R5_MCR2_KNM + 1e-6),
        )
        self.assertEqual(over_limit.returncode, 1)
        report = parse_check_report(over_limit.stdout)
        self.assertEqual(report.conclusion, "FAIL")
        self.assertEqual(report.checks["service_bending"], "FAIL")
        self.assertEqual(report.checks["design_bearing"], "PASS")
        self.assertEqual(report.checks["service_axial_tension"], "PASS")

    def test_service_axial_tension_exact_ncr2_boundary(self) -> None:
        at_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", "100", "--standard", repr(-R5_NCR2_KN), "60",
        )
        self.assertEqual(at_limit.returncode, 0, at_limit.stderr)
        self.assertEqual(parse_check_report(at_limit.stdout).conclusion, "PASS")
        over_limit = run_cli(
            "check", KEY, *gate_args(),
            "--design", "800", "100", "--standard", repr(-(R5_NCR2_KN + 1e-6)), "60",
        )
        self.assertEqual(over_limit.returncode, 1)
        report = parse_check_report(over_limit.stdout)
        self.assertEqual(report.conclusion, "FAIL")
        self.assertEqual(report.checks["service_axial_tension"], "FAIL")
        self.assertEqual(report.checks["service_bending"], "PASS")

    def test_pure_bending_uses_exact_capacity_against_table_display_rounding(self) -> None:
        """原表 Mr=88 是显示值；程序候选纯弯容量显示 87.546，故 87.5 通过、88 不通过。"""
        inside = run_cli("check", KEY, *gate_args(), "--design", "0", "87.5", "--standard", "0", "0")
        self.assertEqual(inside.returncode, 0, inside.stderr)
        report_inside = parse_check_report(inside.stdout)
        self.assertEqual(report_inside.conclusion, "PASS")
        design = report_inside.blocks["design_bearing"]
        self.assertEqual(extract_number(design, "capacity_m_knm"), 87.546)
        self.assertEqual(extract_number(design, "margin_knm"), 0.046)

        outside = run_cli("check", KEY, *gate_args(), "--design", "0", "88", "--standard", "0", "0")
        self.assertEqual(outside.returncode, 1)
        report_outside = parse_check_report(outside.stdout)
        self.assertEqual(report_outside.conclusion, "FAIL")
        self.assertEqual(report_outside.checks["design_bearing"], "FAIL")
        self.assertEqual(extract_number(report_outside.blocks["design_bearing"], "capacity_m_knm"), 87.546)
        self.assertEqual(extract_number(report_outside.blocks["design_bearing"], "margin_knm"), -0.454)

    def test_axial_domain_lower_boundary(self) -> None:
        at_lower = run_cli(
            "check", KEY, *gate_args(), "--design", "-535.5", "0", "--standard", "0", "0",
        )
        self.assertEqual(at_lower.returncode, 0, at_lower.stderr)
        report_at = parse_check_report(at_lower.stdout)
        self.assertEqual(report_at.conclusion, "PASS")
        self.assertEqual(report_at.checks["design_bearing"], "PASS")
        self.assertEqual(report_at.checks["design_pure_tension"], "PASS")
        self.assertEqual(extract_number(report_at.blocks["design_pure_tension"], "capacity_nt_kn"), 535.5)

        below = run_cli(
            "check", KEY, *gate_args(), "--design", "-535.501", "0", "--standard", "0", "0",
        )
        self.assertEqual(below.returncode, 1)
        report_below = parse_check_report(below.stdout)
        self.assertEqual(report_below.conclusion, "FAIL")
        self.assertEqual(report_below.checks["design_bearing"], "OUT_OF_DOMAIN")
        self.assertEqual(report_below.checks["design_pure_tension"], "FAIL")

        below_with_moment = run_cli(
            "check", KEY, *gate_args(), "--design", "-600", "10", "--standard", "0", "0",
        )
        self.assertEqual(below_with_moment.returncode, 1)
        report_undetermined = parse_check_report(below_with_moment.stdout)
        self.assertEqual(report_undetermined.conclusion, "UNDETERMINED")
        self.assertEqual(report_undetermined.checks["design_bearing"], "OUT_OF_DOMAIN")
        self.assertNotIn("design_pure_tension", report_undetermined.checks)

    def test_axial_domain_upper_boundary(self) -> None:
        inside = run_cli(
            "check", KEY, *gate_args(), "--design", "2200", "10", "--standard", "0", "0",
        )
        self.assertEqual(inside.returncode, 0, inside.stderr)
        self.assertEqual(parse_check_report(inside.stdout).conclusion, "PASS")

        near_upper = run_cli(
            "check", KEY, *gate_args(), "--design", "2287.5", "0", "--standard", "0", "0",
        )
        self.assertEqual(near_upper.returncode, 0, near_upper.stderr)
        report_near = parse_check_report(near_upper.stdout)
        self.assertEqual(report_near.conclusion, "PASS")
        self.assertEqual(report_near.checks["design_bearing"], "PASS")
        self.assertEqual(report_near.checks["design_pure_compression"], "PASS")
        self.assertEqual(extract_number(report_near.blocks["design_pure_compression"], "capacity_nr_kn"), 2287.525)

        over_upper = run_cli(
            "check", KEY, *gate_args(), "--design", "2287.525", "0", "--standard", "0", "0",
        )
        self.assertEqual(over_upper.returncode, 1)
        report_over = parse_check_report(over_upper.stdout)
        self.assertEqual(report_over.conclusion, "FAIL")
        self.assertEqual(report_over.checks["design_bearing"], "OUT_OF_DOMAIN")
        self.assertEqual(report_over.checks["design_pure_compression"], "FAIL")

        far_above = run_cli(
            "check", KEY, *gate_args(), "--design", "2300", "10", "--standard", "0", "0",
        )
        self.assertEqual(far_above.returncode, 1)
        report_far = parse_check_report(far_above.stdout)
        self.assertEqual(report_far.conclusion, "UNDETERMINED")
        self.assertEqual(report_far.checks["design_bearing"], "OUT_OF_DOMAIN")

    def test_top_press_out_of_eccentric_domain_separates_pure_compression(self) -> None:
        reference = load_reference_row(KEY)
        top = gate_args(process="top_press")
        out_of_domain = run_cli(
            "check", KEY, *top, "--design", "2500", "0", "--standard", "0", "50",
        )
        self.assertEqual(out_of_domain.returncode, 1)
        report = parse_check_report(out_of_domain.stdout)
        self.assertEqual(report.status, "OK")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks["design_bearing"], "OUT_OF_DOMAIN")
        self.assertEqual(report.checks["design_pure_compression"], "PASS")
        self.assertEqual(report.checks["service_bending"], "PASS")
        self.assertEqual(report.checks["service_axial_tension"], "PASS")
        design = report.blocks["design_bearing"]
        self.assertEqual(extract_number(design, "upper_kn"), 2452.354)
        self.assertIn("upper_control=ZERO_MOMENT", design)
        pure = report.blocks["design_pure_compression"]
        self.assertEqual(extract_number(pure, "capacity_nr_kn"), 2614.314)
        self.assertLessEqual(
            abs(extract_number(pure, "capacity_nr_kn") - reference["nr_top_kn"]),
            HALF_GRID_KN + DISPLAY_MARGIN_KN,
        )

        beyond_pure = run_cli(
            "check", KEY, *top, "--design", "2700", "0", "--standard", "0", "50",
        )
        self.assertEqual(beyond_pure.returncode, 1)
        report_beyond = parse_check_report(beyond_pure.stdout)
        self.assertEqual(report_beyond.conclusion, "FAIL")
        self.assertEqual(report_beyond.checks["design_bearing"], "OUT_OF_DOMAIN")
        self.assertEqual(report_beyond.checks["design_pure_compression"], "FAIL")


class TestCheckErrorsAndFileSafety(TempDirTestCase):
    def test_type_only_key_is_ambiguous_in_check(self) -> None:
        proc = run_cli("check", PILE_TYPE, *gate_args(), *PASS_LOADS)
        self.assertEqual(proc.returncode, 1)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "AMBIGUOUS")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks, {})
        self.assertIn("原因（reason）：请指定配筋变体", proc.stdout)
        self.assertIn("候选配筋（candidates，共 2 项，未默认选择）：", proc.stdout)
        self.assertIn(f"{KEY}｜", proc.stdout)
        self.assertIn(f"{ALT_KEY}｜", proc.stdout)
        self.assertNotIn("PHC300A70", proc.stdout)
        self.assertIn("（未执行：status=AMBIGUOUS，请指定配筋变体）", proc.stdout)

    def test_unknown_key_is_invalid_input_in_check(self) -> None:
        proc = run_cli("check", "PHC999", *gate_args(), *PASS_LOADS)
        self.assertEqual(proc.returncode, 1)
        report = parse_check_report(proc.stdout)
        self.assertEqual(report.status, "INVALID_INPUT")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertEqual(report.checks, {})
        self.assertIn("原因（reason）：未找到配筋键", proc.stdout)
        self.assertIn("（未执行：status=INVALID_INPUT，未找到配筋键）", proc.stdout)

    def test_unsupported_gate_values_are_unverified_not_pass(self) -> None:
        base = gate_args()

        def with_option(option: str, value: str) -> list[str]:
            args = list(base)
            args[args.index(option) + 1] = value
            return args

        cases = (
            (with_option("--needs-buckling", "true"), "needs_buckling=true 的压屈验算尚未实现"),
            (with_option("--eta", "1.1"), "首期只接受未放大的 eta=1.0"),
            (with_option("--section-region", "other"), "仅支持 section_region='pile_body'"),
            (with_option("--moment-basis", "first_order_amplified"), "first_order_untreated"),
            (with_option("--eta-source", "   "), "缺少 eta_source"),
        )
        for args, expected_reason in cases:
            with self.subTest(expected_reason=expected_reason):
                proc = run_cli("check", KEY, *args, *PASS_LOADS)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                report = parse_check_report(proc.stdout)
                self.assertEqual(report.status, "OK")
                self.assertEqual(report.conclusion, "UNDETERMINED")
                self.assertEqual(report.checks["design_bearing"], "UNVERIFIED")
                self.assertIn(expected_reason, report.blocks["design_bearing"])
                self.assertEqual(report.checks["service_bending"], "PASS")

    def test_parameter_errors_return_exit_2_with_empty_stdout(self) -> None:
        cases = (
            ("check", KEY, "--design", "800", "100", "--standard", "-300", "60"),
            ("check", KEY, "--process", "bogus", "--design", "800", "100"),
            ("check", KEY, *gate_args(), "--design", "800", "--standard", "-300", "60"),
            ("check", KEY, *gate_args(), "--design", "nan", "0", "--standard", "-300", "60"),
            ("check", KEY, *gate_args(), "--design", "inf", "0", "--standard", "-300", "60"),
            ("check", KEY, "--process", "hammer", "--needs-buckling", "maybe", *PASS_LOADS),
            ("check", KEY, *gate_args(), "--unknown-option"),
        )
        for args in cases:
            with self.subTest(args=args[:6]):
                proc = run_cli(*args)
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertTrue(proc.stderr.strip())

    def test_missing_inputs_file_returns_exit_2(self) -> None:
        missing = str(self.temp_dir / "缺失桩库.json")
        cases = (
            ("select", KEY, "--inputs", missing),
            ("check", KEY, *gate_args(), *PASS_LOADS, "--inputs", missing),
            ("curve", KEY, "--process", "hammer", "--steps", "4", "--inputs", missing),
        )
        for args in cases:
            with self.subTest(command=args[0]):
                proc = run_cli(*args)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn("文件错误", proc.stderr)

    def test_malformed_inputs_json_behaviour(self) -> None:
        bad_file = self.temp_dir / "坏桩库.json"
        bad_file.write_text("{不是 JSON", encoding="utf-8")
        select_proc = run_cli("select", KEY, "--inputs", str(bad_file))
        self.assertEqual(select_proc.returncode, 2)
        self.assertEqual(select_proc.stdout, "")
        self.assertIn("桩库装载失败", select_proc.stderr)

        check_proc = run_cli("check", KEY, *gate_args(), *PASS_LOADS, "--inputs", str(bad_file))
        self.assertEqual(check_proc.returncode, 1)
        report = parse_check_report(check_proc.stdout)
        self.assertEqual(report.status, "INVALID_INPUT")
        self.assertEqual(report.conclusion, "UNDETERMINED")

        target = self.temp_dir / "不应生成.json"
        curve_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4",
            "--out", str(target), "--inputs", str(bad_file),
        )
        self.assertEqual(curve_proc.returncode, 1)
        self.assertIn("结果状态（status）：INVALID_INPUT", curve_proc.stdout)
        self.assertFalse(target.exists())

    def test_missing_release_basis_is_unverified(self) -> None:
        payload = json.loads(FULL_INPUTS.read_text(encoding="utf-8"))
        payload["material"].pop("release_basis", None)
        no_basis = self.temp_dir / "缺放张依据.json"
        no_basis.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False), encoding="utf-8")

        select_proc = run_cli("select", KEY, "--inputs", str(no_basis))
        self.assertEqual(select_proc.returncode, 2)
        self.assertIn("桩库装载失败", select_proc.stderr)
        self.assertIn("release_basis", select_proc.stderr)

        check_proc = run_cli("check", KEY, *gate_args(), *PASS_LOADS, "--inputs", str(no_basis))
        self.assertEqual(check_proc.returncode, 1)
        report = parse_check_report(check_proc.stdout)
        self.assertEqual(report.status, "UNVERIFIED")
        self.assertEqual(report.conclusion, "UNDETERMINED")
        self.assertIn("release_basis", check_proc.stdout)

        curve_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4", "--inputs", str(no_basis),
        )
        self.assertEqual(curve_proc.returncode, 1)
        self.assertIn("结果状态（status）：UNVERIFIED", curve_proc.stdout)

    def test_output_file_refuses_silent_overwrite_and_supports_chinese_path(self) -> None:
        target = self.temp_dir / "中文 输出目录" / "子目录" / "验算报告.txt"
        args = ["check", KEY, *gate_args(), *PASS_LOADS, "--out", str(target)]
        first = run_cli(*args)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertTrue(target.is_file())
        self.assertEqual(target.read_text(encoding="utf-8"), first.stdout)
        original_bytes = target.read_bytes()

        second = run_cli(*args)
        self.assertEqual(second.returncode, 2)
        self.assertEqual(second.stdout, "")
        self.assertIn("输出错误", second.stderr)
        self.assertIn("拒绝覆盖", second.stderr)
        self.assertIn("--overwrite", second.stderr)
        self.assertEqual(target.read_bytes(), original_bytes)

        third = run_cli(*args, "--overwrite")
        self.assertEqual(third.returncode, 0, third.stderr)
        self.assertEqual(target.read_text(encoding="utf-8"), third.stdout)

    def test_output_path_equal_to_inputs_is_refused_even_with_overwrite(self) -> None:
        inputs_copy = self.temp_dir / "桩库副本.json"
        shutil.copyfile(FULL_INPUTS, inputs_copy)
        original_bytes = inputs_copy.read_bytes()
        check_proc = run_cli(
            "check", KEY, *gate_args(), *PASS_LOADS,
            "--inputs", str(inputs_copy), "--out", str(inputs_copy), "--overwrite",
        )
        self.assertEqual(check_proc.returncode, 2)
        self.assertEqual(check_proc.stdout, "")
        self.assertIn("输出路径与输入桩库相同", check_proc.stderr)
        self.assertEqual(inputs_copy.read_bytes(), original_bytes)

        curve_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4",
            "--inputs", str(inputs_copy), "--out", str(inputs_copy), "--overwrite",
        )
        self.assertEqual(curve_proc.returncode, 2)
        self.assertIn("输出路径与输入桩库相同", curve_proc.stderr)
        self.assertEqual(inputs_copy.read_bytes(), original_bytes)


class TestCurveAcceptance(TempDirTestCase):
    def export_json(self, steps: int, file_name: str = "曲线 结果.json") -> tuple[subprocess.CompletedProcess[str], dict[str, Any], Path]:
        target = self.temp_dir / file_name
        proc = run_cli("curve", KEY, "--process", "hammer", "--steps", str(steps), "--out", str(target))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload: dict[str, Any] = json.loads(target.read_text(encoding="utf-8"))
        return proc, payload, target

    def test_curve_json_export_values_summary_and_platforms(self) -> None:
        proc, data, target = self.export_json(8)
        self.assertTrue(target.is_file())
        self.assertEqual(data["key"], KEY)
        self.assertEqual(data["process"], "hammer")
        self.assertEqual(data["status"], "OK")
        self.assertEqual(data["method"], "PHC-23G409-R1")
        self.assertEqual(data["eta"], 1.0)
        self.assertEqual(data["compression_ea_mm"], 20.0)
        self.assertEqual(data["moment_basis"], "external")
        self.assertEqual(data["lower_kn"], -535.5)
        self.assertAlmostEqual(data["upper_kn"], 2287.524772572016, delta=1e-9)
        self.assertEqual(data["axial_cap_kn"], data["upper_kn"])
        self.assertEqual(data["upper_control"], "AXIAL_CAP")
        for warning in ("C45_PROXY", "ATLAS_ONLY", "P0_LOSS_ASSUMPTION", "G4_LIMITED_CANDIDATE", "NO_BUCKLING"):
            self.assertIn(warning, data["warnings"])

        points: list[dict[str, Any]] = data["points"]
        self.assertEqual(len(points), 19)
        self.assertEqual({point["branch"] for point in points}, {"tension", "compression"})
        for point in points:
            self.assertEqual(point["status"], "OK")
            for field in CHECK_FIELDS:
                self.assertTrue(math.isfinite(point[field]), f"{field} 非有限：{point[field]}")
            self.assertLessEqual(abs(point["residual_n"]), 1e-6)
            self.assertGreaterEqual(point["alpha"], 0.0)
            self.assertLessEqual(point["alpha"], 1.0)
            self.assertGreaterEqual(point["alpha_t"], 0.0)
            self.assertLessEqual(point["alpha_t"], 1.0)
        self.assertEqual(points[0]["n_kn"], data["lower_kn"])
        self.assertEqual(points[-1]["n_kn"], data["upper_kn"])
        zero_points = [point for point in points if point["n_kn"] == 0.0]
        self.assertEqual(len(zero_points), 2)
        self.assertAlmostEqual(zero_points[0]["m_knm"], 87.54573162672452, delta=1e-9)
        self.assertEqual(zero_points[1]["m_knm"], zero_points[0]["m_knm"])

        peak = data["peak"]
        self.assertAlmostEqual(peak["n_kn"], 946.4209493135595, delta=1e-9)
        self.assertAlmostEqual(peak["m_knm"], 143.82485181813414, delta=1e-9)
        self.assertAlmostEqual(max(point["m_knm"] for point in points), peak["m_knm"], delta=1e-12)

        platforms = data["platforms"]
        self.assertEqual(len(platforms), 2)
        self.assertEqual(platforms[0]["n_kn"], -535.5)
        self.assertEqual(platforms[0]["m_min_knm"], 0.0)
        self.assertEqual(platforms[0]["m_max_knm"], points[0]["m_knm"])
        self.assertEqual(platforms[0]["branch"], "tension")
        self.assertEqual(platforms[1]["n_kn"], data["upper_kn"])
        self.assertEqual(platforms[1]["m_min_knm"], 0.0)
        self.assertEqual(platforms[1]["m_max_knm"], points[-1]["m_knm"])
        self.assertEqual(platforms[1]["branch"], "compression")
        self.assertAlmostEqual(platforms[1]["m_max_knm"], 26.63510966271189, delta=1e-9)

        reference = load_reference_row(KEY)
        self.assertLessEqual(abs(abs(data["lower_kn"]) - reference["nt_kn"]), HALF_GRID_KN + 1e-9)
        self.assertLessEqual(abs(data["axial_cap_kn"] - reference["nr_side_hammer_kn"]), HALF_GRID_KN + 1e-9)

        self.assertIn("点列数（points）：19", proc.stdout)
        self.assertIn("峰值（peak）：status=OK，n_kn=946.421 kN，m_knm=143.825 kN·m", proc.stdout)
        self.assertIn("lower_kn：-535.500 kN", proc.stdout)
        self.assertIn("upper_kn：2287.525 kN", proc.stdout)
        self.assertIn("已导出（json）：", proc.stdout)
        self.assertIn(str(target), proc.stdout)

    def test_curve_csv_matches_json_export_exactly(self) -> None:
        json_target = self.temp_dir / "曲线.json"
        csv_target = self.temp_dir / "曲线.csv"
        json_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4", "--out", str(json_target),
        )
        csv_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4", "--out", str(csv_target),
        )
        self.assertEqual(json_proc.returncode, 0, json_proc.stderr)
        self.assertEqual(csv_proc.returncode, 0, csv_proc.stderr)
        data: dict[str, Any] = json.loads(json_target.read_text(encoding="utf-8"))
        with csv_target.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(tuple(rows[0]), CURVE_COLUMNS)
        self.assertEqual(len(rows) - 1, len(data["points"]))
        self.assertEqual(len(rows) - 1, 11)
        for row, point in zip(rows[1:], data["points"]):
            self.assertEqual(len(row), len(CURVE_COLUMNS))
            self.assertEqual(row[CURVE_COLUMNS.index("series_id")], f"{KEY}@hammer")
            self.assertEqual(row[CURVE_COLUMNS.index("branch")], point["branch"])
            self.assertEqual(row[CURVE_COLUMNS.index("segment")], point["segment"])
            self.assertEqual(int(row[CURVE_COLUMNS.index("seq")]), point["seq"])
            self.assertEqual(row[CURVE_COLUMNS.index("status")], "OK")
            for column in CHECK_FIELDS:
                self.assertEqual(float(row[CURVE_COLUMNS.index(column)]), point[column])
        self.assertIn("点列数（points）：11", csv_proc.stdout)
        self.assertIn("已导出（csv）：", csv_proc.stdout)
        self.assertIn(str(csv_target), csv_proc.stdout)

    def test_curve_stdout_and_explicit_format(self) -> None:
        json_proc = run_cli("curve", KEY, "--process", "hammer", "--steps", "4")
        self.assertEqual(json_proc.returncode, 0, json_proc.stderr)
        data = json.loads(json_proc.stdout)
        self.assertEqual(data["status"], "OK")
        self.assertEqual(len(data["points"]), 11)

        csv_proc = run_cli("curve", KEY, "--process", "hammer", "--steps", "4", "--format", "csv")
        self.assertEqual(csv_proc.returncode, 0, csv_proc.stderr)
        self.assertEqual(csv_proc.stdout.splitlines()[0], ",".join(CURVE_COLUMNS))

        custom_target = self.temp_dir / "自定义后缀.txt"
        txt_proc = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "4",
            "--out", str(custom_target), "--format", "csv",
        )
        self.assertEqual(txt_proc.returncode, 0, txt_proc.stderr)
        self.assertEqual(custom_target.read_text(encoding="utf-8").splitlines()[0], ",".join(CURVE_COLUMNS))

    def test_curve_errors_exit_1_and_do_not_create_output(self) -> None:
        target = self.temp_dir / "不应生成.json"
        cases = (
            ("AMBIGUOUS", ["curve", PILE_TYPE, "--process", "hammer", "--steps", "4", "--out", str(target)]),
            ("INVALID_INPUT", ["curve", "PHC400AB95/99x9.9", "--process", "hammer", "--steps", "4", "--out", str(target)]),
            ("INVALID_INPUT", ["curve", KEY, "--process", "hammer", "--steps", "1", "--out", str(target)]),
            ("INVALID_INPUT", ["curve", KEY, "--process", "hammer", "--steps", "10001", "--out", str(target)]),
        )
        for expected_status, args in cases:
            with self.subTest(expected_status=expected_status, tail=args[-3]):
                proc = run_cli(*args)
                self.assertEqual(proc.returncode, 1)
                self.assertIn(f"结果状态（status）：{expected_status}", proc.stdout)
                self.assertFalse(target.exists())
                if expected_status == "AMBIGUOUS":
                    self.assertIn("候选配筋（candidates，共 2 项，未默认选择）", proc.stdout)
                    self.assertIn(f"{KEY}｜", proc.stdout)
                    self.assertIn(f"{ALT_KEY}｜", proc.stdout)
                    self.assertNotIn("PHC300A70", proc.stdout)
        steps_reason = run_cli("curve", KEY, "--process", "hammer", "--steps", "1")
        self.assertIn("每段采样数须为 2 至 10000 的整数", steps_reason.stdout)

    def test_curve_overwrite_protection(self) -> None:
        target = self.temp_dir / "覆盖.json"
        first = run_cli("curve", KEY, "--process", "hammer", "--steps", "4", "--out", str(target))
        self.assertEqual(first.returncode, 0, first.stderr)
        original_bytes = target.read_bytes()
        second = run_cli("curve", KEY, "--process", "hammer", "--steps", "8", "--out", str(target))
        self.assertEqual(second.returncode, 2)
        self.assertEqual(second.stdout, "")
        self.assertIn("拒绝覆盖", second.stderr)
        self.assertEqual(target.read_bytes(), original_bytes)
        third = run_cli(
            "curve", KEY, "--process", "hammer", "--steps", "8", "--out", str(target), "--overwrite",
        )
        self.assertEqual(third.returncode, 0, third.stderr)
        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(len(payload["points"]), 19)
        self.assertIn("已导出（json）：", third.stdout)

    def test_curve_parameter_and_file_errors_exit_2(self) -> None:
        cases = (
            ("curve", KEY, "--steps", "4"),
            ("curve", KEY, "--process", "bogus", "--steps", "4"),
            ("curve", KEY, "--process", "hammer", "--steps", "abc"),
            ("curve", KEY, "--process", "hammer", "--steps", "4", "--inputs", str(self.temp_dir / "缺失.json")),
        )
        for args in cases:
            with self.subTest(tail=args[-2:]):
                proc = run_cli(*args)
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertTrue(proc.stderr.strip())

    def test_curve_peak_reproduces_check_boundary(self) -> None:
        """用 curve 导出的峰值点回查 check：同点 PASS，M 增加 1e-6 则 FAIL。"""
        proc, data, _ = self.export_json(8)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        peak = data["peak"]
        n_peak = repr(float(peak["n_kn"]))
        m_peak = repr(float(peak["m_knm"]))
        at_peak = run_cli(
            "check", KEY, *gate_args(), "--design", n_peak, m_peak, "--standard", "0", "0",
        )
        self.assertEqual(at_peak.returncode, 0, at_peak.stderr + at_peak.stdout)
        report_at = parse_check_report(at_peak.stdout)
        self.assertEqual(report_at.conclusion, "PASS")
        self.assertEqual(report_at.checks["design_bearing"], "PASS")
        self.assertEqual(extract_number(report_at.blocks["design_bearing"], "capacity_m_knm"), 143.825)

        over_peak = run_cli(
            "check", KEY, *gate_args(),
            "--design", n_peak, repr(float(peak["m_knm"]) + 1e-6), "--standard", "0", "0",
        )
        self.assertEqual(over_peak.returncode, 1)
        report_over = parse_check_report(over_peak.stdout)
        self.assertEqual(report_over.conclusion, "FAIL")
        self.assertEqual(report_over.checks["design_bearing"], "FAIL")


class TestLegacyEntryCompatibility(unittest.TestCase):
    def test_legacy_direct_key_and_capacity_at_n(self) -> None:
        direct = run_cli("--inputs", str(FULL_INPUTS), KEY)
        self.assertEqual(direct.returncode, 0, direct.stderr)
        payload = json.loads(direct.stdout)
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["status"], "OK")
        self.assertEqual(payload[0]["method"], "PHC-23G409-R1")
        self.assertAlmostEqual(payload[0]["values"]["sigma_pc_mpa"], 5.7536, delta=0.001)

        capacity = run_cli("--inputs", str(FULL_INPUTS), KEY, "--n-kn", "800", "--process", "hammer")
        self.assertEqual(capacity.returncode, 0, capacity.stderr)
        item = json.loads(capacity.stdout)[0]
        self.assertEqual(item["status"], "OK")
        self.assertEqual(item["process"], "hammer")
        self.assertEqual(item["n_kn"], 800.0)
        self.assertAlmostEqual(item["m_knm"], R5_DESIGN_CAPACITY_AT_N800_KNM, delta=1e-9)
        self.assertEqual(item["branch"], "compression")
        self.assertLessEqual(abs(item["residual_n"]), 1e-6)

        # 旧入口不传 --inputs 时仍使用 inputs.json（2 键样例），保持兼容。
        default_proc = run_cli(KEY)
        self.assertEqual(default_proc.returncode, 0, default_proc.stderr)
        self.assertEqual(json.loads(default_proc.stdout)[0]["status"], "OK")

    def test_legacy_ambiguous_invalid_and_argument_errors(self) -> None:
        ambiguous = run_cli("--inputs", str(FULL_INPUTS), PILE_TYPE)
        self.assertEqual(ambiguous.returncode, 1)
        first = json.loads(ambiguous.stdout)[0]
        self.assertEqual(first["status"], "AMBIGUOUS")
        self.assertEqual(first["candidates"], [KEY, ALT_KEY])

        invalid = run_cli("--inputs", str(FULL_INPUTS), "PHC999")
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(json.loads(invalid.stdout)[0]["status"], "INVALID_INPUT")

        without_process = run_cli("--inputs", str(FULL_INPUTS), KEY, "--n-kn", "800")
        self.assertEqual(without_process.returncode, 2)
        self.assertEqual(without_process.stdout, "")
        self.assertIn("--process", without_process.stderr)

        steps_without_curve = run_cli("--inputs", str(FULL_INPUTS), KEY, "--steps", "4")
        self.assertEqual(steps_without_curve.returncode, 2)
        self.assertEqual(steps_without_curve.stdout, "")


if __name__ == "__main__":
    unittest.main()