#!/usr/bin/env python3
"""
从 Wikimedia Commons 抓真实图片（公共领域 / CC），供 DesignWise「内容型设计取真图」用（Phase 3.5）。

为什么有这个脚本：内容型设计（鹦鹉/咖啡/马来西亚…）必须用真图，不能 CSS 色块糊弄。
每次让模型现写抓图逻辑既慢又容易漏坑（忘清代理→TLS 炸 / 忘合规 UA→429）。这里固化好，下次只改关键词。

专项代理：
  代理地址按以下优先级解析（显式环境变量 > 本地用户配置 > 未配置）：
    1. DESIGNWISE_IMAGE_PROXY 环境变量（如 http://127.0.0.1:<port>）
    2. ~/.config/designwise/runtime.json 中的 image_proxy 字段
  配置后，本脚本只对 commons.wikimedia.org / upload.wikimedia.org 的 HTTPS 请求使用该代理；
  重定向目标也必须在这两个域名内。未配置时保持直连兼容行为，且不读取全局代理环境变量。
  不修改全局 HTTP_PROXY/HTTPS_PROXY，不影响 GPT Image 与其他素材来源。

用法：
  python3 scripts/fetch_images.py --query "Petronas Towers" "Langkawi beach" "George Town street" \\
    --out 项目/assets/img --count 2 --width 1600
  （需要临时覆盖本地配置时才设置 DESIGNWISE_IMAGE_PROXY。）

每个 query 取前 count 张、缩放到 width、下载到 out，并打印清单（路径 | 许可 | 作者 | 来源页）便于诚实性核对。
全部抓不到 → 退出码 1，提示走 Phase 3.5 取图三级兜底（Unsplash/Pexels → 生图 → 诚实 placeholder）。

适配说明：移植自 huashu-design `scripts/fetch_images.py`（MIT，上游作者 alchaincyf），
按 DesignWise 单图片来源与用户本地专项代理配置适配。
"""
from __future__ import annotations

import argparse
import http.client
import io
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
# 合规 User-Agent 是硬性要求，否则 Wikimedia 返 429
UA = "DesignWise-image-fetcher/1.1 (https://github.com/tongsailong/designwise; skill contact)"

ALLOWED_HOSTS = frozenset(("commons.wikimedia.org", "upload.wikimedia.org"))
CONNECT_TIMEOUT = 3.0
READ_TIMEOUT = 20.0
MAX_RETRIES = 2
BACKOFF_BASE = 1.0
MAX_BACKOFF = 5.0
RETRYABLE_HTTP = frozenset((408, 425, 429, 500, 502, 503, 504))
API_RETRYABLE_CODES = frozenset((
    "cirrussearch-too-busy-error",
    "ratelimited",
    "maxlag",
    "readonly",
    "timeout",
))

CTYPE_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/svg+xml": ".svg",
}


class FetchError(Exception):
    """带分类与可重试标记的网络/素材获取错误。"""

    def __init__(self, kind, message, *, retryable=False, status=None, retry_after=None):
        self.kind = kind
        self.message = message
        self.retryable = retryable
        self.status = status
        self.retry_after = retry_after
        super().__init__(f"[{kind}] {message}")


def _validate_wikimedia_url(url):
    """只允许 HTTPS 访问两个 Wikimedia 素材域名，拒绝用户信息和非 443 端口。"""
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError as e:
        raise FetchError("url-policy", f"invalid URL: {e}") from None
    scheme = (parts.scheme or "").lower()
    host = (parts.hostname or "").lower().rstrip(".")
    if scheme != "https":
        raise FetchError("url-policy", f"only HTTPS is allowed (got {scheme or '<empty>'})")
    if host not in ALLOWED_HOSTS:
        raise FetchError("url-policy", f"host is not allowed: {host or '<empty>'}")
    if parts.username or parts.password:
        raise FetchError("url-policy", "URL userinfo is not allowed")
    if port not in (None, 443):
        raise FetchError("url-policy", f"non-default port is not allowed: {port}")
    return parts


