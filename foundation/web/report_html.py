"""PHC Web 第一阶段可打印 HTML 报告渲染器（F01 主审兜底参考实现）。

纯函数：只消费 ``phc-web-view-v1`` 视图模型并返回独立 HTML 字符串。
不重新计算、不重新舍入、不改变 status/conclusion，不访问文件或网络。
所有动态文本均 HTML 转义；无脚本、无外链、无外部字体或图片。
"""
from __future__ import annotations

import re
from html import escape
from typing import Any, Mapping, Sequence

SCHEMA = "phc-web-view-v1"
_TONES = ("pass", "fail", "undetermined")

_CSS = """
:root {
  color-scheme: light;
  --ink: #17212b;
  --muted: #52606d;
  --line: #c9d3de;
  --soft-line: #e3e9ef;
  --paper: #ffffff;
  --backdrop: #eef2f6;
  --accent: #1d4e78;
  --pass: #0b5f34;
  --pass-bg: #e5f3ea;
  --fail: #8d1b1b;
  --fail-bg: #f9e7e7;
  --undetermined: #6f4700;
  --undetermined-bg: #fff2d0;
  --warning-bg: #fff7dc;
  --warning-line: #d7a514;
}
* { box-sizing: border-box; }
@page { size: A4 portrait; margin: 15mm 13mm; }
html { background: var(--backdrop); }
body {
  margin: 0;
  color: var(--ink);
  background: var(--backdrop);
  font-family: "Microsoft YaHei", "Noto Sans SC", "PingFang SC",
    "Source Han Sans SC", "SimSun", sans-serif;
  font-size: 10.5pt;
  line-height: 1.62;
}
.report {
  max-width: 980px;
  margin: 0 auto;
  padding: 30px 34px 44px;
  background: var(--paper);
  box-shadow: 0 2px 18px rgba(20, 35, 50, 0.12);
}
.report-header { border-bottom: 3px solid var(--accent); padding-bottom: 14px; margin-bottom: 20px; }
.eyebrow { margin: 0 0 4px; color: var(--accent); font-size: 9.5pt; font-weight: 700; letter-spacing: .04em; }
h1 { margin: 0 0 10px; font-size: 22pt; line-height: 1.3; }
h2 { margin: 0 0 10px; font-size: 14pt; line-height: 1.35; border-left: 4px solid var(--accent); padding-left: 8px; }
h3 { margin: 0; font-size: 11.5pt; line-height: 1.4; }
p { margin: 6px 0; }
code { font-family: Consolas, "Courier New", monospace; font-size: .95em; overflow-wrap: anywhere; }
.notice { background: var(--warning-bg); border: 1px solid var(--warning-line); border-radius: 4px; padding: 9px 12px; margin: 12px 0 0; }
.screen-only { color: var(--muted); font-size: 9pt; margin: 4px 0 0; }
.report-section { margin: 0 0 22px; }
.keep-together { break-inside: avoid; }
.verdict { border: 2px solid var(--line); border-radius: 6px; padding: 14px 16px; margin-bottom: 22px; }
.verdict h2 { border: 0; padding: 0; margin: 0; font-size: 15pt; }
.verdict.tone-pass { border-color: var(--pass); background: var(--pass-bg); color: var(--pass); }
.verdict.tone-fail { border-color: var(--fail); background: var(--fail-bg); color: var(--fail); }
.verdict.tone-undetermined { border-color: var(--undetermined); background: var(--undetermined-bg); color: var(--undetermined); }
.verdict .kicker { margin: 0 0 3px; font-size: 9pt; font-weight: 700; letter-spacing: .08em; }
.verdict .verdict-detail { color: var(--ink); margin-top: 8px; }
.verdict-top { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px; align-items: flex-start; }
.verdict-word { font-weight: 800; }
.kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 6px 20px; margin: 0; }
.kv > div { border-top: 1px solid var(--soft-line); padding-top: 4px; }
.kv dt { color: var(--muted); font-size: 8.5pt; }
.kv dd { margin: 0; overflow-wrap: anywhere; }
table { width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 9.5pt; }
caption { text-align: left; color: var(--muted); padding-bottom: 3px; }
th, td { border: 1px solid var(--line); padding: 5px 8px; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: #f0f4f8; font-weight: 700; }
tbody tr:nth-child(even) td { background: #fbfcfd; }
.table-wrap { overflow-x: auto; }
.check { border: 1px solid var(--line); border-radius: 5px; padding: 10px 12px; margin: 10px 0; break-inside: avoid; }
.check-head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 6px 16px; }
.check-meta { color: var(--muted); font-size: 9pt; margin: 4px 0; }
.reason { margin: 5px 0; }
.chip { display: inline-block; border: 1px solid currentColor; border-radius: 3px; padding: 1px 7px; font-size: 8.5pt; font-weight: 700; white-space: nowrap; }
.check[data-status="PASS"] .chip { color: var(--pass); background: var(--pass-bg); }
.check[data-status="FAIL"] .chip { color: var(--fail); background: var(--fail-bg); }
.check[data-status="OUT_OF_DOMAIN"] .chip,
.check[data-status="UNVERIFIED"] .chip,
.check[data-status="NON_CONVERGED"] .chip { color: var(--undetermined); background: var(--undetermined-bg); }
.empty { color: var(--muted); font-style: italic; }
ul { margin: 5px 0; padding-left: 1.4em; }
li { margin: 3px 0; overflow-wrap: anywhere; }
.warnings { background: var(--warning-bg); border-left: 4px solid var(--warning-line); padding: 8px 12px 8px 28px; }
.candidate { border-top: 1px solid var(--soft-line); padding: 6px 0; }
.candidate:first-child { border-top: 0; }
.footer { margin-top: 26px; padding-top: 8px; border-top: 1px solid var(--line); color: var(--muted); font-size: 8.5pt; }
@media (max-width: 640px) {
  .report { padding: 18px 16px 30px; box-shadow: none; }
  h1 { font-size: 18pt; }
  .verdict-top { display: block; }
}
@media print {
  html, body { background: #fff; }
  body { font-size: 9.5pt; }
  .report { max-width: none; margin: 0; padding: 0; box-shadow: none; }
  .screen-only { display: none !important; }
  h1, h2, h3 { break-after: avoid; }
  .verdict, .check, tr, .candidate { break-inside: avoid; }
  thead { display: table-header-group; }
  .table-wrap { overflow: visible; }
  a { color: inherit; text-decoration: none; }
}
""".strip()


