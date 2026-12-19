"""仅导出当前项目会话的公开问答，按轮次去重。"""
import json
import os
import re
from datetime import datetime
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parent
GROUPS = ("管桩项目", "钢结构项目", "项目管理")
PILE = re.compile(r"管桩|23G409|PHC|foundation", re.I)
STEEL = re.compile(r"檩条|钢梁|钢结构|PKPM|purlin", re.I)


def question(text):
    text = text.strip()
    if text.startswith(("# AGENTS.md instructions", "<environment_context>", "<INSTRUCTIONS>")):
        return ""
    if text.startswith("<send_user_message_question_reply>"):
        answers = json.loads(text.split(">", 1)[1].split("</", 1)[0])
        return "\n".join(x["answer"] for x in answers)
    if text.startswith("# Files mentioned by the user:"):
        return text.partition("## My request:")[2].strip() or "【仅附件，未归档】"
    return text


def clean(text):
    text = re.sub(r"(?is)-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|\Z)", "【密钥已隐藏】", text)
    text = re.sub(r"(?im)^.*(?:password|密码|口令|密钥|api[_ -]?key|access_token|authorization|token)\s*[:=：].*$", "【敏感行已隐藏】", text)
    text = re.sub(r"(?i)(?:sk-|gh[pousr]_|github_pat_|bearer\s+)[\w.-]{8,}|https?://[^/\s]+@|data:\S+;base64,\S+", "【凭据或附件已隐藏】", text)
    return re.sub(r"(?i)[a-z]:[\\/]Users[\\/][^\\/\s]+", "~", text)


def category(q, a, previous):
    if re.search(r"git|分支|推送|提交|远端|对话|归档|额度|token|同步|工作目录", q, re.I):
        return GROUPS[2]
    for text in (q, a):
        pile = PILE.search(text)
        steel = STEEL.search(text)
        if pile or steel:
            return GROUPS[2] if pile and steel else GROUPS[0 if pile else 1]
    return previous


def _hits(texts, pattern):
    return sum(len(pattern.findall(text or "")) for text in texts)


def session_category(questions, answers=()):
    """按整个会话的用户提问给会话定一次目录，同一会话各轮始终同组。

    先数用户提问中的项目词，项目词多者归该项目；项目词为 0 时用答复回退。
    两项目词数打平（含都未出现）归项目管理。管理类关键词只随项目管理默认归类，
    不再让 token、git、归档等单个词把同一会话的其它轮次搬到项目管理。
    """
    pile = _hits(questions, PILE)
    steel = _hits(questions, STEEL)
    if pile == 0 and steel == 0:
        pile = _hits(answers, PILE)
        steel = _hits(answers, STEEL)
    if pile > steel:
        return GROUPS[0]
    if steel > pile:
        return GROUPS[1]
    return GROUPS[2]


def turns(lines):
    current = None
    for line in lines:
        if not line.endswith("\n"):
            break  # 活动文件可能只写入了半行
        event = json.loads(line)
        m = event.get("payload") or {}
        kind = m.get("type")
        if event["type"] == "event_msg" and kind == "task_started":
            current = str(UUID(m["turn_id"]))
            stamp = datetime.fromisoformat(event["timestamp"]).astimezone().isoformat(timespec="seconds")
            questions, answer = [], ""
        elif current and event["type"] == "response_item" and kind == "message":
            role = m.get("role")
            if role == "user":
                q = question("\n".join(x["text"] for x in m["content"] if x.get("type") == "input_text"))
                if q:
                    questions.append(q)
            elif role == "assistant" and m.get("phase") == "final_answer":
                answer = "\n".join(x["text"] for x in m["content"] if x.get("type") == "output_text")
        elif current and event["type"] == "event_msg" and kind == "task_complete":
            if questions:
                yield current, stamp, "\n\n".join(questions), answer or "【本轮无正式回复】"
            current = None


def export(source, root=ROOT):
    count = added = 0
    with source.open(encoding="utf-8") as stream:
        items = list(turns(stream))
    group = session_category([q for _, _, q, a in items], [a for _, _, q, a in items])
    for uid, stamp, q, a in items:
        count += 1
        name = stamp[:10] + "-" + uid + ".md"
        matches = [g for g in GROUPS if (root / g / name).exists()]
        if matches:
            if group not in matches:  # 旧版按轮分类留下的同会话文件，迁到会话目录
                (root / group).mkdir(parents=True, exist_ok=True)
                (root / matches[0] / name).replace(root / group / name)
            continue
        folder = root / group
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        body = f"# {stamp}\n\n## 用户\n\n{clean(q)}\n\n## Codex\n\n{clean(a)}\n"
        with path.open("x", encoding="utf-8") as out:
            out.write(body)
        added += 1
    return count, added


if __name__ == "__main__":
    thread = str(UUID(os.environ["CODEX_THREAD_ID"]))
    sessions = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    source, = sessions.glob(f"*/*/*/*-{thread}.jsonl")
    with source.open(encoding="utf-8") as stream:
        meta = json.loads(next(stream))
    if meta["type"] != "session_meta" or Path(meta["payload"]["cwd"]).resolve() != ROOT.parents[1]:
        raise SystemExit("会话目录与项目根目录不符，已停止。")
    print("completed, added:", export(source))
