#!/usr/bin/env python3
"""prompt_lint.py 的契约测试。

锁三件事：
1. 五件套缺项能被逐个指出，不是只给一个总分；
2. 悬空形容词/冲突密度/图标场景化只在证据成立时告警（同一行有锚点就不告警）；
3. `--strict` 才改退出码，普通模式永远 advisory。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import prompt_lint as PL  # noqa: E402

COMPLETE = """# B-home v1

产品：读点心，面向通勤碎片时间想读完长文的用户；场景是晚上 22 点。
结构：单列，首屏 1 个主卡 + 3 条列表；不用卡片墙。
第一眼主角：今晚这一篇的封面与标题。
主动作：唯一主按钮「现在读这篇」，琥珀色 #C46A2E。
信息优先级：标题 > 时长 > 来源；列表用 8dp 间距节奏，正文 15sp。
视觉：纸色 #F3EDE2、墨色 #1C1A17，圆角 12px，光源为夜读台灯。
比例 1024x1536，图内文字为中文示意，不得出现编造数据与伪控件。
"""


class LintTests(unittest.TestCase):
    def test_complete_prompt_has_no_missing_sections(self):
        report = PL.lint(COMPLETE)
        self.assertEqual(report["missing"], [])
        self.assertTrue(report["advisory"])
        self.assertEqual(report["schema"], PL.SCHEMA)

    def test_missing_sections_are_named(self):
        report = PL.lint("产品：一个阅读 App。视觉：暖色，精致。")
        keys = {row["key"] for row in report["missing"]}
        self.assertIn("structure", keys)
        self.assertIn("focal", keys)
        self.assertIn("action", keys)
        self.assertIn("hierarchy", keys)

    def test_vague_adjective_without_anchor_is_flagged(self):
        report = PL.lint("整体要高级、有质感。")
        codes = [w["code"] for w in report["warnings"]]
        self.assertIn("vague-adjective", codes)

    def test_vague_adjective_with_anchor_is_not_flagged(self):
        report = PL.lint("整体要高级：主色 #1C1A17 占 6%，间距 24px。")
        codes = [w["code"] for w in report["warnings"]]
        self.assertNotIn("vague-adjective", codes)

    def test_conflicting_density_is_flagged(self):
        report = PL.lint("首屏要高密度信息，同时大留白。")
        codes = [w["code"] for w in report["warnings"]]
        self.assertIn("conflicting-density", codes)

    def test_icon_prompt_with_scene_objects_is_flagged(self):
        report = PL.lint("App 图标：台灯、书、杯子、窗、月亮。")
        codes = [w["code"] for w in report["warnings"]]
        self.assertIn("icon-not-illustration", codes)
        self.assertIn("icon-scene-like", codes)

    def test_correct_icon_prompt_uses_icon_sections(self):
        icon = """读点心 App 图标（产品：稍后读；用户：通勤上班族），1024×1024 正方形。
一个核心母题：灯罩与翻开的书页合成一个剪影，只允许 3 个形状层。
配色：背景 #F3EDE2 + 母题 #1C1A17 + 强调 #C46A2E，最小线宽 ≥30px。
构图：母题位于中心 66% 安全区内。禁止文字、手机、UI、照片写实。
"""
        report = PL.lint(icon)
        self.assertEqual(report["missing"], [])
        codes = [w["code"] for w in report["warnings"]]
        self.assertNotIn("icon-not-illustration", codes)
        self.assertNotIn("icon-scene-like", codes)

    def test_boundary_and_forbidden_are_reported_when_absent(self):
        text = COMPLETE.replace("比例 1024x1536，图内文字为中文示意，", "").replace("不得出现", "")
        report = PL.lint(text)
        codes = [w["code"] for w in report["warnings"]]
        self.assertIn("boundary-missing", codes)
        self.assertIn("forbidden-missing", codes)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, "prompt_lint.py"), *args],
                              capture_output=True, text=True)

    def test_cli_is_advisory_by_default(self):
        path = self.dir / "p.md"
        path.write_text("产品：一个阅读 App。", encoding="utf-8")
        proc = self.run_cli("--prompt", str(path))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_strict_fails_on_missing_sections(self):
        path = self.dir / "p.md"
        path.write_text("产品：一个阅读 App。", encoding="utf-8")
        proc = self.run_cli("--prompt", str(path), "--strict")
        self.assertEqual(proc.returncode, 1)

    def test_json_output_has_no_verdict(self):
        path = self.dir / "p.md"
        path.write_text(COMPLETE, encoding="utf-8")
        out = self.dir / "lint.json"
        proc = self.run_cli("--prompt", str(path), "--out", str(out))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(out.read_text(encoding="utf-8"))
        blob = json.dumps(payload, ensure_ascii=False)
        for word in ("score", "pass", "fail"):
            self.assertNotIn(f'"{word}"', blob)

    def test_missing_prompt_file_exits_2(self):
        proc = self.run_cli("--prompt", str(self.dir / "nope.md"))
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
