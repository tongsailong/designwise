#!/usr/bin/env python3
"""test_fetch_images.py — fetch_images.py 的零网络定向测试。

覆盖：专项代理解析（环境变量 > ~/.config/designwise/runtime.json > 未配置）、只允许 Wikimedia 两域名与 HTTPS、重定向主机拦截、
NO_PROXY 不旁路专项代理、连接/读取超时分离、有限重试与退避、API 忙重试、
HTTP/TLS/超时/连接错误分类、MIME/图片完整性校验、API 与下载失败区分、
许可/作者/来源元数据输出。
运行：python3 scripts/test_fetch_images.py
"""
import email.message
import io
import json
import os
import socket
import ssl
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
import urllib.request

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_images as fi  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover - 本机依赖检查
    Image = None


def _png_bytes():
    if Image is None:
        return None
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), (10, 20, 30)).save(buf, "PNG")
    return buf.getvalue()


class ProxyConfigAndUrlPolicyTests(unittest.TestCase):
    def test_proxy_url_normalization(self):
        self.assertIsNone(fi.normalize_proxy_url(None))
        self.assertIsNone(fi.normalize_proxy_url("  "))
        self.assertEqual(fi.normalize_proxy_url("http://127.0.0.1:18080"), "http://127.0.0.1:18080")
        self.assertEqual(fi.normalize_proxy_url("127.0.0.1:18080"), "http://127.0.0.1:18080")
        self.assertEqual(fi.normalize_proxy_url("https://localhost:18080/"), "https://localhost:18080")

    def test_proxy_url_rejects_bad_config(self):
        for raw in ("socks5://127.0.0.1:18080", "http://127.0.0.1:18080/path",
                    "http://user:pass@127.0.0.1:18080", "http://127.0.0.1:99999"):
            with self.subTest(raw=raw):
                with self.assertRaises(fi.FetchError) as ctx:
                    fi.normalize_proxy_url(raw)
                self.assertEqual(ctx.exception.kind, "proxy-config")

    def test_only_two_wikimedia_hosts_over_https(self):
        self.assertEqual(fi._validate_wikimedia_url("https://commons.wikimedia.org/w/api.php").hostname,
                         "commons.wikimedia.org")
        self.assertEqual(fi._validate_wikimedia_url("https://upload.wikimedia.org/a.jpg").hostname,
                         "upload.wikimedia.org")
        for url in (
            "http://commons.wikimedia.org/w/api.php",
            "https://thumb.wikimedia.org/a.jpg",
            "https://commons.wikimedia.org.evil.example/a",
            "https://upload.wikimedia.org:8443/a.jpg",
            "https://user:pass@commons.wikimedia.org/a",
        ):
            with self.subTest(url=url):
                with self.assertRaises(fi.FetchError) as ctx:
                    fi._validate_wikimedia_url(url)
                self.assertEqual(ctx.exception.kind, "url-policy")

    def test_redirect_target_must_stay_on_allowed_hosts(self):
        handler = fi._SafeRedirectHandler()
        req = urllib.request.Request("https://commons.wikimedia.org/wiki/File:X")
        with self.assertRaises(fi.FetchError) as ctx:
            handler.redirect_request(req, None, 302, "Found", email.message.Message(),
                                     "https://evil.example/steal")
        self.assertEqual(ctx.exception.kind, "redirect-host")

    def test_strict_proxy_ignores_no_proxy_env(self):
        handler = fi._StrictProxyHandler("http://127.0.0.1:18080")
        req = urllib.request.Request("https://commons.wikimedia.org/w/api.php")
        old_np = os.environ.get("NO_PROXY")
        old_np_l = os.environ.get("no_proxy")
        os.environ["NO_PROXY"] = "*"
        os.environ["no_proxy"] = "*"
        try:
            handler.proxy_open(req, "http://127.0.0.1:18080", "https")
        finally:
            if old_np is None:
                os.environ.pop("NO_PROXY", None)
            else:
                os.environ["NO_PROXY"] = old_np
            if old_np_l is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = old_np_l
        self.assertEqual(req.host, "127.0.0.1:18080")
        self.assertEqual(req._tunnel_host, "commons.wikimedia.org")

    def test_unconfigured_opener_has_no_proxies(self):
        opener = fi.build_opener(None)
        proxy_handlers = [h for h in opener.handlers if isinstance(h, urllib.request.ProxyHandler)]
        # 空 ProxyHandler 不注册 open 方法，opener 中直接没有代理处理器 -> 保持既有直连行为并忽略全局代理 env
        self.assertEqual(proxy_handlers, [])
        self.assertFalse(any(isinstance(h, urllib.request.ProxyHandler) for h in opener.handlers))

    def test_pick_download_url_normalizes_thumb_host(self):
        raw = "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/800px-X.jpg?utm_source=x"
        got = fi._pick_download_url({"thumburl": raw})
        self.assertEqual(got, "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/800px-X.jpg?utm_source=x")
        self.assertEqual(fi._pick_download_url({"url": "https://upload.wikimedia.org/a.jpg"}),
                         "https://upload.wikimedia.org/a.jpg")
        self.assertIsNone(fi._pick_download_url({}))


