#!/usr/bin/env python3
"""test_zcode_image.py — zcode_image.py 的零费用行为测试（不请求上游接口）。

覆盖：批量全部成功、批量部分失败不落半批文件、旧输出保护、坏 base64/缺
b64_json、数量不足、尺寸适配成功与失败、env provider 覆盖、退出码。
全部使用本地合成图片与 mock 响应；运行：python3 scripts/test_zcode_image.py
"""

import base64
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zcode_image as zi  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover - 本机依赖检查
    Image = None

# image_complete() 只做结构校验：PNG 末尾 12 字节含 IEND，JPEG 以 FFD9 结束。
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8 + b"\x00\x00\x00\x00IEND\xaeB`\x82"
BAD = b"not an image at all" + b"\x00" * 20
SVG_OK = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    b'<path d="M2 2h20v20H2z" fill="#00C08B"/>'
    b'<circle cx="12" cy="12" r="4" fill="#0F1412"/></svg>'
)


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def real_png(size=(20, 20)) -> bytes:
    if Image is None:
        raise unittest.SkipTest("Pillow 未安装，跳过尺寸适配测试")
    buf = io.BytesIO()
    Image.new("RGB", size, (255, 0, 0)).save(buf, "PNG")
    return buf.getvalue()


def real_png_rgba(size=(32, 32)) -> bytes:
    if Image is None:
        raise unittest.SkipTest("Pillow 未安装")
    buf = io.BytesIO()
    Image.new("RGBA", size, (255, 0, 0, 128)).save(buf, "PNG")
    return buf.getvalue()


class ImageBatchTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(prefix="zcode_image_test_")
        self.addCleanup(self.tmpdir.cleanup)
        self.root = self.tmpdir.name
        self.out = os.path.join(self.root, "out.png")
        self.payloads = []
        self.orig_post = zi.post
        self.orig_endpoint = zi.load_endpoint
        zi.load_endpoint = lambda: ("http://127.0.0.1:1/v1", "dummy")
        self.addCleanup(self._restore)

    def _restore(self):
        zi.post = self.orig_post
        zi.load_endpoint = self.orig_endpoint

    def _run(self, response, *extra, post=None):
        def fake_post(url, key, payload, timeout):
            self.payloads.append(payload)
            return response

        zi.post = post or fake_post
        old = sys.argv
        sys.argv = ["zcode_image.py", "--prompt", "test", "--out", self.out] + list(extra)
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = zi.main()
        finally:
            sys.argv = old
        return code, out.getvalue(), err.getvalue()

    def _outputs(self):
        # 生成记录与 prompt 原文默认落在产物旁边（<out>.meta.json / <out>.prompt.txt），
        # 它们不是「产物」；这里只数图片，避免默认证据链把既有断言全部打红。
        return sorted(n for n in os.listdir(self.root)
                      if not n.endswith((".prompt.txt", ".meta.json")))

    def test_batch_success_writes_all(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}, {"b64_json": b64(PNG)}]}, "--n", "2")
        self.assertEqual(code, 0, out)
        self.assertEqual(self._outputs(), ["out-1.png", "out-2.png"])
        self.assertIn("out-1.png", out)
        self.assertIn("out-2.png", out)

    def test_partial_batch_leaves_no_half_written_outputs(self):
        first = os.path.join(self.root, "out-1.png")
        with open(first, "wb") as fh:
            fh.write(b"OLD-CONTENT")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}, {"b64_json": b64(BAD)}]}, "--n", "2")
        self.assertEqual(code, 1, out)
        with open(first, "rb") as fh:
            self.assertEqual(fh.read(), b"OLD-CONTENT", "既有输出不得被半批结果覆盖")
        self.assertFalse(os.path.exists(os.path.join(self.root, "out-2.png")))
        self.assertFalse([n for n in os.listdir(self.root)
                          if n.startswith(".zcode-image-")], "临时文件必须清理")

    def test_directory_target_is_preflighted_before_any_replace(self):
        first = os.path.join(self.root, "out-1.png")
        with open(first, "wb") as fh:
            fh.write(b"OLD-CONTENT")
        os.makedirs(os.path.join(self.root, "out-2.png"))
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}, {"b64_json": b64(PNG)}]}, "--n", "2")
        self.assertEqual(code, 1, out)
        self.assertIn("输出路径是目录", out)
        with open(first, "rb") as fh:
            self.assertEqual(fh.read(), b"OLD-CONTENT", "预检失败不得替换第一个文件")
        self.assertTrue(os.path.isdir(os.path.join(self.root, "out-2.png")))
        self.assertFalse([n for n in os.listdir(self.root)
                          if n.startswith((".zcode-image-", ".zcode-backup-"))])

    def test_short_batch_fails_closed(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]}, "--n", "2")
        self.assertEqual(code, 1, out)
        self.assertEqual(self._outputs(), [], "数量不足时不得留下任何输出")

    def test_missing_b64_json_fails_closed(self):
        code, out, _ = self._run({"data": [{"url": "https://example.invalid/x.png"}]})
        self.assertEqual(code, 1, out)
        self.assertEqual(self._outputs(), [])
        self.assertIn("b64_json", out)

    def test_invalid_base64_fails_closed(self):
        code, out, _ = self._run({"data": [{"b64_json": "!!!"}]})
        self.assertEqual(code, 1, out)
        self.assertEqual(self._outputs(), [])

    def test_non_object_response_fails_closed(self):
        code, out, _ = self._run(["not", "a", "dict"])
        self.assertEqual(code, 1, out)
        self.assertEqual(self._outputs(), [])

    def test_fit_failure_preserves_existing_output(self):
        with open(self.out, "wb") as fh:
            fh.write(b"OLD-CONTENT")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}]}, "--size", "10x10")
        self.assertEqual(code, 1, out)
        with open(self.out, "rb") as fh:
            self.assertEqual(fh.read(), b"OLD-CONTENT", "适配失败不得覆盖既有输出")
        self.assertFalse([n for n in os.listdir(self.root)
                          if n.startswith(".zcode-image-")])

    def test_fit_success_is_exact_and_atomic(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png((32, 32)))}]}, "--size", "16x16")
        self.assertEqual(code, 0, out)
        with Image.open(self.out) as im:
            self.assertEqual(im.size, (16, 16))
        self.assertFalse([n for n in os.listdir(self.root)
                          if n.startswith(".zcode-image-")])

    def test_extra_items_are_ignored_for_n1(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}, {"b64_json": b64(BAD)}]})
        self.assertEqual(code, 0, out)
        self.assertEqual(self._outputs(), ["out.png"])

    def test_n_above_cap_warns_and_clamps(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)} for _ in range(4)]}, "--n", "5")
        self.assertEqual(code, 0, out)
        self.assertIn("--n 上限为 4", out)
        self.assertEqual(len(self._outputs()), 4)

    # ------------------------------------------------ GPT-Image-2.6 路由与参数契约

    def test_default_route_is_26_sunburst_high_high(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]})
        self.assertEqual(code, 0, out)
        payload = self.payloads[-1]
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(payload["complexity"], "high")
        self.assertEqual(payload["quality"], "high")
        self.assertEqual(payload["output_format"], "png")
        self.assertNotIn("gpt-image-2.5", json.dumps(payload))

    def test_explore_profile_routes_flare_medium_medium(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--profile", "explore")
        self.assertEqual(code, 0, out)
        payload = self.payloads[-1]
        self.assertEqual(payload["model"], "gpt-image-2.6-flare")
        self.assertEqual(payload["complexity"], "medium")
        self.assertEqual(payload["quality"], "medium")

    def test_premium_profile_uses_xhigh(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--profile", "premium")
        self.assertEqual(code, 0, out)
        payload = self.payloads[-1]
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(payload["complexity"], "high")
        self.assertEqual(payload["quality"], "xhigh")

    def test_max_profile_uses_max_quality(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--profile", "max")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.payloads[-1]["quality"], "max")

    def test_explicit_model_and_parameters_override_profile(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}]},
            "--profile", "explore", "--model", "gpt-image-2.6-sunburst",
            "--complexity", "low", "--quality", "high")
        self.assertEqual(code, 0, out)
        payload = self.payloads[-1]
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(payload["complexity"], "low")
        self.assertEqual(payload["quality"], "high")

    def test_edit_request_carries_26_parameters(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        ref = os.path.join(self.root, "ref.png")
        with open(ref, "wb") as fh:
            fh.write(real_png((32, 32)))
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png_rgba())}]},
            "--ref", ref, "--profile", "premium", "--background", "transparent")
        self.assertEqual(code, 0, out)
        payload = self.payloads[-1]
        self.assertIn("images", payload)
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(payload["complexity"], "high")
        self.assertEqual(payload["quality"], "xhigh")
        self.assertEqual(payload["background"], "transparent")

    def test_png_compression_is_rejected_before_request(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--compression", "80")
        self.assertEqual(code, 1, out)
        self.assertIn("PNG 不支持", out)
        self.assertEqual(self.payloads, [])

    def test_size_must_be_multiple_of_16(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--size", "1000x1536")
        self.assertEqual(code, 1, out)
        self.assertIn("16 的倍数", out)
        self.assertEqual(self.payloads, [])

    def test_size_ratio_must_be_within_1_to_3(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--size", "1024x4096")
        self.assertEqual(code, 1, out)
        self.assertIn("1:3", out)
        self.assertEqual(self.payloads, [])

    def test_output_extension_must_match_format(self):
        code, out, _ = self._run({"data": [{"b64_json": b64(PNG)}]},
                                 "--out", os.path.join(self.root, "x.webp"))
        self.assertEqual(code, 1, out)
        self.assertIn("不一致", out)
        self.assertEqual(self.payloads, [])

    def test_non_26_model_warns_and_omits_complexity(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}]},
            "--model", "gpt-image-2.5", "--complexity", "high")
        self.assertEqual(code, 0, out)
        self.assertIn("非 2.6 模型", out)
        self.assertNotIn("complexity", self.payloads[-1])

    def test_api_error_does_not_fallback_or_write(self):
        calls = []

        def failing_post(url, key, payload, timeout):
            calls.append(url)
            raise urllib.error.HTTPError(url, 503, "upstream", {}, io.BytesIO(b"down"))

        code, out, _ = self._run(None, post=failing_post)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(calls), 1, "失败时不得重试或切换模型")
        self.assertIn("HTTP 503", out)
        self.assertEqual(self._outputs(), [])

    def test_webp_conversion_and_meta_contract(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        meta_path = os.path.join(self.root, "out.meta.json")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png((64, 64)))},
                      {"size": "1536x1024", "output_format": "png",
                       "quality": "low", "usage": {"output_tokens": 10}}]},
            "--out", os.path.join(self.root, "hero.webp"),
            "--output-format", "webp", "--compression", "82",
            "--size", "32x32", "--meta-out", meta_path)
        self.assertEqual(code, 0, out)
        with Image.open(os.path.join(self.root, "hero.webp")) as im:
            self.assertEqual(im.format, "WEBP")
            self.assertEqual(im.size, (32, 32))
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertEqual(meta["schema"], "designwise-image-meta/v1")
        self.assertEqual(meta["request"]["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(meta["request"]["profile"], "final")
        self.assertEqual(meta["request"]["complexity"], "high")
        self.assertEqual(meta["request"]["quality"], "high")
        self.assertEqual(meta["request"]["output_format"], "webp")
        self.assertEqual(meta["request"]["compression"], 82)
        self.assertEqual(meta["assets"][0]["format"], "webp")
        self.assertEqual(meta["assets"][0]["width"], 32)
        self.assertEqual(len(meta["assets"][0]["sha256"]), 64)
        text = json.dumps(meta)
        self.assertNotIn("dummy", text)
        self.assertNotIn("Authorization", text)
        self.assertNotIn("api_key", text)

    def test_failed_generation_leaves_a_failed_record(self):
        """失败也要留下 status=failed 的原始记录，且 assets 为空，不冒充成功。"""
        meta_path = os.path.join(self.root, "out.meta.json")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(BAD)}]}, "--meta-out", meta_path)
        self.assertEqual(code, 1, out)
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertEqual(meta["status"], "failed")
        self.assertEqual(meta["assets"], [])
        self.assertTrue(meta["error"])

    def test_prompt_and_request_record_persist_before_request(self):
        """请求发出时 prompt 原文与 status=requested 记录必须已经在盘上。"""
        if Image is None:
            self.skipTest("Pillow 未安装")
        meta_path = os.path.join(self.root, "out.meta.json")
        prompt_path = os.path.join(self.root, "out.prompt.txt")
        seen = {}

        def fake_post(url, key, payload, timeout):
            with open(meta_path, encoding="utf-8") as fh:
                seen["record"] = json.load(fh)
            with open(prompt_path, encoding="utf-8") as fh:
                seen["prompt"] = fh.read()
            return {"data": [{"b64_json": b64(real_png((16, 16)))}]}

        code, out, _ = self._run(
            {}, "--meta-out", meta_path, "--prompt-out", prompt_path,
            post=fake_post)
        self.assertEqual(code, 0, out)
        self.assertEqual(seen["record"]["status"], "requested")
        self.assertEqual(seen["record"]["request"]["prompt_file"], prompt_path)
        self.assertEqual(seen["record"]["request"]["prompt_sha256"],
                         zi.hashlib.sha256(b"test").hexdigest())
        # 落盘必须逐字节等于实际发送的 prompt；补换行会让 prompt_sha256 对不上文件，
        # 事后无法按指纹证明「这次请求实际发了什么」。
        self.assertEqual(seen["prompt"], "test")
        self.assertEqual(
            zi.hashlib.sha256(seen["prompt"].encode("utf-8")).hexdigest(),
            seen["record"]["request"]["prompt_sha256"])
        with open(meta_path, encoding="utf-8") as fh:
            final = json.load(fh)
        self.assertEqual(final["status"], "ok")
        self.assertEqual(final["request_id"], seen["record"]["request_id"])
        self.assertTrue(final["completed_at"])

    def test_prompt_and_record_default_to_output_stem(self):
        """不传 --prompt-out/--meta-out 也必须先落盘：忘传参数 ≠ 这次生成没有证据。"""
        if Image is None:
            self.skipTest("Pillow 未安装")
        prompt_path = os.path.join(self.root, "out.prompt.txt")
        meta_path = os.path.join(self.root, "out.meta.json")
        seen = {}

        def fake_post(url, key, payload, timeout):
            with open(prompt_path, encoding="utf-8") as fh:
                seen["prompt"] = fh.read()
            with open(meta_path, encoding="utf-8") as fh:
                seen["record"] = json.load(fh)
            seen["payload"] = payload
            return {"data": [{"b64_json": b64(real_png((16, 16)))}]}

        code, out, _ = self._run({}, post=fake_post)
        self.assertEqual(code, 0, out)
        # 请求已经发出时两条记录都必须在盘上，且 prompt 与真正发送的内容逐字节一致。
        self.assertEqual(seen["record"]["status"], "requested")
        self.assertEqual(seen["prompt"], seen["payload"]["prompt"])
        self.assertEqual(
            seen["record"]["request"]["prompt_sha256"],
            zi.hashlib.sha256(seen["payload"]["prompt"].encode("utf-8")).hexdigest())
        self.assertEqual(seen["record"]["request"]["prompt_file"], prompt_path)
        with open(meta_path, encoding="utf-8") as fh:
            final = json.load(fh)
        self.assertEqual(final["status"], "ok")
        self.assertTrue(final["request_id"])

    def test_default_record_covers_every_image_in_a_batch(self):
        """一次请求的批量输出共用一条记录：n=2 的两个产物都要能按 sha256 查到。"""
        if Image is None:
            self.skipTest("Pillow 未安装")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png((16, 16)))},
                      {"b64_json": b64(real_png((16, 16)))}]}, "--n", "2")
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.root, "out.meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertEqual(meta["status"], "ok")
        files = sorted(a["file"] for a in meta["assets"])
        self.assertEqual([os.path.basename(f) for f in files],
                         ["out-1.png", "out-2.png"])
        for asset in meta["assets"]:
            self.assertTrue(asset["sha256"])

    def test_unwritable_default_record_blocks_the_request(self):
        """默认记录写不进去就不发请求：没有证据的生成不允许发生。"""
        # 在默认 prompt 路径上放一个目录，让原子写入失败（EISDIR）。
        os.makedirs(os.path.join(self.root, "out.prompt.txt"))
        code, out, _ = self._run({})
        self.assertEqual(code, 1, out)
        self.assertEqual(self.payloads, [])
        self.assertIn("未发出生图请求", out)

    def test_quality_echo_mismatch_is_reported_but_not_silent(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}], "quality": "low", "size": "1024x1536"})
        self.assertEqual(code, 0, out)
        self.assertIn("quality=low 与请求 high 不一致", out)

    def test_quality_echo_is_recorded_in_meta(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        meta_path = os.path.join(self.root, "out.meta.json")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png((32, 32)))}], "quality": "low"},
            "--meta-out", meta_path)
        self.assertEqual(code, 0, out)
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertTrue(meta["response"]["quality_echo_mismatch"])
        self.assertFalse(meta["response"]["complexity_echoed"])

    def test_transparent_background_without_alpha_fails_closed(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png((32, 32)))}]},
            "--background", "transparent")
        self.assertEqual(code, 1, out)
        self.assertIn("alpha", out)
        self.assertEqual(self._outputs(), [])

    def test_transparent_background_with_alpha_passes(self):
        if Image is None:
            self.skipTest("Pillow 未安装")
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(real_png_rgba())}]},
            "--background", "transparent")
        self.assertEqual(code, 0, out)
        with Image.open(self.out) as im:
            self.assertIn(im.mode, ("RGBA", "LA", "PA"))

    def test_transparent_jpeg_is_rejected_before_request(self):
        code, out, _ = self._run(
            {"data": [{"b64_json": b64(PNG)}]},
            "--out", os.path.join(self.root, "x.jpg"),
            "--output-format", "jpeg", "--background", "transparent")
        self.assertEqual(code, 1, out)
        self.assertIn("JPEG 不支持透明", out)
        self.assertEqual(self.payloads, [])


