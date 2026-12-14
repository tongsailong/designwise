#!/usr/bin/env python3
"""zcode_image.py — ZCode 宿主的真实图像生成适配器

为什么有它：生图方法论已并入本 skill（见 `references/image-generation.md`），不依赖任何
外部生图 skill。ZCode 自己配置的 CPA 代理已暴露 `gpt-image-*` 模型，这个脚本把那条通路
收窄成一条命令，只做一件事：**真的调用图像接口，拿回真的 PNG 字节**。

它不搜索图片、不写提示词交差、不用占位图——拿不到图就非零退出并说明原因。

用法：
    python3 scripts/zcode_image.py --health
    python3 scripts/zcode_image.py --prompt "..." --out out.png
    python3 scripts/zcode_image.py --prompt "..." --out out.webp --profile premium \
      --size 1024x1536 --fit cover --output-format webp --compression 82 \
      --meta-out out.meta.json
    python3 scripts/zcode_image.py --prompt "..." --out out.png --ref base.png --size 1536x1024 [--fit cover|contain|stretch]
    python3 scripts/zcode_image.py --prompt "..." --out a.png --n 2   # 输出 a-1.png a-2.png
    # 视觉上下文包：多参考图必须逐张说明用途（keep/borrow/avoid/constraint）
    python3 scripts/zcode_image.py --prompt "..." --out out.png \
      --ref home.png --ref-brand brand.png \
      --ref-intent "keep=暗色底+绿色主色;borrow=卡片圆角" --ref-intent "borrow=图形语言;avoid=品牌 logo"
    # 精准编辑：透明 PNG markup 标注编辑区域（需 --ref 底图，尺寸与底图一致）
    python3 scripts/zcode_image.py --prompt "只改标记区域的..." --out out.png \
      --ref base.png --markup region.png
    # 矢量/动画输出：svg 与 gif 由模型直接产出，脚本校验真矢量/真动画，绝不由位图改名
    python3 scripts/zcode_image.py --prompt "..." --out icon.svg --output-format svg
    python3 scripts/zcode_image.py --prompt "..." --out loop.gif --output-format gif

模型路由（默认 final = gpt-image-2.6-sunburst / high / high）：
    final     Sunburst  high    high    正式素材默认
    premium   Sunburst  high    xhigh   核心主题插画/首页主视觉
    max       Sunburst  high    max     少量最高优先级资产
    explore   Flare     medium  medium  快速探索/多方案初稿
    draft     Flare     low     low     低成本构图验证
`--model` / `--complexity` / `--quality` 可逐项覆盖；脚本不会在失败时静默回退到旧模型。

输出格式：png / jpeg / webp 由本地 Pillow 规范化并回读校验；svg / gif 只接受上游真正
返回的矢量 XML / 动画 GIF，网关把格式静默归一成 PNG 时失败关闭（不改名、不伪造）。
`--markup` 只在 `/images/edits` 上与 `--ref` 底图配合使用，透明 PNG 之外会先报错不发请求。

退出码：0 = 拿到真实图片；2 = 本机无可用图像模型或默认 2.6 模型缺失；1 = 调用失败。
凭据只从 ZCode provider 配置或 ZCODE_CPA_BASE_URL / ZCODE_CPA_API_KEY 读取，
不打印、不落盘。
"""

import argparse
import base64
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime

CONFIG = os.path.expanduser(
    os.environ.get("ZCODE_PROVIDER_CONFIG", "~/.zcode/v2/provider_config.json"))

# GPT-Image-2.6 把「生成前规划」与「像素渲染质量」拆成两个参数：
# complexity 控制规划算力（默认 high），quality 控制渲染细节。两者不能混用。
PROFILES = {
    "final": {"model": "gpt-image-2.6-sunburst", "complexity": "high", "quality": "high",
              "purpose": "正式素材默认：常规插画、场景与重要页面素材"},
    "premium": {"model": "gpt-image-2.6-sunburst", "complexity": "high", "quality": "xhigh",
                "purpose": "精品素材：核心主题插画、首页主视觉、精细编辑"},
    "max": {"model": "gpt-image-2.6-sunburst", "complexity": "high", "quality": "max",
            "purpose": "少量最高优先级精品资产"},
    "explore": {"model": "gpt-image-2.6-flare", "complexity": "medium", "quality": "medium",
                "purpose": "快速探索、多方案初稿、普通素材尝试"},
    "draft": {"model": "gpt-image-2.6-flare", "complexity": "low", "quality": "low",
              "purpose": "低成本构图验证与快速迭代"},
}
DEFAULT_PROFILE = "final"
DEFAULT_MODEL = PROFILES[DEFAULT_PROFILE]["model"]
COMPLEXITY_VALUES = ("low", "medium", "high")
QUALITY_VALUES = ("auto", "low", "medium", "high", "xhigh", "max")
OUTPUT_FORMATS = ("png", "jpeg", "webp", "svg", "gif")
RASTER_FORMATS = ("png", "jpeg", "webp")
VECTOR_FORMATS = ("svg", "gif")
BACKGROUND_VALUES = ("auto", "opaque", "transparent")
IMAGE_26_PREFIX = "gpt-image-2.6"
EXT_BY_FORMAT = {"png": ".png", "jpeg": ".jpg", "webp": ".webp",
                 "svg": ".svg", "gif": ".gif"}
MAGIC = {
    b"\x89PNG\r\n\x1a\n": "png",
    b"\xff\xd8\xff": "jpeg",
    b"GIF87a": "gif",
    b"GIF89a": "gif",
}
MIME = {"png": "image/png", "jpeg": "image/jpeg", "webp": "image/webp",
        "svg": "image/svg+xml", "gif": "image/gif"}
# SVG 真矢量判定用的几何元素；只认这些才算「可编辑矢量」，文本/位图都不算。
SVG_SHAPES = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line"}
SVG_FORBIDDEN = {"script", "foreignobject", "iframe", "image", "video", "audio"}
REF_INTENT_KEYS = {"keep": "keep", "borrow": "borrow", "avoid": "avoid",
                   "forbid": "avoid", "constraint": "constraint",
                   "保留": "keep", "借鉴": "borrow", "禁止": "avoid", "约束": "constraint"}



class ConfigError(RuntimeError):
    """provider 配置缺失或不可读；消息里不出现密钥。"""


class ImageOutputError(RuntimeError):
    """上游返回的图片数据不完整或不符合契约。"""