class RuntimeConfigProxyResolutionTests(unittest.TestCase):
    def _write_config(self, home, payload=None, *, raw=None):
        path = os.path.join(home, ".config", "designwise", "runtime.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            if raw is not None:
                f.write(raw)
            else:
                json.dump(payload, f)
        return path

    def test_missing_env_and_config_keeps_unconfigured_behavior(self):
        with tempfile.TemporaryDirectory() as home:
            path = fi.runtime_config_path(home)
            self.assertIsNone(fi.resolve_image_proxy(environ={}, config_path=path))
            self.assertIsNone(fi.normalize_proxy_url(None))

    def test_runtime_config_is_used_when_env_absent(self):
        with tempfile.TemporaryDirectory() as home:
            path = self._write_config(home, {"image_proxy": "http://127.0.0.1:18080"})
            self.assertEqual(fi.resolve_image_proxy(environ={}, config_path=path),
                             "http://127.0.0.1:18080")
            with unittest.mock.patch.dict(os.environ, {"HOME": home}, clear=False):
                os.environ.pop("DESIGNWISE_IMAGE_PROXY", None)
                self.assertEqual(fi.resolve_image_proxy(), "http://127.0.0.1:18080")

    def test_explicit_env_overrides_runtime_config(self):
        with tempfile.TemporaryDirectory() as home:
            path = self._write_config(home, {"image_proxy": "http://127.0.0.1:18080"})
            got = fi.resolve_image_proxy(
                environ={"DESIGNWISE_IMAGE_PROXY": "http://127.0.0.1:19090"},
                config_path=path,
            )
            self.assertEqual(got, "http://127.0.0.1:19090")
            # 空白环境变量视为未设置，回退本地配置
            got = fi.resolve_image_proxy(
                environ={"DESIGNWISE_IMAGE_PROXY": "   "},
                config_path=path,
            )
            self.assertEqual(got, "http://127.0.0.1:18080")

    def test_env_override_does_not_depend_on_local_config(self):
        with tempfile.TemporaryDirectory() as home:
            path = self._write_config(home, raw="{not-json")
            got = fi.resolve_image_proxy(
                environ={"DESIGNWISE_IMAGE_PROXY": "http://127.0.0.1:19090"},
                config_path=path,
            )
            self.assertEqual(got, "http://127.0.0.1:19090")

    def test_invalid_runtime_config_reports_explicit_error(self):
        with tempfile.TemporaryDirectory() as home:
            for raw in ("{not-json", "[]", "null"):
                with self.subTest(raw=raw):
                    path = self._write_config(home, raw=raw)
                    with self.assertRaises(fi.FetchError) as ctx:
                        fi.resolve_image_proxy(environ={}, config_path=path)
                    self.assertEqual(ctx.exception.kind, "runtime-config")
                    self.assertIn(path, str(ctx.exception))

    def test_runtime_config_proxy_field_validation(self):
        with tempfile.TemporaryDirectory() as home:
            path = self._write_config(home, {"image_proxy": 7897})
            with self.assertRaises(fi.FetchError) as ctx:
                fi.resolve_image_proxy(environ={}, config_path=path)
            self.assertEqual(ctx.exception.kind, "runtime-config")
            self.assertIn("image_proxy", str(ctx.exception))

            path = self._write_config(home, {"image_proxy": "socks5://127.0.0.1:18080"})
            with self.assertRaises(fi.FetchError) as ctx:
                fi.resolve_image_proxy(environ={}, config_path=path)
            self.assertEqual(ctx.exception.kind, "proxy-config")
            self.assertIn("runtime.json image_proxy", str(ctx.exception))

            # 凭据型代理必须拒绝且错误文本不回显完整 URL / 凭据
            path = self._write_config(home, {"image_proxy": "http://user:supersecret@127.0.0.1:18080"})
            with self.assertRaises(fi.FetchError) as ctx:
                fi.resolve_image_proxy(environ={}, config_path=path)
            self.assertEqual(ctx.exception.kind, "proxy-config")
            self.assertNotIn("supersecret", str(ctx.exception))
            self.assertNotIn("user:", str(ctx.exception))

            path = self._write_config(home, {"image_proxy": "  "})
            self.assertIsNone(fi.resolve_image_proxy(environ={}, config_path=path))
            path = self._write_config(home, {"image_proxy": None})
            self.assertIsNone(fi.resolve_image_proxy(environ={}, config_path=path))

    def test_main_exits_2_on_invalid_runtime_config(self):
        with tempfile.TemporaryDirectory() as home:
            self._write_config(home, raw="{not-json")
            err = io.StringIO()
            env = {"HOME": home}
            with unittest.mock.patch.dict(os.environ, env, clear=True), \
                    unittest.mock.patch.object(sys, "stderr", err):
                with self.assertRaises(SystemExit) as cm:
                    fi.main(["--query", "coffee", "--out", os.path.join(home, "out")])
            self.assertEqual(cm.exception.code, 2)
            self.assertIn("[FAIL config]", err.getvalue())
            self.assertIn("runtime-config", err.getvalue())
            self.assertFalse(os.path.exists(os.path.join(home, "out")))


class TimeoutAndRetryTests(unittest.TestCase):
    def test_connect_and_read_timeouts_are_separate(self):
        conn = fi._TimeoutHTTPSConnection("commons.wikimedia.org", connect_timeout=2.0, read_timeout=17.0)
        self.assertEqual(conn._connect_timeout, 2.0)
        self.assertEqual(conn._read_timeout, 17.0)
        self.assertEqual(conn.timeout, 17.0)

    def test_finite_retries_with_backoff(self):
        calls = []
        sleeps = []

        def fail(_attempt):
            calls.append(_attempt)
            raise fi.FetchError("timeout", "timed out", retryable=True)

        with self.assertRaises(fi.FetchError) as ctx:
            fi._with_retries(fail, sleep=sleeps.append)
        self.assertEqual(ctx.exception.kind, "timeout")
        self.assertEqual(calls, [0, 1, 2])
        self.assertEqual(sleeps, [1.0, 2.0])
        self.assertEqual(fi.MAX_RETRIES, 2)

    def test_non_retryable_error_does_not_retry(self):
        calls = []

        def fail(_attempt):
            calls.append(_attempt)
            raise fi.FetchError("mime", "bad type", retryable=False)

        with self.assertRaises(fi.FetchError):
            fi._with_retries(fail, sleep=lambda _: None)
        self.assertEqual(calls, [0])

    def test_classification_http_tls_timeout_dns_and_proxy_refused(self):
        headers = email.message.Message()
        headers["Retry-After"] = "2"
        http429 = urllib.error.HTTPError("https://commons.wikimedia.org", 429, "Too Many", headers, io.BytesIO(b""))
        err = fi._classify_exception(http429, False)
        self.assertEqual((err.kind, err.status, err.retryable, err.retry_after), ("http", 429, True, 2.0))
        http404 = urllib.error.HTTPError("https://commons.wikimedia.org", 404, "Not Found", email.message.Message(), io.BytesIO(b""))
        err = fi._classify_exception(http404, False)
        self.assertEqual((err.kind, err.retryable), ("http", False))

        err = fi._classify_exception(ssl.SSLCertVerificationError("certificate verify failed"), False)
        self.assertEqual((err.kind, err.retryable), ("tls", False))
        err = fi._classify_exception(socket.timeout("timed out"), False)
        self.assertEqual((err.kind, err.retryable), ("timeout", True))
        err = fi._classify_exception(urllib.error.URLError(socket.gaierror(-2, "Name or service not known")), False)
        self.assertEqual((err.kind, err.retryable), ("dns", True))
        err = fi._classify_exception(ConnectionRefusedError("refused"), True, "http://127.0.0.1:18080")
        self.assertEqual((err.kind, err.retryable), ("proxy-connect", True))
        self.assertIn("DIRECT", str(err))

    def test_api_busy_error_is_retried_then_succeeds(self):
        busy = json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}}).encode()
        ok = json.dumps({"query": {"pages": {}}}).encode()
        responses = [(200, {}, busy), (200, {}, ok)]
        calls = []

        def fake_open(req, opener, **kw):
            calls.append(req.full_url)
            return responses[len(calls) - 1]

        sleeps = []
        with unittest.mock.patch.object(fi, "_open_bytes", side_effect=fake_open), \
                unittest.mock.patch.object(fi.time, "sleep", side_effect=sleeps.append):
            data = fi._api_get({"action": "query"}, object(), proxy_enabled=True,
                               proxy_url="http://127.0.0.1:18080")
        self.assertEqual(data, {"query": {"pages": {}}})
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleeps, [1.0])