def _escape(value: Any) -> str:
    if value is None:
        return ""
    return escape(str(value), quote=True)


def _text(value: Any, fallback: str = "未提供") -> str:
    if value is None:
        return fallback
    text = str(value)
    return text if text != "" else fallback


def _slug(value: Any) -> str:
    """仅用于 CSS class 的 ASCII 安全化；不用于展示。"""
    return re.sub(r"[^a-z0-9_-]", "-", str(value).lower())[:40] or "unknown"


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _sequence(value: Any) -> Sequence[Any]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _kv_list(pairs: Sequence[tuple[str, Any]]) -> str:
    items = []
    for label, value in pairs:
        items.append(
            '<div><dt>' + _escape(label) + '</dt><dd>' + _escape(_text(value, "—")) + '</dd></div>'
        )
    return '<dl class="kv">' + "".join(items) + "</dl>"


def _render_details(details: Any) -> str:
    rows = _sequence(details)
    if not rows:
        return '<p class="empty">无明细字段。</p>'
    out = [
        '<div class="table-wrap"><table><caption>明细（显示文本来自 service 冻结结果）</caption>'
        "<thead><tr><th>字段</th><th>显示值</th></tr></thead><tbody>"
    ]
    for row in rows:
        item = _mapping(row)
        out.append(
            "<tr><td><code>" + _escape(_text(item.get("name"), "")) + "</code></td><td>"
            + _escape(_text(item.get("text"), "")) + "</td></tr>"
        )
    out.append("</tbody></table></div>")
    return "".join(out)


def _render_checks(checks: Any) -> str:
    rows = _sequence(checks)
    if not rows:
        return '<p class="empty">无已执行检查项。</p>'
    out: list[str] = []
    for check in rows:
        item = _mapping(check)
        status = _text(item.get("status"), "?")
        out.append('<article class="check" data-status="' + _escape(status) + '">')
        out.append('<div class="check-head"><h3>' + _escape(_text(item.get("title"), ""))
                   + '</h3><span class="chip">' + _escape(status) + "</span></div>")
        clause = _text(item.get("clause"), "")
        if clause:
            out.append('<p class="check-meta">条款：' + _escape(clause) + "</p>")
        reason = _text(item.get("reason"), "")
        if reason:
            out.append('<p class="reason"><strong>说明：</strong>' + _escape(reason) + "</p>")
        out.append(_render_details(item.get("details")))
        out.append("</article>")
    return "".join(out)


