#!/usr/bin/env python3
"""DesignWise asset slot contract: check a slot definition, preview a real crop.

为什么要有这一步（2026-12-12 环球页实战）：
- 416×900 的竖图进 3.15:1 的横槽，`centerCrop` 后只剩约 15% 画面，主体早被裁掉；
- 这类失败在生成前就能算出来，不必花一次调用再靠肉眼发现。

Commands:
  check    校验槽位合同本身（比例、格式、透明、必填字段、id 唯一）
  preview  校验 + 用真实图片按合同裁切，输出显示尺寸预览与中心安全区预览

合同格式见 references/image-generation.md §4.6；本工具只给几何事实与失败，
不判断「主体是否有辨识度」——那要人看真实裁切图。

Exit code: 0 = pass, 1 = 合同/裁切不通过, 2 = 用法或文件错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

CROP_MODES = ("cover", "contain", "stretch")
BACKGROUNDS = ("dark", "light", "both", "any")
FORMATS = ("png", "jpeg", "webp", "svg")
REQUIRED = ("id", "purpose", "container", "output", "crop", "focus",
            "background", "transparent", "allow_text")
TRANSPARENT_SAFE_FORMATS = ("png", "webp")


class SlotError(Exception):
    """用法或文件错误（合同不可读、图片打不开）：退出码 2。"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SlotError(f"读不到槽位合同：{path}（{exc}）") from exc
    if not isinstance(data, dict) or not isinstance(data.get("slots"), list):
        raise SlotError(f"{path} 必须是含 'slots' 数组的 JSON 对象")
    return data


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def slot_px(container: dict) -> tuple[int, int] | None:
    """容器换算成目标像素；unit=dp/pt 时用 scale（默认 3），px 时 scale=1。"""
    w, h = container.get("w"), container.get("h")
    if not (_num(w) and _num(h)) or w <= 0 or h <= 0:
        return None
    unit = str(container.get("unit", "px")).lower()
    scale = 1 if unit == "px" else (container.get("scale") or 3)
    if not _num(scale) or scale <= 0:
        return None
    return int(round(w * scale)), int(round(h * scale))


def check_contract(data: dict, aspect_tolerance: float = 0.25) -> list[dict]:
    """逐槽校验；返回每个槽的 {id, errors, warnings, ratios}。"""
    results, seen = [], set()
    ids = {str(s.get("id")) for s in data["slots"] if isinstance(s, dict) and s.get("id")}
    for index, slot in enumerate(data["slots"], start=1):
        errors, warnings = [], []
        if not isinstance(slot, dict):
            results.append({"id": f"#{index}", "errors": ["槽位不是 JSON 对象"], "warnings": []})
            continue
        sid = str(slot.get("id") or f"#{index}")
        if sid in seen:
            errors.append(f"id 重复：{sid}")
        seen.add(sid)
        for field in REQUIRED:
            if field not in slot or slot.get(field) in (None, "", [], {}):
                errors.append(f"缺少必填字段 {field}")

        container = slot.get("container") or {}
        output = slot.get("output") or {}
        px = slot_px(container) if isinstance(container, dict) else None
        if px is None:
            errors.append("container 需要正数 w/h，且 unit=dp/pt 时要给正数 scale")
        if not isinstance(output, dict):
            errors.append("output 必须是对象")
            output = {}
        ow, oh = output.get("width"), output.get("height")
        if not (_num(ow) and _num(oh)) or ow <= 0 or oh <= 0:
            errors.append("output.width/height 必须是正整数")
        fmt = str(output.get("format", "")).lower()
        if fmt and fmt not in FORMATS:
            errors.append(f"output.format 非法：{fmt}（只用 {'/'.join(FORMATS)}）")

        crop = str(slot.get("crop", "")).lower()
        if crop and crop not in CROP_MODES:
            errors.append(f"crop 非法：{crop}（只用 {'/'.join(CROP_MODES)}）")
        bg = str(slot.get("background", "")).lower()
        if bg and bg not in BACKGROUNDS:
            errors.append(f"background 非法：{bg}（只用 {'/'.join(BACKGROUNDS)}）")

        asset_slot = slot.get("asset_slot")
        if asset_slot is not None and str(asset_slot) not in ids:
            errors.append(f"asset_slot 指向不存在的槽位：{asset_slot}")
        focus = slot.get("focus")
        if not (isinstance(focus, list) and len(focus) == 2 and all(_num(v) and 0 <= v <= 1 for v in focus)):
            errors.append("focus 必须是 [x, y]，两值都在 0..1")

        if not isinstance(slot.get("transparent"), bool):
            errors.append("transparent 必须是 true/false")
        elif slot["transparent"] and fmt and fmt not in TRANSPARENT_SAFE_FORMATS:
            errors.append(f"transparent=true 时 format 不能是 {fmt}（无 alpha 通道）")
        if not isinstance(slot.get("allow_text"), bool):
            errors.append("allow_text 必须是 true/false")

        max_bytes = output.get("max_bytes")
        if max_bytes is not None and (not _num(max_bytes) or max_bytes <= 0):
            errors.append("output.max_bytes 必须是正整数")

        ratios = {}
        if px and _num(ow) and _num(oh) and ow > 0 and oh > 0:
            container_ratio = round(px[0] / px[1], 4)
            output_ratio = round(ow / oh, 4)
            delta = abs(output_ratio - container_ratio) / container_ratio
            ratios = {"container": container_ratio, "output": output_ratio,
                      "relative_delta": round(delta, 4)}
            # 复用别的槽位素材（如缩略图取封面中心）时不要求本槽比例等于素材比例。
            reuses = asset_slot is not None and str(asset_slot) != sid
            if delta > aspect_tolerance and not reuses:
                msg = (f"输出比例 {output_ratio:.3f} 与容器比例 {container_ratio:.3f} 相差 "
                       f"{delta:.1%}（容差 {aspect_tolerance:.0%}）")
                if crop in ("cover", "stretch"):
                    errors.append(msg + "；cover/stretch 会在裁切或拉伸后丢失构图")
                else:
                    warnings.append(msg + "；contain 会留边，确认留边可接受")
        results.append({"id": sid, "errors": errors, "warnings": warnings, "ratios": ratios,
                        "display_px": px})
    if not data["slots"]:
        results.append({"id": "#all", "errors": ["slots 为空"], "warnings": []})
    return results


