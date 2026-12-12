#!/usr/bin/env python3
"""DesignWise series style lock check: one spec, one anchor, measurable drift.

为什么需要它（2026-12-12 环球页实战）：
- 20 城系列里，没有画风锚点的首批两张（伦敦/东京 v1）夜空被画成藏蓝：
  mean 116 / 108、冷色相占比 83.6% / 63.7%，肉眼在暗色版画上却没第一眼看出；
- 加了「画风锚点参考图 + 按色相桶统计的上限」后，20 张落到同一色相签名。

本工具只做一件事：把**项目自己定的**系列规格变成可复算的通过/失败。
没有全局色相区间、没有全局亮度阈值——规格由项目写进 spec，脚本不发明标准。
量化指标只辅助判断，不代替真实视觉检查（主体是否可辨、是否有水印/伪控件仍要人看）。

用法：
    python3 scripts/series_check.py --spec series.json --anchor anchor.webp \
        --json out.json a.webp b.webp c.webp

规格字段见 references/image-generation.md §4.7。
Exit code: 0 = 全部通过, 1 = 有文件不通过, 2 = 用法/规格错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

BUCKETS = 12


class SeriesError(Exception):
    """用法或规格错误：退出码 2。"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeriesError(f"读不到系列规格：{path}（{exc}）") from exc
    if not isinstance(spec, dict):
        raise SeriesError(f"{path} 必须是 JSON 对象")
    size = spec.get("size", [1536, 512])
    if not (isinstance(size, list) and len(size) == 2
            and all(isinstance(v, int) and v > 0 for v in size)):
        raise SeriesError("spec.size 必须是 [width, height] 正整数")
    checks = spec.get("checks", {})
    if not isinstance(checks, dict):
        raise SeriesError("spec.checks 必须是对象")
    if "mean" in checks and not (isinstance(checks["mean"], list) and len(checks["mean"]) == 2):
        raise SeriesError("spec.checks.mean 必须是两元数组")
    if "hue_ranges" in checks:
        ranges = checks["hue_ranges"]
        if not (isinstance(ranges, list) and ranges):
            raise SeriesError("spec.checks.hue_ranges 必须是非空数组")
        for rng in ranges:
            if not (isinstance(rng, list) and len(rng) == 2
                    and all(isinstance(v, (int, float)) for v in rng)):
                raise SeriesError("spec.checks.hue_ranges 的每一项必须是 [start, end] 度数")
    return spec


def measure(path: Path, size: tuple[int, int]) -> dict:
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise SeriesError("未安装 Pillow，无法量测系列一致性") from exc
    if not path.is_file():
        raise SeriesError(f"素材不存在：{path}")
    try:
        with Image.open(path) as im:
            rgb = im.convert("RGB").resize(size)
    except Exception as exc:
        raise SeriesError(f"图片打不开：{path}（{type(exc).__name__}: {exc}）") from exc
    hsv = rgb.convert("HSV")
    h, s, v = hsv.split()
    hp, sp, vp = list(h.getdata()), list(s.getdata()), list(v.getdata())
    n = len(vp)
    mean = sum(vp) / n
    dark = sum(1 for x in vp if x < 60) / n
    bright = sum(1 for x in vp if x > 200) / n
    buckets = [0] * BUCKETS
    saturated = 0
    hues = []
    for hh, ss in zip(hp, sp):
        if ss >= 48:
            saturated += 1
            buckets[(hh * BUCKETS) // 256] += 1
            hues.append(hh * 360.0 / 256.0)
    hue = [round(b / saturated, 4) for b in buckets] if saturated else [0.0] * BUCKETS
    top = max(range(BUCKETS), key=lambda i: buckets[i]) if saturated else None
    return {
        "file": str(path),
        "sha256": sha256_file(path),
        "mean": round(mean, 2),
        "dark_lt60": round(dark, 4),
        "bright_gt200": round(bright, 4),
        "saturated_ratio": round(saturated / n, 4),
        "hue_buckets": hue,
        "cool_hue_ratio": round(sum(hue[6:]), 4),
        "warm_hue_ratio": round(sum(hue[0:3]), 4),
        "signature_bucket": top,
        "signature_share": round(buckets[top] / saturated, 4) if saturated and top is not None else 0.0,
        "_hues": hues,
    }


def in_ranges(hues: list[float], ranges: list[list[float]]) -> float:
    if not hues:
        return 0.0
    hit = 0
    for deg in hues:
        for start, end in ranges:
            if start <= end:
                ok = start <= deg <= end
            else:  # 跨 0°：如 [350, 10]
                ok = deg >= start or deg <= end
            if ok:
                hit += 1
                break
    return hit / len(hues)


def hue_l1(a: list[float], b: list[float]) -> float:
    """两个色相分布的 L1 距离，归一到 0..1（0 = 完全同分布）。"""
    return round(sum(abs(x - y) for x, y in zip(a, b)) / 2.0, 4)


def coarse_mae(path_a: Path, path_b: Path) -> float:
    from PIL import Image
    with Image.open(path_a) as ia, Image.open(path_b) as ib:
        a = ia.convert("L").resize((32, 32))
        b = ib.convert("L").resize((32, 32))
    pa, pb = list(a.getdata()), list(b.getdata())
    return round(sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa), 3)


