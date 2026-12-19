# -*- coding: utf-8 -*-
"""E01 候选：命令行与报告测试（待审，集成时对应 foundation/test/test_cli.py）。

测试数据来源：
- foundation/data/inputs/full_phc.json：G4 已签发的 69 键全库（随项目提供，非合成）；
- foundation/协作/签发/G1/inputs.json：G1 签发的 2 键样例（随项目提供，非合成）；
- 非法 JSON / 缺放张依据 / 中文路径与覆盖测试文件：在本机临时目录内合成生成，
  测试结束自动清理，不写入项目正式目录。

运行（项目根目录）：
  python -B -m unittest discover -s foundation/incoming/E01 -p "test_cli.py" -v
"""
from __future__ import annotations

import ast
import contextlib
import copy
import csv
import inspect
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Sequence


def _find_root(start: Path) -> Path:
    for base in (start, *start.parents):
        if (base / "foundation" / "data" / "inputs" / "full_phc.json").is_file():
            return base
    raise RuntimeError("未找到项目根目录（缺少 foundation/data/inputs/full_phc.json）")


_HERE = Path(__file__).resolve().parent
_ROOT = _find_root(_HERE)
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if (_HERE / "cli.py").is_file():
    if str(_HERE) not in sys.path:
        sys.path.insert(0, str(_HERE))
    import cli  # 候选文件本身
    import report  # 候选文件本身
    _CANDIDATE_LAYOUT = True
else:  # 已集成到 foundation/test/ 时
    from foundation.main import cli, report  # type: ignore[no-redef]
    _CANDIDATE_LAYOUT = False

from foundation.core.checks import CalculationOptions, LoadCase  # noqa: E402
from foundation.core.models import METHOD  # noqa: E402
from foundation.main import service  # noqa: E402
from foundation.main.atlas_catalog import load_catalog as load_strict_catalog  # noqa: E402

FULL_INPUTS = _ROOT / "foundation" / "data" / "inputs" / "full_phc.json"
G1_INPUTS = _ROOT / "foundation" / "协作" / "签发" / "G1" / "inputs.json"
KEY = "PHC400AB95/7x10.7"
TYPES = "PHC400AB95"
GATE_ARGS = [
    "--process", "hammer",
    "--environment", "二b",
    "--section-region", "pile_body",
    "--needs-buckling", "false",
    "--eta", "1.0",
    "--eta-source", "单元测试-未放大一阶组合",
    "--moment-basis", "first_order_untreated",
]
PASS_LOADS = ["--design", "800", "100", "--standard", "-300", "60"]
CURVE_COLUMNS = [
    "series_id", "branch", "segment", "seq", "status",
    "n_kn", "m_knm", "internal_knm", "eccentric_knm",
    "alpha", "alpha_t", "residual_n", "residual_nmm",
]


