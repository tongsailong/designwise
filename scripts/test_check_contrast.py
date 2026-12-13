#!/usr/bin/env python3
"""check-contrast.py 的退出码契约：0 通过 / 1 阻断 / 2 输入错误。

对比度是交付包里少数可以机械判定的门槛；测试守的是「不合格真的拦、输入错误不算通过」，
不证明设计质量。
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check-contrast.py")


class CheckContrastTest(unittest.TestCase):
    def run_pairs(self, pairs):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairs.json"
            path.write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), str(path)],
                                  capture_output=True, text=True)

    def test_text_pass_exits_zero(self):
        proc = self.run_pairs([
            {"name": "主文字", "fg": "#111418", "bg": "#F4F5F3", "tier": "text"},
        ])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("PASS", proc.stdout)

    def test_text_fail_exits_one(self):
        proc = self.run_pairs([
            {"name": "灰字", "fg": "#888888", "bg": "#999999", "tier": "text"},
        ])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stdout)

    def test_large_text_threshold_is_three(self):
        # 3.03:1 未达正文 4.5，但达到大字 3.0；字号 24px 应判大字通过。
        proc = self.run_pairs([
            {"name": "大字", "fg": "#949494", "bg": "#FFFFFF", "tier": "text", "size": 24},
        ])
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("text(large)", proc.stdout)

    def test_same_color_as_body_text_still_fails(self):
        # 同一对比度按正文判必须失败：字号字段不能被忽略。
        proc = self.run_pairs([
            {"name": "小字", "fg": "#949494", "bg": "#FFFFFF", "tier": "text", "size": 14},
        ])
        self.assertEqual(proc.returncode, 1)

    def test_graphic_fail_exits_one(self):
        proc = self.run_pairs([
            {"name": "图标", "fg": "#AAAAAA", "bg": "#FFFFFF", "tier": "graphic"},
        ])
        self.assertEqual(proc.returncode, 1)

    def test_decorative_has_no_threshold(self):
        proc = self.run_pairs([
            {"name": "装饰线", "fg": "#EEEEEE", "bg": "#FFFFFF", "tier": "decorative"},
        ])
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_invalid_hex_is_input_error_not_pass(self):
        proc = self.run_pairs([
            {"name": "坏色值", "fg": "#12345", "bg": "#FFFFFF", "tier": "text"},
        ])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("非法 HEX", proc.stdout)

    def test_missing_color_is_input_error(self):
        proc = self.run_pairs([{"name": "缺背景", "fg": "#111111", "tier": "text"}])
        self.assertEqual(proc.returncode, 2)

    def test_empty_array_is_input_error(self):
        proc = self.run_pairs([])
        self.assertEqual(proc.returncode, 2)

    def test_malformed_json_is_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairs.json"
            path.write_text("{not json", encoding="utf-8")
            proc = subprocess.run([sys.executable, str(SCRIPT), str(path)],
                                  capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
