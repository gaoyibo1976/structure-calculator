# -*- coding: utf-8 -*-
"""F01 Web 适配层测试：视图模型、请求校验、HTTP 路由与状态透传。"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from foundation.core import checks as core_checks
from foundation.main import report
from foundation.main.atlas_catalog import load_catalog
from foundation.web import api
from foundation.web.server import create_server

INPUTS = Path(__file__).resolve().parents[2] / "foundation" / "data" / "inputs" / "full_phc.json"

GATES = {
    "process": "hammer", "environment": "二b", "section_region": "pile_body",
    "needs_buckling": False, "eta": 1.0, "eta_source": "示例",
    "moment_basis": "first_order_untreated",
}


def _request(options: dict | None = None, **overrides: object) -> dict:
    body: dict = {
        "key": "PHC400AB95/7x10.7",
        "options": dict(GATES if options is None else options),
        "design": {"n_kn": 800, "m_knm": 100},
        "standard": {"n_kn": -300, "m_knm": 60},
    }
    body.update(overrides)
    return body


class WebApiDirectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = load_catalog(INPUTS)

    def _check(self, body: dict, **kwargs: object) -> dict:
        return api.check_payload(self.catalog, INPUTS, body, **kwargs)

    def test_supported_environments_match_core(self) -> None:
        self.assertEqual(set(api.SUPPORTED_ENVIRONMENTS), set(core_checks._CRACK_LEVEL))

    def test_report_public_helpers(self) -> None:
        self.assertEqual(report.detail_value_text("n_kn", 800), "800.000 kN")
        self.assertEqual(report.detail_value_text("upper_control", "AXIAL_CAP"), "AXIAL_CAP")
        self.assertEqual(report.detail_value_text("flag", True), "True")
        self.assertEqual(report.detail_value_text("x", None), "（无）")
        self.assertTrue(report.warning_text("ATLAS_ONLY"))
        self.assertEqual(report.process_text("hammer"), "锤击")
        self.assertEqual(len(report.LEGEND), 4)

    def test_pass_view_keeps_frozen_values(self) -> None:
        payload = self._check(_request(), generated_at="2026-12-19T23:20:00+08:00")
        result, view = payload["result"], payload["view"]
        self.assertEqual((result["status"], result["conclusion"]), ("OK", "PASS"))
        self.assertEqual(view["verdict"]["tone"], "pass")
        self.assertEqual(view["meta"]["generated_at"], "2026-12-19T23:20:00+08:00")
        self.assertEqual(view["snapshot"]["key"], "PHC400AB95/7x10.7")
        self.assertEqual(len(view["sections"]), 2)
        ids = [c["id"] for s in view["sections"] for c in s["checks"]]
        self.assertEqual(ids, ["design_bearing", "service_bending", "service_axial_tension"])
        first = view["sections"][0]["checks"][0]
        self.assertEqual(first["status"], "PASS")
        details = {item["name"]: item["text"] for item in first["details"]}
        self.assertEqual(details["capacity_m_knm"], "142.335 kN·m")
        self.assertEqual(details["n_kn"], "800.000 kN")
        self.assertEqual(details["upper_control"], "AXIAL_CAP")
        self.assertEqual(view["warnings"][0]["code"], "ATLAS_ONLY")
        self.assertEqual(len(view["legend"]), 4)
        self.assertIn("diagnostics", view)

    def test_missing_gates_are_not_defaulted(self) -> None:
        payload = self._check(_request(options={"process": "hammer", "environment": "二b"}))
        result, view = payload["result"], payload["view"]
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        self.assertEqual(set(result["missing"]),
                         {"eta", "eta_source", "moment_basis", "needs_buckling", "section_region"})
        self.assertEqual(view["verdict"]["tone"], "undetermined")
        for name in ("section_region", "needs_buckling", "eta", "eta_source", "moment_basis"):
            self.assertIsNone(payload["snapshot"]["options"][name])
        labels = {item["field"]: item["label"] for item in view["missing"]}
        self.assertEqual(labels["eta_source"], "η 来源")
        design = view["sections"][0]["checks"][0]
        self.assertEqual((design["id"], design["status"]), ("design_bearing", "UNVERIFIED"))
        self.assertTrue(design["reason"])

    def test_missing_standard(self) -> None:
        body = _request()
        body.pop("standard")
        payload = self._check(body)
        result, view = payload["result"], payload["view"]
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        self.assertIn("standard", result["missing"])
        self.assertIn({"field": "standard", "label": "标准组合"}, view["missing"])
        self.assertIsNone(payload["snapshot"]["standard"])
        standard_checks = [c for s in view["sections"] for c in s["checks"]
                           if c["id"] == "service_standard"]
        self.assertEqual(len(standard_checks), 1)
        self.assertEqual(standard_checks[0]["status"], "UNVERIFIED")

    def test_environment_2a_without_quasi_is_undetermined(self) -> None:
        payload = self._check(_request(options={**GATES, "environment": "二a"}))
        result, view = payload["result"], payload["view"]
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        self.assertIn("quasi_permanent", result["missing"])
        statuses = {c["id"]: c["status"] for s in view["sections"] for c in s["checks"]}
        self.assertEqual(statuses["quasi_permanent_tensile_stress"], "UNVERIFIED")
        self.assertEqual(statuses["general_crack_width"], "UNVERIFIED")
        self.assertEqual(view["verdict"]["tone"], "undetermined")

    def test_fail_environment_three(self) -> None:
        payload = self._check(_request(options={**GATES, "environment": "三类"}))
        result, view = payload["result"], payload["view"]
        self.assertEqual(result["conclusion"], "FAIL")
        self.assertEqual(view["verdict"]["tone"], "fail")
        statuses = {c["id"]: c["status"] for s in view["sections"] for c in s["checks"]}
        self.assertEqual(statuses["service_bending"], "FAIL")

    def test_out_of_domain_top_press(self) -> None:
        payload = self._check(_request(
            options={**GATES, "process": "top_press"},
            design={"n_kn": 2500, "m_knm": 0}, standard={"n_kn": 0, "m_knm": 50}))
        result, view = payload["result"], payload["view"]
        self.assertEqual(result["conclusion"], "UNDETERMINED")
        statuses = {c["id"]: c["status"] for s in view["sections"] for c in s["checks"]}
        self.assertEqual(statuses["design_bearing"], "OUT_OF_DOMAIN")
        self.assertEqual(statuses["design_pure_compression"], "PASS")
        self.assertEqual(view["verdict"]["tone"], "undetermined")

    def test_ambiguous_check_lists_two_candidates(self) -> None:
        payload = self._check(_request(key="PHC400AB95"))
        result, view = payload["result"], payload["view"]
        self.assertEqual((result["status"], result["conclusion"]), ("AMBIGUOUS", "UNDETERMINED"))
        self.assertEqual([item["key"] for item in view["candidates"]],
                         ["PHC400AB95/7x10.7", "PHC400AB95/10x9.0"])
        self.assertEqual(view["sections"], [])
        self.assertEqual(view["verdict"]["tone"], "undetermined")
        self.assertEqual(view["verdict"]["headline"], "未选择配筋变体，未执行验算")
        self.assertIn("请指定配筋变体", view["verdict"]["detail"])

    def test_diagnostics_are_separate(self) -> None:
        payload = self._check(_request())
        view = payload["view"]
        self.assertEqual(len(view["diagnostics"]), 1)
        diag = view["diagnostics"][0]
        self.assertEqual(diag["id"], "standard_eccentric_stress")
        self.assertIn("不参与 PASS/FAIL", diag["title"])
        self.assertTrue(diag["rows"])

    def test_validation_errors(self) -> None:
        bad_cases: list[tuple[str, dict]] = []
        body = _request()
        body["options"].pop("process")
        bad_cases.append(("missing process", body))
        bad_cases.append(("unknown process", _request(options={**GATES, "process": "bogus"})))
        bad_cases.append(("eta string", _request(options={**GATES, "eta": "1.0"})))
        bad_cases.append(("eta bool", _request(options={**GATES, "eta": True})))
        bad_cases.append(("needs_buckling string", _request(options={**GATES, "needs_buckling": "false"})))
        bad_cases.append(("unknown top field", {**_request(), "extra": 1}))
        bad_cases.append(("unknown option", _request(options={**GATES, "foo": 1})))
        body = _request()
        body["design"].pop("m_knm")
        bad_cases.append(("load missing m", body))
        body = _request()
        body["design"]["extra"] = 1
        bad_cases.append(("load extra field", body))
        bad_cases.append(("load bool", _request(design={"n_kn": True, "m_knm": 0})))
        bad_cases.append(("options not object", {**_request(), "options": []}))
        for label, payload in bad_cases:
            with self.subTest(label=label):
                with self.assertRaises(api.ApiError) as caught:
                    self._check(payload)
                self.assertEqual(caught.exception.status, 400)
                self.assertEqual(caught.exception.code, "INVALID_REQUEST")
                self.assertTrue(caught.exception.fields)

    def test_select_payload(self) -> None:
        item = api.select_payload(self.catalog, {"query": "PHC400AB95"})
        self.assertEqual(item["status"], "AMBIGUOUS")
        self.assertEqual([c["key"] for c in item["candidates"]],
                         ["PHC400AB95/7x10.7", "PHC400AB95/10x9.0"])
        self.assertIsNone(item["pile"])
        ok = api.select_payload(self.catalog, {"query": "PHC400AB95/7x10.7"})
        self.assertEqual(ok["status"], "OK")
        self.assertEqual(ok["pile"]["bars"], 7)
        bad = api.select_payload(self.catalog, {"query": "PHC400AB95/99x9.9"})
        self.assertEqual(bad["status"], "INVALID_INPUT")
        with self.assertRaises(api.ApiError):
            api.select_payload(self.catalog, {"query": 1})


class WebHttpTests(unittest.TestCase):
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

    def _call(self, method: str, path: str, payload: object | None = None,
              raw: bytes | None = None) -> tuple[int, dict, bytes]:
        data = raw if raw is not None else (
            json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def _json(self, method: str, path: str, payload: object | None = None,
              raw: bytes | None = None) -> tuple[int, dict]:
        status, _headers, body = self._call(method, path, payload, raw)
        return status, json.loads(body.decode("utf-8"))

    def test_meta_catalog_and_index(self) -> None:
        status, meta = self._json("GET", "/api/meta")
        self.assertEqual(status, 200)
        self.assertEqual(meta["method"], "PHC-23G409-R1")
        self.assertEqual(meta["total_keys"], 69)
        self.assertEqual([p["value"] for p in meta["processes"]],
                         ["hammer", "side_press", "top_press"])
        self.assertIn("二a", meta["environments"])
        status, catalog = self._json("GET", "/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(catalog["total"], 69)
        first = catalog["piles"][0]
        self.assertIn("key", first)
        self.assertIn("pile_line", first)
        self.assertIn("pile", first)
        status, _headers, body = self._call("GET", "/")
        self.assertIn(status, (200, 503))
        if status == 200:
            self.assertIn("text/html", _headers.get("Content-Type", ""))

    def test_http_select_and_check(self) -> None:
        status, selected = self._json("POST", "/api/select", {"query": "PHC400AB95"})
        self.assertEqual(status, 200)
        self.assertEqual(selected["status"], "AMBIGUOUS")
        self.assertEqual(len(selected["candidates"]), 2)
        status, payload = self._json("POST", "/api/check", _request())
        self.assertEqual(status, 200)
        self.assertEqual(payload["result"]["conclusion"], "PASS")
        self.assertEqual(payload["view"]["verdict"]["tone"], "pass")
        self.assertEqual(payload["schema"], "phc-web-v1")

    def test_http_errors(self) -> None:
        status, error = self._json("GET", "/api/check")
        self.assertEqual(status, 405)
        self.assertEqual(error["error"]["code"], "METHOD_NOT_ALLOWED")
        status, error = self._json("POST", "/api/meta", {})
        self.assertEqual(status, 405)
        status, error = self._json("GET", "/api/unknown")
        self.assertEqual(status, 404)
        self.assertEqual(error["error"]["code"], "NOT_FOUND")
        status, error = self._json("POST", "/api/check", raw=b"{bad")
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["code"], "INVALID_JSON")
        status, error = self._json(
            "POST", "/api/check",
            raw=b'{"key":"PHC400AB95/7x10.7","options":{"process":"hammer","eta":NaN}}')
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["code"], "INVALID_JSON")
        status, error = self._json("POST", "/api/check", _request(options={"process": "hammer", "eta": "x"}))
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["code"], "INVALID_REQUEST")
        status, error = self._json("POST", "/api/select", {"query": 1})
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["fields"], ["query"])
        status, _headers, _body = self._call("GET", "/static/%2e%2e/web/api.py")
        self.assertEqual(status, 404)
        status, error = self._json("POST", "/api/check", raw=b"x" * (65 * 1024))
        self.assertEqual(status, 413)
        self.assertEqual(error["error"]["code"], "BODY_TOO_LARGE")


if __name__ == "__main__":
    unittest.main()
