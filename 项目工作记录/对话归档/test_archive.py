import json
import tempfile
import unittest
from pathlib import Path

from archive import clean, export, question, category


class ArchiveTests(unittest.TestCase):
    def test_filter(self):
        self.assertEqual(question("# AGENTS.md instructions for x"), "")
        self.assertEqual(question("# Files mentioned by the user: x\n## My request: 你好"), "你好")
        self.assertNotIn("secret", clean("密码：secret\nBearer secret12345"))
        self.assertEqual(category("檩条", "", ""), "钢结构项目")

    def test_repeat(self):
        def row(kind, **payload):
            return json.dumps(dict(type=kind, timestamp="2026-12-19T01:00:00Z", payload=payload)) + "\n"

        def msg(role, text, phase=None):
            return row("response_item", type="message", role=role, phase=phase,
                       content=[dict(type="input_text" if role == "user" else "output_text", text=text)])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "session"
            start = row("event_msg", type="task_started", turn_id="1"*32)
            src.write_text(start + msg("user", "管桩") + msg("assistant", "隐藏", "commentary")
                           + msg("assistant", "完成", "final_answer") + row("event_msg", type="task_complete")
                           + start + msg("user", "隐藏") + "{", encoding="utf8")
            self.assertEqual(export(src, root), (1, 1))
            self.assertEqual(export(src, root), (1, 0))
            body = next((root / "管桩项目").glob("*.md")).read_text(encoding="utf8")
            self.assertIn("完成", body)
            self.assertNotIn("隐藏", body)