def _open_image(path: Path):
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - 环境缺依赖
        raise SlotError("未安装 Pillow，无法做真实裁切预览") from exc
    if not path.is_file():
        raise SlotError(f"素材不存在：{path}")
    try:
        im = Image.open(path)
        im.load()
        return im
    except Exception as exc:
        raise SlotError(f"图片打不开：{path}（{type(exc).__name__}: {exc}）") from exc


def crop_box(size: tuple[int, int], ratio: float, focus: list[float]) -> tuple[int, int, int, int]:
    """按目标比例与焦点求源图上的裁切框（cover）。"""
    w, h = size
    if w / h > ratio:          # 源图更宽：裁左右
        cw, ch = max(1, int(round(h * ratio))), h
    else:                      # 源图更高：裁上下
        cw, ch = w, max(1, int(round(w / ratio)))
    cx, cy = w * focus[0], h * focus[1]
    left = int(round(cx - cw / 2))
    top = int(round(cy - ch / 2))
    left = min(max(left, 0), w - cw)
    top = min(max(top, 0), h - ch)
    return left, top, left + cw, top + ch


def preview_slot(im, slot: dict, out_dir: Path, min_retained: float,
                 max_upscale: float) -> dict:
    from PIL import Image

    sid = str(slot["id"])
    min_retained = float(slot.get("min_retained", min_retained))
    px = slot_px(slot.get("container") or {}) or (0, 0)
    target_ratio = px[0] / px[1] if px[0] and px[1] else 1.0
    crop = str(slot.get("crop", "cover")).lower()
    focus = slot.get("focus") or [0.5, 0.5]
    src_w, src_h = im.size
    src_ratio = src_w / src_h
    failures, facts = [], {}

    if crop == "cover":
        box = crop_box(im.size, target_ratio, focus)
        cw, ch = box[2] - box[0], box[3] - box[1]
        retained = (cw * ch) / (src_w * src_h)
        facts.update({"width_kept": round(cw / src_w, 3), "height_kept": round(ch / src_h, 3),
                      "retained": round(retained, 4), "crop_box": list(box)})
        if retained < min_retained:
            failures.append(
                f"按 cover 裁到 {target_ratio:.3f}:1 后只保留 {retained:.1%} 源画面"
                f"（下限 {min_retained:.0%}）；这张图不适合这个槽位，先重构图再生成")
        work = im.convert("RGB").crop(box)
    elif crop == "contain":
        retained = 1.0
        fill = min(target_ratio / src_ratio, src_ratio / target_ratio)
        facts.update({"retained": 1.0, "fill_ratio": round(fill, 4)})
        canvas = Image.new("RGB", (src_w, src_h), (0, 0, 0))
        canvas.paste(im.convert("RGB"), (0, 0))
        work = canvas
        if fill < 0.6:
            failures.append(
                f"contain 只填满容器 {fill:.0%}，其余为留边；确认这是设计意图而不是比例错配")
    else:  # stretch
        retained = 1.0
        facts.update({"retained": 1.0, "distortion": round(abs(src_ratio - target_ratio) / target_ratio, 4)})
        work = im.convert("RGB")
        if facts["distortion"] > 0.05:
            failures.append(f"stretch 会把画面横向/纵向拉伸 {facts['distortion']:.1%}；不要用于正式素材")

    # 源图是否够显示尺寸：cover 用裁切区，contain/stretch 用整图
    need_w = px[0] if px[0] else 1
    need_h = px[1] if px[1] else 1
    avail = work.size
    upscale = max(need_w / avail[0], need_h / avail[1])
    facts["upscale"] = round(upscale, 3)
    if upscale > max_upscale:
        failures.append(
            f"显示尺寸需要放大约 {upscale:.2f}×（上限 {max_upscale:.2f}×）；补生成更大尺寸或用原生绘制")

    out_dir.mkdir(parents=True, exist_ok=True)
    preview_path = out_dir / f"slot-{sid}.png"
    resized = work.resize((max(1, need_w), max(1, need_h)), Image.LANCZOS)
    resized.save(preview_path)

    # 中心 1:1 安全区：只给事实与真实裁切图，辨识度由人看
    side = min(src_w, src_h)
    left = int(round(src_w * focus[0] - side / 2))
    top = int(round(src_h * focus[1] - side / 2))
    left = min(max(left, 0), src_w - side)
    top = min(max(top, 0), src_h - side)
    square = im.convert("L").crop((left, top, left + side, top + side))
    gray = list(square.getdata())
    mean = sum(gray) / len(gray)
    variance = sum((v - mean) ** 2 for v in gray) / len(gray)
    center_path = out_dir / f"center-{sid}.png"
    square.resize((512, 512), Image.LANCZOS).save(center_path)
    facts.update({"center_square": str(center_path), "center_std": round(variance ** 0.5, 2),
                  "center_box": [left, top, left + side, top + side]})
    if variance ** 0.5 < 6:
        facts["center_note"] = "中心 1:1 近乎单色，无法独立成立；缩略图裁中会变成一块纯色"
    if slot.get("transparent") is True and im.mode not in ("RGBA", "LA", "PA"):
        failures.append("合同要求透明，但素材没有 alpha 通道")

    return {"id": sid, "ok": not failures, "failures": failures,
            "preview": str(preview_path), "source_size": [src_w, src_h],
            "display_px": list(px), **facts}


