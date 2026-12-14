#!/usr/bin/env python3
"""icon_check.py — 图标多尺寸导出与客观事实（不判定合格）

图标的问题只有在 16/48 px 才暴露，1024 px 看着漂亮没有意义。本脚本做两件事：
  1. 按给定尺寸导出（LANCZOS），每个尺寸记 sha256；
  2. 量出可核对的事实：色数、边缘密度、缩回原尺寸后的相关系数、
     内容包围盒与安全区关系、透明区域占比、主要颜色。

**不做的事（硬边界）**：
  - 不输出 pass/fail、不设合格阈值、不改退出码；
  - 不判断"这个图标好不好看"——判定按 `references/app-icon.md` §6 由 ZCode 做；
  - 不修改源图。

用法：
    python3 scripts/icon_check.py --image icon.png --out-dir shots/icon
    python3 scripts/icon_check.py --image icon.png --out-dir shots/icon \
        --sizes 1024,180,48,16 --out shots/icon/facts.json

退出码：0 = 正常输出；2 = 用法或环境错误（缺 Pillow/numpy、图片无法解码）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:  # pragma: no cover
    np = None
    Image = None
    ImageFilter = None

SCHEMA = "designwise-icon-check/v1"
EDGE_THRESHOLD = 24
BG_TOLERANCE = 24
SAFE_ZONE_RATIO = 72 / 108  # Android 108dp 画布 / 72dp 安全区


def die(msg: str) -> None:
    print(f"错误：{msg}", file=sys.stderr)
    raise SystemExit(2)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rgba(path: Path) -> Image.Image:
    if not path.is_file():
        die(f"图片不存在：{path}")
    try:
        with Image.open(path) as im:
            return im.convert("RGBA")
    except Exception as exc:  # Pillow 抛的异常类型不稳定
        die(f"无法解码 {path}：{exc}")


def edge_density(im: Image.Image) -> float:
    edges = im.convert("L").filter(ImageFilter.FIND_EDGES)
    arr = np.asarray(edges, dtype=np.uint8)
    return float((arr > EDGE_THRESHOLD).mean())


def gray_correlation(a: Image.Image, b: Image.Image) -> float:
    x = np.asarray(a.convert("L"), dtype=np.float64).ravel()
    y = np.asarray(b.convert("L"), dtype=np.float64).ravel()
    x = x - x.mean()
    y = y - y.mean()
    denom = float(np.sqrt((x * x).sum() * (y * y).sum()))
    if denom == 0:
        return 1.0 if np.allclose(x, y) else 0.0
    return float((x * y).sum() / denom)


def _pack_rgb(rgb) -> np.ndarray:
    """把 (N,3) uint8 颜色压成一维 uint32，用一维 unique 替代 unique(axis=0)。

    排序仍按 (r,g,b) 字典序，等价于原 axis=0 的结果，但快一个数量级。
    """
    rgb = np.ascontiguousarray(rgb, dtype=np.uint32)
    return (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]


def _unpack_rgb(code: int):
    code = int(code)
    return (code >> 16) & 0xFF, (code >> 8) & 0xFF, code & 0xFF


def background_color(im: Image.Image):
    """取四角与边缘出现最多的不透明颜色作为背景估计。"""
    arr = np.asarray(im, dtype=np.uint8).reshape(-1, 4)
    h, w = im.height, im.width
    grid = np.asarray(im, dtype=np.uint8)
    border = np.concatenate([
        grid[0, :, :].reshape(-1, 4),
        grid[-1, :, :].reshape(-1, 4),
        grid[:, 0, :].reshape(-1, 4),
        grid[:, -1, :].reshape(-1, 4),
    ])
    opaque = border[border[:, 3] > 0]
    if len(opaque) == 0:
        return (0, 0, 0, 0), 0.0
    codes, counts = np.unique(_pack_rgb(opaque[:, :3]), return_counts=True)
    idx = int(counts.argmax())
    return _unpack_rgb(codes[idx]) + (255,), float(counts[idx] / len(opaque))


def content_bbox(im: Image.Image, bg) -> dict:
    arr = np.asarray(im, dtype=np.int16)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    dist = np.abs(rgb - np.array(bg[:3], dtype=np.int16)).sum(axis=2)
    mask = (alpha > 0) & (dist > BG_TOLERANCE)
    total = mask.size
    if not mask.any():
        return {"x0": 0, "y0": 0, "x1": 0, "y1": 0, "ratio": 0.0, "ink_ratio": 0.0,
                "inside_safe_zone": False, "touches_edge": False}
    ys, xs = np.where(mask)
    h, w = mask.shape
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    cx0, cx1 = w * (1 - SAFE_ZONE_RATIO) / 2, w * (1 + SAFE_ZONE_RATIO) / 2
    cy0, cy1 = h * (1 - SAFE_ZONE_RATIO) / 2, h * (1 + SAFE_ZONE_RATIO) / 2
    inside = x0 >= cx0 and x1 <= cx1 and y0 >= cy0 and y1 <= cy1
    touches = x0 <= 1 or y0 <= 1 or x1 >= w - 2 or y1 >= h - 2
    return {
        "x0": x0, "y0": y0, "x1": x1, "y1": y1,
        "width_ratio": round(bw / w, 4),
        "height_ratio": round(bh / h, 4),
        "ratio": round((bw * bh) / total, 4),
        "ink_ratio": round(float(mask.mean()), 4),
        "inside_safe_zone": bool(inside),
        "touches_edge": bool(touches),
    }


def palette(im: Image.Image, limit: int = 5):
    arr = np.asarray(im, dtype=np.uint8).reshape(-1, 4)
    arr = arr[arr[:, 3] > 0][:, :3]
    if len(arr) == 0:
        return []
    codes, counts = np.unique(_pack_rgb(arr), return_counts=True)
    order = counts.argsort()[::-1][:limit]
    total = int(counts.sum())
    return [
        {"rgb": list(_unpack_rgb(codes[i])), "hex": "#%06X" % int(codes[i]),
         "ratio": round(float(counts[i]) / total, 4)}
        for i in order
    ]


def analyze(path: Path, sizes, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        die(f"无法创建输出目录 {out_dir}：{exc}")
    src = load_rgba(path)
    full = src.copy()
    bg, bg_ratio = background_color(src)
    source_edges = edge_density(full)
    arr = np.asarray(src, dtype=np.uint8)
    alpha = arr[:, :, 3]

    exports = []
    for size in sizes:
        if size <= 0:
            die(f"非法尺寸：{size}")
        small = full.resize((size, size), Image.LANCZOS)
        out_path = out_dir / f"icon-{size}.png"
        small.save(out_path)
        back = small.resize(full.size, Image.LANCZOS)
        small_edges = edge_density(small)
        exports.append({
            "size": size,
            "path": str(out_path),
            "sha256": sha256_file(out_path),
            "unique_colors": int(len(np.unique(_pack_rgb(np.asarray(small.convert("RGB")).reshape(-1, 3))))),
            "edge_density": round(small_edges, 5),
            "roundtrip_correlation": round(gray_correlation(full, back), 4),
        })

    return {
        "schema": SCHEMA,
        "advisory": True,
        "verdict": None,
        "note": "只给事实；等级判断按 references/app-icon.md §6 由 ZCode 做",
        "image": str(path),
        "sha256": sha256_file(path),
        "source": {
            "width": full.width,
            "height": full.height,
            "mode": src.mode,
            "has_alpha": bool((alpha < 255).any()),
            "transparent_ratio": round(float((alpha == 0).mean()), 4),
            "background": {"rgb": list(bg[:3]), "hex": "#%02X%02X%02X" % bg[:3],
                           "border_ratio": round(bg_ratio, 4)},
            "edge_density": round(source_edges, 5),
            "palette": palette(src),
            "content": content_bbox(src, bg),
        },
        "exports": exports,
        "out_dir": str(out_dir),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="图标多尺寸导出与客观事实（不判定）")
    ap.add_argument("--image", required=True, help="源图标（建议 1024×1024 或 108dp 画布导出）")
    ap.add_argument("--out-dir", required=True, help="导出目录（会创建）")
    ap.add_argument("--sizes", default="1024,512,180,48,32,16",
                    help="逗号分隔的方形尺寸，默认 1024,512,180,48,32,16")
    ap.add_argument("--out", help="事实 JSON 的输出路径（默认 <out-dir>/icon-facts.json）")
    args = ap.parse_args(argv)

    if np is None or Image is None:
        die("未安装 Pillow 与 numpy（python3 -m pip install pillow numpy）；无法测量")

    try:
        sizes = [int(part) for part in args.sizes.split(",") if part.strip()]
    except ValueError:
        die(f"尺寸格式错误：{args.sizes}")
    if not sizes:
        die("至少给一个尺寸")

    out_dir = Path(args.out_dir)
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        die(f"无法创建输出目录 {out_dir}：{exc}")

    report = analyze(Path(args.image), sizes, out_dir)
    target = Path(args.out) if args.out else out_dir / "icon-facts.json"
    try:
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        die(f"无法写入 {target}：{exc}")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
