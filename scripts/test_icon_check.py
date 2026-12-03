#!/usr/bin/env python3
"""icon_check.py 的契约测试。

锁三件事：
1. 每个请求尺寸都真的导出成文件，且各自 sha256 不同；
2. 缩小时的细节损失能被量出来（细线图在 16px 的相关系数明显低于 512px）；
3. 输出只有事实，不含 pass/fail/score；非法输入退出码 2。
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import icon_check as IC  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402


def make_block_icon(path: Path, size=1024) -> Path:
    im = Image.new("RGBA", (size, size), (243, 237, 226, 255))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((300, 300, 724, 724), radius=96, fill=(196, 106, 46, 255))
    im.save(path)
    return path


def make_thin_lines(path: Path, size=1024, step=8) -> Path:
    im = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    draw = ImageDraw.Draw(im)
    for x in range(0, size, step):
        draw.line((x, 0, x, size), fill=(20, 20, 20, 255), width=1)
    im.save(path)
    return path


class FactsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_exports_every_size_with_distinct_hash(self):
        src = make_block_icon(self.dir / "icon.png")
        report = IC.analyze(src, [1024, 48, 16], self.dir / "out")
        sizes = [row["size"] for row in report["exports"]]
        self.assertEqual(sizes, [1024, 48, 16])
        hashes = {row["sha256"] for row in report["exports"]}
        self.assertEqual(len(hashes), 3)
        for row in report["exports"]:
            self.assertTrue(Path(row["path"]).is_file())
            with Image.open(row["path"]) as exported:
                self.assertEqual(exported.size, (row["size"], row["size"]))
            self.assertIn("unique_colors", row)
            self.assertIn("roundtrip_correlation", row)

    def test_content_bbox_reports_safe_zone(self):
        src = make_block_icon(self.dir / "icon.png")
        report = IC.analyze(src, [1024], self.dir / "out")
        content = report["source"]["content"]
        self.assertTrue(content["inside_safe_zone"])
        self.assertFalse(content["touches_edge"])
        self.assertGreater(content["ink_ratio"], 0.1)
        self.assertEqual(report["source"]["background"]["hex"], "#F3EDE2")

    def test_thin_lines_lose_detail_at_small_size(self):
        src = make_thin_lines(self.dir / "lines.png")
        report = IC.analyze(src, [512, 16], self.dir / "out")
        by_size = {row["size"]: row for row in report["exports"]}
        self.assertLess(by_size[16]["roundtrip_correlation"],
                        by_size[512]["roundtrip_correlation"])
        self.assertLess(by_size[16]["unique_colors"], by_size[512]["unique_colors"])

    def test_report_has_no_verdict(self):
        src = make_block_icon(self.dir / "icon.png")
        report = IC.analyze(src, [48], self.dir / "out")
        self.assertIsNone(report["verdict"])
        self.assertTrue(report["advisory"])
        blob = json.dumps(report, ensure_ascii=False)
        for word in ('"pass"', '"fail"', '"score"', "合格"):
            self.assertNotIn(word, blob)

    def test_missing_file_fails_closed(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                IC.analyze(self.dir / "nope.png", [48], self.dir / "out")
        self.assertEqual(ctx.exception.code, 2)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_cli_writes_facts_and_exports(self):
        src = make_block_icon(self.dir / "icon.png")
        out_dir = self.dir / "shots"
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "icon_check.py"),
             "--image", str(src), "--out-dir", str(out_dir), "--sizes", "1024,48,16"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads((out_dir / "icon-facts.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], IC.SCHEMA)
        self.assertEqual(len(payload["exports"]), 3)
        self.assertTrue((out_dir / "icon-16.png").is_file())

    def test_bad_size_exits_2(self):
        src = make_block_icon(self.dir / "icon.png", size=64)
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "icon_check.py"),
             "--image", str(src), "--out-dir", str(self.dir / "o"), "--sizes", "abc"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
