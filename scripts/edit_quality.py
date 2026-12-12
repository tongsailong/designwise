#!/usr/bin/env python3
"""DesignWise precise-edit quality: how local did the edit actually stay?

2026-12-12 东京雨棚实测（864×1536，标记区 6.93%）：标记区内平均绝对差 22.45，
标记区外 9.42——改动确实向标记区集中（约 2.4 倍），但模型仍是整图重绘。
所以本工具永远报告 `pixel_exact: false` 除非前后逐像素完全相同；
「局部」是倾向，不是保证。

用法：
    python3 scripts/edit_quality.py --before v2.webp --after v4.webp \
        --markup markup.png --spec edit-quality.json --json measure.json

没有 --spec 时只给事实、退出 0（除非前后完全相同）；给了 --spec 就按项目阈值判通过/失败。
阈值示例见 references/image-generation.md §4.9。
Exit code: 0 = 量测完成（或通过），1 = 未合格/无变化，2 = 用法或文件错误。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALPHA_MARKED = 96
ALPHA_UNMARKED = 8
CHANGED_MAD = 2.0  # 单像素平均通道差 > 2/255 记为「变化像素」


class EditError(Exception):
    """用法或文件错误：退出码 2。"""


def load_spec(path: str | None) -> dict:
    if not path:
        return {}
    try:
        spec = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EditError(f"读不到编辑质量规格：{path}（{exc}）") from exc
    if not isinstance(spec, dict):
        raise EditError(f"{path} 必须是 JSON 对象")
    return spec


def open_rgb(path: Path):
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise EditError("未安装 Pillow，无法量测编辑局部性") from exc
    if not path.is_file():
        raise EditError(f"图片不存在：{path}")
    try:
        im = Image.open(path).convert("RGB")
        im.load()
        return im
    except Exception as exc:
        raise EditError(f"图片打不开：{path}（{type(exc).__name__}: {exc}）") from exc


def open_markup(path: Path, size: tuple[int, int]):
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise EditError("未安装 Pillow，无法读取 markup") from exc
    if not path.is_file():
        raise EditError(f"markup 不存在：{path}")
    try:
        im = Image.open(path)
        if (im.format or "").lower() != "png":
            raise EditError(f"markup 必须是 PNG（实际 {im.format or '未知'}）")
        if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
            raise EditError("markup 没有 alpha 通道，无法区分标记区内外")
        rgba = im.convert("RGBA")
    except EditError:
        raise
    except Exception as exc:
        raise EditError(f"markup 打不开：{path}（{type(exc).__name__}: {exc}）") from exc
    if rgba.size != size:
        raise EditError(f"markup 尺寸 {rgba.size} 与编辑图 {size} 不一致")
    alpha = list(rgba.getchannel("A").getdata())
    marked = [i for i, a in enumerate(alpha) if a >= ALPHA_MARKED]
    if not marked:
        raise EditError("markup 没有任何有效标记像素（alpha ≥ 96），无法评估局部性")
    return alpha, marked


def block_map(before, after, marked_set: set[int], width: int, grid: int = 8) -> list[dict]:
    """把整图分成 grid×grid 块，报告平均差最大的几块，并标注是否与标记区相交。"""
    bp, ap = list(before.getdata()), list(after.getdata())
    h = len(bp) // width
    blocks = []
    for gy in range(grid):
        for gx in range(grid):
            x0, x1 = gx * width // grid, (gx + 1) * width // grid
            y0, y1 = gy * h // grid, (gy + 1) * h // grid
            total, hits, touched = 0, 0, 0
            for y in range(y0, y1):
                row = y * width
                for x in range(x0, x1):
                    i = row + x
                    b, a = bp[i], ap[i]
                    d = (abs(b[0] - a[0]) + abs(b[1] - a[1]) + abs(b[2] - a[2])) / 3.0
                    total += d
                    if d > CHANGED_MAD:
                        hits += 1
                    if i in marked_set:
                        touched += 1
            count = max(1, (x1 - x0) * (y1 - y0))
            blocks.append({"block": [gx, gy], "x": [x0, x1], "y": [y0, y1],
                           "mean_diff": round(total / count, 3),
                           "changed_ratio": round(hits / count, 4),
                           "marked_share": round(touched / count, 4)})
    return sorted(blocks, key=lambda b: b["mean_diff"], reverse=True)


def coarse_structure_mae(before, after) -> float:
    a = before.convert("L").resize((32, 32))
    b = after.convert("L").resize((32, 32))
    pa, pb = list(a.getdata()), list(b.getdata())
    return round(sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa), 3)


def run(args) -> dict:
    before = open_rgb(Path(args.before))
    after = open_rgb(Path(args.after))
    if before.size != after.size:
        raise EditError(f"编辑前后尺寸不同：{before.size} vs {after.size}；不做跨尺寸比较")
    alpha, marked = open_markup(Path(args.markup), before.size)
    spec = load_spec(args.spec)

    width, height = before.size
    bp, ap = list(before.getdata()), list(after.getdata())
    marked_set = set(marked)
    sums = {"marked": 0.0, "unmarked": 0.0}
    counts = {"marked": 0, "unmarked": 0, "soft": 0}
    changed = {"marked": 0, "unmarked": 0}
    for i, a in enumerate(alpha):
        b, c = bp[i], ap[i]
        d = (abs(b[0] - c[0]) + abs(b[1] - c[1]) + abs(b[2] - c[2])) / 3.0
        if a >= ALPHA_MARKED:
            key = "marked"
        elif a <= ALPHA_UNMARKED:
            key = "unmarked"
        else:
            counts["soft"] += 1
            continue
        sums[key] += d
        counts[key] += 1
        if d > CHANGED_MAD:
            changed[key] += 1

    marked_mad = round(sums["marked"] / max(1, counts["marked"]), 3)
    unmarked_mad = round(sums["unmarked"] / max(1, counts["unmarked"]), 3)
    concentration = round(marked_mad / unmarked_mad, 2) if unmarked_mad > 0 else None
    total = width * height
    result = {
        "before": str(args.before),
        "after": str(args.after),
        "markup": str(args.markup),
        "size": [width, height],
        "marked_ratio": round(counts["marked"] / total, 4),
        "unmarked_ratio": round(counts["unmarked"] / total, 4),
        "soft_edge_ratio": round(counts["soft"] / total, 4),
        "mean_abs_diff_marked": marked_mad,
        "mean_abs_diff_unmarked": unmarked_mad,
        "changed_ratio_marked": round(changed["marked"] / max(1, counts["marked"]), 4),
        "changed_ratio_unmarked": round(changed["unmarked"] / max(1, counts["unmarked"]), 4),
        "concentration": concentration,
        "coarse_structure_mae_32": coarse_structure_mae(before, after),
        "pixel_exact": marked_mad == 0 and unmarked_mad == 0,
        "top_change_blocks": block_map(before, after, marked_set, width)[:3],
        "note": "模型是整图重绘：标记外差值非零即证明不是像素级保持；"
                "需要逐像素不变的部分用确定性合成。",
    }

    failures = []
    if result["pixel_exact"]:
        failures.append("编辑前后完全相同：这次编辑没有产生任何修改")
    if "min_marked_mad" in spec and marked_mad < spec["min_marked_mad"]:
        failures.append(f"标记区内变化 {marked_mad} < {spec['min_marked_mad']}，可能没改到目标区域")
    if "max_unmarked_mad" in spec and unmarked_mad > spec["max_unmarked_mad"]:
        failures.append(f"标记区外平均差 {unmarked_mad} > {spec['max_unmarked_mad']}，整图重绘过度")
    if "min_concentration" in spec:
        if concentration is None:
            failures.append("标记区外没有任何变化，无法计算集中度；确认 markup 是否覆盖了真实编辑区")
        elif concentration < spec["min_concentration"]:
            failures.append(f"改动集中度 {concentration} < {spec['min_concentration']}，改动不够局部")
    result["failures"] = failures
    # 没有 spec 时只报告事实（ok=True，除非完全没改）；有 spec 时按阈值判定。
    result["ok"] = not failures
    return result


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="DesignWise precise-edit quality measurement")
    p.add_argument("--before", required=True, help="pre-edit image")
    p.add_argument("--after", required=True, help="post-edit image")
    p.add_argument("--markup", required=True, help="transparent PNG used for the edit")
    p.add_argument("--spec", default=None, help="optional threshold JSON")
    p.add_argument("--json", default=None)
    p.add_argument("--advisory", action="store_true", help="report failures but exit 0")
    args = p.parse_args(argv)
    try:
        result = run(args)
    except EditError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
    print(f"{'PASS' if result['ok'] else 'FAIL'} · 标记区 {result['marked_ratio']:.1%} · "
          f"区内差 {result['mean_abs_diff_marked']} · 区外差 {result['mean_abs_diff_unmarked']} · "
          f"集中度 {result['concentration']} · 粗结构 MAE {result['coarse_structure_mae_32']}")
    print(f"pixel_exact={result['pixel_exact']}（整图重绘，不承诺像素级保持）")
    for err in result["failures"]:
        print(f"  ✗ {err}")
    if result["ok"] or args.advisory:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
