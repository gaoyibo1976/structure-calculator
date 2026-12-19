"""PHC Web 第一阶段本地 HTTP 服务（仅标准库）。

只监听 127.0.0.1（由 __main__ 固定）；提供静态页面与 /api/* JSON 接口。
所有计算都委托 foundation.main.service，本模块不复制任何求解或判定。
"""
from __future__ import annotations

import json
import mimetypes
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from foundation.main.atlas_catalog import load_catalog as load_strict_catalog

from . import api

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 64 * 1024
MAX_DRAIN_BYTES = 1024 * 1024
JSON_TYPE = "application/json; charset=utf-8"
TEXT_TYPE = "text/plain; charset=utf-8"
HTML_TYPE = "text/html; charset=utf-8"

_GET_ONLY = ("/api/meta", "/api/catalog")
_POST_ONLY = ("/api/select", "/api/check", "/api/report.html")


class _Handler(BaseHTTPRequestHandler):
    server_version = "PHCWeb/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if getattr(self.server, "quiet", False):
            return
        super().log_message(format, *args)

    # ---- 响应 ---------------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str,
              extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: Any,
                   extra: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._send(status, body, JSON_TYPE, extra)

    def _send_error(self, status: int, code: str, message: str,
                    fields: list[str] | None = None,
                    extra: dict[str, str] | None = None) -> None:
        self._send_json(status, {"error": {"code": code, "message": message,
                                           "fields": list(fields or [])}}, extra)

    # ---- GET ----------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if path == "/":
            self._serve_index()
            return
        if path.startswith("/static/"):
            self._serve_static(path)
            return
        if path in _GET_ONLY:
            try:
                if path == "/api/meta":
                    payload = api.meta_payload(self.server.inputs_path,
                                               self.server.catalog)  # type: ignore[attr-defined]
                else:
                    payload = api.catalog_payload(self.server.catalog)  # type: ignore[attr-defined]
                self._send_json(200, payload)
            except Exception:
                traceback.print_exc()
                self._send_error(500, "INTERNAL_ERROR", "服务器内部错误，请查看终端输出")
            return
        if path in _POST_ONLY:
            self._send_error(405, "METHOD_NOT_ALLOWED", "该接口只接受 POST", extra={"Allow": "POST"})
            return
        if path.startswith("/api/"):
            self._send_error(404, "NOT_FOUND", "接口不存在")
            return
        self._send(404, "未找到页面\n".encode("utf-8"), TEXT_TYPE)

    def _serve_index(self) -> None:
        index = STATIC_DIR / "index.html"
        if not index.is_file():
            self._send(503, "前端页面尚未安装。\n".encode("utf-8"), TEXT_TYPE)
            return
        self._send(200, index.read_bytes(), HTML_TYPE)

    def _serve_static(self, path: str) -> None:
        name = unquote(path[len("/static/"):])
        if (not name or "/" in name or "\\" in name
                or name.startswith(".") or name in (".", "..")):
            self._send(404, "未找到资源\n".encode("utf-8"), TEXT_TYPE)
            return
        target = STATIC_DIR / name
        if not target.is_file():
            self._send(404, "未找到资源\n".encode("utf-8"), TEXT_TYPE)
            return
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    # ---- POST ---------------------------------------------------------
    def do_POST(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if path not in _POST_ONLY:
            if path in _GET_ONLY:
                self._send_error(405, "METHOD_NOT_ALLOWED", "该接口只接受 GET",
                                 extra={"Allow": "GET"})
            elif path.startswith("/api/"):
                self._send_error(404, "NOT_FOUND", "接口不存在")
            else:
                self._send(404, "未找到页面\n".encode("utf-8"), TEXT_TYPE)
            return
        try:
            raw = self._read_json()
            if path == "/api/select":
                self._send_json(200, api.select_payload(self.server.catalog, raw))  # type: ignore[attr-defined]
                return
            payload = api.check_payload(
                self.server.catalog, self.server.inputs_path, raw,  # type: ignore[attr-defined]
            )
            if path == "/api/check":
                self._send_json(200, payload)
                return
            try:
                from . import report_html
            except ImportError:
                self._send_error(503, "REPORT_RENDERER_MISSING", "HTML 报告渲染器尚未安装")
                return
            html = report_html.render_report_html(payload["view"])
            self._send(200, html.encode("utf-8"), HTML_TYPE)
        except api.ApiError as exc:
            self._send_json(exc.status, exc.payload())
        except Exception:
            traceback.print_exc()
            self._send_error(500, "INTERNAL_ERROR", "服务器内部错误，请查看终端输出")

    def _read_json(self) -> Any:
        header = self.headers.get("Content-Length")
        if header is None:
            raise api.ApiError("INVALID_REQUEST", "缺少 Content-Length", fields=[])
        try:
            length = int(header)
        except ValueError as exc:
            raise api.ApiError("INVALID_REQUEST", "Content-Length 非法") from exc
        if length < 0:
            raise api.ApiError("INVALID_REQUEST", "Content-Length 非法")
        if length > MAX_BODY_BYTES:
            # 小超限请求先读掉请求体，避免客户端仍在发送时连接被关闭（Windows 会报连接中止）。
            if length <= MAX_DRAIN_BYTES:
                self.rfile.read(length)
            else:
                self.close_connection = True
            raise api.ApiError("BODY_TOO_LARGE", "请求体超过 64 KiB", status=413)
        body = self.rfile.read(length)
        if len(body) != length:
            raise api.ApiError("INVALID_REQUEST", "请求体不完整")
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise api.ApiError("INVALID_JSON", "请求体须为 UTF-8 JSON") from exc

        def _reject_constant(token: str) -> None:
            raise ValueError(f"不接受非有限数值：{token}")

        try:
            return json.loads(text, parse_constant=_reject_constant)
        except ValueError as exc:
            raise api.ApiError("INVALID_JSON", f"请求体不是合法 JSON：{exc}") from exc


def create_server(host: str = "127.0.0.1", port: int = 8765,
                  inputs_path: Path | str | None = None, *,
                  quiet: bool = False) -> ThreadingHTTPServer:
    """装载桩库并创建服务；端口被占用等 OSError 原样抛给调用方。"""
    path = Path(inputs_path) if inputs_path is not None else api.default_inputs_path()
    catalog = load_strict_catalog(path)
    server = ThreadingHTTPServer((host, port), _Handler)
    server.daemon_threads = True
    server.catalog = catalog          # type: ignore[attr-defined]
    server.inputs_path = path         # type: ignore[attr-defined]
    server.quiet = quiet              # type: ignore[attr-defined]
    return server
