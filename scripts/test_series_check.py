#!/usr/bin/env python3
"""test_series_check.py — series_check.py 的行为测试（纯本地，无网络）。

覆盖：规格驱动的亮度/冷色相/色相区间/最强桶判定、锚点偏差、重复素材、
缺失锚点失败关闭、manual_checks 透传、JSON 产物与退出码。

运行：python3 scripts/test_series_check.py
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
import series_check as sc  # noqa: E402


def has_pil():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def make_image(path, color, size=(64, 32)):
    from PIL import Image
    Image.new("RGB", size, color).save(path)


GREEN = (10, 60, 40)       # V=60, 色相约 156°（青绿），冷色相 0
GREEN2 = (20, 70, 50)
BLUE = (30, 30, 220)       # V=220，冷色相 100%，mean 93
RED = (200, 20, 20)        # 色相约 0°，与青绿锚点分布差异大


def base_spec():
    return {
        "version": 1,
        "series": "unit-test",
        "size": [64, 32],
        "checks": {
            "mean": [40, 80],
            "cool_hue_max": 0.3,
            "hue_ranges": [[90, 210]],
            "hue_in_range_min": 0.8,
        },
        "manual_checks": ["主体是否可辨", "是否有水印"],
        "forbidden": ["图内文字"],
    }


@unittest.skipUnless(has_pil(), "需要 Pillow")
class SeriesCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, name, color, size=(64, 32)):
        path = self.dir / name
        make_image(path, color, size)
        return str(path)

    def write_spec(self, spec):
        path = self.dir / "series.json"
        path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = sc.main(argv)
        return code, out.getvalue()

    def test_pass(self):
        a, b = self.save("a.png", GREEN), self.save("b.png", GREEN2)
        code, text = self.run_main(["--spec", self.write_spec(base_spec()),
                                    "--json", str(self.dir / "out.json"), a, b])
        self.assertEqual(code, 0, text)
        data = json.loads((self.dir / "out.json").read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["manual_checks"], ["主体是否可辨", "是否有水印"])
        self.assertGreaterEqual(data["files"][0]["hue_in_range"], 0.99)

    def test_bright_blue_fails_luminance_and_cool(self):
        a, b = self.save("a.png", GREEN), self.save("b.png", BLUE)
        code, text = self.run_main(["--spec", self.write_spec(base_spec()), a, b])
        self.assertEqual(code, 1)
        self.assertIn("mean", text)
        self.assertIn("冷色相", text)
        self.assertIn("允许色相区间", text)

    def test_signature_bucket_required(self):
        spec = base_spec()
        spec["checks"] = {"signature_bucket": 5}
        a = self.save("a.png", GREEN)
        code, text = self.run_main(["--spec", self.write_spec(spec), a])
        self.assertEqual(code, 0, text)
        spec["checks"] = {"signature_bucket": 7}
        code, text = self.run_main(["--spec", self.write_spec(spec), a])
        self.assertEqual(code, 1)
        self.assertIn("最强色相桶", text)

    def test_anchor_drift_fails(self):
        spec = base_spec()
        spec["anchor"] = {"max_hue_l1": 0.05, "max_mean_delta": 10}
        anchor = self.save("anchor.png", GREEN)
        off = self.save("off.png", RED)
        code, text = self.run_main(["--spec", self.write_spec(spec), "--anchor", anchor, off])
        self.assertEqual(code, 1)
        self.assertIn("锚点", text)

    def test_missing_anchor_is_usage_error(self):
        spec = base_spec()
        spec["anchor"] = {"max_hue_l1": 0.2}
        a = self.save("a.png", GREEN)
        code, text = self.run_main(["--spec", self.write_spec(spec), a])
        self.assertEqual(code, 2)
        self.assertIn("anchor", text)

    def test_duplicate_detected(self):
        spec = base_spec()
        spec["duplicates"] = {"max_mae": 4}
        a = self.save("a.png", GREEN)
        code, text = self.run_main(["--spec", self.write_spec(spec), a, a])
        self.assertEqual(code, 1)
        self.assertIn("重复", text)

    def test_advisory_returns_zero(self):
        a = self.save("a.png", BLUE)
        code, text = self.run_main(["--spec", self.write_spec(base_spec()), "--advisory", a])
        self.assertEqual(code, 0)
        self.assertIn("不通过", text)

    def test_bad_spec_size_is_usage_error(self):
        spec = base_spec()
        spec["size"] = [64]
        a = self.save("a.png", GREEN)
        code, text = self.run_main(["--spec", self.write_spec(spec), a])
        self.assertEqual(code, 2)

    def test_missing_file_is_usage_error(self):
        code, text = self.run_main(["--spec", self.write_spec(base_spec()),
                                    str(self.dir / "nope.png")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
