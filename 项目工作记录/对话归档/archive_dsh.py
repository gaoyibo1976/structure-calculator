"""导出当前项目 DeepSeek Harness 会话的公开问答，按轮次去重。

主审及经用户授权的代主审在每轮结束前（含纯问答）运行本脚本，补录当前会话
已结束的公开问答；本轮正式回复在同一会话下次运行时落盘。读取本机 DSH
当前会话的压缩 JSONL，只处理已有 turn/end 的轮次；输出目录、分类和敏感行
过滤沿用 archive.py。本工具不归档推理、工具调用、系统提醒或后台任务通知。
"""
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

from archive import GROUPS, clean, session_category

ROOT = Path(__file__).resolve().parent

_NODE_UNZSTD = (
    "const fs=require('node:fs'),z=require('node:zlib');"
    "process.stdout.write(z.zstdDecompressSync(fs.readFileSync(process.argv[1])))"
)


def read_lines(path: Path) -> list[str]:
    """用 DSH 自带 Node 解压 session.v4.jsonl.zstd，逐行返回 JSON 文本。"""
    exe = os.environ.get("DSH_NODE_EXECUTABLE")
    if not exe:
        raise RuntimeError("缺少 DSH_NODE_EXECUTABLE，无法解压会话")
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    done = subprocess.run([exe, "-e", _NODE_UNZSTD, str(path)], env=env,
                          capture_output=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.decode("utf8", "replace")[:500])
    return done.stdout.decode("utf8").splitlines()


def _text(message: dict) -> str:
    return "\n".join(block.get("text", "") for block in message.get("content", [])
                     if block.get("type") == "text").strip()


def turns(lines: list[str]):
    """产出 (轮号, 本地时间戳, 会话 id, 用户问题, 正式答复, 结束原因)。"""
    current = None
    session_id = ""
    for line in lines:
        if not line:
            continue
        event = json.loads(line)
        kind = event.get("type")
        data = event.get("data") or {}
        if kind == "session":
            session_id = event.get("id", "")
        elif kind == "turn/start":
            current = dict(turn=data.get("turn"), time=event.get("time"),
                           questions=[], answer="", reason="")
        elif kind == "user/message" and current is not None:
            if (data.get("source") or {}).get("kind") == "user":
                text = _text(data)
                if text:
                    current["questions"].append(text)
        elif kind == "assistant/message" and current is not None:
            blocks = (data.get("message") or {}).get("content", [])
            if not any(block.get("type") == "tool-call" for block in blocks):
                text = _text({"content": blocks})
                if text:
                    current["answer"] = text
        elif kind == "turn/end" and current is not None:
            reason = (data.get("reason") or {}).get("kind", "")
            if current["questions"]:
                yield (current["turn"], current["time"], session_id,
                       "\n\n".join(current["questions"]), current["answer"], reason)
            current = None


def export_lines(lines: list[str], root: Path = ROOT) -> tuple[int, int]:
    """导出已结束轮次，返回 (已结束轮次数, 新写入文件数)。重复执行不覆盖。"""
    count = added = 0
    items = list(turns(lines))
    group = session_category([q for _, _, _, q, a, _ in items],
                             [a for _, _, _, q, a, _ in items])
    for turn, millis, session_id, question, answer, reason in items:
        count += 1
        stamp = datetime.fromtimestamp(millis / 1000).astimezone().isoformat(timespec="seconds")
        name = f"{stamp[:10]}-dsh-{session_id}-turn{turn}.md"
        matches = [g for g in GROUPS if (root / g / name).exists()]
        if matches:
            if group not in matches:  # 旧版按轮分类留下的同会话文件，迁到会话目录
                (root / group).mkdir(parents=True, exist_ok=True)
                (root / matches[0] / name).replace(root / group / name)
            continue
        if reason != "completed":
            answer = "【本轮被中断，无正式回复】"
        elif not answer:
            answer = "【本轮无正式回复】"
        folder = root / group
        folder.mkdir(parents=True, exist_ok=True)
        body = (f"# {stamp}\n\n## 用户\n\n{clean(question)}\n\n"
                f"## DeepSeek Flash（代主审）\n\n{clean(answer)}\n")
        with (folder / name).open("x", encoding="utf8") as out:
            out.write(body)
        added += 1
    return count, added


def session_file() -> Path:
    home = Path(os.environ.get("DSH_HOME", Path.home() / ".dsh"))
    session_id = os.environ.get("DSH_SESSION_ID", "")
    hits = list((home / "sessions").glob(f"*/{session_id}/session.v4.jsonl.zstd"))
    if not session_id or len(hits) != 1:
        raise SystemExit("未找到唯一的当前 DSH 会话")
    return hits[0]


if __name__ == "__main__":
    lines = read_lines(session_file())
    meta = json.loads(lines[0])
    if meta.get("type") != "session" or Path(meta.get("cwd", "")).resolve() != ROOT.parents[1]:
        raise SystemExit("会话目录与项目根目录不符，已停止。")
    print("completed, added:", export_lines(lines))