def evaluate(spec: dict, rows: list[dict], anchor: dict | None) -> list[dict]:
    checks = spec.get("checks", {})
    anchor_checks = spec.get("anchor", {}) if isinstance(spec.get("anchor"), dict) else {}
    ranges = checks.get("hue_ranges")
    verdicts = []
    for row in rows:
        fails = []
        if ranges:
            share = in_ranges(row["_hues"], ranges)
            row["hue_in_range"] = round(share, 4)
            if "hue_in_range_min" in checks and share < checks["hue_in_range_min"]:
                fails.append(f"允许色相区间内只占 {share:.1%}（下限 {checks['hue_in_range_min']:.0%}）")
        if "mean" in checks:
            lo, hi = checks["mean"]
            if not lo <= row["mean"] <= hi:
                fails.append(f"mean {row['mean']} 不在 [{lo}, {hi}]")
        if "dark_lt60_min" in checks and row["dark_lt60"] < checks["dark_lt60_min"]:
            fails.append(f"暗部占比 {row['dark_lt60']:.1%} < {checks['dark_lt60_min']:.0%}")
        if "bright_gt200_max" in checks and row["bright_gt200"] > checks["bright_gt200_max"]:
            fails.append(f"亮部占比 {row['bright_gt200']:.1%} > {checks['bright_gt200_max']:.0%}")
        if "cool_hue_max" in checks and row["cool_hue_ratio"] > checks["cool_hue_max"]:
            fails.append(f"冷色相占比 {row['cool_hue_ratio']:.1%} > {checks['cool_hue_max']:.0%}")
        if "signature_bucket" in checks and row["signature_bucket"] != checks["signature_bucket"]:
            fails.append(f"最强色相桶 {row['signature_bucket']} ≠ 要求的 {checks['signature_bucket']}")
        if "signature_min_share" in checks and row["signature_share"] < checks["signature_min_share"]:
            fails.append(f"最强桶占比 {row['signature_share']:.1%} < {checks['signature_min_share']:.0%}")
        if anchor:
            row["anchor_hue_l1"] = hue_l1(row["hue_buckets"], anchor["hue_buckets"])
            row["anchor_mean_delta"] = round(row["mean"] - anchor["mean"], 2)
            if "max_hue_l1" in anchor_checks and row["anchor_hue_l1"] > anchor_checks["max_hue_l1"]:
                fails.append(f"与锚点色相分布 L1 {row['anchor_hue_l1']} > {anchor_checks['max_hue_l1']}")
            if "max_mean_delta" in anchor_checks \
                    and abs(row["anchor_mean_delta"]) > anchor_checks["max_mean_delta"]:
                fails.append(f"与锚点 mean 差 {row['anchor_mean_delta']} 超过 ±{anchor_checks['max_mean_delta']}")
        verdicts.append({"file": row["file"], "ok": not fails, "failures": fails})
    return verdicts


def duplicates(spec: dict, rows: list[dict]) -> list[dict]:
    dup = spec.get("duplicates") or {}
    max_mae = dup.get("max_mae")
    if max_mae is None:
        return []
    found = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            if a["sha256"] == b["sha256"]:
                found.append({"a": a["file"], "b": b["file"], "reason": "sha256 完全相同"})
                continue
            mae = coarse_mae(Path(a["file"]), Path(b["file"]))
            if mae <= max_mae:
                found.append({"a": a["file"], "b": b["file"],
                              "reason": f"32×32 灰度 MAE {mae} ≤ {max_mae}，疑似重复素材"})
    return found


def cmd(args) -> int:
    spec = load_spec(Path(args.spec))
    paths = [Path(p) for p in args.files]
    if not paths:
        raise SeriesError("至少给一张素材")
    size = tuple(spec["size"])
    rows = [measure(p, size) for p in paths]
    anchor = measure(Path(args.anchor), size) if args.anchor else None
    if spec.get("anchor") and not anchor:
        raise SeriesError("规格声明了 anchor 阈值，但没有 --anchor；不能跳过锚点一致性检查")
    verdicts = evaluate(spec, rows, anchor)
    dup = duplicates(spec, rows)

    # evaluate 会把锚点差值写回 rows，复制要放在它之后。
    public = [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows]
    payload = {
        "series": spec.get("series"),
        "size": list(size),
        "anchor": ({k: v for k, v in anchor.items() if not k.startswith("_")} if anchor else None),
        "files": public,
        "verdicts": verdicts,
        "duplicates": dup,
        "manual_checks": spec.get("manual_checks", []),
        "forbidden": spec.get("forbidden", []),
        "ok": all(v["ok"] for v in verdicts) and not dup,
        "note": "量化指标只拦整图漂移与重复；主体辨识度、水印、伪控件仍须看真实缩略图。",
    }
    if args.json:
        Path(args.json).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
    for row, verdict in zip(public, verdicts):
        print(f"{'PASS' if verdict['ok'] else 'FAIL'} {Path(row['file']).name} · "
              f"mean {row['mean']} · dark {row['dark_lt60']:.1%} · bright {row['bright_gt200']:.1%} · "
              f"cool {row['cool_hue_ratio']:.1%} · 桶{row['signature_bucket']}"
              + (f" · 锚点L1 {row.get('anchor_hue_l1')}" if "anchor_hue_l1" in row else ""))
        for err in verdict["failures"]:
            print(f"  ✗ {err}")
    for item in dup:
        print(f"FAIL 重复：{Path(item['a']).name} ↔ {Path(item['b']).name}（{item['reason']}）")
    if payload["manual_checks"]:
        print("仍须目视：" + "；".join(payload["manual_checks"]))
    print("结论：" + ("通过" if payload["ok"] else "不通过"))
    if payload["ok"] or args.advisory:
        return 0
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="DesignWise series style lock check")
    p.add_argument("--spec", required=True, help="series spec JSON (per project)")
    p.add_argument("--anchor", default=None, help="anchor/master image")
    p.add_argument("--json", default=None)
    p.add_argument("--advisory", action="store_true", help="report failures but exit 0")
    p.add_argument("files", nargs="+")
    p.set_defaults(func=cmd)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SeriesError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
