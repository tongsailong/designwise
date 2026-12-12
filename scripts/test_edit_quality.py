#!/usr/bin/env python3
"""test_edit_quality.py — edit_quality.py 的行为测试（纯本地，无网络）。

覆盖：局部改动的集中度、区外过度变化、完全没改、尺寸不一致、
markup 无 alpha / 无标记、规格阈值、JSON 产物与退出码。

运行：python3 scripts/test_edit_quality.py
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edit_quality as eq  # noqa: E402


def has_pil():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


W, H = 64, 48
BOX = (10, 10, 26, 26)


def make_before(path):
    from PIL import Image
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            px[x, y] = (x * 3 % 180, y * 3 % 180, 80)
    im.save(path)


def make_local_edit(src, dst):
    """全图 +1，标记区改成高亮：模拟「整图重绘但改动集中在标记区」。"""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    px = im.load()
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            if BOX[0] <= x < BOX[2] and BOX[1] <= y < BOX[3]:
                px[x, y] = (250, 250, 250)
            else:
                px[x, y] = (min(255, r + 1), min(255, g + 1), min(255, b + 1))
    im.save(dst)


def make_diffuse_edit(src, dst):
    from PIL import Image
    im = Image.open(src).convert("RGB")
    px = im.load()
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            px[x, y] = (min(255, r + 40), min(255, g + 40), min(255, b + 40))
    im.save(dst)


def make_markup(path, box=BOX, alpha=True):
    from PIL import Image
    mode = "RGBA" if alpha else "RGB"
    im = Image.new(mode, (W, H), (255, 0, 0, 0) if alpha else (0, 0, 0))
    if alpha:
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                im.putpixel((x, y), (255, 0, 0, 255))
    im.save(path)


@unittest.skipUnless(has_pil(), "需要 Pillow")
class EditQualityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.before = self.dir / "before.png"
        self.after = self.dir / "after.png"
        self.markup = self.dir / "markup.png"
        make_before(self.before)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = eq.main(argv)
        return code, out.getvalue()

    def args(self, extra=None):
        return ["--before", str(self.before), "--after", str(self.after),
                "--markup", str(self.markup),
                "--json", str(self.dir / "out.json")] + (extra or [])

    def test_local_edit_passes_with_spec(self):
        make_local_edit(self.before, self.after)
        make_markup(self.markup)
        spec = self.dir / "spec.json"
        spec.write_text(json.dumps({"min_concentration": 2, "max_unmarked_mad": 3,
                                    "min_marked_mad": 5}), encoding="utf-8")
        code, text = self.run_main(self.args(["--spec", str(spec)]))
        self.assertEqual(code, 0, text)
        data = json.loads((self.dir / "out.json").read_text(encoding="utf-8"))
        self.assertFalse(data["pixel_exact"])
        self.assertGreater(data["concentration"], 2)
        self.assertLess(data["mean_abs_diff_unmarked"], 3)
        self.assertAlmostEqual(data["marked_ratio"], 256 / (W * H), places=3)

    def test_diffuse_edit_fails_concentration(self):
        make_diffuse_edit(self.before, self.after)
        make_markup(self.markup)
        spec = self.dir / "spec.json"
        spec.write_text(json.dumps({"min_concentration": 2}), encoding="utf-8")
        code, text = self.run_main(self.args(["--spec", str(spec)]))
        self.assertEqual(code, 1)
        self.assertIn("集中度", text)

    def test_no_change_fails(self):
        import shutil
        shutil.copyfile(self.before, self.after)
        make_markup(self.markup)
        code, text = self.run_main(self.args())
        self.assertEqual(code, 1)
        self.assertIn("没有产生任何修改", text)
        data = json.loads((self.dir / "out.json").read_text(encoding="utf-8"))
        self.assertTrue(data["pixel_exact"])

    def test_size_mismatch_is_usage_error(self):
        from PIL import Image
        make_markup(self.markup)
        Image.new("RGB", (32, 24), (0, 0, 0)).save(self.after)
        code, text = self.run_main(self.args())
        self.assertEqual(code, 2)
        self.assertIn("尺寸", text)

    def test_markup_without_alpha_is_usage_error(self):
        make_local_edit(self.before, self.after)
        make_markup(self.markup, alpha=False)
        code, text = self.run_main(self.args())
        self.assertEqual(code, 2)
        self.assertIn("alpha", text)

    def test_markup_without_marks_is_usage_error(self):
        make_local_edit(self.before, self.after)
        from PIL import Image
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(self.markup)
        code, text = self.run_main(self.args())
        self.assertEqual(code, 2)
        self.assertIn("标记", text)

    def test_advisory_returns_zero(self):
        make_diffuse_edit(self.before, self.after)
        make_markup(self.markup)
        spec = self.dir / "spec.json"
        spec.write_text(json.dumps({"min_concentration": 2}), encoding="utf-8")
        code, text = self.run_main(self.args(["--spec", str(spec), "--advisory"]))
        self.assertEqual(code, 0)

    def test_facts_without_spec(self):
        make_local_edit(self.before, self.after)
        make_markup(self.markup)
        code, text = self.run_main(self.args())
        self.assertEqual(code, 0, text)
        data = json.loads((self.dir / "out.json").read_text(encoding="utf-8"))
        self.assertIn("top_change_blocks", data)
        self.assertEqual(len(data["top_change_blocks"]), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
