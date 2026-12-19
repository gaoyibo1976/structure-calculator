"""本地启动 PHC Web 界面：python -B -m foundation.web [--port 8765] [--no-browser]."""
from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from . import api
from .server import create_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -B -m foundation.web",
        description="PHC 管桩本地 Web 界面（仅监听 127.0.0.1，仅标准库）",
    )
    parser.add_argument("--port", type=int, default=8765,
                        help="监听端口，默认 8765；0 表示由系统选择空闲端口")
    parser.add_argument("--inputs", type=Path, default=None,
                        help="桩库 JSON 路径，默认 foundation/data/inputs/full_phc.json")
    parser.add_argument("--no-browser", action="store_true",
                        help="启动后不自动打开浏览器")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        print("端口须在 0～65535 之间", file=sys.stderr)
        return 2
    inputs = args.inputs if args.inputs is not None else api.default_inputs_path()
    try:
        server = create_server("127.0.0.1", args.port, inputs)
    except (OSError, ValueError) as exc:
        print(f"启动失败：{exc}", file=sys.stderr)
        return 2
    host, port = server.server_address[:2]
    url = f"http://127.0.0.1:{port}/"
    print(f"PHC 管桩 Web 界面：{url}")
    print("仅监听本机 127.0.0.1；按 Ctrl+C 停止。", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
