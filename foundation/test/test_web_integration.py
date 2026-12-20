"""F01 集成测试：静态前端、HTML 报告与适配层贯通。"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from foundation.web.server import create_server

INPUTS = Path(__file__).resolve().parents[2] / "foundation" / "data" / "inputs" / "full_phc.json"

GATES = {
    "process": "hammer", "environment": "二b", "section_region": "pile_body",
    "needs_buckling": False, "eta": 1.0, "eta_source": "示例",
    "moment_basis": "first_order_untreated",
}


def _request(options: dict[str, Any] | None = None, **overrides: object) -> dict[str, Any]:
    body: dict[str, Any] = {
        "key": "PHC400AB95/7x10.7",
        "options": dict(GATES if options is None else options),
        "design": {"n_kn": 800, "m_knm": 100},
        "standard": {"n_kn": -300, "m_knm": 60},
    }
    body.update(overrides)
    return body


class WebIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = create_server("127.0.0.1", 0, INPUTS, quiet=True)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)

    def _call(self, method: str, path: str, payload: object | None = None) -> tuple[int, dict[str, str], bytes]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def _json(self, method: str, path: str, payload: object | None = None) -> tuple[int, dict[str, Any]]:
        status, _headers, body = self._call(method, path, payload)
        return status, json.loads(body.decode("utf-8"))

    def test_index_static_assets_are_local_and_complete(self) -> None:
        status, headers, body = self._call("GET", "/")
        self.assertEqual(status, 200)
        html = body.decode("utf-8")
        self.assertIn("text/html", headers.get("Content-Type", ""))
        for marker in ('id="view-select"', 'id="view-form"', 'id="view-result"',
                       'id="opt-process"', 'id="check-form"', 'id="result-meta"',
                       'src="/static/app.js"', 'href="/static/app.css"'):
            self.assertIn(marker, html)
        self.assertNotRegex(html, r"https?://")
        self.assertNotIn("<script>", html)

        status, headers, css_body = self._call("GET", "/static/app.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers.get("Content-Type", ""))
        css = css_body.decode("utf-8")
        self.assertIn("@media", css)
        self.assertNotRegex(css, r"https?://|@import|url\(")

        status, headers, js_body = self._call("GET", "/static/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers.get("Content-Type", ""))
        js = js_body.decode("utf-8")
        self.assertIn("/api/select", js)
        self.assertIn("/api/check", js)
        self.assertIn("/api/report.html", js)
        self.assertIn("textContent", js)
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("eval(", js)
        self.assertNotRegex(js, r"https?://")
        status, _headers, _body = self._call("GET", "/static/not-there.txt")
        self.assertEqual(status, 404)

    def test_report_html_matches_same_check_request(self) -> None:
        body = _request()
        status, payload = self._json("POST", "/api/check", body)
        self.assertEqual(status, 200)
        view = payload["view"]
        status, headers, report_body = self._call("POST", "/api/report.html", body)
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        html = report_body.decode("utf-8")
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertIn('<html lang="zh-CN">', html)
        self.assertNotRegex(html, r"(?i)<script\b")
        self.assertNotRegex(html, r"https?://")
        self.assertIn(view["verdict"]["conclusion"], html)
        self.assertIn(view["verdict"]["headline"], html)
        for section in view["sections"]:
            self.assertIn(section["title"], html)
            for check in section["checks"]:
                self.assertIn(check["title"], html)
                self.assertIn(check["status"], html)
                for detail in check["details"]:
                    self.assertIn(detail["text"], html)
        for warning in view["warnings"]:
            self.assertIn(warning["code"], html)
        self.assertIn("142.335 kN·m", html)
        self.assertIn(view["meta"]["method"], html)
        self.assertIn("未提供", html)

    def test_report_html_escapes_user_text(self) -> None:
        payload = '<script>alert(1)</script><img src=x onerror=alert(2)> & " \''
        body = _request(options={**GATES, "eta_source": payload, "environment": payload})
        status, check_payload = self._json("POST", "/api/check", body)
        self.assertEqual(status, 200)
        # 用户输入确实进入了视图模型，但报告必须按纯文本转义。
        options = {item["name"]: item for item in check_payload["view"]["snapshot"]["options"]}
        self.assertEqual(options["eta_source"]["text"], payload)
        self.assertEqual(options["environment"]["text"], payload)
        status, _headers, report_body = self._call("POST", "/api/report.html", body)
        self.assertEqual(status, 200)
        html = report_body.decode("utf-8")
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<img src=x onerror=alert(2)>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", html)
        self.assertIn("&amp;", html)

    def test_report_endpoint_returns_json_error_for_bad_request(self) -> None:
        status, error = self._json("POST", "/api/report.html", _request(options={"process": "hammer", "eta": "1.0"}))
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["code"], "INVALID_REQUEST")
        self.assertEqual(error["error"]["fields"], ["options.eta"])

    def test_report_endpoint_rejects_get(self) -> None:
        status, error = self._json("GET", "/api/report.html")
        self.assertEqual(status, 405)
        self.assertEqual(error["error"]["code"], "METHOD_NOT_ALLOWED")


if __name__ == "__main__":
    unittest.main()
