"""DSH 主审同轮自动归档：等当前轮 turn/end 落盘后立即导出该轮。

在最终回复发出前以后台进程运行：
    python -B 项目工作记录/对话归档/archive_dsh_autoclose.py --turn 18
只调用 archive_dsh 的只读解析与 export_lines，不读取推理/工具内容、不覆盖已有正文。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import archive_dsh  # noqa: E402


def ended(lines: list[str], turn: int) -> bool:
    """当前轮已有 turn/end 即表示正式答复已落盘，可以导出。"""
    for line in lines:
        event = json.loads(line)
        if (event.get("type") == "turn/end"
                and (event.get("data") or {}).get("turn") == turn):
            return True
    return False


def wait_for_turn(turn: int, *, timeout: float = 900.0, interval: float = 0.5,
                  session_path: Path | None = None) -> tuple[int, int]:
    """轮询会话文件；检测到本轮 turn/end 后执行与 archive_dsh 相同的导出。"""
    path = session_path or archive_dsh.session_file()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        lines = archive_dsh.read_lines(path)
        if ended(lines, turn):
            return archive_dsh.export_lines(lines)
        time.sleep(interval)
    raise TimeoutError(f"等待第 {turn} 轮 turn/end 超时")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, required=True, help="当前尚未结束的 DSH 轮号")
    parser.add_argument("--timeout", type=float, default=900.0)
    args = parser.parse_args(argv)
    try:
        count, added = wait_for_turn(args.turn, timeout=args.timeout)
    except TimeoutError as exc:
        print(str(exc), file=sys.stderr, flush=True)
        return 1
    print(f"turn {args.turn}: completed, added: ({count}, {added})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
