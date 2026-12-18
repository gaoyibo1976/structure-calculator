# -*- coding: utf-8 -*-
"""檩条防火界面启动回归：通过真正的启动界面.bat 访问网页并执行一次验算。"""
import json
import os
import socket
import subprocess
import time
import unittest
import urllib.request


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PURLIN_DIR = os.path.join(ROOT, 'steel', 'purlin_fire')
BAT = os.path.join(PURLIN_DIR, '启动界面.bat')


class BatchStaticTest(unittest.TestCase):

    def test_batch_is_utf8_no_bom_and_sets_console_codepage(self):
        with open(BAT, 'rb') as fh:
            raw = fh.read()
        self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
        text = raw.decode('utf-8')
        self.assertTrue(text.startswith('@echo off'))
        for required in ('chcp 65001', 'PYTHONUTF8', 'PYTHONIOENCODING',
                         'gui.py', 'if not "%RC%"=="0"', 'PURLIN_PYTHON'):
            self.assertIn(required, text)


@unittest.skipUnless(os.name == 'nt', '启动界面.bat 为 Windows 批处理')
class RunningGuiStartupTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        cls.port = sock.getsockname()[1]
        sock.close()
        cls.base = 'http://127.0.0.1:%d' % cls.port
        cls.proc = subprocess.Popen(
            ['cmd.exe', '/d', '/c', 'call', '启动界面.bat', '--no-browser',
             '--port', str(cls.port)],
            cwd=PURLIN_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 25.0
        cls.meta = None
        while time.time() < deadline:
            if cls.proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(cls.base + '/api/meta', timeout=2) as r:
                    cls.meta = json.loads(r.read().decode('utf-8'))
                break
            except Exception:
                time.sleep(0.2)
        if cls.meta is None:
            cls._stop()
            raise RuntimeError('启动界面.bat 未能在25秒内提供 /api/meta')

    @classmethod
    def _stop(cls):
        if cls.proc.poll() is None:
            subprocess.call(['taskkill', '/PID', str(cls.proc.pid), '/T', '/F'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            cls.proc.wait(timeout=10)
        except Exception:
            cls.proc.kill()

    @classmethod
    def tearDownClass(cls):
        cls._stop()
        if cls.proc.stdout is not None:
            out = cls.proc.stdout.read()
            cls.stdout_text = out.decode('utf-8', errors='strict')
            cls.proc.stdout.close()
            if '使用解释器' not in cls.stdout_text or '网页界面已启动' not in cls.stdout_text:
                raise AssertionError('启动提示不是可读的 UTF-8 中文输出：%r' % cls.stdout_text[:500])

    def test_index_and_meta_are_available(self):
        with urllib.request.urlopen(self.base + '/', timeout=5) as r:
            self.assertEqual(r.status, 200)
            body = r.read().decode('utf-8')
        self.assertIn('<title>檩条耐火验算', body)
        self.assertIsInstance(self.meta, dict)
        self.assertTrue(self.meta.get('default'))
        self.assertIn('areas', self.meta)

    def test_default_case_can_be_calculated_via_api(self):
        payload = json.dumps(self.meta['default'], ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(self.base + '/api/calc', data=payload,
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=90) as r:
            self.assertEqual(r.status, 200)
            result = json.loads(r.read().decode('utf-8'))
        self.assertTrue(result.get('ok'), result.get('error'))
        self.assertIn('summary', result)
        self.assertTrue(result.get('report'))
        self.assertTrue(str(result.get('chart', '')).startswith('data:image/png;base64,'))

    def test_section_factor_switch_after_warmup(self):
        # PF-01：同一服务和同一截面，比较正反两种切换顺序下的两条曲线。
        def calculate(mode, value):
            case = dict(self.meta['default'], fv_mode=mode, fv_override=value,
                        protection={'kind': 'expanding', 'Ri': 0.20})
            req = urllib.request.Request(self.base + '/api/calc',
                                         data=json.dumps(case).encode('utf-8'),
                                         headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=90) as response:
                data = json.load(response)
            self.assertTrue(data['ok'])
            result = data['summary']
            self.assertEqual(result['F_V_mode'], mode)
            self.assertIn('F/V = %.2f' % result['F_V'], data['report'])
            return result

        contour = calculate('code4', None)
        manual = calculate('override', 200)
        self.assertEqual(calculate('override', 350)['F_V'], 350)
        self.assertEqual(contour, calculate('code4', None))
        self.assertEqual(manual, calculate('override', 200))
        self.assertAlmostEqual(contour['F_V'], 841.3635, places=3)
        self.assertEqual(manual['F_V'], 200)
        self.assertFalse(contour['standard']['pass'])
        self.assertTrue(manual['standard']['pass'])

    def test_service_stays_running_until_closed(self):
        # 正常启动提示的可读性在 tearDownClass 关闭进程后检查。
        self.assertIsNone(self.proc.poll(), '界面服务在测试过程中不应提前退出')


if __name__ == '__main__':
    unittest.main()