def _render_options(options: Any) -> str:
    rows = _sequence(options)
    if not rows:
        return '<p class="empty">无选项快照。</p>'
    out = ['<div class="table-wrap"><table><caption>本次提交的工况与门槛（空值为“未提供”）</caption>'
           "<thead><tr><th>项目</th><th>显示值</th></tr></thead><tbody>"]
    for row in rows:
        item = _mapping(row)
        out.append("<tr><td>" + _escape(_text(item.get("label"), "")) + "</td><td>"
                   + _escape(_text(item.get("text"), "未提供")) + "</td></tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _render_loads(loads: Any) -> str:
    rows = _sequence(loads)
    if not rows:
        return '<p class="empty">无荷载快照。</p>'
    out = ['<div class="table-wrap"><table><caption>荷载组合（N 压正拉负，kN；M，kN·m）</caption>'
           "<thead><tr><th>组合</th><th>是否提供</th><th>显示值</th></tr></thead><tbody>"]
    for row in rows:
        item = _mapping(row)
        present = "已提供" if item.get("present") is True else "未提供"
        out.append("<tr><td>" + _escape(_text(item.get("label"), "")) + "</td><td>" + present
                   + "</td><td>" + _escape(_text(item.get("text"), "未提供")) + "</td></tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _render_diagnostics(diagnostics: Any) -> str:
    rows = _sequence(diagnostics)
    if not rows:
        return '<p class="empty">无诊断量。</p>'
    out: list[str] = []
    for diag in rows:
        item = _mapping(diag)
        out.append('<section class="check"><h3>' + _escape(_text(item.get("title"), "")) + "</h3>")
        detail_rows = _sequence(item.get("rows"))
        if not detail_rows:
            out.append('<p class="empty">无诊断明细。</p>')
        else:
            out.append('<div class="table-wrap"><table><thead><tr><th>字段</th><th>显示值</th></tr></thead><tbody>')
            for row in detail_rows:
                cell = _mapping(row)
                out.append("<tr><td><code>" + _escape(_text(cell.get("name"), "")) + "</code></td><td>"
                           + _escape(_text(cell.get("text"), "")) + "</td></tr>")
            out.append("</tbody></table></div>")
        out.append("</section>")
    return "".join(out)


def _render_missing(missing: Any) -> str:
    rows = _sequence(missing)
    if not rows:
        return '<p class="empty">无缺失项。</p>'
    items = []
    for row in rows:
        item = _mapping(row)
        items.append("<li>" + _escape(_text(item.get("label"), "")) + "（<code>"
                     + _escape(_text(item.get("field"), "")) + "</code>）</li>")
    return "<ul>" + "".join(items) + "</ul>"


def _render_warnings(warnings: Any) -> str:
    rows = _sequence(warnings)
    if not rows:
        return '<p class="empty">无警告。</p>'
    items = []
    for row in rows:
        item = _mapping(row)
        items.append("<li><code>" + _escape(_text(item.get("code"), "")) + "</code> "
                     + _escape(_text(item.get("text"), "")) + "</li>")
    return '<ul class="warnings">' + "".join(items) + "</ul>"


def _render_candidates(candidates: Any) -> str:
    rows = _sequence(candidates)
    if not rows:
        return '<p class="empty">无候选。</p>'
    out = []
    for row in rows:
        item = _mapping(row)
        out.append('<div class="candidate"><p><code>' + _escape(_text(item.get("key"), "")) + "</code></p>")
        pile_line = _text(item.get("pile_line"), "")
        if pile_line:
            out.append("<p>" + _escape(pile_line) + "</p>")
        out.append("</div>")
    return "".join(out)


def _render_snapshot(snapshot: Any) -> str:
    snap = _mapping(snapshot)
    parts: list[str] = [
        '<div class="report-section" id="snapshot">',
        "<h2>一、本次输入快照</h2>",
        "<p><strong>配筋键：</strong><code>" + _escape(_text(snap.get("key"), "")) + "</code></p>",
    ]
    pile_line = _text(snap.get("pile_line"), "")
    if pile_line:
        parts.append('<p class="pile-line">' + _escape(pile_line) + "</p>")
    parts.append("<h3>工况与门槛</h3>")
    parts.append(_render_options(snap.get("options")))
    parts.append('<div class="keep-together"><h3>荷载组合</h3>')
    parts.append(_render_loads(snap.get("loads")))
    parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def render_report_html(view: Mapping[str, Any]) -> str:
    """把 ``phc-web-view-v1`` 渲染成完整、可打印、无脚本的独立 HTML 文档。"""
    if not isinstance(view, Mapping):
        raise TypeError("view 须为映射")
    meta = _mapping(view.get("meta"))
    verdict = _mapping(view.get("verdict"))
    tone = str(verdict.get("tone", ""))
    if tone not in _TONES:
        tone = "undetermined"
    status = _text(verdict.get("status"), "?")
    conclusion = _text(verdict.get("conclusion"), "?")
    generated_at = _text(meta.get("generated_at"), "—")
    title = _text(view.get("title"), "PHC 管桩图集工况单次验算报告")
    page_title = "PHC 验算报告｜" + _text(verdict.get("conclusion"), "?").strip()

    sections = _sequence(view.get("sections"))
    sections_html: list[str] = []
    for section in sections:
        item = _mapping(section)
        sections_html.append(
            '<section class="report-section check-section"><h2>' + _escape(_text(item.get("title"), ""))
            + "</h2>" + _render_checks(item.get("checks")) + "</section>"
        )
    if not sections_html:
        sections_html.append('<section class="report-section"><h2>检查项</h2>'
                             '<p class="empty">无已执行检查项（未执行验算或输入存在歧义）。</p></section>')

    parts: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="color-scheme" content="light">',
        "<title>" + _escape(page_title) + "</title>",
        "<style>" + _CSS + "</style>",
        "</head>",
        '<body data-schema="' + _escape(_text(view.get("schema"), "")) + '">',
        '<main class="report">',
        '<header class="report-header">',
        '<p class="eyebrow">PHC 管桩 · 23G409 图集复现（atlas）· 本机验算报告</p>',
        "<h1>" + _escape(title) + "</h1>",
        '<p class="notice"><strong>范围声明：</strong>' + _escape(_text(view.get("notice"), "—")) + "</p>",
        '<p class="screen-only">提示：在本页面使用浏览器“打印”（Ctrl+P）即可打印或另存为 PDF。 '
        "屏幕控件不会出现在打印结果中。</p>",
        "</header>",
        '<section class="verdict tone-' + tone + '" id="verdict">',
        '<div class="verdict-top"><div><p class="kicker">验算结论</p>',
        '<h2><span class="verdict-word">' + _escape(conclusion) + "</span> "
        '<span class="verdict-headline">' + _escape(_text(verdict.get("headline"), "")) + "</span></h2></div>",
        '<dl class="kv">',
        "<div><dt>result.status</dt><dd><code>" + _escape(status) + "</code></dd></div>",
        "<div><dt>result.conclusion</dt><dd><code>" + _escape(conclusion) + "</code></dd></div>",
        "</dl></div>",
        '<p class="verdict-detail">' + _escape(_text(verdict.get("detail"), "")) + "</p>",
        "</section>",
        '<section class="report-section" id="meta"><h2>计算版本与输入</h2>',
        _kv_list([
            ("计算版本 method", meta.get("method")),
            ("生成时间 generated_at", generated_at),
            ("桩库 inputs_label", meta.get("inputs_label")),
            ("视图模型 schema", meta.get("schema")),
        ]),
        "</section>",
        _render_snapshot(view.get("snapshot")),
    ]
    parts.extend(sections_html)
    parts.extend([
        '<section class="report-section" id="diagnostics"><h2>诊断量（不参与 PASS/FAIL）</h2>'
        '<p class="check-meta">诊断量仅供阅图参考，不改变任何检查状态或总体结论。</p>'
        + _render_diagnostics(view.get("diagnostics")) + "</section>",
        '<section class="report-section" id="missing"><h2>缺失输入</h2>'
        + _render_missing(view.get("missing")) + "</section>",
        '<section class="report-section" id="warnings"><h2>警告与限制</h2>'
        + _render_warnings(view.get("warnings")) + "</section>",
        '<section class="report-section" id="candidates"><h2>同名候选（未默认选择）</h2>'
        + _render_candidates(view.get("candidates")) + "</section>",
        '<section class="report-section" id="legend"><h2>状态与限制说明</h2>',
    ])
    legend = _sequence(view.get("legend"))
    if legend:
        parts.append("<ul>" + "".join("<li>" + _escape(_text(item, "")) + "</li>" for item in legend) + "</ul>")
    else:
        parts.append('<p class="empty">无说明。</p>')
    parts.extend([
        "</section>",
        '<footer class="footer">本报告由本机 PHC Web 界面按 service.check_load 冻结结果生成；'
        "不重新计算承载力或抗裂，不作为工程设计、施工或实际工程合格判定依据。"
        "生成时间：" + _escape(generated_at) + "。</footer>",
        "</main>",
        "</body>",
        "</html>",
    ])
    return "\n".join(parts) + "\n"


__all__ = ["SCHEMA", "render_report_html"]
