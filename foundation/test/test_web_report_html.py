"""F01 HTML 报告渲染器测试（主审兜底参考实现）。"""
from __future__ import annotations

import copy
import json
import re
import unittest
from pathlib import Path
from typing import Any

from foundation.web.report_html import render_report_html

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "协作" / "接口" / "examples"
CHECK_FILES = (
    "check_pass.json",
    "check_missing_gates.json",
    "check_fail.json",
    "check_out_of_domain.json",
    "check_ambiguous.json",
)


def _load_view(name: str) -> dict[str, Any]:
    data = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
    return data["view"]


def _verdict_tone(html: str) -> str:
    match = re.search(r'<section class="verdict (tone-[a-z]+)" id="verdict">', html)
    if match is None:
        raise AssertionError("未找到 verdict 区块")
    return match.group(1)


class ReportHtmlTests(unittest.TestCase):
    def test_all_examples_render_complete_standalone_documents(self) -> None:
        for name in CHECK_FILES:
            with self.subTest(name=name):
                html = render_report_html(_load_view(name))
                self.assertTrue(html.startswith("<!DOCTYPE html>\n"))
                self.assertIn('<html lang="zh-CN">', html)
                self.assertIn('<meta charset="utf-8">', html)
                self.assertTrue(html.rstrip().endswith("</html>"))
                self.assertIn("<style>", html)
                self.assertNotRegex(html, r"(?i)<script\b")
                self.assertNotRegex(html, r"(?i)<link\b")
                self.assertNotRegex(html, r"(?i)\bsrc\s*=")
                self.assertNotRegex(html, r"(?i)@import\b")
                self.assertNotIn("url(", html)
                self.assertNotRegex(html, r"https?://")

    def test_pass_report_contains_all_sections_and_display_text(self) -> None:
        view = _load_view("check_pass.json")
        html = render_report_html(view)
        self.assertEqual(_verdict_tone(html), "tone-pass")
        self.assertIn("PASS", html)
        self.assertIn("ATLAS_ONLY", html)
        self.assertIn("G4_LIMITED_CANDIDATE", html)
        self.assertIn("NOT_DESIGN_APPROVAL", html)
        for section in view["sections"]:
            self.assertIn(section["title"], html)
            for check in section["checks"]:
                self.assertIn(check["title"], html)
        self.assertIn("142.335 kN·m", html)
        self.assertIn(view["meta"]["generated_at"], html)
        self.assertIn(view["meta"]["method"], html)
        self.assertIn(view["notice"], html)
        self.assertIn("诊断量（不参与 PASS/FAIL）", html)
        self.assertIn("同名候选（未默认选择）", html)

    def test_missing_gates_are_undetermined_not_pass(self) -> None:
        view = _load_view("check_missing_gates.json")
        html = render_report_html(view)
        self.assertEqual(_verdict_tone(html), "tone-undetermined")
        self.assertIn("UNDETERMINED", html)
        for label in ("偏心距增大系数 η", "η 来源", "弯矩计算基准", "是否考虑压屈", "截面区段"):
            self.assertIn(label, html)
        self.assertIn("未提供", html)

    def test_fail_example_uses_fail_tone(self) -> None:
        html = render_report_html(_load_view("check_fail.json"))
        self.assertEqual(_verdict_tone(html), "tone-fail")
        self.assertIn("FAIL", html)
        self.assertIn('data-status="FAIL"', html)

    def test_out_of_domain_example_shows_domain_failure_and_undetermined(self) -> None:
        html = render_report_html(_load_view("check_out_of_domain.json"))
        self.assertIn("OUT_OF_DOMAIN", html)
        self.assertEqual(_verdict_tone(html), "tone-undetermined")

    def test_ambiguous_example_lists_both_candidates(self) -> None:
        view = _load_view("check_ambiguous.json")
        html = render_report_html(view)
        self.assertEqual(_verdict_tone(html), "tone-undetermined")
        self.assertIn("未默认选择", html)
        self.assertEqual(len(view["candidates"]), 2)
        for candidate in view["candidates"]:
            self.assertIn(candidate["key"], html)

    def test_all_dynamic_text_is_escaped(self) -> None:
        view = copy.deepcopy(_load_view("check_pass.json"))
        payload = '<script>alert(1)</script><img src=x onerror=alert(2)> & " \''
        view["title"] = payload
        view["notice"] = payload
        view["meta"]["method"] = payload
        view["snapshot"]["pile_line"] = payload
        view["snapshot"]["options"][0]["label"] = payload
        view["snapshot"]["options"][0]["text"] = payload
        view["verdict"]["headline"] = payload
        view["verdict"]["detail"] = payload
        view["sections"][0]["title"] = payload
        check = view["sections"][0]["checks"][0]
        check["title"] = payload
        check["clause"] = payload
        check["reason"] = payload
        check["details"][0]["name"] = payload
        check["details"][0]["text"] = payload
        view["diagnostics"][0]["title"] = payload
        view["diagnostics"][0]["rows"][0]["name"] = payload
        view["diagnostics"][0]["rows"][0]["text"] = payload
        view["missing"] = [{"field": "x", "label": payload}]
        view["warnings"] = [{"code": "X", "text": payload}]
        view["candidates"] = [{"key": payload, "pile_line": payload}]
        view["legend"] = [payload]
        html = render_report_html(view)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<img src=x onerror=alert(2)>", html)
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", html)
        self.assertIn("&amp;", html)
        self.assertIn("&#x27;", html)
        self.assertIn("&quot;", html)
        self.assertNotIn("onerror=alert(2)>", html)

    def test_empty_collections_and_missing_optional_fields_do_not_crash(self) -> None:
        minimal = {
            "title": "空报告",
            "notice": "范围",
            "verdict": {"status": "AMBIGUOUS", "conclusion": "UNDETERMINED",
                        "tone": "undetermined", "headline": "未执行", "detail": "说明"},
            "snapshot": {"key": "", "pile_line": "", "options": [], "loads": []},
            "sections": [],
            "diagnostics": [],
            "missing": [],
            "warnings": [],
            "candidates": [],
            "legend": [],
        }
        html = render_report_html(minimal)
        for text in ("无已执行检查项", "无诊断量", "无缺失项", "无警告", "无候选", "无说明"):
            self.assertIn(text, html)
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertEqual(_verdict_tone(html), "tone-undetermined")

    def test_render_is_deterministic_and_has_print_rules(self) -> None:
        view = _load_view("check_pass.json")
        first = render_report_html(view)
        second = render_report_html(view)
        self.assertEqual(first, second)
        self.assertIn("@media print", first)
        self.assertIn("@page", first)
        self.assertIn("break-inside: avoid", first)
        self.assertIn("A4 portrait", first)
        self.assertNotRegex(first, r"(?i)\bon\w+\s*=")
        self.assertNotIn("javascript:", first)

    def test_invalid_tone_does_not_inject_markup(self) -> None:
        view = copy.deepcopy(_load_view("check_pass.json"))
        view["verdict"]["tone"] = 'pass" onmouseover="alert(1)'
        html = render_report_html(view)
        self.assertEqual(_verdict_tone(html), "tone-undetermined")
        self.assertNotIn("onmouseover=", html)

    def test_non_mapping_input_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            render_report_html(["not", "a", "mapping"])  # type: ignore[arg-type]

    def test_no_external_resource_or_script_patterns(self) -> None:
        html = render_report_html(_load_view("check_pass.json"))
        self.assertIsNone(re.search(r"(?i)<(?:script|iframe|object|embed|link|img)\b", html))
        self.assertNotIn("@import", html)
        self.assertNotIn("url(", html)


if __name__ == "__main__":
    unittest.main()