def cmd_check(args) -> int:
    data = load_json(Path(args.slots))
    results = check_contract(data, args.aspect_tolerance)
    payload = {"slots": results, "ok": all(not r["errors"] for r in results)}
    emit(payload, args.json)
    return 0 if payload["ok"] else 1


def cmd_preview(args) -> int:
    data = load_json(Path(args.slots))
    contract = check_contract(data, args.aspect_tolerance)
    bad = [r for r in contract if r["errors"]]
    if bad:
        emit({"contract": contract, "ok": False,
              "error": "合同本身不通过，先修合同再做裁切预览"}, args.json)
        return 1
    slots = data["slots"]
    if args.slot:
        slots = [s for s in slots if s.get("id") in set(args.slot)]
        if not slots:
            raise SlotError(f"--slot 没有匹配到任何槽位：{args.slot}")
    path = Path(args.file)
    im = _open_image(path)
    out_dir = Path(args.out_dir)
    rows = [preview_slot(im, s, out_dir, args.min_retained, args.max_upscale) for s in slots]
    payload = {"file": str(path), "sha256": sha256_file(path),
               "source_format": (im.format or "").lower(), "bytes": path.stat().st_size,
               "slots": rows, "ok": all(r["ok"] for r in rows)}
    emit(payload, args.json)
    if payload["ok"] or args.advisory:
        return 0
    return 1


def emit(payload: dict, json_path: str | None) -> None:
    if json_path:
        Path(json_path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in payload.get("slots", []):
        mark = "PASS" if row.get("ok", not row.get("errors")) else "FAIL"
        print(f"{mark} {row.get('id')}")
        for err in row.get("failures") or row.get("errors") or []:
            print(f"  ✗ {err}")
        for warn in row.get("warnings") or []:
            print(f"  ! {warn}")
        if row.get("retained") is not None:
            print(f"  · 保留画面 {row['retained']:.1%} · 显示 {row.get('display_px')} "
                  f"· 放大 {row.get('upscale')}×")
    if payload.get("error"):
        print(f"ERROR: {payload['error']}")
    print("结论：" + ("通过" if payload.get("ok") else "不通过"))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="DesignWise asset slot contract tool")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="validate slot contracts")
    c.add_argument("--slots", required=True, help="slot contract JSON")
    c.add_argument("--aspect-tolerance", type=float, default=0.25,
                      help="输出与容器比例的相对容差；过小会误杀正常的 cover 裁切")
    c.add_argument("--json", default=None)
    c.set_defaults(func=cmd_check)

    v = sub.add_parser("preview", help="validate contracts and render real crops")
    v.add_argument("--slots", required=True)
    v.add_argument("--file", required=True, help="source image to preview")
    v.add_argument("--out-dir", required=True)
    v.add_argument("--slot", action="append", help="limit to these slot ids; repeatable")
    v.add_argument("--aspect-tolerance", type=float, default=0.25)
    v.add_argument("--min-retained", type=float, default=0.5,
                   help="minimum share of source pixels kept by cover crop (default 0.5)")
    v.add_argument("--max-upscale", type=float, default=1.05)
    v.add_argument("--advisory", action="store_true", help="report failures but exit 0")
    v.add_argument("--json", default=None)
    v.set_defaults(func=cmd_preview)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SlotError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
