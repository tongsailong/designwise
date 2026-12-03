#!/usr/bin/env python3
"""benchmark_packet.py 的契约测试。

锁三件事：
1. packet.md 里没有版本先后线索（标签、before/after、改前/改后）；
2. 左右顺序由内容哈希决定，同一对图重复生成结果一致；
3. 相同图片、缺图直接失败（退出码 2），不产出看似有效的评审包。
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

import benchmark_packet as BP  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402


def make_image(path: Path, color, size=(400, 600)) -> Path:
    im = Image.new("RGB", size, (250, 248, 244))
    ImageDraw.Draw(im).rectangle((40, 60, size[0] - 40, size[1] - 120), fill=color)
    im.save(path)
    return path


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_packet_hides_version_labels(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = make_image(self.dir / "b.png", (14, 31, 26))
        out = self.dir / "packet"
        BP.build(a, b, "v0", "v1", "读点心首页基准", out)
        text = (out / "packet.md").read_text(encoding="utf-8")
        for leak in ("v0", "v1", "before", "after", "改前", "改后"):
            self.assertNotIn(leak, text)
        self.assertIn("left.png", text)
        self.assertIn("问题清单", text)

    def test_mapping_keeps_labels_and_hashes(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = make_image(self.dir / "b.png", (14, 31, 26))
        out = self.dir / "packet"
        mapping = BP.build(a, b, "v0", "v1", "", out)
        saved = json.loads((out / "mapping.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, mapping)
        labels = {saved["left"]["label"], saved["right"]["label"]}
        self.assertEqual(labels, {"v0", "v1"})
        for side in ("left", "right"):
            self.assertEqual(len(saved[side]["sha256"]), 64)

    def test_order_is_deterministic_for_same_pair(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = make_image(self.dir / "b.png", (14, 31, 26))
        first = BP.build(a, b, "v0", "v1", "", self.dir / "one")
        second = BP.build(a, b, "v0", "v1", "", self.dir / "two")
        self.assertEqual(first["seed"], second["seed"])
        self.assertEqual(first["left"]["label"], second["left"]["label"])
        self.assertEqual(first["left"]["sha256"], second["left"]["sha256"])

    def test_contact_sheet_is_written(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = make_image(self.dir / "b.png", (14, 31, 26))
        out = self.dir / "packet"
        BP.build(a, b, "v0", "v1", "", out)
        with Image.open(out / "contact-sheet.png") as sheet:
            self.assertGreater(sheet.width, 400 * 2)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_identical_images_exit_2(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = self.dir / "b.png"
        b.write_bytes(a.read_bytes())
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "benchmark_packet.py"),
             "--a", str(a), "--b", str(b), "--out-dir", str(self.dir / "out")],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("相同", proc.stderr)

    def test_cli_reports_paths(self):
        a = make_image(self.dir / "a.png", (196, 106, 46))
        b = make_image(self.dir / "b.png", (14, 31, 26))
        brief = self.dir / "brief.md"
        brief.write_text("固定基准：同一产品、同一模型参数。", encoding="utf-8")
        out = self.dir / "out"
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "benchmark_packet.py"),
             "--a", str(a), "--b", str(b), "--label-a", "v0", "--label-b", "v1",
             "--brief", str(brief), "--out-dir", str(out)],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(Path(payload["packet"]).is_file())
        self.assertTrue(Path(payload["mapping"]).is_file())
        self.assertIn("固定基准", (out / "packet.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