def run_cli(args: Sequence[str]) -> tuple[int, str, str]:
    """进程内执行 cli.main，捕获 stdout/stderr 与 argparse 的 SystemExit。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(args))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 2)
    return int(code), out.getvalue(), err.getvalue()


def check_options(**overrides: Any) -> CalculationOptions:
    values: dict[str, Any] = dict(
        process="hammer", mode="atlas", environment="二b", section_region="pile_body",
        needs_buckling=False, eta=1.0, eta_source="单元测试-未放大一阶组合",
        moment_basis="first_order_untreated")
    values.update(overrides)
    return CalculationOptions(**values)


class TempDirMixin:
    def make_temp_dir(self, *parts: str) -> Path:
        root = Path(tempfile.mkdtemp(prefix="E01_cli_"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        target = root.joinpath(*parts)
        target.mkdir(parents=True, exist_ok=True)
        return root


class TestDisplayHelpers(unittest.TestCase):
    def test_display_number_half_up(self) -> None:
        self.assertEqual(report.display_number(142.3350219958294, 3), "142.335")
        self.assertEqual(report.display_number(2.5, 0), "3")
        self.assertEqual(report.display_number(1.2345, 3), "1.235")
        self.assertEqual(report.display_number(-0.0005, 3), "-0.001")
        self.assertEqual(report.display_number(0.0004, 3), "0.000")
        with self.assertRaises(ValueError):
            report.display_number(float("nan"), 3)
        with self.assertRaises(ValueError):
            report.display_number(float("inf"), 3)
        with self.assertRaises(ValueError):
            report.display_number(True, 3)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            report.display_number(1.0, -1)

    def test_format_quantity_units(self) -> None:
        self.assertEqual(report.format_quantity("capacity_m_knm", 142.3350219958294), "142.335 kN·m")
        self.assertEqual(report.format_quantity("capacity_ncr_kn", 830.6419166692415), "830.642 kN")
        self.assertEqual(report.format_quantity("edge_plus_m_mpa", 1.23456), "1.2346 MPa")
        self.assertEqual(report.format_quantity("area_mm2", 90.0), "90.00 mm²")
        self.assertEqual(report.format_quantity("compression_ea_mm", 20.0), "20.000 mm")
        with self.assertRaises(ValueError):
            report.format_quantity("capacity_unknown", 1.0)
        with self.assertRaises(ValueError):
            report.format_quantity("capacity_m_knm", float("nan"))

    def test_report_module_has_only_stdlib_pure_imports(self) -> None:
        """守卫：report.py 不导入任何求解/几何/截面模块，结构上无法重算承载力。"""
        tree = ast.parse(inspect.getsource(report))
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    modules.add(f".{node.module or ''}")
                elif node.module:
                    modules.add(node.module.split(".")[0])
        self.assertTrue(modules <= {"__future__", "csv", "io", "json", "decimal", "math", "typing"},
                        f"report.py 出现非纯标准库导入：{sorted(modules)}")

    def test_check_report_echoes_frozen_values_without_recompute(self) -> None:
        result = service.check_load(
            FULL_INPUTS, KEY, check_options(),
            design=LoadCase(800.0, 100.0), standard=LoadCase(-300.0, 60.0))
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["conclusion"], "PASS")
        original = copy.deepcopy(result)
        check = next(c for c in original["checks"] if c["id"] == "design_bearing")
        check["capacity_m_knm"] = 999.1234
        check["demand_m_abs_knm"] = 0.5
        check["margin_knm"] = 998.6234
        text = report.check_report(original)
        self.assertIn("capacity_m_knm=999.123 kN·m", text)
        self.assertIn("demand_m_abs_knm=0.500 kN·m", text)
        self.assertIn("margin_knm=998.623 kN·m", text)
        self.assertNotIn("142.335", text)  # 若重算会重现原承载力，此处证明只是转述
        self.assertIn("综合结论（conclusion）：PASS", text)

    def test_curve_csv_rejects_non_ok_or_non_finite(self) -> None:
        with self.assertRaises(ValueError):
            report.curve_csv({"status": "INVALID_INPUT", "points": []})
        point = {column: 1.0 for column in CURVE_COLUMNS}
        point.update({"series_id": "S", "branch": "compression", "segment": "T", "seq": 1,
                      "status": "OK"})
        point["n_kn"] = float("nan")
        with self.assertRaises(ValueError):
            report.curve_csv({"status": "OK", "points": [point]})

    def test_cli_module_imports_only_service_entry_not_core_solvers(self) -> None:
        """守卫：cli.py 只从 core 导入选项/荷载类型与工艺常量，不直接调用求解/包络。"""
        tree = ast.parse(inspect.getsource(cli))
        imported: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.extend(f"{node.module}:{alias.name}" for alias in node.names)
        joined = "\n".join(imported)
        for forbidden in ("core.section", "Envelope", "solve_section"):
            self.assertNotIn(forbidden, joined)
        checks_imports = [item for item in imported if "core.checks:" in item]
        self.assertTrue(checks_imports)
        self.assertTrue(all(item.split(":")[1] in ("CalculationOptions", "LoadCase")
                            for item in checks_imports), checks_imports)
        interaction_imports = [item for item in imported if "core.interaction:" in item]
        self.assertTrue(all(item.split(":")[1] == "PROCESSES" for item in interaction_imports),
                        interaction_imports)


class TestSelectCli(unittest.TestCase, TempDirMixin):
    def test_select_single_key_ok(self) -> None:
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS), KEY])
        self.assertEqual(code, 0, err)
        self.assertIn(f"计算版本（method）：{METHOD}", out)
        self.assertIn("有效配筋键：69", out)
        self.assertIn(f"查询 {KEY} -> 状态 OK", out)
        self.assertIn("配筋 7×10.7", out)
        self.assertIn("单根公称面积 90 mm²", out)
        self.assertIn("外径 D=400 mm", out)
        self.assertIn("壁厚 t=95 mm", out)

    def test_select_pile_type_ambiguous_lists_two_candidates(self) -> None:
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS), TYPES])
        self.assertEqual(code, 1, err)
        self.assertIn(f"查询 {TYPES} -> 状态 AMBIGUOUS", out)
        self.assertIn("候选（2 项，未默认选择）", out)
        self.assertIn("PHC400AB95/7x10.7｜", out)
        self.assertIn("PHC400AB95/10x9.0｜", out)
        self.assertIn("配筋 10×9.0", out)
        # 只列同桩型候选，不把全库其他桩型混入
        self.assertNotIn("PHC300A70", out)

    def test_select_without_query_lists_all_69_keys(self) -> None:
        catalog = load_strict_catalog(FULL_INPUTS)
        self.assertEqual(len(catalog.piles), 69)
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS)])
        self.assertEqual(code, 0, err)
        self.assertIn("全部配筋键列表（69 项，含被拒绝项）", out)
        for key in catalog.piles:
            self.assertIn(f"状态 OK\n    配筋与几何：{key}｜", out)

    def test_select_unknown_and_missing_file(self) -> None:
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS), "PHC999"])
        self.assertEqual(code, 1)
        self.assertIn("状态 INVALID_INPUT", out)
        code, out, _ = run_cli(["select", "--inputs", str(FULL_INPUTS), "PHC400AB95/99x9.9"])
        self.assertEqual(code, 1)
        self.assertIn("状态 INVALID_INPUT", out)
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS.parent / "无此文件.json"), KEY])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("文件错误", err)

    def test_select_json_output(self) -> None:
        code, out, err = run_cli(["select", "--inputs", str(FULL_INPUTS), "--json", TYPES])
        self.assertEqual(code, 1, err)
        payload = json.loads(out)
        self.assertEqual(len(payload), 1)
        item = payload[0]
        self.assertEqual(item["status"], "AMBIGUOUS")
        self.assertEqual([c["key"] for c in item["candidates"]],
                         ["PHC400AB95/7x10.7", "PHC400AB95/10x9.0"])
        self.assertIsNotNone(item["candidates"][0]["pile"])


class TestCheckCli(unittest.TestCase, TempDirMixin):
    def test_check_pass_report_fields_and_sections(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS, *PASS_LOADS]
        code, out, err = run_cli(args)
        self.assertEqual(code, 0, err + out)
        expected = service.check_load(
            FULL_INPUTS, KEY, check_options(),
            design=LoadCase(800.0, 100.0), standard=LoadCase(-300.0, 60.0))
        self.assertIn(f"计算版本（method）：{METHOD}", out)
        self.assertIn("配筋与几何：PHC400AB95/7x10.7｜", out)
        self.assertIn("配筋 7×10.7（单根公称面积 90 mm²）", out)
        self.assertIn("工况（options）：", out)
        self.assertIn("process=hammer（锤击）", out)
        self.assertIn("environment=二b", out)
        self.assertIn("needs_buckling=false；eta=1.0；eta_source=单元测试-未放大一阶组合", out)
        self.assertIn("设计组合（design 输入）：N=800.000 kN，M=100.000 kN·m", out)
        self.assertIn("标准组合（standard 输入）：N=-300.000 kN，M=60.000 kN·m", out)
        self.assertIn("准永久组合（quasi_permanent 输入）：未提供", out)
        self.assertIn("结果状态（status）：OK（评估已执行，不是合格标记）", out)
        self.assertIn("综合结论（conclusion）：PASS", out)
        # 分开显示：承载力节在前、抗裂节在后，子项各归其节
        bearing_head = out.index("【一、承载力（设计组合）】")
        service_head = out.index("【二、抗裂（标准组合）】")
        diag_head = out.index("【三、诊断量（不参与 PASS/FAIL）】")
        self.assertLess(bearing_head, service_head)
        self.assertLess(service_head, diag_head)
        self.assertLess(bearing_head, out.index("design_bearing｜状态 PASS"))
        self.assertLess(out.index("design_bearing｜状态 PASS"), service_head)
        self.assertLess(service_head, out.index("service_bending｜状态 PASS"))
        self.assertLess(service_head, out.index("service_axial_tension｜状态 PASS"))
        # 数值来自 service，且带单位
        by_id = {c["id"]: c for c in expected["checks"]}
        for check_id, field in (("design_bearing", "capacity_m_knm"), ("design_bearing", "margin_knm"),
                                ("service_bending", "capacity_mcr_knm"), ("service_bending", "margin_knm"),
                                ("service_axial_tension", "capacity_ncr_kn"),
                                ("service_axial_tension", "margin_kn")):
            self.assertIn(f"{field}={report.format_quantity(field, by_id[check_id][field])}", out)
        self.assertIn("142.335 kN·m", out)  # R5 记录值：7x10.7 设计组合候选承载力
        self.assertIn("69.569 kN·m", out)   # R5 记录值：7x10.7 二b 标准组合抗裂承载力
        self.assertIn("830.642 kN", out)    # R5 记录值：7x10.7 标准组合轴拉抗裂承载力
        # 诊断量单列，不混入判定节
        self.assertGreater(out.index("standard_eccentric_stress"), diag_head)
        self.assertIn("edge_plus_m_mpa=13.2598 MPa", out)
        self.assertIn("ATLAS_ONLY", out)
        self.assertIn("NOT_DESIGN_APPROVAL", out)

    def test_check_fail_returns_1_and_keeps_sections(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS,
                "--environment", "三类", *PASS_LOADS]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("综合结论（conclusion）：FAIL", out)
        bearing = out[out.index("【一、承载力（设计组合）】"):out.index("【二、抗裂（标准组合）】")]
        service_part = out[out.index("【二、抗裂（标准组合）】"):out.index("【三、诊断量")]
        self.assertIn("design_bearing｜状态 PASS", bearing)
        self.assertIn("service_bending｜状态 FAIL", service_part)
        self.assertIn("service_axial_tension｜状态 PASS", service_part)
        self.assertIn("control_level=1；environment=三类", service_part)

    def test_check_missing_standard_is_undetermined(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS, "--design", "800", "100"]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        self.assertIn("service_standard｜状态 UNVERIFIED", out)
        self.assertIn("缺少标准组合", out)
        missing_part = out[out.index("【四、缺失输入（missing）】"):out.index("【五、警告")]
        self.assertIn("standard", missing_part)
        bearing = out[out.index("【一、承载力（设计组合）】"):out.index("【二、抗裂（标准组合）】")]
        self.assertIn("design_bearing｜状态 PASS", bearing)

    def test_check_out_of_domain_reports_without_overall_pass(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS,
                "--process", "top_press", "--design", "2500", "0", "--standard", "0", "50"]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        bearing = out[out.index("【一、承载力（设计组合）】"):out.index("【二、抗裂（标准组合）】")]
        self.assertIn("design_bearing｜状态 OUT_OF_DOMAIN", bearing)
        self.assertIn("design_pure_compression｜状态 PASS", bearing)
        self.assertIn("轴力超出 7.6 偏心包络域", bearing)
        self.assertIn("upper_kn=2452.354 kN", bearing)
        self.assertNotIn("综合结论（conclusion）：PASS", out)

    def test_check_environment_2a_requires_quasi_permanent(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS,
                "--environment", "二a", *PASS_LOADS]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        service_part = out[out.index("【二、抗裂（标准组合）】"):out.index("【三、诊断量")]
        self.assertIn("quasi_permanent_tensile_stress｜状态 UNVERIFIED", service_part)
        self.assertIn("general_crack_width｜状态 UNVERIFIED", service_part)
        self.assertIn("quasi_permanent", out[out.index("【四、缺失输入"):out.index("【五、警告")])

    def test_check_ambiguous_pile_type_lists_same_type_candidates_only(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), TYPES, *GATE_ARGS, *PASS_LOADS]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("结果状态（status）：AMBIGUOUS", out)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        self.assertIn("候选配筋（candidates，共 2 项，未默认选择）：", out)
        self.assertIn("PHC400AB95/7x10.7｜", out)
        self.assertIn("PHC400AB95/10x9.0｜", out)
        self.assertNotIn("PHC300A70", out)
        self.assertIn("（未执行：status=AMBIGUOUS", out)

    def test_check_missing_gates_are_not_silently_defaulted(self) -> None:
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, "--process", "hammer",
                "--environment", "二b", *PASS_LOADS]
        code, out, err = run_cli(args)
        self.assertEqual(code, 1, err)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        self.assertIn("design_bearing｜状态 UNVERIFIED", out)
        self.assertIn("section_region=未提供", out)
        self.assertIn("needs_buckling=未提供", out)
        self.assertIn("eta=未提供", out)
        self.assertIn("eta_source=未提供", out)
        self.assertIn("moment_basis=未提供", out)
        missing_part = out[out.index("【四、缺失输入（missing）】"):out.index("【五、警告")]
        for field in ("section_region", "needs_buckling", "eta", "moment_basis"):
            self.assertIn(field, missing_part)
        service_part = out[out.index("【二、抗裂（标准组合）】"):out.index("【三、诊断量")]
        self.assertIn("service_bending｜状态 PASS", service_part)

    def test_check_out_refuses_overwrite_and_supports_chinese_path(self) -> None:
        root = self.make_temp_dir("中文输出目录 带空格", "子目录")
        target = root / "验算报告.txt"
        args = ["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS, *PASS_LOADS,
                "--out", str(target)]
        code, out, err = run_cli(args)
        self.assertEqual(code, 0, err + out)
        self.assertTrue(target.is_file())
        saved = target.read_text(encoding="utf-8")
        self.assertEqual(saved, out)
        original_bytes = target.read_bytes()
        # 第二次：不加 --overwrite -> 拒绝覆盖，退出码 2，文件不变，标准输出为空
        code, out2, err2 = run_cli(args)
        self.assertEqual(code, 2)
        self.assertEqual(out2, "")
        self.assertIn("拒绝覆盖", err2)
        self.assertIn("--overwrite", err2)
        self.assertEqual(target.read_bytes(), original_bytes)
        # 第三次：显式 --overwrite -> 允许覆盖
        code, out3, err3 = run_cli([*args, "--overwrite"])
        self.assertEqual(code, 0, err3 + out3)
        self.assertEqual(target.read_text(encoding="utf-8"), out3)

    def test_out_same_as_inputs_is_refused_even_with_overwrite(self) -> None:
        root = self.make_temp_dir("防自覆盖")
        inputs_copy = root / "桩库副本.json"
        shutil.copyfile(FULL_INPUTS, inputs_copy)
        original = inputs_copy.read_bytes()
        args = ["check", "--inputs", str(inputs_copy), KEY, *GATE_ARGS, *PASS_LOADS,
                "--out", str(inputs_copy), "--overwrite"]
        code, out, err = run_cli(args)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("输出路径与输入桩库相同", err)
        self.assertEqual(inputs_copy.read_bytes(), original)
        code, out, err = run_cli(["curve", "--inputs", str(inputs_copy), KEY,
                                  "--process", "hammer", "--steps", "4",
                                  "--out", str(inputs_copy), "--overwrite"])
        self.assertEqual(code, 2)
        self.assertIn("输出路径与输入桩库相同", err)
        self.assertEqual(inputs_copy.read_bytes(), original)

    def test_check_error_inputs(self) -> None:
        # 非有限荷载 -> 参数错误，退出码 2
        code, out, err = run_cli(["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS,
                                  "--design", "nan", "0"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("参数错误", err)
        # 输入文件不存在 -> 文件错误，退出码 2
        code, out, err = run_cli(["check", "--inputs", str(FULL_INPUTS.parent / "缺失.json"),
                                  KEY, *GATE_ARGS, *PASS_LOADS])
        self.assertEqual(code, 2)
        self.assertIn("文件错误", err)
        # 非法工艺 -> argparse 退出码 2
        code, out, err = run_cli(["check", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "未知工艺", *GATE_ARGS[2:], *PASS_LOADS])
        self.assertEqual(code, 2)
        # 非法 --needs-buckling -> argparse 退出码 2
        code, out, err = run_cli(["check", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--needs-buckling", "也许",
                                  *PASS_LOADS])
        self.assertEqual(code, 2)
        # 非法 JSON 桩库 -> service 返回 INVALID_INPUT，退出码 1
        root = self.make_temp_dir("错误输入")
        bad_json = root / "坏桩库.json"
        bad_json.write_text("{不是 JSON", encoding="utf-8")
        code, out, err = run_cli(["check", "--inputs", str(bad_json), KEY, *GATE_ARGS, *PASS_LOADS])
        self.assertEqual(code, 1, err)
        self.assertIn("结果状态（status）：INVALID_INPUT", out)
        self.assertIn("综合结论（conclusion）：UNDETERMINED", out)
        # 缺放张依据 -> UNVERIFIED，退出码 1
        payload = json.loads(FULL_INPUTS.read_text(encoding="utf-8"))
        payload["material"].pop("release_basis", None)
        no_basis = root / "缺放张依据.json"
        no_basis.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        code, out, err = run_cli(["check", "--inputs", str(no_basis), KEY, *GATE_ARGS, *PASS_LOADS])
        self.assertEqual(code, 1, err)
        self.assertIn("结果状态（status）：UNVERIFIED", out)
        self.assertIn("release_basis", out)

    def test_legacy_positional_mode_preserved(self) -> None:
        code, out, err = run_cli(["--inputs", str(FULL_INPUTS), KEY])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload[0]["status"], "OK")
        self.assertEqual(payload[0]["method"], METHOD)
        code, out, err = run_cli(["--inputs", str(FULL_INPUTS), TYPES])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)[0]["status"], "AMBIGUOUS")
        code, out, err = run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("select", out)
        self.assertIn("check", out)
        self.assertIn("curve", out)


class TestCurveCli(unittest.TestCase, TempDirMixin):
    def test_curve_export_json_chinese_path_matches_service(self) -> None:
        root = self.make_temp_dir("中文 目录", "曲线")
        target = root / "曲线导出.json"
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--steps", "8", "--out", str(target)])
        self.assertEqual(code, 0, err + out)
        expected = service.interaction_curve(FULL_INPUTS, KEY, "hammer", 8)
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), expected)
        self.assertIn(f"计算版本（method）：{METHOD}", out)
        self.assertIn("工艺（process）：hammer（锤击）", out)
        self.assertIn("每段等分数（steps）：8", out)
        self.assertIn("结果状态（status）：OK", out)
        self.assertIn(f"点列数（points）：{len(expected['points'])}", out)
        self.assertIn("配筋 7×10.7", out)
        self.assertIn("已导出（json）：", out)
        self.assertIn(str(target), out)

    def test_curve_export_csv(self) -> None:
        root = self.make_temp_dir("csv导出")
        target = root / "曲线.csv"
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--steps", "6", "--out", str(target)])
        self.assertEqual(code, 0, err + out)
        expected = service.interaction_curve(FULL_INPUTS, KEY, "hammer", 6)
        rows = list(csv.reader(io.StringIO(target.read_text(encoding="utf-8"))))
        self.assertEqual(rows[0], CURVE_COLUMNS)
        self.assertEqual(len(rows) - 1, len(expected["points"]))
        for row, point in zip(rows[1:], expected["points"]):
            self.assertEqual(len(row), len(CURVE_COLUMNS))
            self.assertEqual(row[CURVE_COLUMNS.index("series_id")], point["series_id"])
            self.assertEqual(row[CURVE_COLUMNS.index("branch")], point["branch"])
            self.assertEqual(int(row[CURVE_COLUMNS.index("seq")]), point["seq"])
            self.assertEqual(float(row[CURVE_COLUMNS.index("n_kn")]), point["n_kn"])
            self.assertEqual(float(row[CURVE_COLUMNS.index("m_knm")]), point["m_knm"])
            for column in ("n_kn", "m_knm", "internal_knm", "eccentric_knm",
                           "alpha", "alpha_t", "residual_n", "residual_nmm"):
                value = float(row[CURVE_COLUMNS.index(column)])
                self.assertTrue(value == value and abs(value) != float("inf"))
        self.assertIn("已导出（csv）：", out)

    def test_curve_refuses_silent_overwrite(self) -> None:
        root = self.make_temp_dir("覆盖测试")
        target = root / "覆盖.json"
        args = ["curve", "--inputs", str(FULL_INPUTS), KEY, "--process", "hammer",
                "--steps", "8", "--out", str(target)]
        code, out, err = run_cli(args)
        self.assertEqual(code, 0, err)
        first_bytes = target.read_bytes()
        # 不加 --overwrite -> 退出码 2，文件字节不变，标准输出为空
        code, out2, err2 = run_cli(args[:-2] + ["--steps", "4", "--out", str(target)])
        self.assertEqual(code, 2)
        self.assertEqual(out2, "")
        self.assertIn("拒绝覆盖", err2)
        self.assertEqual(target.read_bytes(), first_bytes)
        # 显式 --overwrite -> 覆盖为新结果
        code, out3, err3 = run_cli(args[:-2] + ["--steps", "4", "--out", str(target), "--overwrite"])
        self.assertEqual(code, 0, err3 + out3)
        second = json.loads(target.read_text(encoding="utf-8"))
        first = json.loads(first_bytes.decode("utf-8"))
        self.assertEqual(second["status"], "OK")
        self.assertNotEqual(len(first["points"]), len(second["points"]))
        self.assertEqual(second, service.interaction_curve(FULL_INPUTS, KEY, "hammer", 4))

    def test_curve_ambiguous_and_invalid_do_not_create_output(self) -> None:
        root = self.make_temp_dir("失败不落盘")
        target = root / "不应存在.json"
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), TYPES,
                                  "--process", "hammer", "--out", str(target)])
        self.assertEqual(code, 1, err)
        self.assertFalse(target.exists())
        self.assertIn("结果状态（status）：AMBIGUOUS", out)
        self.assertIn("候选配筋（candidates，共 2 项，未默认选择）：", out)
        self.assertIn("PHC400AB95/7x10.7｜", out)
        self.assertIn("PHC400AB95/10x9.0｜", out)
        self.assertNotIn("PHC300A70", out)
        # 未知配筋键
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), "PHC400AB95/99x9.9",
                                  "--process", "hammer", "--out", str(target)])
        self.assertEqual(code, 1, err)
        self.assertFalse(target.exists())
        self.assertIn("INVALID_INPUT", out)
        # steps 越界（service 返回 INVALID_INPUT）
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--steps", "1", "--out", str(target)])
        self.assertEqual(code, 1, err)
        self.assertFalse(target.exists())
        self.assertIn("INVALID_INPUT", out)
        self.assertIn("每段采样数须为 2 至 10000 的整数", out)
        # 输入文件不存在 -> 退出码 2
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS.parent / "缺失.json"),
                                  KEY, "--process", "hammer", "--out", str(target)])
        self.assertEqual(code, 2)
        self.assertFalse(target.exists())

    def test_curve_stdout_without_out(self) -> None:
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--steps", "4"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload, service.interaction_curve(FULL_INPUTS, KEY, "hammer", 4))
        code, out, err = run_cli(["curve", "--inputs", str(FULL_INPUTS), KEY,
                                  "--process", "hammer", "--steps", "4", "--format", "csv"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out.splitlines()[0], ",".join(CURVE_COLUMNS))

    def test_curve_missing_g1_basis_is_unverified(self) -> None:
        root = self.make_temp_dir("缺依据")
        payload = json.loads(FULL_INPUTS.read_text(encoding="utf-8"))
        payload["material"].pop("release_basis", None)
        no_basis = root / "缺放张依据.json"
        no_basis.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        code, out, err = run_cli(["curve", "--inputs", str(no_basis), KEY, "--process", "hammer"])
        self.assertEqual(code, 1, err)
        self.assertIn("结果状态（status）：UNVERIFIED", out)


class TestSubprocessCli(unittest.TestCase, TempDirMixin):
    """真实子进程核验退出码、UTF-8 中文输出与中文路径写文件。"""

    def _launch(self, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONPATH"] = str(_ROOT)
        if _CANDIDATE_LAYOUT:
            code = "import sys; sys.path.insert(0, sys.argv[1]); import cli; raise SystemExit(cli.main(sys.argv[2:]))"
            command = [sys.executable, "-B", "-c", code, str(_HERE), *args]
        else:
            code = "import sys; from foundation.main import cli; raise SystemExit(cli.main(sys.argv[1:]))"
            command = [sys.executable, "-B", "-c", code, *args]
        return subprocess.run(command, cwd=str(_ROOT), env=env, capture_output=True, timeout=120)

    def test_real_process_select_check_curve(self) -> None:
        proc = self._launch(["select", "--inputs", str(FULL_INPUTS), TYPES])
        self.assertEqual(proc.returncode, 1, proc.stderr.decode("utf-8", "replace"))
        out = proc.stdout.decode("utf-8")
        self.assertIn("状态 AMBIGUOUS", out)
        self.assertIn("PHC400AB95/7x10.7｜", out)
        self.assertIn("PHC400AB95/10x9.0｜", out)

        root = self.make_temp_dir("中文子进程", "输出")
        target = root / "曲线 结果.json"
        proc = self._launch(["curve", "--inputs", str(FULL_INPUTS), KEY, "--process", "hammer",
                             "--steps", "8", "--out", str(target)])
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertTrue(target.is_file())
        self.assertIn("已导出（json）", proc.stdout.decode("utf-8"))
        # 再跑一次不覆盖 -> 退出码 2
        proc = self._launch(["curve", "--inputs", str(FULL_INPUTS), KEY, "--process", "hammer",
                             "--steps", "8", "--out", str(target)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("拒绝覆盖", proc.stderr.decode("utf-8"))

        proc = self._launch(["check", "--inputs", str(FULL_INPUTS), KEY, *GATE_ARGS, *PASS_LOADS])
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertIn("综合结论（conclusion）：PASS", proc.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()