def normalize_proxy_url(raw, *, source="DESIGNWISE_IMAGE_PROXY"):
    """解析代理地址；空值返回 None（保持直连兼容行为）。"""
    if raw is None:
        return None
    raw = raw.strip()
    if not raw:
        return None
    candidate = raw if "://" in raw else "http://" + raw
    try:
        parts = urllib.parse.urlsplit(candidate)
        port = parts.port
    except ValueError as e:
        raise FetchError("proxy-config", f"invalid {source}: {e}") from None
    scheme = (parts.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise FetchError("proxy-config", f"{source} must use http:// or https://")
    if not parts.hostname:
        raise FetchError("proxy-config", f"{source} is missing a host")
    if parts.username or parts.password:
        raise FetchError("proxy-config", "authenticated proxy URLs are not supported; use a local proxy")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise FetchError("proxy-config", f"{source} must be a bare proxy origin (no path/query)")
    if port is not None and not (1 <= port <= 65535):
        raise FetchError("proxy-config", f"invalid proxy port: {port}")
    return f"{scheme}://{parts.hostname}" + (f":{port}" if port is not None else "")


RUNTIME_CONFIG_RELPATH = os.path.join(".config", "designwise", "runtime.json")


def runtime_config_path(home=None):
    """返回当前用户的运行时配置路径（默认 ~/.config/designwise/runtime.json）。"""
    base = os.path.expanduser("~") if home is None else home
    return os.path.join(base, RUNTIME_CONFIG_RELPATH)


def load_runtime_config(config_path=None):
    """读取本地 runtime.json；文件不存在视为未配置，格式错误必须显式报错。"""
    path = config_path or runtime_config_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        detail = f"line {e.lineno} column {e.colno}" if isinstance(e, json.JSONDecodeError) else e.reason
        raise FetchError("runtime-config", f"invalid runtime config {path}: {detail}") from None
    except OSError as e:
        raise FetchError(
            "runtime-config",
            f"cannot read runtime config {path}: {e.strerror or type(e).__name__}",
        ) from None
    if not isinstance(data, dict):
        raise FetchError("runtime-config", f"runtime config {path} must be a JSON object")
    return data


def resolve_image_proxy(environ=None, config_path=None):
    """按优先级解析 Wikimedia 专项代理：环境变量 > runtime.json > 未配置。"""
    env = os.environ if environ is None else environ
    raw_env = env.get("DESIGNWISE_IMAGE_PROXY")
    if raw_env is not None and raw_env.strip():
        return normalize_proxy_url(raw_env, source="DESIGNWISE_IMAGE_PROXY")

    path = config_path or runtime_config_path()
    config = load_runtime_config(path)
    if "image_proxy" not in config or config.get("image_proxy") is None:
        return None
    raw_config = config.get("image_proxy")
    if not isinstance(raw_config, str):
        raise FetchError("runtime-config", f"{path}: image_proxy must be a JSON string")
    if not raw_config.strip():
        return None
    return normalize_proxy_url(raw_config, source="runtime.json image_proxy")


class _TimeoutMixin:
    """把 TCP/TLS 建连超时和读取超时分开；连接后把 socket 超时切到 read_timeout。"""

    def __init__(self, host, port=None, timeout=None, *,
                 connect_timeout=CONNECT_TIMEOUT, read_timeout=READ_TIMEOUT, **kwargs):
        self._connect_timeout = connect_timeout
        self._read_timeout = read_timeout
        super().__init__(host, port, timeout=read_timeout, **kwargs)

    def connect(self):
        saved = self.timeout
        self.timeout = self._connect_timeout
        try:
            super().connect()
        finally:
            self.timeout = saved
        if self.sock is not None:
            self.sock.settimeout(self._read_timeout)


class _TimeoutHTTPConnection(_TimeoutMixin, http.client.HTTPConnection):
    pass


class _TimeoutHTTPSConnection(_TimeoutMixin, http.client.HTTPSConnection):
    pass


class _TimeoutHTTPHandler(urllib.request.HTTPHandler):
    def __init__(self, connect_timeout, read_timeout):
        super().__init__()
        self._connect_timeout = connect_timeout
        self._read_timeout = read_timeout

    def http_open(self, req):
        return self.do_open(
            _TimeoutHTTPConnection, req,
            connect_timeout=self._connect_timeout, read_timeout=self._read_timeout,
        )


class _TimeoutHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, connect_timeout, read_timeout):
        super().__init__()
        self._connect_timeout = connect_timeout
        self._read_timeout = read_timeout

    def https_open(self, req):
        return self.do_open(
            _TimeoutHTTPSConnection, req,
            context=self._context,
            connect_timeout=self._connect_timeout, read_timeout=self._read_timeout,
        )


