import json
import tempfile
import unittest
from pathlib import Path

from archive_dsh import export_lines
from archive_dsh_autoclose import ended


def row(kind, timestamp=1797653509000, **data):
    return json.dumps(dict(type=kind, time=timestamp, data=data), ensure_ascii=False)


def user(text, kind="user"):
    return row("user/message", content=[dict(type="text", text=text)], source=dict(kind=kind))


def assistant(text, tool=False):
    blocks = [dict(type="reasoning", text="内部推理")]
    if text:
        blocks.append(dict(type="text", text=text))
    if tool:
        blocks.append(dict(type="tool-call", name="pwsh"))
    return row("assistant/message", message=dict(content=blocks))


def event(kind, **data):
    return json.dumps(dict(type=kind, time=1797653509000, data=data), ensure_ascii=False)


class DshArchiveTests(unittest.TestCase):
    def test_only_completed_public_turns(self):
        lines = [
            json.dumps(dict(type="session", id="session-test-1", cwd=".")),
            event("turn/start", turn=1), user("第一问", kind="user"),
            user("系统提醒", kind="time-context"), assistant("", tool=True),
            event("turn/end", reason=dict(kind="aborted")),
            event("turn/start", turn=2), user("管桩第二问"),
            assistant("工具调用中的文字", tool=True), assistant("正式答复：完成"),
            event("turn/end", reason=dict(kind="completed")),
            event("turn/start", turn=3), user("尚未结束"), assistant("进行中"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(export_lines(lines, root), (2, 2))
            self.assertEqual(export_lines(lines, root), (2, 0))
            bodies = list(root.rglob("*.md"))
            self.assertEqual(len(bodies), 2)
            text = "\n".join(p.read_text(encoding="utf8") for p in bodies)
            self.assertIn("第一问", text)
            self.assertIn("本轮被中断", text)
            self.assertIn("正式答复：完成", text)
            self.assertNotIn("系统提醒", text)
            self.assertNotIn("内部推理", text)
            self.assertNotIn("工具调用中的文字", text)
            self.assertNotIn("尚未结束", text)
            self.assertTrue(any("dsh-session-test-1-turn2.md" in p.name for p in bodies))
            self.assertEqual(len(list((root / "管桩项目").glob("*.md"))), 2)

    def test_same_session_stays_in_one_group(self):
        lines = [
            json.dumps(dict(type="session", id="session-test-2", cwd=".")),
            event("turn/start", turn=1), user("管桩承载力怎么算"), assistant("正式答复一"),
            event("turn/end", reason=dict(kind="completed")),
            event("turn/start", turn=2), user("你的 token 台账呢"), assistant("正式答复二：仍是管桩会话"),
            event("turn/end", reason=dict(kind="completed")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(export_lines(lines, root), (2, 2))
            self.assertEqual(len(list((root / "管桩项目").glob("*.md"))), 2)
            self.assertFalse((root / "项目管理").exists())


class DshAutoCloseTests(unittest.TestCase):
    def test_only_target_turn_ended(self):
        lines = [
            event("turn/start", turn=1), user("管桩第一问"), assistant("第一答复"),
            event("turn/end", turn=1, reason=dict(kind="completed")),
            event("turn/start", turn=2), user("管桩第二问"), assistant("第二答复"),
        ]
        self.assertTrue(ended(lines, 1))
        self.assertFalse(ended(lines, 2))
        lines.append(event("turn/end", turn=2, reason=dict(kind="completed")))
        self.assertTrue(ended(lines, 2))


if __name__ == "__main__":
    unittest.main()