def load_endpoint():
    """返回 (baseUrl, apiKey)。

    宿主无关的覆盖方式：同时设置 ZCODE_CPA_BASE_URL / ZCODE_CPA_API_KEY 即可，
    不要求存在 ~/.zcode 配置。两者都没设置时才回落到 ZCode provider 配置。
    """
    env_base = os.environ.get("ZCODE_CPA_BASE_URL", "").strip()
    env_key = os.environ.get("ZCODE_CPA_API_KEY", "").strip()
    if env_base and env_key:
        return env_base.rstrip("/"), env_key
    config = os.path.expanduser(os.environ.get("ZCODE_PROVIDER_CONFIG", CONFIG))
    try:
        with open(config, "r", encoding="utf-8") as f:
            cfg = json.load(f)["config"]
        for pr in cfg["providerConfigRules"]["providerRules"]:
            c = pr.get("config") or {}
            base = ((c.get("api") or {}).get("baseUrl") or "").rstrip("/")
            key = ((c.get("access") or {}).get("apiKey") or "").strip()
            label = f"{pr.get('name') or ''} {pr.get('id') or ''}".lower()
            # 只看名称/id 与 baseUrl，不对整条 rule（含密钥字段）做子串匹配
            if base and key and ("8317" in base or "cpa" in label or "cpa" in base.lower()):
                return base, key
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ConfigError(f"无法读取 provider 配置：{config}（{type(exc).__name__}）") from exc
    raise ConfigError(
        "找不到可用的 CPA provider 配置；可设置 ZCODE_CPA_BASE_URL / "
        f"ZCODE_CPA_API_KEY，或提供 {config}")