class _StrictProxyHandler(urllib.request.ProxyHandler):
    """仅使用专项代理；忽略 NO_PROXY 等环境旁路，避免静默切到 DIRECT。"""

    def __init__(self, proxy_url):
        super().__init__({"http": proxy_url, "https": proxy_url} if proxy_url else {})

    def proxy_open(self, req, proxy, type):
        orig_type = req.type
        proxy_type, user, password, hostport = urllib.request._parse_proxy(proxy)
        if proxy_type is None:
            proxy_type = orig_type
        if user or password:
            raise FetchError("proxy-config", "authenticated proxy URLs are not supported")
        hostport = urllib.parse.unquote(hostport)
        req.set_proxy(hostport, proxy_type)
        if orig_type == proxy_type or orig_type == "https":
            return None
        return self.parent.open(req)


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """跟随重定向前校验目标主机，不允许代理被重定向扩展到任意外部域名。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        try:
            _validate_wikimedia_url(target)
        except FetchError as e:
            target_host = (urllib.parse.urlsplit(target).hostname or "<empty>")
            raise FetchError("redirect-host", f"blocked redirect to {target_host}: {e.message}") from None
        return super().redirect_request(req, fp, code, msg, headers, target)


def build_opener(proxy_url=None, *, connect_timeout=CONNECT_TIMEOUT, read_timeout=READ_TIMEOUT):
    """构建隔离的 opener：未配置专项代理时显式直连，配置后只走指定代理。"""
    handlers = [
        _StrictProxyHandler(proxy_url),
        _SafeRedirectHandler(),
        _TimeoutHTTPHandler(connect_timeout, read_timeout),
        _TimeoutHTTPSHandler(connect_timeout, read_timeout),
    ]
    return urllib.request.build_opener(*handlers)


def _parse_retry_after(value):
    if not value:
        return None
    try:
        seconds = float(value.strip())
    except (TypeError, ValueError):
        return None
    if seconds < 0:
        return None
    return min(seconds, MAX_BACKOFF)


def _classify_network_reason(reason, proxy_enabled, proxy_url=""):
    if isinstance(reason, socket.gaierror):
        return FetchError("dns", f"DNS lookup failed: {reason}", retryable=True)
    if isinstance(reason, ssl.SSLCertVerificationError):
        return FetchError("tls", f"TLS certificate verification failed: {reason}", retryable=False)
    if isinstance(reason, ssl.SSLError):
        return FetchError("tls", f"TLS error: {reason}", retryable=False)
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return FetchError("timeout", f"request timed out: {reason}", retryable=True)
    if isinstance(reason, ConnectionRefusedError):
        if proxy_enabled:
            return FetchError(
                "proxy-connect",
                f"proxy connection refused ({proxy_url or 'configured proxy'}); refusing DIRECT fallback: {reason}",
                retryable=True,
            )
        return FetchError("connect", f"connection refused: {reason}", retryable=True)
    if isinstance(reason, OSError):
        kind = "proxy-connect" if proxy_enabled else "connect"
        return FetchError(kind, f"network connection failed: {reason}", retryable=True)
    return FetchError("network", f"network request failed: {reason}", retryable=False)


def _classify_exception(exc, proxy_enabled, proxy_url=""):
    if isinstance(exc, FetchError):
        return exc
    if isinstance(exc, urllib.error.HTTPError):
        code = int(exc.code)
        retry_after = _parse_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
        kind = "http"
        return FetchError(
            kind,
            f"HTTP {code} {exc.reason}",
            retryable=code in RETRYABLE_HTTP,
            status=code,
            retry_after=retry_after,
        )
    if isinstance(exc, urllib.error.URLError):
        return _classify_network_reason(exc.reason, proxy_enabled, proxy_url)
    if isinstance(exc, (ssl.SSLError, ConnectionRefusedError, TimeoutError, socket.timeout, socket.gaierror, OSError)):
        return _classify_network_reason(exc, proxy_enabled, proxy_url)
    if isinstance(exc, http.client.IncompleteRead):
        return FetchError("download", f"incomplete HTTP body: {exc}", retryable=True)
    return FetchError("network", f"{type(exc).__name__}: {exc}", retryable=False)


def _with_retries(attempt_fn, *, sleep=None):
    """最多重试 MAX_RETRIES 次（总尝试次数 3），指数退避，尊重有限 Retry-After。"""
    if sleep is None:
        sleep = time.sleep
    last = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            return attempt_fn(attempt)
        except FetchError as e:
            last = e
            if not e.retryable or attempt >= MAX_RETRIES:
                raise
            delay = e.retry_after if e.retry_after is not None else BACKOFF_BASE * (2 ** attempt)
            sleep(min(max(delay, 0.0), MAX_BACKOFF))
    raise last


def _open_bytes(req, opener, *, proxy_enabled, proxy_url):
    try:
        with opener.open(req) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            headers = resp.headers
            body = resp.read()
            final_url = resp.geturl()
            _validate_wikimedia_url(final_url)
            return status, headers, body
    except FetchError:
        raise
    except Exception as e:
        raise _classify_exception(e, proxy_enabled, proxy_url) from None


def _api_get(params, opener, *, proxy_enabled=False, proxy_url=""):
    url = API + "?" + urllib.parse.urlencode(params)
    _validate_wikimedia_url(url)

    def attempt(_attempt_no):
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept": "application/json",
        })
        status, _headers, body = _open_bytes(
            req, opener, proxy_enabled=proxy_enabled, proxy_url=proxy_url)
        if status != 200:
            raise FetchError("http", f"unexpected API HTTP status {status}", status=status)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise FetchError("api-json", f"invalid API JSON: {e}", retryable=False) from None
        if isinstance(payload, dict) and payload.get("error"):
            err = payload.get("error") or {}
            code = str(err.get("code") or "api-error")
            info = str(err.get("info") or "")
            retryable = (
                code in API_RETRYABLE_CODES
                or re.search(r"busy|rate.?limit|too many|timeout|temporar", f"{code} {info}", re.I) is not None
            )
            raise FetchError(
                "api-rate-limit" if retryable else "api",
                f"{code}: {info}".strip(": "),
                retryable=retryable,
            )
        return payload

    return _with_retries(attempt)


def _verify_image_bytes(body, ctype):
    if not body:
        raise FetchError("integrity", "downloaded image is empty", retryable=False)
    if ctype == "image/svg+xml":
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError as e:
            raise FetchError("integrity", f"invalid SVG encoding: {e}", retryable=False) from None
        if "<svg" not in text.lower():
            raise FetchError("integrity", "SVG body lacks an <svg> element", retryable=False)
        return
    try:
        from PIL import Image
    except ImportError:
        raise FetchError("integrity", "Pillow is required to validate downloaded image integrity") from None
    expected_fmt = {
        "image/jpeg": "JPEG",
        "image/png": "PNG",
        "image/webp": "WEBP",
        "image/gif": "GIF",
    }.get(ctype)
    try:
        with Image.open(io.BytesIO(body)) as im:
            fmt = (im.format or "").upper()
            im.verify()
        with Image.open(io.BytesIO(body)) as im:
            im.load()
            width, height = im.size
    except Exception as e:
        raise FetchError("integrity", f"image cannot be parsed: {e}", retryable=False) from None
    if width <= 0 or height <= 0:
        raise FetchError("integrity", "image has zero dimensions", retryable=False)
    if expected_fmt and fmt != expected_fmt:
        raise FetchError("mime-mismatch", f"Content-Type {ctype} does not match decoded {fmt}", retryable=False)


def _download_image(url, opener, *, proxy_enabled=False, proxy_url=""):
    _validate_wikimedia_url(url)

    def attempt(_attempt_no):
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept": "image/*",
        })
        status, headers, body = _open_bytes(
            req, opener, proxy_enabled=proxy_enabled, proxy_url=proxy_url)
        if status != 200:
            raise FetchError("http", f"unexpected download HTTP status {status}", status=status)
        ctype = (headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype not in CTYPE_EXT:
            raise FetchError("mime", f"unsupported or missing Content-Type: {ctype or '<missing>'}", retryable=False)
        length = headers.get("Content-Length")
        if length is not None:
            try:
                expected = int(length)
            except ValueError:
                expected = None
            if expected is not None and expected != len(body):
                raise FetchError(
                    "integrity",
                    f"Content-Length mismatch: expected {expected}, got {len(body)}",
                    retryable=False,
                )
        _verify_image_bytes(body, ctype)
        return body, ctype

    return _with_retries(attempt)


def _pick_download_url(ii):
    """选择可下载 URL；Wikimedia API 的缩略图主机 thumb.wikimedia.org 归一到
    允许的 upload.wikimedia.org 路径（同一缩略图对象，实测 200），避免给代理放行额外域名。"""
    raw = ii.get("thumburl") or ii.get("url")
    if not raw:
        return None
    parts = urllib.parse.urlsplit(raw)
    if (parts.hostname or "").lower() == "thumb.wikimedia.org":
        raw = urllib.parse.urlunsplit((parts.scheme, "upload.wikimedia.org", parts.path, parts.query, parts.fragment))
    return raw


def _safe(name):
    return re.sub(r"[^\w\-.]", "_", name)[:60]


def fetch(query, out, count, width, *, opener=None, proxy_url=None):
    """搜索并下载一个 query 的图片；API 失败与下载失败分别报告。"""
    if opener is None:
        opener = build_opener(proxy_url)
    proxy_enabled = bool(proxy_url)
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": count,
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": width,
    }
    try:
        data = _api_get(params, opener, proxy_enabled=proxy_enabled, proxy_url=proxy_url or "")
    except FetchError as e:
        print(f"[FAIL search] {query}: {e}", file=sys.stderr)
        return []
    pages = (data.get("query", {}) or {}).get("pages", {})
    got = []
    for p in list(pages.values())[:count]:
        ii = (p.get("imageinfo") or [{}])[0]
        thumb = _pick_download_url(ii)
        if not thumb:
            print(f"[FAIL dl] {p.get('title', '<untitled>')}: [api-missing-url] no image URL", file=sys.stderr)
            continue
        meta = ii.get("extmetadata", {}) or {}
        lic = (meta.get("LicenseShortName", {}) or {}).get("value", "?")
        artist = re.sub("<[^>]+>", "", (meta.get("Artist", {}) or {}).get("value", "?")).strip()
        # 扩展名只从 URL 的路径取（缩略图 URL 带 ?utm_source=commons.wikimedia.org…，整串 splitext 会取到 .org&…）
        ext = os.path.splitext(urllib.parse.urlparse(thumb).path)[1].lower()
        fn = _safe(query) + "_" + _safe(p.get("title", "img").replace("File:", ""))
        fn = os.path.splitext(fn)[0][:55]
        try:
            body, ctype = _download_image(
                thumb, opener, proxy_enabled=proxy_enabled, proxy_url=proxy_url or "")
        except FetchError as e:
            print(f"[FAIL dl] {thumb}: {e}", file=sys.stderr)
            continue
        ext = CTYPE_EXT.get(ctype) or (ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg") else ".jpg")
        path = os.path.join(out, fn + ext)
        try:
            with open(path, "wb") as f:
                f.write(body)
        except OSError as e:
            print(f"[FAIL dl] {path}: [write] {e}", file=sys.stderr)
            continue
        got.append(path)
        print(f"[OK] {path}  | {lic} | {artist} | {ii.get('descriptionurl','')}")
    if not got:
        print(f"[EMPTY] 「{query}」没抓到——换关键词，或走 Phase 3.5 兜底", file=sys.stderr)
    return got


def main(argv=None):
    ap = argparse.ArgumentParser(description="Wikimedia Commons 真图抓取（DesignWise 素材 T0）")
    ap.add_argument("--query", nargs="+", required=True, help="一个或多个英文关键词（英文命中率高）")
    ap.add_argument("--out", required=True, help="输出目录（建议 项目/assets/img）")
    ap.add_argument("--count", type=int, default=2, help="每个关键词抓几张（默认 2）")
    ap.add_argument("--width", type=int, default=1600, help="缩放宽度 px（默认 1600）")
    a = ap.parse_args(argv)
    try:
        proxy_url = resolve_image_proxy()
        opener = build_opener(proxy_url)
    except FetchError as e:
        print(f"[FAIL config] {e}", file=sys.stderr)
        sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    allgot = []
    for q in a.query:
        allgot += fetch(q, a.out, a.count, a.width, opener=opener, proxy_url=proxy_url)
    print(f"\n=== 共下载 {len(allgot)} 张到 {a.out} ===")
    print("⚠️ 诚实性核对：去掉每张图信息是否有损？许可是否允许用途？不合适的删掉。")
    if not allgot:
        print("❌ 全部失败 → 走 Phase 3.5 取图三级兜底（Unsplash/Pexels → 生图 → 诚实 placeholder，不卡流程）", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