class VectorAndEditTests(unittest.TestCase):
    """svg/gif 真格式、markup 精准编辑与参考图用途（全部零网络）。"""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(prefix="zcode_image_vec_")
        self.addCleanup(self.tmpdir.cleanup)
        self.root = self.tmpdir.name
        self.payloads = []
        self.orig_post = zi.post
        self.orig_endpoint = zi.load_endpoint
        zi.load_endpoint = lambda: ("http://127.0.0.1:1/v1", "dummy")
        self.addCleanup(self._restore)

    def _restore(self):
        zi.post = self.orig_post
        zi.load_endpoint = self.orig_endpoint

    def _path(self, name):
        return os.path.join(self.root, name)

    def _write(self, name, data):
        p = self._path(name)
        with open(p, "wb") as fh:
            fh.write(data)
        return p

    def _run(self, response, *extra):
        def fake_post(url, key, payload, timeout):
            self.payloads.append(payload)
            return response

        zi.post = fake_post
        old = sys.argv
        sys.argv = ["zcode_image.py"] + list(extra)
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = zi.main()
        finally:
            sys.argv = old
        return code, out.getvalue()

    def _png(self, name, size=(64, 64), rgba=False):
        if Image is None:
            self.skipTest("Pillow 未安装")
        buf = io.BytesIO()
        mode = "RGBA" if rgba else "RGB"
        Image.new(mode, size, (0, 200, 120, 255) if rgba else (0, 200, 120)).save(buf, "PNG")
        return self._write(name, buf.getvalue())

    def _markup_png(self, name, size=(64, 64), alpha=True):
        if Image is None:
            self.skipTest("Pillow 未安装")
        im = Image.new("RGBA", size, (0, 0, 0, 0))
        for x in range(size[0] // 4, size[0] // 2):
            for y in range(size[0] // 4, size[0] // 2):
                im.putpixel((x, y), (255, 0, 0, 255))
        buf = io.BytesIO()
        (im if alpha else im.convert("RGB")).save(buf, "PNG")
        return self._write(name, buf.getvalue())

    def _gif(self, name, frames=3):
        if Image is None:
            self.skipTest("Pillow 未安装")
        imgs = [Image.new("RGB", (24, 24), (i * 60, 20, 20)) for i in range(frames)]
        buf = io.BytesIO()
        if frames == 1:
            imgs[0].save(buf, format="GIF")
        else:
            imgs[0].save(buf, format="GIF", save_all=True, append_images=imgs[1:],
                         duration=120, loop=0)
        return self._write(name, buf.getvalue())

    def test_svg_output_is_validated_and_written(self):
        out = self._path("icon.svg")
        code, text = self._run(
            {"data": [{"b64_json": b64(SVG_OK)}]},
            "--prompt", "p", "--out", out, "--output-format", "svg", "--meta-out",
            self._path("icon.meta.json"))
        self.assertEqual(code, 0, text)
        with open(out, "rb") as fh:
            self.assertIn(b"<path", fh.read())
        with open(self._path("icon.meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertEqual(meta["assets"][0]["format"], "svg")
        self.assertEqual(meta["assets"][0]["shapes"], 2)
        self.assertTrue(meta["assets"][0]["vector"])
        self.assertIn("#00c08b", meta["assets"][0]["colors"])

    def test_svg_request_returning_png_fails_closed(self):
        out = self._path("icon.svg")
        with open(out, "wb") as fh:
            fh.write(b"OLD-VECTOR")
        code, text = self._run(
            {"data": [{"b64_json": b64(real_png())}]},
            "--prompt", "p", "--out", out, "--output-format", "svg")
        self.assertEqual(code, 1, text)
        self.assertIn("不把 png 改名成 svg", text)
        with open(out, "rb") as fh:
            self.assertEqual(fh.read(), b"OLD-VECTOR", "失败不得覆盖既有文件")

    def test_svg_with_embedded_raster_is_rejected(self):
        bad = (b'<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/png;base64,'
               b'AAAA"/><rect width="1" height="1"/></svg>')
        code, text = self._run({"data": [{"b64_json": b64(bad)}]},
                               "--prompt", "p", "--out", self._path("x.svg"),
                               "--output-format", "svg")
        self.assertEqual(code, 1, text)
        self.assertIn("<image>", text)
        self.assertFalse(os.path.exists(self._path("x.svg")))

    def test_svg_with_script_is_rejected(self):
        bad = (b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script>'
               b'<path d="M0 0h1"/></svg>')
        code, text = self._run({"data": [{"b64_json": b64(bad)}]},
                               "--prompt", "p", "--out", self._path("x.svg"),
                               "--output-format", "svg")
        self.assertEqual(code, 1, text)
        self.assertIn("<script>", text)

    def test_svg_without_geometry_is_rejected(self):
        bad = b'<svg xmlns="http://www.w3.org/2000/svg"><g id="empty"></g></svg>'
        code, text = self._run({"data": [{"b64_json": b64(bad)}]},
                               "--prompt", "p", "--out", self._path("x.svg"),
                               "--output-format", "svg")
        self.assertEqual(code, 1, text)
        self.assertIn("没有任何几何形状", text)

    def test_gif_animation_is_validated_and_written(self):
        out = self._path("loop.gif")
        gif = self._gif("src.gif")
        with open(gif, "rb") as fh:
            raw = fh.read()
        code, text = self._run(
            {"data": [{"b64_json": b64(raw)}]},
            "--prompt", "p", "--out", out, "--output-format", "gif", "--meta-out",
            self._path("loop.meta.json"))
        self.assertEqual(code, 0, text)
        with open(self._path("loop.meta.json"), encoding="utf-8") as fh:
            asset = json.load(fh)["assets"][0]
        self.assertEqual(asset["frames"], 3)
        self.assertEqual(asset["durations_ms"], [120.0, 120.0, 120.0])

    def test_gif_single_frame_is_rejected(self):
        gif = self._gif("still.gif", frames=1)
        with open(gif, "rb") as fh:
            raw = fh.read()
        code, text = self._run({"data": [{"b64_json": b64(raw)}]},
                               "--prompt", "p", "--out", self._path("x.gif"),
                               "--output-format", "gif")
        self.assertEqual(code, 1, text)
        self.assertIn("不是真实动画", text)

    def test_gif_request_returning_png_fails_closed(self):
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.gif"),
                               "--output-format", "gif")
        self.assertEqual(code, 1, text)
        self.assertFalse(os.path.exists(self._path("x.gif")))

    def test_vector_formats_reject_size_background_compression_before_request(self):
        cases = [
            (["--size", "1024x1024"], "不支持 --size"),
            (["--background", "transparent"], "不支持 --background"),
            (["--compression", "80"], "output_compression"),
        ]
        for extra, needle in cases:
            code, text = self._run({"data": [{"b64_json": b64(SVG_OK)}]},
                                   "--prompt", "p", "--out", self._path("x.svg"),
                                   "--output-format", "svg", *extra)
            self.assertEqual(code, 1, text)
            self.assertIn(needle, text)
        self.assertEqual(self.payloads, [], "参数不兼容时不得发请求")

    def test_markup_requires_base_image(self):
        m = self._markup_png("m.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--markup", m)
        self.assertEqual(code, 1, text)
        self.assertIn("需要底层图片", text)
        self.assertEqual(self.payloads, [])

    def test_markup_without_alpha_is_rejected_before_request(self):
        base = self._png("base.png")
        m = self._markup_png("m.png", alpha=False)
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base, "--markup", m)
        self.assertEqual(code, 1, text)
        self.assertIn("alpha", text)
        self.assertEqual(self.payloads, [])

    def test_markup_size_must_match_base(self):
        base = self._png("base.png", size=(64, 64))
        m = self._markup_png("m.png", size=(32, 32))
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base, "--markup", m)
        self.assertEqual(code, 1, text)
        self.assertIn("尺寸", text)
        self.assertEqual(self.payloads, [])

    def test_markup_is_sent_with_base_image(self):
        base = self._png("base.png")
        m = self._markup_png("m.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base, "--markup", m,
                               "--meta-out", self._path("x.meta.json"))
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.payloads), 1)
        payload = self.payloads[0]
        self.assertEqual(payload["images"][0]["image_url"][:22], "data:image/png;base64,")
        self.assertTrue(payload["markup"]["image_url"].startswith("data:image/png;base64,"))
        with open(self._path("x.meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertGreater(meta["request"]["markup"]["marked_ratio"], 0)
        self.assertIn("sha256", meta["request"]["markup"])

    def test_two_refs_without_intent_is_rejected_before_request(self):
        a = self._png("a.png")
        b = self._png("b.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", a, "--ref", b)
        self.assertEqual(code, 1, text)
        self.assertIn("逐张说明用途", text)
        self.assertEqual(self.payloads, [])

    def test_ref_intent_count_mismatch_is_rejected(self):
        a = self._png("a.png")
        b = self._png("b.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", a, "--ref", b, "--ref-intent", "keep=布局")
        self.assertEqual(code, 1, text)
        self.assertIn("一一对应", text)
        self.assertEqual(self.payloads, [])

    def test_ref_intent_block_reaches_prompt_and_meta(self):
        base = self._png("base.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "统一首页视觉",
                               "--out", self._path("x.png"), "--ref", base,
                               "--ref-intent", "keep=暗色底+绿色主色;borrow=卡片圆角;avoid=品牌 logo",
                               "--meta-out", self._path("x.meta.json"))
        self.assertEqual(code, 0, text)
        prompt = self.payloads[0]["prompt"]
        self.assertIn("参考图角色", prompt)
        self.assertIn("必须保留 暗色底+绿色主色", prompt)
        self.assertIn("可借鉴 卡片圆角", prompt)
        self.assertIn("禁止复制 品牌 logo", prompt)
        self.assertIn("统一首页视觉", prompt)
        with open(self._path("x.meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        intent = meta["request"]["refs"][0]["intent"]
        self.assertEqual(intent["keep"], "暗色底+绿色主色")
        self.assertTrue(meta["request"]["ref_intent_block_sha256"])

    def test_chinese_intent_keys_are_accepted(self):
        base = self._png("base.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base, "--ref-intent", "保留=环形结构;禁止=文字")
        self.assertEqual(code, 0, text)
        self.assertIn("必须保留 环形结构", self.payloads[0]["prompt"])
        self.assertIn("禁止复制 文字", self.payloads[0]["prompt"])

    def test_forbid_is_alias_for_avoid(self):
        # C6 的三种意图写作 keep/borrow/forbid；forbid 与 avoid 同义。
        base = self._png("base.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base,
                               "--ref-intent", "keep=纸张语言;borrow=构图;forbid=照片质感")
        self.assertEqual(code, 0, text)
        self.assertIn("禁止复制 照片质感", self.payloads[0]["prompt"])

    def test_unknown_intent_key_is_rejected(self):
        base = self._png("base.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"),
                               "--ref", base, "--ref-intent", "copy=全部")
        self.assertEqual(code, 1, text)
        self.assertIn("未知键", text)
        self.assertEqual(self.payloads, [])

    def test_single_ref_without_intent_still_allowed(self):
        base = self._png("base.png")
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"), "--ref", base)
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.payloads), 1)

    def test_vector_reference_is_rejected_before_request(self):
        svg_ref = self._write("r.svg", SVG_OK)
        code, text = self._run({"data": [{"b64_json": b64(real_png())}]},
                               "--prompt", "p", "--out", self._path("x.png"), "--ref", svg_ref)
        self.assertEqual(code, 1, text)
        self.assertIn("参考图必须是 png/jpeg/webp", text)
        self.assertEqual(self.payloads, [])


class ConfigTests(unittest.TestCase):

    def test_env_endpoint_override_needs_no_local_config(self):
        with unittest.mock.patch.dict(
                os.environ,
                {"ZCODE_CPA_BASE_URL": "http://example.invalid/v1/",
                 "ZCODE_CPA_API_KEY": "test-key"}, clear=False):
            self.assertEqual(zi.load_endpoint(), ("http://example.invalid/v1", "test-key"))

    def test_missing_config_raises_config_error(self):
        with unittest.mock.patch.dict(os.environ, {}, clear=True), \
                unittest.mock.patch.object(
                    zi, "CONFIG", "/nonexistent/provider-config.json"):
            with self.assertRaises(zi.ConfigError):
                zi.load_endpoint()

    def test_health_config_error_returns_2(self):
        with unittest.mock.patch.dict(os.environ, {}, clear=True), \
                unittest.mock.patch.object(
                    zi, "CONFIG", "/nonexistent/provider-config.json"), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(zi.health(), 2)

    def test_health_fails_closed_when_default_26_model_missing(self):
        with unittest.mock.patch.object(
                zi, "load_endpoint", return_value=("http://example.invalid/v1", "k")), \
                unittest.mock.patch.object(
                    zi, "get_models",
                    return_value=["gpt-image-2.5", "gpt-image-2.6-flare"]), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(zi.health(), 2)
        self.assertIn("不会静默降级", out.getvalue())

    def test_health_passes_when_default_26_model_present(self):
        with unittest.mock.patch.object(
                zi, "load_endpoint", return_value=("http://example.invalid/v1", "k")), \
                unittest.mock.patch.object(
                    zi, "get_models",
                    return_value=["gpt-image-2.6-sunburst", "gpt-image-2.6-flare"]), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(zi.health(), 0)
        self.assertIn("gpt-image-2.6-sunburst", out.getvalue())

    def test_main_config_error_returns_2_without_writing(self):
        out = os.path.join(tempfile.mkdtemp(prefix="zcode_image_cfg_"), "out.png")
        with unittest.mock.patch.dict(os.environ, {}, clear=True), \
                unittest.mock.patch.object(
                    zi, "CONFIG", "/nonexistent/provider-config.json"), \
                contextlib.redirect_stdout(io.StringIO()):
            old = sys.argv
            sys.argv = ["zcode_image.py", "--prompt", "x", "--out", out]
            try:
                code = zi.main()
            finally:
                sys.argv = old
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main(verbosity=2)