def post(url, key, payload, timeout):
    req = urllib.request.Request(
        url,
        method="POST",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        data=json.dumps(payload).encode(),
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get_models(base, key):
    req = urllib.request.Request(base + "/models", headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=60) as r:
        return [m.get("id", "") for m in json.loads(r.read()).get("data", [])]


def health():
    try:
        base, key = load_endpoint()
    except ConfigError as exc:
        print(f"❌ {exc}")
        return 2
    try:
        models = get_models(base, key)
    except Exception as e:
        print(f"❌ 无法列出模型：{type(e).__name__}")
        return 2
    image_models = sorted(m for m in models if "image" in m)
    if not image_models:
        print("❌ 接口可达，但没有 image 模型")
        return 2
    print("✅ 图片接口可用（零成本检查，未生成图片）")
    print("   默认 final：" + DEFAULT_MODEL + "（Sunburst / complexity=high / quality=high）")
    if DEFAULT_MODEL not in image_models:
        print(f"❌ 默认模型 {DEFAULT_MODEL} 不在可用列表；本脚本不会静默降级到旧模型")
        print("   可用模型：" + "、".join(image_models))
        return 2
    if PROFILES["explore"]["model"] not in image_models:
        print(f"   ⚠️ 快速探索模型 {PROFILES['explore']['model']} 不在可用列表；"
              "explore/draft 档不可用")
    models_26 = [m for m in image_models if m.startswith(IMAGE_26_PREFIX)]
    print("   可用 2.6 模型：" + ("、".join(models_26) if models_26 else "无"))
    print("   全部 image 模型：" + "、".join(image_models))
    return 0


def sniff(raw):
    for magic, kind in MAGIC.items():
        if raw.startswith(magic):
            return kind
    # RIFF 容器不止 WebP（WAVE/AVI 也用它）；必须再核对 WEBP 标识与 VP8 块。
    if len(raw) >= 16 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" \
            and raw[12:16] in (b"VP8 ", b"VP8L", b"VP8X"):
        return "webp"
    # SVG 是文本：允许 UTF-8 BOM / 前导空白，但根元素必须是 svg（严格 XML 见 validate_svg）。
    head = raw[:4096].lstrip(b"\xef\xbb\xbf").lstrip()
    if head.startswith(b"<?xml") or head.startswith(b"<svg"):
        if b"<svg" in head[:1024]:
            return "svg"
    return None


def image_complete(raw, kind):
    """只凭魔数不足以证明「完整图片」；这里再加一个廉价的尾部/长度结构检查。"""
    if kind == "png":
        return raw.rstrip(b"\x00")[-12:].find(b"IEND") >= 0
    if kind == "jpeg":
        return raw.rstrip(b"\x00").endswith(b"\xff\xd9")
    if kind == "webp":
        if len(raw) < 12:
            return False
        size = int.from_bytes(raw[4:8], "little")
        return len(raw) >= size + 8
    if kind == "gif":
        # 结构完整性与是否真动画由 Pillow 的 gif_info() 判定；这里只挡明显截断。
        return len(raw) >= 32 and raw.rstrip(b"\x00").endswith(b"\x3b")
    if kind == "svg":
        # XML 合法性、真矢量与危险节点由 validate_svg() 判定；这里只挡空壳。
        return b"</svg>" in raw or (b"<svg" in raw and raw.rstrip().endswith(b">"))
    return False


def _tag_name(tag):
    """'{http://www.w3.org/2000/svg}path' → 'path'。"""
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else str(tag).lower()


def validate_svg(raw):
    """证明这是「可编辑的真矢量」：合法 XML、几何形状、无位图/外链/脚本。

    返回事实字典；不合格抛 ImageOutputError（消息里说明是哪一条不合格）。
    """
    import xml.etree.ElementTree as ET
    lower = raw.lower()
    if b"<!doctype" in lower or b"<!entity" in lower:
        raise ImageOutputError("SVG 含 DOCTYPE/ENTITY 声明，拒绝解析（可能是 XXE 或实体膨胀）")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ImageOutputError(f"SVG 不是合法 XML（{exc}）") from exc
    if _tag_name(root.tag) != "svg":
        raise ImageOutputError(f"SVG 根元素是 <{_tag_name(root.tag)}>，不是 <svg>")
    shapes, colors, total = 0, set(), 0
    for el in root.iter():
        name = _tag_name(el.tag)
        total += 1
        if name in SVG_FORBIDDEN:
            raise ImageOutputError(
                f"SVG 含 <{name}>：位图/脚本/外嵌内容不算可编辑矢量，不得当 SVG 素材交付")
        if name in SVG_SHAPES:
            shapes += 1
        for attr, value in el.attrib.items():
            a = attr.rsplit("}", 1)[-1].lower()
            v = (value or "").strip().lower()
            if a in ("href", "src") and (v.startswith(("http://", "https://", "data:", "//"))):
                raise ImageOutputError(f"SVG 含外部/内嵌资源引用（{a}={v[:40]}），不是自包含矢量")
            if a in ("fill", "stroke") and v.startswith("#"):
                colors.add(v)
            elif a in ("fill", "stroke") and v.startswith("url(") and "http" in v:
                raise ImageOutputError("SVG 的 fill/stroke 引用了外部资源")
    if shapes < 1:
        raise ImageOutputError("SVG 没有任何几何形状（path/rect/circle…），不是可编辑矢量图形")
    return {"format": "svg", "elements": total, "shapes": shapes,
            "colors": sorted(colors), "vector": True, "bytes": len(raw)}


def gif_info(path):
    """回读 GIF：帧数、尺寸、帧间隔、循环；单帧 GIF 不算动画，失败关闭。"""
    try:
        from PIL import Image
    except ImportError as e:
        raise ImageOutputError("未安装 Pillow，无法验证 GIF 帧结构") from e
    try:
        with Image.open(path) as im:
            if (im.format or "").lower() != "gif":
                raise ImageOutputError(f"GIF 文件实际格式是 {im.format or '未知'}")
            n = getattr(im, "n_frames", 1)
            durations, start = [], float(im.info.get("duration") or 0)
            for i in range(n):
                im.seek(i)
                durations.append(float(im.info.get("duration") or start or 0))
            if n < 2:
                raise ImageOutputError("GIF 只有 1 帧，不是真实动画（不得把静态图改名成 gif）")
            if any(d <= 0 for d in durations):
                raise ImageOutputError(f"GIF 帧间隔缺失或非正（{durations}），不是可用动画")
            return {"format": "gif", "frames": n, "width": im.width, "height": im.height,
                    "durations_ms": durations, "loop": im.info.get("loop"),
                    "bytes": os.path.getsize(path)}
    except ImageOutputError:
        raise
    except Exception as e:
        raise ImageOutputError(f"GIF 帧结构校验失败（{type(e).__name__}）：{e}") from e


def markup_check(path, base_paths):
    """markup 是标注编辑区域的透明 PNG：必须有 alpha，且既透明又确有笔迹。

    同时要求与底图像素尺寸一致——尺寸不一致时上游的叠加语义无法保证，先报错。
    """
    try:
        from PIL import Image
    except ImportError as e:
        raise ImageOutputError("未安装 Pillow，无法验证 markup 透明层") from e
    try:
        with Image.open(path) as im:
            if (im.format or "").lower() != "png":
                raise ImageOutputError(f"markup 必须是 PNG（实际 {im.format or '未知'}）")
            if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
                raise ImageOutputError("markup 没有 alpha 通道；标注层必须是透明底 PNG")
            rgba = im.convert("RGBA")
            alpha = rgba.split()[3]
            lo, hi = alpha.getextrema()
            if hi < 8:
                raise ImageOutputError("markup 全透明，没有任何标注笔迹")
            hist = alpha.histogram()
            total = sum(hist)
            transparent = sum(hist[:9])   # alpha <= 8：视为透明
            marked = sum(hist[96:])       # alpha >= 96：视为有效笔迹
            if transparent / total < 0.5:
                raise ImageOutputError(
                    "markup 透明像素不足 50%：这不是「标注区域」的叠加层，而像整图/背景层")
            if marked / total < 0.0005:
                raise ImageOutputError("markup 标注笔迹太少（<0.05% 像素），无法定位编辑区域")
            size = rgba.size
            for p in base_paths:
                try:
                    with Image.open(p) as base_im:
                        if base_im.size != size:
                            raise ImageOutputError(
                                f"markup 尺寸 {size} 与底图 {os.path.basename(p)} 的 "
                                f"{base_im.size} 不一致；标注层必须与底图同尺寸")
                except ImageOutputError:
                    raise
                except Exception:
                    continue  # 底图不是 Pillow 可读格式时，只能记录无法核对
            return {"file": path, "sha256": sha256_file(path), "width": size[0],
                    "height": size[1], "marked_ratio": round(marked / total, 4),
                    "transparent_ratio": round(transparent / total, 3), "lo_alpha": lo}
    except ImageOutputError:
        raise
    except Exception as e:
        raise ImageOutputError(f"markup 校验失败（{type(e).__name__}）：{e}") from e


def parse_ref_intents(specs):
    """解析 --ref-intent：'keep=…;borrow=…;avoid=…;constraint=…' → dict 列表。

    avoid 与 forbid 等价（都表示禁止），保留/借鉴/禁止/约束是中文别名。
    """
    intents = []
    for spec in specs:
        parts = {}
        for chunk in str(spec).split(";"):
            chunk = chunk.strip()
            if not chunk:
                continue
            if "=" not in chunk:
                raise ConfigError(
                    f"--ref-intent 片段缺少 '='：{chunk!r}（格式 keep=…;borrow=…;avoid|forbid=…;constraint=…）")
            k, v = chunk.split("=", 1)
            key = REF_INTENT_KEYS.get(k.strip().lower()) or REF_INTENT_KEYS.get(k.strip())
            if not key:
                raise ConfigError(
                    f"--ref-intent 未知键 {k.strip()!r}；只用 keep/borrow/avoid（forbid）/constraint（或保留/借鉴/禁止/约束）")
            v = v.strip()
            if not v:
                raise ConfigError(f"--ref-intent 的 {k.strip()} 值为空")
            parts[key] = v
        if not parts:
            raise ConfigError("--ref-intent 为空；至少要说明这张参考图保留/借鉴/禁止什么")
        intents.append(parts)
    return intents


def ref_intent_block(refs, intents):
    """把每张参考图的用途写成模型可执行的约束块（顺序与 --ref 一致）。"""
    labels = {"keep": "必须保留", "borrow": "可借鉴", "avoid": "禁止复制",
              "constraint": "约束"}
    lines = ["参考图角色（按参考图顺序，逐张遵守；未写到的部分不作要求）："]
    for i, (path, _raw, _kind) in enumerate(refs):
        intent = intents[i] if i < len(intents) else {}
        bits = [f"{labels[k]} {intent[k]}" for k in ("keep", "borrow", "avoid", "constraint")
                if intent.get(k)]
        name = os.path.basename(path)
        lines.append(f"- 参考图 {i + 1}「{name}」：" + ("；".join(bits) if bits else "仅作整体参考"))
    lines.append("参考图之间冲突时，以列表中更靠前的参考图为准；不得引入参考图之外的新品牌/新文字。")
    return "\n".join(lines)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- 尺寸适配
# 参考实现：huashu-gpt-image 的 gen_via_cpa.py（fit_to_size / _ratio_hint）。
# CPA 实测不遵守 size 参数，最终像素只能由本地 Pillow 保证；比例诉求靠 hint
# 写进 prompt 让模型自选画布时贴近目标比例，这里的裁剪量就是模型没听话的代价。

class FitError(RuntimeError):
    """尺寸适配失败：调用方必须明确报错，不得带着错误尺寸的文件继续。"""


def _parse_size(size):
    if not size:
        return None
    m = re.fullmatch(r"\s*(\d+)\s*[x×]\s*(\d+)\s*", size)
    if not m:
        return None
    w, h = int(m.group(1)), int(m.group(2))
    return (w, h) if w > 0 and h > 0 else None


def _ratio_hint(size):
    """把目标尺寸翻成一句写给模型的构图约束（语义与参考实现一致）。"""
    t = _parse_size(size)
    if not t:
        return ""
    w, h = t
    g = math.gcd(w, h)
    rw, rh = w // g, h // g
    ratio = f"{rw}:{rh}" if max(rw, rh) <= 40 else f"{w / h:.2f}:1"
    orient = "横构图" if w > h else ("竖构图" if h > w else "方形构图")
    return (f"构图约束：按 {ratio} 的目标宽高比做{orient}，主体居中、四周留出安全边距，"
            f"不要贴边（成图会再适配到 {size}）。")


def size_error(size):
    """官方尺寸约束：宽高为 16 的倍数，宽高比 1:3–3:1。返回错误说明或 None。"""
    t = _parse_size(size)
    if not t:
        return f"无效的目标尺寸：{size!r}（应为宽x高，如 1024x1536）"
    w, h = t
    if w % 16 or h % 16:
        return f"尺寸 {w}x{h} 不符合官方约束：宽高都必须是 16 的倍数"
    if not (1 / 3 <= w / h <= 3):
        return f"尺寸 {w}x{h} 不符合官方约束：宽高比必须在 1:3 到 3:1 之间"
    return None


def fit_to_size(path, size, mode):
    """把已写盘的图片适配到目标像素。返回一句说明；失败抛 FitError。

    cover   = 等比铺满后居中裁剪（满幅无留白，裁掉超出的一边）
    contain = 完整保留内容，短边方向留白（不裁内容，留白区为透明，落盘为
              不支持透明的格式时合成到白底）
    stretch = 直接拉伸到目标尺寸（会变形）
    """
    target = _parse_size(size)
    if not target:
        raise FitError(f"无效的目标尺寸：{size!r}")
    try:
        from PIL import Image
    except ImportError as e:
        raise FitError("未安装 Pillow，无法保证精确输出尺寸（本脚本不做无尺寸保证的输出）") from e
    tw, th = target
    if tw < 1 or th < 1:
        raise FitError(f"目标尺寸无效：{tw}x{th}")
    try:
        with Image.open(path) as im:
            src = im.size
            if src == (tw, th):
                return f"尺寸对齐：模型原始就是 {src[0]}x{src[1]}，无需适配"
            if mode == "stretch":
                out = im.convert("RGBA").resize((tw, th), Image.LANCZOS)
                nw, nh = tw, th
            elif mode == "contain":
                scale = min(tw / src[0], th / src[1])
                nw, nh = max(1, round(src[0] * scale)), max(1, round(src[1] * scale))
                resized = im.convert("RGBA").resize((nw, nh), Image.LANCZOS)
                out = Image.new("RGBA", (tw, th), (255, 255, 255, 0))
                out.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
            else:  # cover：等比放大到铺满，再居中裁剪
                scale = max(tw / src[0], th / src[1])
                nw, nh = max(tw, round(src[0] * scale)), max(th, round(src[1] * scale))
                resized = im.convert("RGBA").resize((nw, nh), Image.LANCZOS)
                left, top = (nw - tw) // 2, (nh - th) // 2
                out = resized.crop((left, top, left + tw, top + th))
            try:
                out.save(path)
            except OSError:
                # 目标格式存不下 alpha（如 JPEG）：合成到白底再存，留白语义不变
                bg = Image.new("RGB", out.size, (255, 255, 255))
                bg.paste(out, mask=out.split()[3])
                bg.save(path)
    except FitError:
        raise
    except Exception as e:
        raise FitError(f"图片适配失败（{type(e).__name__}）：{e}") from e

    # 最终宽高必须严格一致，不能靠「应该对了」
    try:
        with Image.open(path) as chk:
            if chk.size != (tw, th):
                raise FitError(f"适配后尺寸不符：得到 {chk.size[0]}x{chk.size[1]}，要求 {tw}x{th}")
    except FitError:
        raise
    except Exception as e:
        raise FitError(f"适配结果回读校验失败（{type(e).__name__}）：{e}") from e

    note = (f"模型产出 {src[0]}x{src[1]}（{src[0] / src[1]:.2f}:1）→ Pillow 适配到 {tw}x{th}（{tw / th:.2f}:1）")
    if mode == "stretch":
        return note + "；⚠️ stretch 是直接拉伸，原图比例与目标不一致时会变形"
    if mode == "contain":
        kept = (nw * nh) / (tw * th)
        if kept < 0.99:
            return note + f"；{'左右' if nw < tw else '上下'}留白 {1 - kept:.0%}（内容完整保留，未被裁）"
        return note
    if nw > tw:
        cut, axis = (nw - tw) / nw, "左右"
    elif nh > th:
        cut, axis = (nh - th) / nh, "上下"
    else:
        return note
    if cut <= 0.02:
        return note
    if cut >= 0.25:
        return (note + f"；🔴 {axis}裁掉 {cut:.0%}（只留原图 {1 - cut:.0%}）——主体贴边就会被切，"
                       f"建议改 --fit contain、把目标比例改得接近模型画布，或靠比例约束重出")
    if cut >= 0.08:
        return note + f"；注意{axis}裁掉 {cut:.0%}，关键信息别贴边"
    return note + f"；{axis}裁掉 {cut:.0%}"


def convert_format(path, fmt, compression=None):
    """把已写盘图片转成目标格式（Pillow）。返回说明；失败抛 FitError。

    Image API 的 output_format 在当前 CPA 网关会被规范化成 PNG，所以最终格式
    必须由本地保证；JPEG/WebP 的 output_compression 同样在这里落地。
    """
    if fmt not in OUTPUT_FORMATS:
        raise FitError(f"不支持的输出格式：{fmt!r}")
    try:
        from PIL import Image
    except ImportError as e:
        raise FitError("未安装 Pillow，无法转换输出格式") from e
    try:
        with Image.open(path) as im:
            src = (im.format or "").lower()
            if src == fmt and not (fmt in ("jpeg", "webp") and compression is not None):
                return ""
            if fmt == "jpeg":
                # JPEG 无 alpha：透明像素直接丢 alpha 会露出黑底/杂色，先合成到白底
                if im.mode in ("RGBA", "LA") or "transparency" in im.info:
                    rgba = im.convert("RGBA")
                    out = Image.new("RGB", rgba.size, (255, 255, 255))
                    out.paste(rgba, mask=rgba.split()[-1])
                else:
                    out = im.convert("RGB")
            elif im.mode in ("RGBA", "LA") or "transparency" in im.info:
                out = im.convert("RGBA")
            else:
                out = im.convert("RGB")
            kwargs = {}
            if fmt in ("jpeg", "webp") and compression is not None:
                kwargs["quality"] = compression
            if fmt == "jpeg":
                kwargs["optimize"] = True
            elif fmt == "webp":
                kwargs["method"] = 6
            target_format = {"png": "PNG", "jpeg": "JPEG", "webp": "WEBP"}[fmt]
            out_dir = os.path.dirname(os.path.abspath(path)) or "."
            fd, tmp = tempfile.mkstemp(prefix=".zcode-convert-",
                                       suffix=EXT_BY_FORMAT[fmt], dir=out_dir)
            os.close(fd)
            try:
                out.save(tmp, format=target_format, **kwargs)
                os.replace(tmp, path)
            finally:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
    except FitError:
        raise
    except Exception as e:
        raise FitError(f"格式转换失败（{type(e).__name__}）：{e}") from e
    note = f"{src or '未知'}→{fmt}"
    if fmt in ("jpeg", "webp") and compression is not None:
        note += f"（压缩 {compression}）"
    return note


def image_info(path):
    """回读最终文件的真实格式/尺寸/字节数；失败抛 FitError。"""
    try:
        from PIL import Image
    except ImportError as e:
        raise FitError("未安装 Pillow，无法回读图片信息") from e
    try:
        with Image.open(path) as im:
            return {
                "width": im.width,
                "height": im.height,
                "format": (im.format or "").lower(),
                "mode": im.mode,
                "has_alpha": (im.mode in ("RGBA", "LA", "PA")
                              or (im.mode == "P" and "transparency" in im.info)),
                "bytes": os.path.getsize(path),
            }
    except Exception as e:
        raise FitError(f"回读图片信息失败（{type(e).__name__}）：{e}") from e


def write_meta(path, meta):
    """原子写入生成元数据 JSON；不包含任何凭据（prompt 正文见 --prompt-out）。

    证据纪律：`--meta-out` 会在请求发出**前**先写一份 `status: "requested"` 的记录，
    请求结束后原路径原子改写为 `status: "ok" | "failed"`。一次真实生成因此对应
    一条带 `request_id` / `requested_at` / `prompt_sha256` 的原始记录；失败也会留下
    `status: "failed"` 且 `assets: []`，不会被误记成成功。
    """
    path = os.path.abspath(path)
    out_dir = os.path.dirname(path) or "."
    os.makedirs(out_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".zcode-meta-", suffix=".json", dir=out_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def write_text_atomic(path, text):
    """原子写入 prompt 原文；请求发出前调用，保证 prompt 先于生成落盘。

    必须逐字节写入 `text`，不补换行：meta 里的 `prompt_sha256` 是对
    `prompt.encode("utf-8")` 计算的，文件若附加换行就与记录不一致，事后无法按
    指纹核验「这次请求实际发了什么」。
    """
    path = os.path.abspath(path)
    out_dir = os.path.dirname(path) or "."
    os.makedirs(out_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".zcode-prompt-", suffix=".txt", dir=out_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt")
    ap.add_argument("--out")
    ap.add_argument("--profile", choices=sorted(PROFILES), default=DEFAULT_PROFILE,
                    help="模型/参数路由档位（默认 final = 2.6 Sunburst high/high）")
    ap.add_argument("--model", default=None,
                    help=f"覆盖模型；默认取 profile（正式默认 {DEFAULT_MODEL}）")
    ap.add_argument("--complexity", choices=COMPLEXITY_VALUES, default=None,
                    help="覆盖 complexity（2.6 默认 high）")
    ap.add_argument("--quality", choices=QUALITY_VALUES, default=None,
                    help="覆盖 quality（默认 high；精品可用 xhigh/max）")
    ap.add_argument("--output-format", choices=OUTPUT_FORMATS, default="png",
                    help="最终文件格式（默认 png；普通素材建议 webp）")
    ap.add_argument("--compression", type=int, default=None,
                    help="JPEG/WebP 压缩质量 0-100；PNG 不支持")
    ap.add_argument("--background", choices=BACKGROUND_VALUES, default=None,
                    help="背景：auto / opaque / transparent（透明需回读 alpha 验证）")
    ap.add_argument("--meta-out", default=None,
                    help="生成记录 JSON：请求前写 status=requested，结束后改写为 ok/failed"
                         "（含 request_id/prompt_sha256/产物 sha256）；默认 <out>.meta.json")
    ap.add_argument("--prompt-out", default=None,
                    help="把本次实际发送的 prompt 原文在请求前原子落盘（生成证据链必需）；"
                         "默认 <out>.prompt.txt")
    ap.add_argument("--request-id", default=None,
                    help="本次生成记录 id；默认自动生成 uuid4")
    ap.add_argument("--size", default=None, help="如 1536x1024；网关可能只近似遵守，最终尺寸由本地 Pillow 保证")
    ap.add_argument("--fit", choices=["cover", "contain", "stretch"], default="cover",
                    help="尺寸适配模式：cover 居中裁剪（默认）/ contain 留白完整保留 / stretch 直接拉伸")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--ref", action="append", default=[], help="参考图路径（走 /images/edits）")
    ap.add_argument("--ref-intent", action="append", default=[],
                    help="逐张说明参考图用途：keep=…;borrow=…;avoid=…;constraint=…（与 --ref 一一对应；多参考图必填）")
    ap.add_argument("--markup", default=None,
                    help="透明 PNG 标注层，圈出要编辑的区域（需 --ref 底图，走 /images/edits）")
    ap.add_argument("--health", action="store_true")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args()

    if a.health:
        return health()
    if not a.prompt or not a.out:
        ap.error("需要 --prompt 和 --out")

    profile = PROFILES[a.profile]
    model = a.model or profile["model"]
    complexity = a.complexity if a.complexity is not None else profile["complexity"]
    quality = a.quality if a.quality is not None else profile["quality"]
    fmt = a.output_format
    compression = a.compression

    if compression is not None and not (0 <= compression <= 100):
        print("❌ --compression 必须在 0-100 之间")
        return 1
    if compression is not None and fmt not in ("jpeg", "webp"):
        print("❌ PNG 不支持 output_compression（SVG/GIF 同样不支持）；请改用 --output-format webp 或 jpeg")
        return 1
    if a.background == "transparent" and fmt == "jpeg":
        print("❌ JPEG 不支持透明背景；请改用 --output-format png 或 webp")
        return 1
    if fmt in VECTOR_FORMATS:
        # 矢量/动画的画布与帧由模型决定，本地不做改尺寸/改格式，否则会伪造能力。
        if a.size:
            print(f"❌ {fmt} 不支持 --size：画布由模型输出，本地不改矢量/动画尺寸")
            return 1
        if a.background:
            print(f"❌ {fmt} 不支持 --background：{fmt} 本身不带背景参数语义")
            return 1
        if a.fit != "cover":
            print(f"❌ {fmt} 不支持 --fit：没有可裁剪的位图画布")
            return 1
    if a.markup and fmt in VECTOR_FORMATS:
        print(f"❌ {fmt} 不支持 --markup：标注编辑只走位图 /images/edits")
        return 1
    if not model.startswith(IMAGE_26_PREFIX):
        print(f"⚠️ 显式使用非 2.6 模型 {model}；脚本不会自动回退，但该模型不在默认路由内")
        if a.complexity is not None:
            print("   ⚠️ 该模型未声明 complexity 参数，已忽略 --complexity")
            complexity = None

    stem, ext = os.path.splitext(a.out)
    if not ext:
        a.out = a.out + EXT_BY_FORMAT[fmt]
        stem, ext = os.path.splitext(a.out)
    ext_formats = {".png": {"png"}, ".jpg": {"jpeg"}, ".jpeg": {"jpeg"}, ".webp": {"webp"},
                   ".svg": {"svg"}, ".gif": {"gif"}}
    if fmt not in ext_formats.get(ext.lower(), set()):
        print(f"❌ 输出扩展名 {ext} 与 --output-format {fmt} 不一致；请对齐后重试")
        return 1

    if a.size:
        err = size_error(a.size)
        if err:
            print(f"❌ {err}")
            return 1
    target = _parse_size(a.size)
    hint = _ratio_hint(a.size)
    prompt = f"{a.prompt}\n{hint}" if hint else a.prompt
    # 精确尺寸、格式转换与元数据回读都依赖 Pillow：本地可预知的条件必须在发请求前检查。
    if importlib.util.find_spec("PIL") is None:
        need = []
        if target:
            need.append("--size 的精确尺寸")
        if fmt != "png":
            need.append(f"--output-format {fmt} 的格式转换")
        if a.meta_out:
            need.append("--meta-out 的产物回读")
        if a.markup:
            need.append("--markup 的透明层校验")
        if need:
            print("❌ 未安装 Pillow，无法保证" + "、".join(need) + "；未发起生成请求")
            return 1

    try:
        base, key = load_endpoint()
    except ConfigError as exc:
        print(f"❌ {exc}")
        return 2
    if a.n > 4:
        print("⚠️ --n 上限为 4，按 4 处理")
    n = max(1, min(int(a.n), 4))

    refs = []
    for p in a.ref:
        p = os.path.abspath(os.path.expanduser(p))
        if not os.path.isfile(p):
            print(f"❌ 参考图不存在：{p}")
            return 1
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            print(f"❌ 参考图读取失败：{p}（{type(exc).__name__}）")
            return 1
        kind = sniff(raw)
        if not kind or not image_complete(raw, kind):
            print(f"❌ 参考图不是完整图片：{p}")
            return 1
        if kind not in RASTER_FORMATS:
            print(f"❌ 参考图必须是 png/jpeg/webp（实际 {kind}）："
                  "矢量/动画不作为参考图输入，避免上游语义不明")
            return 1
        refs.append((p, raw, kind))
        print(f"参考图 {p} · {kind} · {len(raw)} B · sha256 {hashlib.sha256(raw).hexdigest()[:16]}")

    # 视觉上下文包：多参考图必须逐张说明用途，否则等于把图不加说明地堆进 prompt。
    try:
        intents = parse_ref_intents(a.ref_intent)
    except ConfigError as exc:
        print(f"❌ {exc}")
        return 1
    if intents and len(intents) != len(refs):
        print(f"❌ --ref-intent 有 {len(intents)} 条、--ref 有 {len(refs)} 张；必须一一对应")
        return 1
    if len(refs) >= 2 and len(intents) != len(refs):
        print("❌ 多参考图必须逐张说明用途：每张 --ref 配一条 --ref-intent"
              "（keep/borrow/avoid/constraint），不得无说明堆图")
        return 1
    if intents:
        block = ref_intent_block(refs, intents)
        prompt = prompt + "\n" + block if prompt else block
        for i, spec in enumerate(intents):
            print(f"参考图用途 {i + 1}：" + "；".join(f"{k}={v}" for k, v in spec.items()))

    markup = None
    if a.markup:
        if not refs:
            print("❌ --markup 需要底层图片：同时给 --ref <底图>，标注层只在该图上圈区域")
            return 1
        mpath = os.path.abspath(os.path.expanduser(a.markup))
        if not os.path.isfile(mpath):
            print(f"❌ markup 不存在：{mpath}")
            return 1
        try:
            markup = markup_check(mpath, [p for p, _, _ in refs])
        except ImageOutputError as exc:
            print(f"❌ {exc}")
            return 1
        print(f"markup {mpath} · {markup['width']}x{markup['height']} · "
              f"笔迹 {markup['marked_ratio']:.1%} · sha256 {markup['sha256'][:16]}")

    endpoint = "/images/edits" if refs else "/images/generations"
    payload = {
        "model": model,
        "prompt": prompt,
        "n": n,
        "quality": quality,
        "output_format": fmt,
    }
    if complexity:
        payload["complexity"] = complexity
    if a.size:
        payload["size"] = a.size
    if a.background:
        payload["background"] = a.background
    if compression is not None:
        payload["output_compression"] = compression
    if refs:
        payload["images"] = [
            {"image_url": f"data:{MIME[kind]};base64," + base64.b64encode(r).decode()}
            for _, r, kind in refs
        ]
    if markup:
        with open(markup["file"], "rb") as fh:
            markup_b64 = base64.b64encode(fh.read()).decode()
        payload["markup"] = {"image_url": "data:image/png;base64," + markup_b64}
    print(f"请求：{endpoint} · profile={a.profile} · model={model} · "
          f"complexity={complexity or '-'} · quality={quality} · format={fmt} · "
          f"size={a.size or 'auto'} · background={a.background or 'default'}"
          + (f" · compression={compression}" if compression is not None else "")
          + (f" · markup={os.path.basename(markup['file'])}" if markup else ""))

    # 证据链：prompt 原文与请求记录必须在请求发出前落盘。这样「一次真实生成」对应
    # 一条带 request_id 的原始记录，prompt 不会在生成后被反向补写，失败也不会被记成成功。
    # 不给路径也要落盘：默认写到产物同名的 `.prompt.txt` / `.meta.json`——
    # 「忘了传 --prompt-out」不能等于「这次生成没有可追溯记录」。写不进去就不发请求。
    meta_requested = a.meta_out is not None
    if not a.prompt_out:
        a.prompt_out = stem + ".prompt.txt"
    if not a.meta_out:
        a.meta_out = stem + ".meta.json"
    request_id = a.request_id or uuid.uuid4().hex
    prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    requested_at = datetime.now().astimezone().isoformat(timespec="seconds")
    prompt_out_path = None
    if a.prompt_out:
        prompt_out_path = os.path.abspath(os.path.expanduser(a.prompt_out))
        try:
            write_text_atomic(prompt_out_path, prompt)
        except OSError as exc:
            print(f"❌ prompt 落盘失败（{type(exc).__name__}）：{prompt_out_path}；未发出生图请求")
            return 1
        print(f"prompt 已落盘（请求前）：{prompt_out_path} · sha256 {prompt_sha[:16]}")
    request_block = {
        "model": model,
        "profile": a.profile,
        "profile_purpose": profile.get("purpose"),
        "complexity": complexity,
        "quality": quality,
        "size": a.size,
        "fit": a.fit if target else None,
        "output_format": fmt,
        "compression": compression,
        "background": a.background,
        "n": n,
        "prompt_file": prompt_out_path,
        "prompt_sha256": prompt_sha,
        "refs": [{"file": p, "sha256": hashlib.sha256(r).hexdigest(),
                  "intent": intents[i] if i < len(intents) else None}
                 for i, (p, r, _) in enumerate(refs)],
        "ref_intent_block_sha256": (
            hashlib.sha256(ref_intent_block(refs, intents).encode("utf-8")).hexdigest()
            if intents else None),
        "markup": ({k: v for k, v in markup.items() if k != "file"}
                   if markup else None),
    }

    def build_record(status, *, error=None, response=None, assets=None):
        return {
            "schema": "designwise-image-meta/v1",
            "request_id": request_id,
            "status": status,                      # requested | ok | failed
            "requested_at": requested_at,
            "generated_at": requested_at,          # 兼容旧字段名：记录创建时刻
            "completed_at": datetime.now().astimezone().isoformat(timespec="seconds")
            if status != "requested" else None,
            "endpoint": endpoint,
            "elapsed_s": elapsed_s if status != "requested" else None,
            "error": error,
            "request": request_block,
            "response": response,
            "assets": assets or [],
        }

    def write_record(status, *, error=None, response=None, assets=None):
        if not a.meta_out:
            return
        try:
            write_meta(a.meta_out, build_record(status, error=error,
                                                response=response, assets=assets))
        except OSError as exc:
            print(f"⚠️ 生成记录写入失败（{type(exc).__name__}）：{a.meta_out}")

    # 请求前先写 pending 记录；结束后同一路径改写为最终状态。
    if a.meta_out:
        try:
            write_meta(a.meta_out, build_record("requested"))
        except OSError as exc:
            print(f"❌ 生成记录写入失败（{type(exc).__name__}）：{a.meta_out}；未发出生图请求")
            return 1

    elapsed_s = None
    request_started = time.time()
    try:
        data = post(base + endpoint, key, payload, a.timeout)
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "replace")
        print(f"❌ HTTP {e.code}：{body}")
        write_record("failed", error=f"HTTP {e.code}: {body}")
        return 1
    except Exception as e:
        print(f"❌ {type(e).__name__}：{str(e)[:200]}")
        write_record("failed", error=f"{type(e).__name__}: {str(e)[:200]}")
        return 1
    elapsed_s = round(time.time() - request_started, 2)

    if not isinstance(data, dict):
        print("❌ 响应不是 JSON 对象（接口未真正返回图片数据）")
        write_record("failed", error="response is not a JSON object")
        return 1
    items = data.get("data")
    if not isinstance(items, list) or not items:
        print("❌ 响应里没有图片数据（接口未真正出图）")
        write_record("failed", error="response has no image data")
        return 1
    if len(items) < n:
        print(f"❌ 只返回 {len(items)}/{n} 张图片，结果不完整")
        write_record("failed", error=f"only {len(items)}/{n} images returned")
        return 1
    items = items[:n]

    stem, ext = os.path.splitext(a.out)
    multi = n > 1
    pending = []
    response_meta = {k: data.get(k) for k in
                     ("created", "size", "quality", "background", "output_format", "usage")
                     if k in data}
    response_meta["complexity_echoed"] = "complexity" in data
    if response_meta.get("quality") and response_meta["quality"] != quality:
        response_meta["quality_echo_mismatch"] = True
        print(f"⚠️ 网关响应 quality={response_meta['quality']} 与请求 {quality} 不一致；"
              "响应字段不能作为生效质量证据，以实际产物与视觉验收为准")
    try:
        # 两阶段：先把每个结果写临时文件、适配/转格式并校验；全部通过后才替换目标。
        # 任何一项失败都不会留下半批新文件，也不会覆盖既有输出。
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                raise ImageOutputError(f"第 {i + 1} 项不是对象")
            b64 = it.get("b64_json")
            if not b64 or not isinstance(b64, str):
                raise ImageOutputError(
                    f"第 {i + 1} 项只有 URL 没有 b64_json（请用 --out 要求 b64）")
            try:
                raw = base64.b64decode(b64)
            except Exception as exc:
                raise ImageOutputError(
                    f"第 {i + 1} 项 base64 解码失败（{type(exc).__name__}）") from exc
            kind = sniff(raw)
            if not kind or not image_complete(raw, kind):
                raise ImageOutputError(
                    f"第 {i + 1} 项解码后不是完整图片（前 8 字节 {raw[:8]!r}）")
            out = f"{stem}-{i + 1}{ext}" if multi else a.out
            out_dir = os.path.dirname(os.path.abspath(out)) or "."
            try:
                os.makedirs(out_dir, exist_ok=True)
            except OSError as exc:
                raise ImageOutputError(
                    f"无法创建输出目录 {out_dir}（{type(exc).__name__}）") from exc
            fd, tmp = tempfile.mkstemp(prefix=".zcode-image-",
                                       suffix=EXT_BY_FORMAT.get(kind, ".img"), dir=out_dir)
            pending.append((out, tmp, [], None, None))
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
            notes = []
            final_kind = kind
            asset_meta = None
            if fmt in VECTOR_FORMATS:
                # 矢量/动画不做任何本地转换：上游没给真 svg/gif 就是这条链路不支持，失败关闭。
                if kind != fmt:
                    raise ImageOutputError(
                        f"请求 {fmt}，网关实际返回 {kind}；不把 {kind} 改名成 {fmt}，"
                        "也不伪造矢量/动画支持")
                if fmt == "svg":
                    info = validate_svg(raw)
                    notes.append(f"SVG 矢量校验：{info['shapes']} 个几何形状 / "
                                 f"{info['elements']} 个元素 / {len(info['colors'])} 个显式颜色")
                else:
                    info = gif_info(tmp)
                    notes.append(f"GIF 动画校验：{info['frames']} 帧 / {info['width']}x{info['height']} / "
                                 f"帧间隔 {info['durations_ms']} ms / loop={info['loop']}")
                notes.append("上游直接产出，未经本地转换")
                if a.meta_out:
                    asset_meta = {"file": out, "sha256": sha256_file(tmp),
                                  "bytes": os.path.getsize(tmp), "notes": notes,
                                  **{k: v for k, v in info.items() if k != "bytes"}}
                pending[-1] = (out, tmp, [n for n in notes if n], final_kind, asset_meta)
                continue
            # 记录默认落盘后 a.meta_out 恒为真；没有 Pillow（或产物无法解码）时只降到
            # 「sha256 + 字节数」，不因为「要写记录」把本来可用的 PNG 直出路径整条拒掉。
            # 但显式要求 --meta-out 的时候仍按原契约回读，回读不了就是失败。
            has_pil = importlib.util.find_spec("PIL") is not None
            source_info = None
            if a.meta_out and has_pil:
                try:
                    source_info = image_info(tmp)
                except FitError:
                    source_info = None
            if target:
                notes.append(fit_to_size(tmp, a.size, a.fit))
            with open(tmp, "rb") as fh:
                current_raw = fh.read()
            current_kind = sniff(current_raw)
            if current_kind != fmt or (fmt in ("jpeg", "webp") and compression is not None):
                note = convert_format(tmp, fmt, compression)
                if note:
                    notes.append(note + "（本地 Pillow 规范化）")
            # 最终落盘文件必须是目标格式、完整、且尺寸严格等于请求值。
            with open(tmp, "rb") as fh:
                final_raw = fh.read()
            final_kind = sniff(final_raw)
            if not final_kind or not image_complete(final_raw, final_kind):
                raise FitError("最终文件不是完整受支持图片")
            if final_kind != fmt:
                raise FitError(f"最终格式 {final_kind} 与请求的 {fmt} 不一致")
            info = None
            if target or a.background == "transparent":
                info = image_info(tmp)
            elif a.meta_out:
                if not has_pil:
                    notes.append("未安装 Pillow：记录只含 sha256 与字节数，未回读尺寸/格式")
                else:
                    try:
                        info = image_info(tmp)
                    except FitError as exc:
                        if meta_requested:
                            raise
                        notes.append(f"无法回读尺寸/格式（{exc}）：记录只含 sha256 与字节数")
            if target and (info["width"], info["height"]) != target:
                raise FitError(
                    f"最终尺寸 {info['width']}x{info['height']} 与请求的 {a.size} 不一致")
            if a.background == "transparent" and not info.get("has_alpha"):
                raise FitError("请求了 transparent 背景，但产物没有 alpha 通道；"
                               "不得把不透明图当作透明素材交付（可改用纯色幕布 + chroma_key）")
            if a.meta_out:
                clean_notes = [n for n in notes if n]
                seen_info = info or {}
                asset_meta = {
                    "file": out,
                    "sha256": sha256_file(tmp),
                    "bytes": seen_info.get("bytes") or os.path.getsize(tmp),
                    "width": seen_info.get("width"),
                    "height": seen_info.get("height"),
                    "format": seen_info.get("format"),
                    "mode": seen_info.get("mode"),
                    "has_alpha": seen_info.get("has_alpha"),
                    "source_format": (source_info or {}).get("format"),
                    "source_width": (source_info or {}).get("width"),
                    "source_height": (source_info or {}).get("height"),
                    "notes": clean_notes,
                }
            pending[-1] = (out, tmp, [n for n in notes if n], final_kind, asset_meta)
        # 预检全部目标：目录/不可写父目录必须在任何替换之前失败。
        for out, _tmp, _notes, _kind, _meta in pending:
            if os.path.isdir(out):
                raise ImageOutputError(f"输出路径是目录，拒绝覆盖：{out}")
            out_dir = os.path.dirname(os.path.abspath(out)) or "."
            if not os.access(out_dir, os.W_OK):
                raise ImageOutputError(f"输出目录不可写：{out_dir}")
    except (ImageOutputError, FitError, OSError) as exc:
        for _, tmp, _, _, _ in pending:
            try:
                os.remove(tmp)
            except OSError:
                pass
        print(f"❌ {exc}（未写入或覆盖任何输出）")
        write_record("failed", error=str(exc))
        return 1

    backups = []   # (out, backup) for files that existed before this run
    replaced = []  # outputs successfully replaced
    try:
        for out, tmp, notes, final_kind, asset_meta in pending:
            if os.path.exists(out):
                out_dir = os.path.dirname(os.path.abspath(out)) or "."
                fd, backup = tempfile.mkstemp(prefix=".zcode-backup-", dir=out_dir)
                os.close(fd)
                os.remove(backup)
                try:
                    os.replace(out, backup)
                except OSError:
                    try:
                        os.remove(backup)
                    except OSError:
                        pass
                    raise
                backups.append((out, backup))
            os.replace(tmp, out)
            replaced.append(out)
            print(f"✅ {out} · {final_kind} · {os.path.getsize(out)} B · "
                  f"sha256 {sha256_file(out)[:16]} · model {model} · "
                  f"profile {a.profile} · complexity {complexity or '-'} · quality {quality}")
            for note in notes:
                print(f"   {note}")
    except OSError as exc:
        # 中途失败：删除已替换的新文件，恢复原有文件，再清理剩余临时文件。
        for out in replaced:
            try:
                os.remove(out)
            except OSError:
                pass
        for out, backup in backups:
            try:
                os.replace(backup, out)
            except OSError:
                pass
        for _, tmp, _, _, _ in pending:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        print(f"❌ 写入输出失败（{type(exc).__name__}）：{exc}（已尝试回滚）")
        write_record("failed", error=f"write failed: {type(exc).__name__}: {exc}")
        return 1

    for _, backup in backups:
        try:
            os.remove(backup)
        except OSError:
            pass

    if a.meta_out:
        write_record("ok", response=response_meta,
                     assets=[m for _, _, _, _, m in pending if m])
        print(f"生成记录：{a.meta_out} · request_id {request_id} · "
              f"prompt_sha256 {prompt_sha[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