class ImageValidationAndFetchTests(unittest.TestCase):
    def test_download_validates_mime_length_and_image(self):
        png = _png_bytes()
        if png is None:
            self.skipTest("Pillow 未安装")
        opener = object()
        headers = {"Content-Type": "image/png", "Content-Length": str(len(png))}

        with unittest.mock.patch.object(fi, "_open_bytes", return_value=(200, headers, png)):
            body, ctype = fi._download_image("https://upload.wikimedia.org/a.png", opener)
        self.assertEqual((body, ctype), (png, "image/png"))

        with unittest.mock.patch.object(fi, "_open_bytes", return_value=(200, {"Content-Type": "text/plain"}, png)):
            with self.assertRaises(fi.FetchError) as ctx:
                fi._download_image("https://upload.wikimedia.org/a.png", opener)
        self.assertEqual(ctx.exception.kind, "mime")

        bad_len = {"Content-Type": "image/png", "Content-Length": str(len(png) + 5)}
        with unittest.mock.patch.object(fi, "_open_bytes", return_value=(200, bad_len, png)):
            with self.assertRaises(fi.FetchError) as ctx:
                fi._download_image("https://upload.wikimedia.org/a.png", opener)
        self.assertEqual(ctx.exception.kind, "integrity")

        with unittest.mock.patch.object(fi, "_open_bytes", return_value=(200, {"Content-Type": "image/png"}, b"not-png")):
            with self.assertRaises(fi.FetchError) as ctx:
                fi._download_image("https://upload.wikimedia.org/a.png", opener)
        self.assertEqual(ctx.exception.kind, "integrity")

    def test_fetch_distinguishes_search_and_download_failures(self):
        err = io.StringIO()
        with unittest.mock.patch.object(fi, "_api_get", side_effect=fi.FetchError("timeout", "slow", retryable=True)), \
                unittest.mock.patch.object(sys, "stderr", err):
            got = fi.fetch("coffee", "/tmp", 1, 800, opener=object(), proxy_url="http://127.0.0.1:18080")
        self.assertEqual(got, [])
        self.assertIn("[FAIL search] coffee: [timeout]", err.getvalue())

        payload = {"query": {"pages": {"1": {
            "title": "File:Coffee.jpg",
            "imageinfo": [{
                "thumburl": "https://upload.wikimedia.org/a.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Coffee.jpg",
                "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"},
                                "Artist": {"value": "<a href='#'>Alice</a>"}},
            }],
        }}}}
        err = io.StringIO()
        with unittest.mock.patch.object(fi, "_api_get", return_value=payload), \
                unittest.mock.patch.object(fi, "_download_image", side_effect=fi.FetchError("mime", "bad mime")), \
                unittest.mock.patch.object(sys, "stderr", err):
            got = fi.fetch("coffee", "/tmp", 1, 800, opener=object(), proxy_url="http://127.0.0.1:18080")
        self.assertEqual(got, [])
        self.assertIn("[FAIL dl]", err.getvalue())
        self.assertIn("[mime]", err.getvalue())

    def test_fetch_writes_file_and_prints_license_metadata(self):
        png = _png_bytes()
        if png is None:
            self.skipTest("Pillow 未安装")
        payload = {"query": {"pages": {"1": {
            "title": "File:Coffee.png",
            "imageinfo": [{
                "url": "https://upload.wikimedia.org/a.png",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Coffee.png",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    "Artist": {"value": "<a href='#'>Alice</a>"},
                },
            }],
        }}}}
        out = io.StringIO()
        err = io.StringIO()
        with tempfile.TemporaryDirectory(prefix="fetch_images_test_") as d:
            with unittest.mock.patch.object(fi, "_api_get", return_value=payload), \
                    unittest.mock.patch.object(fi, "_download_image", return_value=(png, "image/png")), \
                    unittest.mock.patch.object(sys, "stdout", out), \
                    unittest.mock.patch.object(sys, "stderr", err):
                got = fi.fetch("coffee", d, 1, 800, opener=object())
            self.assertEqual(len(got), 1)
            path = got[0]
            self.assertTrue(path.endswith(".png"))
            with open(path, "rb") as f:
                self.assertEqual(f.read(), png)
        text = out.getvalue()
        self.assertIn("[OK]", text)
        self.assertIn("CC BY-SA 4.0", text)
        self.assertIn("Alice", text)
        self.assertIn("https://commons.wikimedia.org/wiki/File:Coffee.png", text)


if __name__ == "__main__":
    unittest.main()
