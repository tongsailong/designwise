#!/usr/bin/env python3
"""test_asset_slot.py — asset_slot.py 的行为测试（纯本地，无网络）。

覆盖：合同通过/缺字段/比例错配/透明格式冲突/id 重复；真实裁切预览的
保留比例、放大上限、透明缺失、竖图塞横槽失败关闭、advisory、JSON 产物与退出码。

运行：python3 scripts/test_asset_slot.py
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
import asset_slot as slot  # noqa: E402


def has_pil():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def make_image(path, size, color=(10, 60, 40)):
    from PIL import Image
    Image.new("RGB", size, color).save(path)


def base_contract(transparent=False, fmt="webp"):
    return {
        "version": 1,
        "slots": [{
            "id": "cover",
            "purpose": "当前站封面：让用户看见正在走的那座城",
            "container": {"w": 336, "h": 104, "unit": "dp", "scale": 3},
            "output": {"width": 1536, "height": 512, "format": fmt, "max_bytes": 400000},
            "crop": "cover",
            "focus": [0.5, 0.5],
            "background": "dark",
            "transparent": transparent,
            "allow_text": False,
        }],
    }


class SlotContractTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, data, name="slots.json"):
        path = self.dir / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = slot.main(argv)
        return code, out.getvalue()

    def test_contract_pass(self):
        code, text = self.run_main(["check", "--slots", self.write(base_contract())])
        self.assertEqual(code, 0, text)
        self.assertIn("通过", text)

    def test_missing_required_field(self):
        data = base_contract()
        del data["slots"][0]["purpose"]
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 1)
        self.assertIn("purpose", text)

    def test_ratio_mismatch_fails_for_cover(self):
        data = base_contract()
        data["slots"][0]["output"].update({"width": 512, "height": 512})
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 1)
        self.assertIn("比例", text)

    def test_transparent_with_jpeg_fails(self):
        data = base_contract(transparent=True, fmt="jpeg")
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 1)
        self.assertIn("无 alpha", text)

    def test_duplicate_ids_fail(self):
        data = base_contract()
        data["slots"].append(json.loads(json.dumps(data["slots"][0])))
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 1)
        self.assertIn("重复", text)

    def test_bad_crop_mode(self):
        data = base_contract()
        data["slots"][0]["crop"] = "pad"
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 1)
        self.assertIn("crop", text)

    def test_contain_ratio_mismatch_is_warning_only(self):
        data = base_contract()
        data["slots"][0]["crop"] = "contain"
        data["slots"][0]["output"].update({"width": 512, "height": 512})
        code, text = self.run_main(["check", "--slots", self.write(data)])
        self.assertEqual(code, 0, text)
        self.assertIn("contain", text)


@unittest.skipUnless(has_pil(), "需要 Pillow")
class SlotPreviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.out = self.dir / "preview"
        self.img = self.dir / "asset.png"
        self.slots = self.dir / "slots.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write_contract(self, data):
        self.slots.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(self.slots)

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = slot.main(argv)
        return code, out.getvalue()

    def preview(self, extra=None):
        return self.run_main(["preview", "--slots", self.write_contract(base_contract()),
                              "--file", str(self.img), "--out-dir", str(self.out),
                              "--json", str(self.dir / "preview.json")]
                             + (extra or []))

    def test_preview_pass_and_outputs(self):
        make_image(self.img, (1536, 512))
        code, text = self.preview()
        self.assertEqual(code, 0, text)
        preview = self.out / "slot-cover.png"
        center = self.out / "center-cover.png"
        self.assertTrue(preview.is_file())
        self.assertTrue(center.is_file())
        from PIL import Image
        with Image.open(preview) as im:
            self.assertEqual(im.size, (336 * 3, 104 * 3))
        data = json.loads((self.dir / "preview.json").read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertGreater(data["slots"][0]["retained"], 0.8)

    def test_vertical_source_in_wide_slot_fails(self):
        make_image(self.img, (416, 900))
        code, text = self.preview()
        self.assertEqual(code, 1)
        self.assertIn("只保留", text)
        data = json.loads((self.dir / "preview.json").read_text(encoding="utf-8"))
        self.assertLess(data["slots"][0]["retained"], 0.2)

    def test_upscale_limit(self):
        make_image(self.img, (300, 100))
        code, text = self.preview()
        self.assertEqual(code, 1)
        self.assertIn("放大", text)

    def test_transparent_slot_without_alpha_fails(self):
        make_image(self.img, (1536, 512))
        data = base_contract(transparent=True, fmt="png")
        self.slots.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        code, text = self.run_main(["preview", "--slots", str(self.slots), "--file", str(self.img),
                                    "--out-dir", str(self.out)])
        self.assertEqual(code, 1)
        self.assertIn("alpha", text)

    def test_advisory_returns_zero(self):
        make_image(self.img, (416, 900))
        code, text = self.preview(["--advisory"])
        self.assertEqual(code, 0, text)
        self.assertIn("不通过", text)

    def test_missing_image_is_usage_error(self):
        code, text = self.preview()
        self.assertEqual(code, 2)
        self.assertIn("不存在", text)

    def test_contract_error_blocks_preview(self):
        data = base_contract()
        del data["slots"][0]["focus"]
        self.slots.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        make_image(self.img, (1536, 512))
        code, text = self.run_main(["preview", "--slots", str(self.slots), "--file", str(self.img),
                                    "--out-dir", str(self.out)])
        self.assertEqual(code, 1)
        self.assertIn("合同", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
