#!/usr/bin/env python3
"""evidence_facts.py — 统一证据事实与轻量有效性校验（5.0 P0-2/P0-3）。

只验证可由文件与结构化记录直接判定的事实：文件头/可信解码、哈希、目标对应、
结构化动作→目标→场景→期望→观察断言链、动效实际可解码帧变化、触觉观察与
冻结策略/设备绑定、旧协议总体成功与局部断言一致性。
不判断画面质量或真实交互体验是否“好”——那仍由设计评审/真机验收与
可验证的人工或 GPT 视觉判断承担。所有结论区分：结构有效 != 内容正确，
真实失败记录 != 结构矛盾记录，缺失解码/观察能力 != 通过。

文件头解析只做格式预检；验收图片/录屏/关键帧还需要环境中可信解码器实际解码。
无解码能力时返回 capability_missing，由调用方保持未验证而不是降级为通过。
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Any

RUNTIME_SCHEMA = "designwise-runtime-observation/v1"
KEYFRAMES_SCHEMA = "designwise-motion-keyframes/v1"
HAPTIC_SCHEMA = "designwise-haptic-observation/v1"

NA_WORDS = {
    "", "-", "—", "todo", "tbd", "待定", "待补", "待补充", "稍后补充",
    "待完成", "待确认", "暂定", "未定", "未填写", "n/a", "na", "none", "null",
}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _text_ok(value: Any) -> bool:
    return isinstance(value, str) and value.strip().lower() not in NA_WORDS


def _has_value(value: Any) -> bool:
    if isinstance(value, str):
        return _text_ok(value)
    if isinstance(value, dict):
        return any(_has_value(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_value(v) for v in value)
    return value is not None


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        return repr(value)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------- 格式预检 -----------------------------

def _probe_png(data: bytes) -> dict[str, Any]:
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return {"valid": False, "problems": ["not a PNG signature or too short"]}
    if data[12:16] != b"IHDR":
        return {"valid": False, "problems": ["PNG missing IHDR"]}
    length = struct.unpack(">I", data[8:12])[0]
    if length != 13:
        return {"valid": False, "problems": ["PNG IHDR length invalid"]}
    width, height = struct.unpack(">II", data[16:24])
    if width <= 0 or height <= 0:
        return {"valid": False, "problems": ["PNG dimensions invalid"]}
    bit_depth, color_type = data[24], data[25]
    if bit_depth not in (1, 2, 4, 8, 16) or color_type not in (0, 2, 3, 4, 6):
        return {"valid": False, "problems": ["PNG color/bit depth invalid"]}
    if b"IEND" not in data[-16:]:
        return {"valid": False, "problems": ["PNG missing IEND (truncated)"]}
    return {"valid": True, "format": "png", "width": width, "height": height, "problems": []}


def _probe_jpeg(data: bytes) -> dict[str, Any]:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return {"valid": False, "problems": ["not a JPEG SOI"]}
    i = 2
    width = height = None
    while i + 3 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9):
            continue
        if i + 2 > len(data):
            break
        seg_len = struct.unpack(">H", data[i:i + 2])[0]
        if seg_len < 2 or i + seg_len > len(data):
            return {"valid": False, "problems": ["JPEG segment length invalid"]}
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            if seg_len < 7:
                return {"valid": False, "problems": ["JPEG SOF too short"]}
            height, width = struct.unpack(">HH", data[i + 3:i + 7])
            break
        if marker == 0xDA:
            break
        i += seg_len
    if not width or not height:
        return {"valid": False, "problems": ["JPEG dimensions not found"]}
    return {"valid": True, "format": "jpeg", "width": width, "height": height, "problems": []}


def _probe_webp(data: bytes) -> dict[str, Any]:
    if len(data) < 20 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return {"valid": False, "problems": ["not a WebP RIFF container"]}
    fourcc = data[12:16]
    width = height = None
    if fourcc == b"VP8X" and len(data) >= 30:
        width = 1 + int.from_bytes(data[24:27], "little")
        height = 1 + int.from_bytes(data[27:30], "little")
    elif fourcc == b"VP8L" and len(data) >= 25 and data[20] == 0x2F:
        bits = int.from_bytes(data[21:25], "little")
        width = 1 + (bits & 0x3FFF)
        height = 1 + ((bits >> 14) & 0x3FFF)
    elif fourcc == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
        w = int.from_bytes(data[26:28], "little")
        h = int.from_bytes(data[28:30], "little")
        width, height = w & 0x3FFF, h & 0x3FFF
    if not width or not height:
        return {"valid": False, "problems": ["WebP dimensions not parseable"]}
    return {"valid": True, "format": "webp", "width": width, "height": height, "problems": []}


def probe_image_header(path: Path) -> dict[str, Any]:
    """只做格式预检，不证明可解码；验收路径必须再经 decode_image。"""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return {"valid": False, "problems": [f"cannot read image: {exc}"]}
    for fn in (_probe_png, _probe_jpeg, _probe_webp):
        if fn is _probe_png and data.startswith(b"\x89PNG"):
            return fn(data)
        if fn is _probe_jpeg and data.startswith(b"\xff\xd8"):
            return fn(data)
        if fn is _probe_webp and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return fn(data)
    return {"valid": False, "format": "", "width": None, "height": None,
            "problems": ["unsupported/corrupt image header (PNG/JPEG/WebP required)"]}


def decode_image(path: Path) -> dict[str, Any]:
    """用环境可信解码器（可选 Pillow，其次 ffmpeg）实际解码为 RGBA 像素。

    返回 {ok, width, height, pixels, decoder} 或 {ok: False, capability_missing, problems}。
    不引入强制重型媒体依赖。
    """
    try:
        from PIL import Image  # type: ignore
    except Exception:
        Image = None
    if Image is not None:
        try:
            with Image.open(path) as im:
                im.load()
                w, h = im.size
                rgba = im.convert("RGBA")
                pixels = rgba.tobytes()
            if w <= 0 or h <= 0 or len(pixels) != w * h * 4:
                return {"ok": False, "problems": ["decoded RGBA pixel length mismatch"],
                        "decoder": "pillow"}
            return {"ok": True, "width": w, "height": h, "pixels": pixels,
                    "decoder": "pillow", "problems": []}
        except Exception as exc:
            return {"ok": False, "problems": [f"image decode failed: {type(exc).__name__}"],
                    "decoder": "pillow"}
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg and ffprobe:
        header = probe_image_header(path)
        if not header.get("valid"):
            return {"ok": False, "problems": list(header.get("problems") or []),
                    "decoder": "ffmpeg"}
        try:
            proc = subprocess.run(
                [ffmpeg, "-v", "error", "-i", str(path), "-frames:v", "1",
                 "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                capture_output=True, timeout=20, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return {"ok": False, "problems": ["ffmpeg image decode invocation failed"],
                    "decoder": "ffmpeg"}
        w, h = int(header.get("width") or 0), int(header.get("height") or 0)
        pixels = proc.stdout
        if proc.returncode != 0 or len(pixels) != w * h * 4:
            return {"ok": False, "problems": ["ffmpeg image decode produced no valid frame"],
                    "decoder": "ffmpeg"}
        return {"ok": True, "width": w, "height": h, "pixels": pixels,
                "decoder": "ffmpeg", "problems": []}
    return {"ok": False, "capability_missing": True,
            "problems": ["无可用可信图片解码器（Pillow/ffmpeg 均不可用），无法证明图片可解码"],
            "decoder": None}


def probe_image(path: Path) -> dict[str, Any]:
    """格式预检 + 可信解码；不证明图片内容与声明场景一致。"""
    header = probe_image_header(path)
    if not header.get("valid"):
        return header
    dec = decode_image(path)
    if not dec.get("ok"):
        out = dict(header)
        out["valid"] = False
        out["header_valid"] = True
        out["problems"] = list(dec.get("problems") or ["image decode failed"])
        if dec.get("capability_missing"):
            out["capability_missing"] = True
        if dec.get("decoder"):
            out["decoder"] = dec.get("decoder")
        return out
    if (int(dec.get("width") or 0) != int(header.get("width") or 0)
            or int(dec.get("height") or 0) != int(header.get("height") or 0)):
        out = dict(header)
        out["valid"] = False
        out["header_valid"] = True
        out["problems"] = ["decoded dimensions differ from header dimensions"]
        return out
    out = dict(header)
    out["valid"] = True
    out["decodable"] = True
    out["decoder"] = dec.get("decoder")
    return out


def _probe_recording_header(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            data = fh.read(4096)
        size = path.stat().st_size
    except OSError as exc:
        return {"valid": False, "problems": [f"cannot read recording: {exc}"]}
    if size < 16:
        return {"valid": False, "problems": ["recording file too short"]}
    if len(data) >= 12 and data[4:8] == b"ftyp":
        brand = data[8:12]
        if all(32 <= b < 127 for b in brand):
            return {"valid": True, "format": "mp4/mov", "problems": []}
        return {"valid": False, "problems": ["MP4 ftyp brand invalid"]}
    if data[:4] == b"\x1a\x45\xdf\xa3" and size >= 32:
        if b"webm" in data[:4096].lower() or b"matroska" in data[:4096].lower():
            return {"valid": True, "format": "webm/mkv", "problems": []}
        return {"valid": False, "problems": ["EBML container missing webm/matroska doctype"]}
    return {"valid": False, "problems": ["not a recognized MP4/MOV/WebM recording container"]}


def _recording_tools() -> tuple[str | None, str | None]:
    return shutil.which("ffprobe"), shutil.which("ffmpeg")


def _valid_time_range(tr: Any) -> bool:
    if not isinstance(tr, dict):
        return False
    if "start_ms" in tr or "end_ms" in tr:
        a, b = tr.get("start_ms"), tr.get("end_ms")
    else:
        a, b = tr.get("start"), tr.get("end")
    if isinstance(a, bool) or isinstance(b, bool):
        return False
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return False
    if not math.isfinite(float(a)) or not math.isfinite(float(b)):
        return False
    return a >= 0 and b > a


def _decode_recording_frames(
    ffmpeg: str, path: Path, width: int, height: int, indices: list[int]
) -> dict[str, Any]:
    """一次解码指定的视频帧索引并输出原始 RGBA，核对实际输出帧字节。"""
    idxs = sorted(set(int(i) for i in indices))
    if not idxs:
        return {"ok": True, "frames": []}
    select_expr = "+".join(f"eq(n\\,{idx})" for idx in idxs)
    cmd = [ffmpeg, "-v", "error", "-i", str(path), "-map", "0:v:0",
           "-vf", f"select='{select_expr}'", "-vsync", "0",
           "-frames:v", str(len(idxs)), "-f", "rawvideo", "-pix_fmt", "rgba", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"ok": False, "problem": "ffmpeg recording frame decode invocation failed"}
    expected = width * height * 4
    data = proc.stdout
    if proc.returncode != 0:
        return {"ok": False, "problem": "ffmpeg recording frame decode returned non-zero"}
    if len(data) != expected * len(idxs):
        return {"ok": False, "problem": (
            f"ffmpeg recording frame decode produced {len(data)} bytes, expected "
            f"{len(idxs)} {width}x{height} RGBA frames ({expected * len(idxs)} bytes)"
        )}
    frames = [bytes(data[i * expected:(i + 1) * expected]) for i in range(len(idxs))]
    return {"ok": True, "frames": frames, "indices": idxs}


def _ffprobe_frame_times(ffprobe: str, path: Path) -> list[float] | None:
    try:
        p = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "frame=best_effort_timestamp_time,pts_time",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    try:
        data = json.loads(p.stdout or "{}")
    except json.JSONDecodeError:
        return None
    frames = data.get("frames") if isinstance(data, dict) else None
    if not isinstance(frames, list) or not frames:
        return None
    times: list[float] = []
    for f in frames:
        if not isinstance(f, dict):
            continue
        raw = f.get("best_effort_timestamp_time", f.get("pts_time"))
        try:
            t = float(raw)
        except (TypeError, ValueError):
            continue
        if math.isfinite(t) and t >= 0:
            times.append(t * 1000.0)
    return times if times else None


def _parse_ffprobe_duration(stream: dict[str, Any], meta: dict[str, Any]) -> float | None:
    raw_dur = stream.get("duration")
    if raw_dur is None and isinstance(meta.get("format"), dict):
        raw_dur = meta["format"].get("duration")
    try:
        if raw_dur is not None:
            d = float(raw_dur)
            if math.isfinite(d) and d > 0:
                return d * 1000.0
    except (TypeError, ValueError):
        pass
    return None


def probe_recording(path: Path, time_range: dict[str, Any] | None = None) -> dict[str, Any]:
    """录屏容器预检 + 可信 ffprobe/ffmpeg 验证视频轨、实际可解码帧、画面变化与引用区间。"""
    header = _probe_recording_header(path)
    if not header.get("valid"):
        return header
    ffprobe, ffmpeg = _recording_tools()
    if not ffprobe or not ffmpeg:
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "capability_missing": True,
                "problems": ["无可用 ffprobe/ffmpeg，无法验证录屏视频轨与可读帧"]}
    try:
        p = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries",
             "stream=codec_type,width,height,duration,avg_frame_rate,r_frame_rate,nb_frames:format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "problems": ["ffprobe recording invocation failed"]}
    if p.returncode != 0:
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "problems": ["ffprobe cannot read recording container"]}
    try:
        meta = json.loads(p.stdout or "{}")
    except json.JSONDecodeError:
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "problems": ["ffprobe returned non-JSON metadata"]}
    streams = meta.get("streams") if isinstance(meta, dict) else None
    stream = streams[0] if isinstance(streams, list) and streams else None
    if not isinstance(stream, dict) or stream.get("codec_type") != "video":
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "problems": ["recording has no video track"]}
    try:
        w, h = int(stream.get("width") or 0), int(stream.get("height") or 0)
    except (TypeError, ValueError):
        w = h = 0
    if w <= 0 or h <= 0:
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "problems": ["recording video track has invalid dimensions"]}
    duration_ms = _parse_ffprobe_duration(stream, meta if isinstance(meta, dict) else {})
    frame_times = _ffprobe_frame_times(ffprobe, path)
    if frame_times:
        frame_count = len(frame_times)
    else:
        raw_count = stream.get("nb_frames")
        try:
            frame_count = int(raw_count) if raw_count is not None else 0
        except (TypeError, ValueError):
            frame_count = 0
    if frame_count <= 0:
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "width": w, "height": h, "duration_ms": duration_ms,
                "frame_count": 0,
                "problems": ["recording has no decodable video frames"]}
    sample_idxs = sorted(set([0, frame_count // 2, frame_count - 1]))
    decoded = _decode_recording_frames(ffmpeg, path, w, h, sample_idxs)
    if not decoded.get("ok"):
        return {"valid": False, "format": header.get("format"), "header_valid": True,
                "width": w, "height": h, "duration_ms": duration_ms,
                "frame_count": frame_count,
                "problems": [str(decoded.get("problem") or "recording has no output frame")]}
    cache: dict[int, bytes] = {}
    for idx, pixels in zip(decoded.get("indices") or sample_idxs, decoded["frames"]):
        cache[int(idx)] = bytes(pixels)
    visual_change = len({hashlib.sha256(x).hexdigest() for x in cache.values()}) > 1
    if time_range is not None:
        if not _valid_time_range(time_range):
            return {"valid": False, "format": header.get("format"), "header_valid": True,
                    "duration_ms": duration_ms, "frame_count": frame_count,
                    "problems": ["time_range 必须是 start_ms < end_ms 的非负数字区间"]}
        start = float(time_range.get("start_ms", time_range.get("start")))
        end = float(time_range.get("end_ms", time_range.get("end")))
        if duration_ms is not None and end > duration_ms + 1.0:
            return {"valid": False, "format": header.get("format"), "header_valid": True,
                    "duration_ms": duration_ms, "frame_count": frame_count,
                    "problems": [f"time_range 超出录屏时长（{end:.0f}ms > {duration_ms:.0f}ms）"]}
        if frame_times:
            def idx_at(pos_ms: float) -> int:
                chosen = 0
                for idx, ts in enumerate(frame_times):
                    if ts <= pos_ms + 1e-6:
                        chosen = idx
                    else:
                        break
                if pos_ms > frame_times[-1] + 1e-6:
                    return len(frame_times) - 1
                return chosen
        else:
            if duration_ms is None or duration_ms <= 0:
                return {"valid": False, "format": header.get("format"),
                        "header_valid": True, "duration_ms": duration_ms,
                        "frame_count": frame_count,
                        "problems": ["无法确定录屏时间轴，不能验证 time_range 定位"]}
            def idx_at(pos_ms: float) -> int:
                return min(frame_count - 1, max(0, int(pos_ms / duration_ms * frame_count)))
        wanted = [idx_at(start), idx_at(end)]
        missing = [idx for idx in wanted if idx not in cache]
        if missing:
            extra = _decode_recording_frames(ffmpeg, path, w, h, missing)
            if not extra.get("ok"):
                return {"valid": False, "format": header.get("format"),
                        "header_valid": True, "duration_ms": duration_ms,
                        "frame_count": frame_count,
                        "problems": ["time_range 端点无有效可解码帧像素："
                                     + str(extra.get("problem"))]}
            for idx, pixels in zip(extra.get("indices") or missing, extra["frames"]):
                cache[int(idx)] = bytes(pixels)
        if any(idx not in cache for idx in wanted):
            return {"valid": False, "format": header.get("format"), "header_valid": True,
                    "duration_ms": duration_ms, "frame_count": frame_count,
                    "problems": ["time_range 端点无有效可解码帧像素"]}
    return {"valid": True, "format": header.get("format"), "width": w, "height": h,
            "duration_ms": duration_ms, "frame_count": frame_count,
            "visual_change": visual_change,
            "header_valid": True, "decodable": True, "problems": []}


# ----------------------------- 旧运行时记录协议 -----------------------------

def extract_legacy_assertions(data: dict[str, Any]) -> list[dict[str, Any]]:
    """从 check-ui 风格运行记录抽取断言（兼容 action/reach 两种形状）。"""
    records: list[dict[str, Any]] = []

    def _add_action(raw: dict[str, Any]) -> None:
        ok = (raw.get("ok") is True and raw.get("newErrors", 0) == 0
              and raw.get("passed") is not False)
        click = _text(raw.get("click"))
        expect = _text(raw.get("expect"))
        records.append({
            "kind": "action", "ok": ok,
            "assertion": " ".join([x for x in (click, expect) if x]).strip(),
            "targets": [t for t in (click, expect) if t],
        })

    def _add_reach(raw: dict[str, Any]) -> None:
        selector = _text(raw.get("selector"))
        records.append({
            "kind": "reach",
            "ok": raw.get("ok") is True and raw.get("passed") is not False,
            "assertion": selector,
            "targets": [selector] if selector else [],
        })

    reports = data.get("reports")
    if isinstance(reports, list):
        for r in reports:
            if not isinstance(r, dict):
                continue
            for it in r.get("interactions") or []:
                if isinstance(it, dict):
                    _add_action(it)
            for rc in r.get("reach") or []:
                if isinstance(rc, dict):
                    _add_reach(rc)
    # reports 与顶层/其他并存断言来源必须全部收集，不能遇到 reports 就提前返回。
    for it in data.get("interactions") or []:
        if isinstance(it, dict):
            _add_action(it)
    for rc in data.get("reach") or []:
        if isinstance(rc, dict):
            _add_reach(rc)
    return records


def validate_runtime_record_facts(
    data: Any, *, want: str | None = None, assertion: str = ""
) -> dict[str, Any]:
    """旧协议运行记录的结构事实：整体结果、自相矛盾、局部断言与定位。

    返回 {ok, passed, problems}：ok=False 是结构无效/自相矛盾；ok=True 且
    passed=False 是真实失败记录（可留存为 FAIL 证据，但绝不能通过成功校验）。
    """
    problems: list[str] = []
    if not isinstance(data, dict):
        return {"ok": False, "passed": False, "problems": ["运行记录顶层必须是对象"]}

    has_allpass = "allPass" in data
    has_pass = "pass" in data
    allpass = data.get("allPass")
    pass_val = data.get("pass")
    if has_allpass and has_pass and allpass is not pass_val:
        problems.append("运行记录 allPass 与 pass 相互矛盾")
    overall = allpass if has_allpass else (pass_val if has_pass else None)
    if not isinstance(overall, bool):
        problems.append("运行记录缺少布尔总体成功字段 allPass/pass（只有 ok=true 不算总体成功）")
        overall = None
    for key in ("ok", "passed"):
        if key in data:
            if not isinstance(data[key], bool):
                problems.append(f"运行记录 {key} 必须是布尔值")
            elif overall is not None:
                if overall and data[key] is False:
                    problems.append(f"运行记录 {key}=false 与总体成功矛盾，不是成功记录")
                elif overall is False and data[key] is True:
                    problems.append(f"运行记录 {key}=true 与总体失败矛盾（局部不能覆盖总体失败）")

    reports = data.get("reports")
    if isinstance(reports, list):
        for idx, r in enumerate(reports):
            if not isinstance(r, dict):
                problems.append(f"reports[{idx}] 不是对象")
                continue
            for key in ("ok", "pass", "allPass", "passed"):
                if key in r:
                    if not isinstance(r[key], bool):
                        problems.append(f"reports[{idx}].{key} 必须是布尔值")
                    elif r[key] is False:
                        if overall is True:
                            problems.append(f"reports[{idx}].{key}=false 与总体成功矛盾")
    elif reports is not None:
        problems.append("reports 必须是数组")

    legacy_records = extract_legacy_assertions(data)
    structured: list[dict[str, Any]] = []
    all_structured: list[dict[str, Any]] = []
    assertions = data.get("assertions")
    if isinstance(assertions, list) and assertions:
        for idx, a in enumerate(assertions):
            if not isinstance(a, dict):
                problems.append(f"assertions[{idx}] 必须是对象")
                continue
            target = _text(a.get("target"))
            if not target:
                problems.append(f"assertions[{idx}] 缺少可定位 target")
            if not isinstance(a.get("passed"), bool):
                problems.append(f"assertions[{idx}] 缺少布尔 passed")
                continue
            item = {"kind": "assertion", "ok": a["passed"], "targets": [target]}
            all_structured.append(item)
            structured.append(item)
    # 同时在 reports 内出现 structured assertions 时也纳入全局事实。
    reports_list = data.get("reports")
    if isinstance(reports_list, list):
        for ridx, r in enumerate(reports_list):
            if not isinstance(r, dict):
                continue
            r_assertions = r.get("assertions")
            if not isinstance(r_assertions, list):
                continue
            for aidx, a in enumerate(r_assertions):
                if not isinstance(a, dict):
                    problems.append(f"reports[{ridx}].assertions[{aidx}] 必须是对象")
                    continue
                target = _text(a.get("target"))
                if not target:
                    problems.append(
                        f"reports[{ridx}].assertions[{aidx}] 缺少可定位 target")
                if not isinstance(a.get("passed"), bool):
                    problems.append(
                        f"reports[{ridx}].assertions[{aidx}] 缺少布尔 passed")
                    continue
                item = {"kind": "assertion", "ok": a["passed"], "targets": [target]}
                all_structured.append(item)
                structured.append(item)

    all_records = legacy_records + all_structured

    selected: list[dict[str, Any]]
    if want is not None:
        hits = [r for r in legacy_records if r["kind"] == want]
        if not hits:
            kinds = sorted({str(r["kind"]) for r in legacy_records})
            problems.append(
                f"记录里没有 {want} 断言（只有 {'/'.join(kinds) or '空'}）"
            )
        selected = hits
    else:
        selected = all_records
        if not selected:
            problems.append("记录里没有结构化断言（只有成功布尔不能证明交互/状态变化）")

    # 全局一致性：失败/空目标/总体矛盾必须检查记录中的所有断言，不因 want 过滤而漏掉。
    if all_records:
        failed_all = [r for r in all_records if r.get("ok") is not True]
        if failed_all:
            if overall is True:
                problems.append("记录里存在失败断言；其他成功字段不能覆盖失败项")
            elif overall is False:
                pass  # 真实失败记录：结构有效，passed=False
        untargeted_all = [r for r in all_records if not (r.get("targets") or [])]
        if untargeted_all:
            problems.append("存在没有可定位的目标的断言（click/expect/selector/target 为空）；空目标成功标记不算证据")
        if overall is False and not failed_all:
            problems.append("运行记录不是成功记录：总体失败与局部断言全部成功相互矛盾")
    elif overall is False:
        problems.append("运行记录不是成功记录：总体失败与局部断言全部成功相互矛盾")

    if assertion.strip():
        needle = assertion.strip()
        matched = [r for r in all_records if needle in (r.get("targets") or [])]
        if not matched:
            problems.append(f"记录里找不到这条断言目标：{needle}")
        elif not all(r.get("ok") is True for r in matched):
            problems.append(f"断言目标 {needle} 在记录里没有通过")

    ok = not problems
    all_selected_ok = bool(all_records) and all(r.get("ok") is True for r in all_records)
    passed = bool(ok and overall is True and all_selected_ok)
    return {"ok": ok, "passed": passed, "problems": problems}


def validate_runtime_record_data(
    data: Any, *, want: str | None = None, assertion: str = ""
) -> str:
    """校验旧协议 check-ui/原生运行记录；返回空串仅表示成功记录通过。"""
    res = validate_runtime_record_facts(data, want=want, assertion=assertion)
    if not res["ok"]:
        return "；".join(res["problems"])
    if not res["passed"]:
        return "运行记录不是成功记录（总体失败或断言未通过）"
    return ""


def check_legacy_runtime_record(path: Path, want: str, assertion: str = "") -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "不是可解析的 JSON 运行记录（截图、日志、空文件不能证明点击后状态变化）"
    return validate_runtime_record_data(data, want=want, assertion=assertion)


# ----------------------------- 结构化证据校验 -----------------------------

def _resolve_inside(base: Path, raw: Any) -> Path | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    p = Path(raw.strip())
    base_r = base.resolve()
    target = p if p.is_absolute() else base_r / p
    try:
        target = target.resolve()
    except OSError:
        return None
    if target != base_r and base_r not in target.parents:
        return None
    return target


def _target_pair_ok(targets: Any, scope: Any, observable: Any) -> bool:
    sc = _text(scope)
    ob = _text(observable)
    if not isinstance(targets, list) or not sc or not ob:
        return False
    for item in targets:
        if not isinstance(item, dict):
            continue
        if _text(item.get("scope")) == sc and _text(item.get("observable")) == ob:
            return True
    return False


def _scope_linked(label: str, scope: str) -> bool:
    """目标 scope 必须以独立 token 出现在场景/断言目标中，避免 XP01 命中 P01。"""
    if not _text_ok(label) or not scope:
        return False
    pat = r"(?<![A-Za-z0-9_])" + re.escape(scope) + r"(?![A-Za-z0-9_])"
    return re.search(pat, label, flags=re.IGNORECASE) is not None


STATE_CHANGING_OPERATIONS = {
    "tap", "click", "press", "long_press", "longpress", "back", "navigate",
    "scroll", "swipe", "drag", "input", "type", "select", "toggle", "launch",
    "open", "close", "dismiss", "swipe_back",
}
ASSERTION_COMPARATORS = ("equals", "not_equals", "contains", "regex",
                         "gt", "gte", "lt", "lte", "changed")


def _primitive(value: Any) -> bool:
    return isinstance(value, (bool, int, float)) and not isinstance(value, complex)


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            f = float(value.strip())
        except ValueError:
            return None
        return f if math.isfinite(f) else None
    return None


def _scalar_equal(expected: Any, observed: Any) -> bool:
    if isinstance(expected, str) and isinstance(observed, str):
        return expected.strip() == observed.strip()
    ea, ob = _number(expected), _number(observed)
    if ea is not None and ob is not None:
        return ea == ob
    if isinstance(expected, bool) or isinstance(observed, bool):
        return expected is observed
    return _canonical(expected) == _canonical(observed)


def _mechanical_compare(comparator: str, expected: Any, observed: Any) -> tuple[bool | None, str | None]:
    op = comparator.strip().lower()
    if op not in ASSERTION_COMPARATORS:
        return None, f"未知 comparator={comparator!r}，只能是 {'/'.join(ASSERTION_COMPARATORS)}"
    if op == "equals":
        return _scalar_equal(expected, observed), None
    if op == "not_equals":
        return not _scalar_equal(expected, observed), None
    if op == "changed":
        return not _scalar_equal(expected, observed), None
    if op == "contains":
        if isinstance(observed, str) and isinstance(expected, str):
            return expected.strip() in observed, None
        if isinstance(observed, list):
            return any(_scalar_equal(expected, x) for x in observed), None
        return None, "contains 需要字符串或数组 observed"
    if op == "regex":
        if not isinstance(expected, str) or not isinstance(observed, str):
            return None, "regex 需要字符串 expected/observed"
        try:
            return re.search(expected, observed) is not None, None
        except re.error:
            return None, "expected 不是合法正则表达式"
    ea, ob = _number(expected), _number(observed)
    if ea is None or ob is None:
        return None, f"{op} 需要数字 expected/observed"
    if op == "gt":
        return ob > ea, None
    if op == "gte":
        return ob >= ea, None
    if op == "lt":
        return ob < ea, None
    return ob <= ea, None


def _scope_linked_value(value: Any, scope: str) -> bool:
    if not scope:
        return False
    return _scope_linked(_canonical(value), scope)


def _scalar_tokens(value: Any) -> list[Any]:
    """递归收集投影值，用于顶层摘要与局部断言/状态的一致性核对。"""
    if isinstance(value, dict):
        out: list[Any] = []
        for v in value.values():
            out.extend(_scalar_tokens(v))
        return out
    if isinstance(value, list):
        out = []
        for v in value:
            out.extend(_scalar_tokens(v))
        return out
    if isinstance(value, str):
        s = value.strip()
        return [s] if s else []
    if isinstance(value, bool):
        return [value]
    if isinstance(value, (int, float)) and not isinstance(value, complex):
        if isinstance(value, float) and not math.isfinite(value):
            return []
        return [value]
    return []


def _text_contains_scalar(container: Any, scalar: Any) -> bool:
    if isinstance(container, str):
        text = container
    else:
        try:
            text = json.dumps(container, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError):
            text = str(container)
    if isinstance(scalar, bool):
        token = "true" if scalar else "false"
        return re.search(r"(?<![A-Za-z0-9_])" + token + r"(?![A-Za-z0-9_])",
                         text, flags=re.IGNORECASE) is not None
    if isinstance(scalar, (int, float)) and not isinstance(scalar, bool):
        tok = str(scalar)
        pat = r"(?<![0-9.])" + re.escape(tok) + r"(?![0-9.])"
        return re.search(pat, text) is not None
    if isinstance(scalar, str):
        return scalar in text
    return False


def _requirement_applies(req: Any, pair: dict[str, str]) -> bool:
    if not isinstance(req, dict):
        return False
    required = req.get("required_types")
    if isinstance(required, list) and required and "runtime_observation" not in required:
        return False
    targets = req.get("targets")
    if isinstance(targets, list):
        for t in targets:
            if isinstance(t, dict) and _text(t.get("scope")) == pair["scope"] \
                    and _text(t.get("observable")) == pair["observable"]:
                return True
        return False
    if isinstance(targets, list):
        return False
    rscope = _text(req.get("scope"))
    rob = _text(req.get("observable"))
    if rscope and rscope != pair["scope"]:
        return False
    if rob and rob != pair["observable"]:
        return False
    return True


STATE_CHANGE_MODES = ("required", "unchanged", "not_required")


def validate_runtime_observation(
    path: Path,
    *,
    candidate: str,
    device: str,
    targets: list[dict[str, Any]],
    task_dir: Path | None = None,
    require_pass: bool = False,
    requirements: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """校验 5.0 结构化运行观察；返回 {ok, passed, problems, target_pair}。

    结构有效 != PASS：完整记录真实未变化/失败可保存为 FAIL；不可机械核对的
    自由文本、错动作对象、错状态或顶层与局部矛盾不能独立产生 PASS。
    """
    problems: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"ok": False, "passed": False, "problems": ["runtime observation 不是可解析 JSON"]}
    if not isinstance(data, dict):
        return {"ok": False, "passed": False, "problems": ["runtime observation 顶层必须是对象"]}
    if data.get("schema") != RUNTIME_SCHEMA:
        problems.append(f"runtime observation schema 必须是 {RUNTIME_SCHEMA}")
    if str(data.get("candidate") or "").strip() != str(candidate or "").strip():
        problems.append("runtime observation candidate 与证据候选不一致")
    if str(data.get("device") or "").strip() != str(device or "").strip():
        problems.append("runtime observation device 与证据设备不一致")
    scenario = _text(data.get("scenario"))
    if not _text_ok(scenario):
        problems.append("runtime observation 缺少可定位 scenario（页面/状态/场景）")
    target_scope = _text(data.get("target_scope"))
    observable = _text(data.get("observable"))
    target_pair = None
    if not _text_ok(target_scope) or not _text_ok(observable):
        problems.append("runtime observation 缺少 target_scope/observable")
    elif not _target_pair_ok(targets, target_scope, observable):
        problems.append("runtime observation 的 target_scope/observable 不在证据声明的验收目标内")
    else:
        target_pair = {"scope": target_scope, "observable": observable}
        if _text_ok(scenario) and not _scope_linked(scenario, target_scope):
            problems.append(
                f"runtime observation scenario={scenario!r} 未绑定目标 scope={target_scope!r}"
            )

    applicable_reqs: list[dict[str, Any]] = []
    if target_pair is not None and isinstance(requirements, list):
        applicable_reqs = [r for r in requirements if _requirement_applies(r, target_pair)]
    allowed_ops: list[str] = []
    required_state_modes: list[str] = []
    expected_state_reqs: list[dict[str, Any]] = []
    for req in applicable_reqs:
        ops = req.get("operation_targets")
        if isinstance(ops, list):
            allowed_ops.extend(str(x).strip() for x in ops if isinstance(x, str) and str(x).strip())
        sc = req.get("state_change")
        if sc is not None:
            if sc not in STATE_CHANGE_MODES:
                problems.append(
                    f"evidence_requirement.state_change={sc!r} 必须是 {'/'.join(STATE_CHANGE_MODES)}"
                )
            else:
                required_state_modes.append(str(sc))
        es = req.get("expected_state")
        if isinstance(es, dict) and es:
            expected_state_reqs.append(es)
        elif es is not None:
            problems.append("evidence_requirement.expected_state 必须是非空对象")

    op = data.get("operation")
    op_type = ""
    op_tokens: list[str] = []
    if isinstance(op, dict):
        op_type = _text(op.get("type")).lower()
        if not op_type:
            problems.append("runtime observation operation.type 缺失")
        op_tokens = [t for t in (_text(op.get("target")), _text(op.get("selector"))) if _text_ok(t)]
        if not op_tokens:
            problems.append(
                "runtime observation operation 缺少可定位 target/selector"
                "（只有 type 或自由文本不能定位动作目标）"
            )
        elif allowed_ops:
            if not any(tok in allowed_ops for tok in op_tokens):
                problems.append(
                    f"runtime observation operation {op_tokens} 不是冻结义务允许的动作对象 "
                    f"{allowed_ops}；同页错误按钮/其他操作不能证明该义务"
                )
        elif target_scope and not any(_scope_linked(tok, target_scope) for tok in op_tokens):
            problems.append(
                f"runtime observation operation {op_tokens} 未绑定目标 scope={target_scope!r}"
            )
    else:
        problems.append(
            "runtime observation operation 必须是含 type 与 target/selector 的对象"
        )

    top_expected = data.get("expected")
    top_observed = data.get("observed")
    if not _has_value(top_expected):
        problems.append("runtime observation 缺少 expected（期望结果）")
    if not _has_value(top_observed):
        problems.append("runtime observation 缺少 observed（观察结果）")

    assertions = data.get("assertions")
    assertion_results: list[bool] = []
    if not isinstance(assertions, list) or not assertions:
        problems.append("runtime observation 缺少非空结构化 assertions")
    else:
        for idx, a in enumerate(assertions):
            tag = f"assertions[{idx}]"
            if not isinstance(a, dict):
                problems.append(f"{tag} 必须是对象")
                continue
            atarget = _text(a.get("target"))
            if not _text_ok(atarget):
                problems.append(f"{tag} 缺少 target（断言目标）")
            elif target_scope and not _scope_linked(atarget, target_scope):
                problems.append(
                    f"{tag} target={atarget!r} 未绑定冻结目标 scope={target_scope!r}"
                )
            expected = a.get("expected")
            observed = a.get("observed")
            if not _has_value(expected):
                problems.append(f"{tag} 缺少 expected（期望）")
            if not _has_value(observed):
                problems.append(f"{tag} 缺少 observed（实际观察）")
            if _has_value(expected) and _has_value(top_expected):
                for tok in _scalar_tokens(expected):
                    if not _text_contains_scalar(top_expected, tok):
                        problems.append(
                            f"{tag} expected={tok!r} 未反映在顶层 expected 中，顶层与局部期望矛盾"
                        )
                        break
            if _has_value(observed) and _has_value(top_observed):
                for tok in _scalar_tokens(observed):
                    if not _text_contains_scalar(top_observed, tok):
                        problems.append(
                            f"{tag} observed={tok!r} 未反映在顶层 observed 中，顶层与局部观察矛盾"
                        )
                        break
            passed_val = a.get("passed")
            if not isinstance(passed_val, bool):
                problems.append(f"{tag} 缺少布尔 passed（断言结果）")
            comp = _text(a.get("comparator") or a.get("operator") or a.get("compare"))
            mech: bool | None = None
            if comp:
                mech, why = _mechanical_compare(comp, expected, observed)
                if why:
                    problems.append(f"{tag} {why}")
                elif isinstance(passed_val, bool) and passed_val != mech:
                    problems.append(
                        f"{tag} passed={passed_val} 与 {comp} 机械比较结果 {mech} 冲突"
                    )
            elif _has_value(expected) and _has_value(observed):
                equal = _scalar_equal(expected, observed)
                comparable = (_primitive(expected) and _primitive(observed)) or equal
                if comparable:
                    if isinstance(passed_val, bool) and passed_val != equal:
                        problems.append(
                            f"{tag} passed={passed_val} 与 expected/observed 的"
                            f"可核对比较结果 {equal} 冲突"
                        )
                    mech = equal
                else:
                    # 不同自由文本等无法机械判定：passed=true 不能独立产生 PASS；
                    # 真实失败可保留为结构有效 FAIL，但不能被成功字段覆盖。
                    if passed_val is True:
                        problems.append(
                            f"{tag} expected/observed 是不可机械核对的自由文本，"
                            "passed=true 不能独立产生 PASS（请提供 comparator/可核对值）"
                        )
                    mech = False
            if mech is not None:
                assertion_results.append(mech)
            elif isinstance(passed_val, bool):
                assertion_results.append(False)

    before_present = "before" in data and "after" in data
    state_changed = False
    state_required_mode = "required"
    state_expected_ok = True
    if not before_present:
        problems.append("runtime observation 缺少 before/after 状态")
    else:
        before, after = data.get("before"), data.get("after")
        if not isinstance(before, dict) or not isinstance(after, dict):
            problems.append("runtime observation before/after 必须是结构化状态对象")
        elif not _has_value(before) or not _has_value(after):
            problems.append("runtime observation before/after 必须非空")
        else:
            if target_scope:
                if not _scope_linked_value(before, target_scope):
                    problems.append(
                        f"runtime observation before 状态未绑定目标 scope={target_scope!r}（同页/跨页错误状态）"
                    )
                if not _scope_linked_value(after, target_scope):
                    problems.append(
                        f"runtime observation after 状态未绑定目标 scope={target_scope!r}（同页/跨页错误状态）"
                    )
            state_changed = _canonical(before) != _canonical(after)
            if _has_value(top_observed):
                for tok in _scalar_tokens(after):
                    if not _text_contains_scalar(top_observed, tok):
                        problems.append(
                            f"after 状态值 {tok!r} 未反映在顶层 observed 中，顶层与局部状态矛盾"
                        )
                        break
            for es in expected_state_reqs:
                for k, v in es.items():
                    if not _scalar_equal(after.get(k), v):
                        state_expected_ok = False
                        break
                if not state_expected_ok:
                    break
        if "expect_state_change" in data:
            if not isinstance(data["expect_state_change"], bool):
                problems.append("runtime observation expect_state_change 必须是布尔值")
            else:
                state_required_mode = "required" if data["expect_state_change"] else "unchanged"

    if required_state_modes:
        distinct = sorted(set(required_state_modes))
        if len(distinct) > 1:
            problems.append(
                f"适用冻结义务的 state_change 要求相互冲突：{distinct}"
            )
        else:
            req_mode = distinct[0]
            if req_mode in ("required", "unchanged") and state_required_mode != req_mode:
                if "expect_state_change" in data:
                    problems.append(
                        f"runtime observation expect_state_change 与冻结 state_change={req_mode} 冲突"
                    )
                state_required_mode = req_mode
            elif req_mode == "not_required" and "expect_state_change" not in data:
                state_required_mode = "not_required"

    assertions_ok = bool(assertion_results) and all(assertion_results)
    if state_required_mode == "required":
        state_ok = state_changed
    elif state_required_mode == "unchanged":
        state_ok = not state_changed
    else:
        state_ok = True
    state_ok = state_ok and state_expected_ok
    computed = assertions_ok and state_ok
    if not any(k in data for k in ("allPass", "pass", "ok", "passed")):
        problems.append("runtime observation 缺少总体结果字段 allPass/pass/ok/passed")
    for key in ("allPass", "pass", "ok", "passed"):
        if key in data:
            if not isinstance(data[key], bool):
                problems.append(f"runtime observation {key} 必须是布尔值")
            elif computed and data[key] is not True:
                problems.append(f"runtime observation {key}={data[key]} 与断言/状态结果冲突")
            elif not computed and data[key] is True:
                problems.append(f"runtime observation {key}=true 但存在失败断言/未满足状态变化，不能覆盖")
    passed = bool(computed and not problems)
    if require_pass and not passed:
        problems.append("runtime observation 未通过（PASS 证据需要断言与状态变化均成立）")
    return {
        "ok": not problems,
        "passed": passed,
        "problems": problems,
        "target_pair": target_pair if not problems else None,
        "state_changed": state_changed,
        "declared_passed": computed,
        "requirements_applied": len(applicable_reqs),
    }

def _pixel_view(dec: dict[str, Any], region: Any = None) -> tuple[tuple[int, int, bytes] | None, str | None]:
    """返回 (width,height,bytes) 或错误；region 可选 {x,y,w,h} 裁剪比较像素区域。"""
    w, h = int(dec.get("width") or 0), int(dec.get("height") or 0)
    pixels = dec.get("pixels")
    if not isinstance(pixels, (bytes, bytearray)) or len(pixels) != w * h * 4:
        return None, "decoded pixels invalid"
    if region is None:
        return (w, h, bytes(pixels)), None
    if isinstance(region, (list, tuple)) and len(region) == 4:
        rx, ry, rw, rh = region
    elif isinstance(region, dict):
        rx = region.get("x")
        ry = region.get("y")
        rw = region.get("w", region.get("width"))
        rh = region.get("h", region.get("height"))
    else:
        return None, "region 必须是 {x,y,w,h} 或 [x,y,w,h]"
    vals = (rx, ry, rw, rh)
    if any(isinstance(v, bool) or not isinstance(v, int) for v in vals):
        return None, "region 必须包含整数坐标与尺寸"
    x, y, rw, rh = vals
    if x < 0 or y < 0 or rw <= 0 or rh <= 0 or x + rw > w or y + rh > h:
        return None, "region 超出图片尺寸"
    row = rw * 4
    out = bytearray()
    for yy in range(y, y + rh):
        start = (yy * w + x) * 4
        out.extend(pixels[start:start + row])
    return (rw, rh, bytes(out)), None


def _pixel_signature(view: tuple[int, int, bytes]) -> str:
    w, h, data = view
    return f"{w}x{h}:" + hashlib.sha256(data).hexdigest()


def validate_motion_keyframes(
    path: Path,
    *,
    candidate: str,
    device: str,
    targets: list[dict[str, Any]],
    base_dir: Path,
    require_pass: bool = False,
) -> dict[str, Any]:
    """校验关键帧清单：可解码帧、文件哈希对应、真实像素变化、目标绑定与动效类型。"""
    problems: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"ok": False, "passed": False, "problems": ["motion keyframes 不是可解析 JSON"]}
    if not isinstance(data, dict):
        return {"ok": False, "passed": False, "problems": ["motion keyframes 顶层必须是对象"]}
    if data.get("schema") != KEYFRAMES_SCHEMA:
        problems.append(f"motion keyframes schema 必须是 {KEYFRAMES_SCHEMA}")
    if str(data.get("candidate") or "").strip() != str(candidate or "").strip():
        problems.append("motion keyframes candidate 与证据候选不一致")
    if str(data.get("device") or "").strip() != str(device or "").strip():
        problems.append("motion keyframes device 与证据设备不一致")
    if not _text_ok(data.get("trigger")):
        problems.append("motion keyframes 缺少 trigger（触发动作/场景）")
    target_scope = _text(data.get("target_scope"))
    observable = _text(data.get("observable"))
    matched = _target_pair_ok(targets, target_scope, observable)
    if not matched:
        problems.append("motion keyframes target_scope/observable 不在证据声明的验收目标内")
    before_state = _text(data.get("before_state"))
    after_state = _text(data.get("after_state"))
    if not _text_ok(before_state) or not _text_ok(after_state):
        problems.append("motion keyframes 缺少 before_state/after_state")
    motion_observed_raw = data.get("motion_observed")
    motion_observed: bool | None = (
        motion_observed_raw if isinstance(motion_observed_raw, bool) else None
    )
    if motion_observed is None:
        problems.append("motion keyframes motion_observed 必须是布尔值（缺失不能证明动效）")
    motion_type = _text(data.get("motion_type")) or "transition"
    if motion_type not in ("transition", "transient", "rebound", "pulse"):
        problems.append(
            "motion keyframes motion_type 只能是 transition/transient/rebound/pulse"
        )
    if before_state and after_state and before_state == after_state and motion_type == "transition":
        problems.append(
            "motion keyframes transition before_state 与 after_state 相同，不能证明状态过渡；"
            "瞬态/回弹/脉冲动效请显式声明 motion_type"
        )
    region = data.get("region", data.get("focus_region"))
    frames = data.get("frames")
    pixel_sigs: list[str] = []
    capability_missing = False
    if not isinstance(frames, list) or len(frames) < 2:
        problems.append("motion keyframes 至少需要 2 个关键帧")
    else:
        last_at = None
        for idx, frame in enumerate(frames):
            tag = f"frames[{idx}]"
            if not isinstance(frame, dict):
                problems.append(f"{tag} 必须是对象")
                continue
            at = frame.get("at_ms")
            if isinstance(at, bool) or not isinstance(at, (int, float)) or at < 0:
                problems.append(f"{tag}.at_ms 必须是非负数字")
            elif last_at is not None and at < last_at:
                problems.append(f"{tag}.at_ms 必须非递减")
            else:
                last_at = at
            fp = _resolve_inside(base_dir, frame.get("path"))
            if fp is None or not fp.is_file():
                problems.append(f"{tag}.path 不存在或越出任务目录：{frame.get('path')!r}")
                continue
            prob = probe_image_header(fp)
            if not prob.get("valid"):
                problems.append(f"{tag} 不是有效图片格式：{'; '.join(prob.get('problems', []))}")
                continue
            actual_sha = sha256_file(fp)
            expected = str(frame.get("sha256") or "").strip().lower()
            if not expected or expected != actual_sha:
                problems.append(f"{tag}.sha256 缺失或与真实文件不一致")
            dec = decode_image(fp)
            if not dec.get("ok"):
                if dec.get("capability_missing"):
                    capability_missing = True
                problems.append(f"{tag} 无法用可信解码器解码：{'; '.join(dec.get('problems', []))}")
                continue
            view, region_err = _pixel_view(dec, region)
            if view is None:
                problems.append(f"{tag} {region_err}")
                continue
            pixel_sigs.append(_pixel_signature(view))
    if not capability_missing and motion_observed is True:
        if len(pixel_sigs) >= 2 and len(set(pixel_sigs)) < 2:
            problems.append("motion keyframes 解码后像素完全相同（仅改文件编码/哈希不算画面变化）")
        if len(pixel_sigs) >= 2:
            if motion_type == "transition":
                if pixel_sigs[0] == pixel_sigs[-1]:
                    problems.append(
                        "motion keyframes transition 首尾帧像素相同，不能证明过渡/变化；"
                        "瞬态/回弹动效请显式声明 motion_type"
                    )
            else:
                if len(pixel_sigs) < 3 or len(set(pixel_sigs)) < 2:
                    problems.append(
                        f"motion keyframes {motion_type} 需要中间帧相对首帧出现可观察变化"
                    )
                elif before_state == after_state and not any(
                        sig != pixel_sigs[0] for sig in pixel_sigs[1:-1]):
                    problems.append(
                        f"motion keyframes {motion_type} before_state==after_state 时"
                        "必须有中间帧相对首/尾帧出现可观察变化"
                    )
    structured_ok = not problems
    observed_pass = bool(
        structured_ok and motion_observed is True and not capability_missing
        and len(pixel_sigs) >= 2
    )
    # motion_observed=false 的完整记录是结构有效的未观察到动效事实，passed=False，
    # 可保留为 FAIL 证据，但不能支持 PASS，也不能被 require_pass 当作有效 PASS。
    passed = bool(observed_pass and not capability_missing)
    if require_pass and not passed:
        problems.append("motion keyframes 不满足 PASS 证据要求")
    return {
        "ok": not problems,
        "passed": passed,
        "problems": problems,
        "target_pair": (
            {"scope": target_scope, "observable": observable}
            if matched and not problems and not capability_missing else None
        ),
        "capability_missing": capability_missing,
        "motion_observed": motion_observed,
        "structured_ok": structured_ok,
    }


def _emulator_device(device: str) -> bool:
    low = device.lower()
    return any(word in low for word in ("emulator", "avd", "simulator", "模拟器"))


def _system_setting_state(setting: str) -> bool | None:
    low = setting.strip().lower()
    off_tokens = (
        "off", "disabled", "disable", "none", "mute", "静音", "关闭", "禁用",
        "无触感", "无振动", "不振动", "不震动",
    )
    if any(tok in low for tok in off_tokens):
        return False
    on_tokens = (
        "on", "enabled", "enable", "开启", "打开", "有触感", "振动开", "触感开",
    )
    if any(tok in low for tok in on_tokens):
        return True
    return None


def _method_unobservable(method: str) -> bool:
    low = method.strip().lower()
    bad = (
        "无法", "不能观察", "不可观察", "未知", "不确定", "推测", "猜测",
        "unknown", "uncertain", "unverified", "not verified", "cannot", "unable",
        "no observation", "未观察", "未验证", "猜测", "估计",
    )
    return any(tok in low for tok in bad)


def _expected_perceived_from_record(expected: Any) -> bool | None:
    if isinstance(expected, bool):
        return expected
    if isinstance(expected, dict):
        for key in ("perceived", "should_trigger", "trigger"):
            if isinstance(expected.get(key), bool):
                return expected[key]
        if expected.get("suppress") is True:
            return False
        return None
    if isinstance(expected, str):
        low = expected.strip().lower()
        if not low:
            return None
        uncertain = ("maybe", "unknown", "uncertain", "可能", "或许", "不确定", "未知", "视情况")
        if any(tok in low for tok in uncertain):
            return None
        suppress_tokens = (
            "quiet", "suppress", "none", "off", "no haptic", "without haptic",
            "无触感", "不触发", "不振动", "不震动", "关闭", "安静", "不应触发", "无振动",
        )
        if any(t in low for t in suppress_tokens):
            return False
        trigger_tokens = (
            "true", "trigger", "triggered", "yes", "on", "haptic", "light haptic",
            "触发", "轻触", "振动", "震动", "有触感",
        )
        if low in trigger_tokens or any(
                t in low for t in ("触发", "轻触", "振动", "震动", "有触感")):
            return True
        return None
    return None


def _policy_triggers(policy: dict[str, Any]) -> list[str]:
    out: list[str] = []
    tr = policy.get("trigger")
    if isinstance(tr, str) and tr.strip():
        out.append(" ".join(tr.lower().split()))
    trs = policy.get("triggers")
    if isinstance(trs, list):
        for item in trs:
            if isinstance(item, str) and item.strip():
                out.append(" ".join(item.lower().split()))
    return out


def validate_haptic_observation(
    path: Path,
    *,
    candidate: str,
    device: str,
    targets: list[dict[str, Any]],
    require_pass: bool = False,
    policies: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """校验结构化触觉观察：真实设备、触发、预期、观察方式与冻结触觉策略。"""
    problems: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"ok": False, "passed": False,
                "problems": ["haptic observation 不是可解析 JSON（纯文本/截图/录屏不能证明触感）"]}
    if not isinstance(data, dict):
        return {"ok": False, "passed": False, "problems": ["haptic observation 顶层必须是对象"]}
    if data.get("schema") != HAPTIC_SCHEMA:
        problems.append(f"haptic observation schema 必须是 {HAPTIC_SCHEMA}")
    if str(data.get("candidate") or "").strip() != str(candidate or "").strip():
        problems.append("haptic observation candidate 与证据候选不一致")
    if str(data.get("device") or "").strip() != str(device or "").strip():
        problems.append("haptic observation device 与证据设备不一致")
    if _emulator_device(str(data.get("device") or "")):
        problems.append("haptic observation 必须来自真实设备，模拟器/AVD 不作为触觉证据")
    scenario = _text(data.get("scenario"))
    if not _text_ok(scenario):
        problems.append("haptic observation 缺少 scenario")
    target_scope = _text(data.get("target_scope"))
    observable = _text(data.get("observable"))
    matched = _target_pair_ok(targets, target_scope, observable)
    if not matched:
        problems.append("haptic observation target_scope/observable 不在证据声明的验收目标内")
    elif _text_ok(scenario) and not _scope_linked(scenario, target_scope):
        problems.append(
            f"haptic observation scenario={scenario!r} 未绑定目标 scope={target_scope!r}"
        )
    trigger = _text(data.get("trigger"))
    if not _text_ok(trigger):
        problems.append("haptic observation 缺少 trigger（触发动作）")
    expected_raw = data.get("expected")
    if not _has_value(expected_raw):
        problems.append("haptic observation 缺少 expected（期望触感/抑制策略）")
    observed = data.get("observed")
    perceived = None
    system_setting = ""
    if not isinstance(observed, dict):
        problems.append("haptic observation observed 必须是结构化对象")
    else:
        if not isinstance(observed.get("perceived"), bool):
            problems.append("haptic observation observed.perceived 必须是布尔值")
        else:
            perceived = observed["perceived"]
        method = _text(observed.get("method"))
        if not _text_ok(method):
            problems.append("haptic observation observed.method 缺失（真机感知/测量方式）")
        elif _method_unobservable(method):
            problems.append(
                f"haptic observation observed.method={method!r} 表示无法观察/未知，"
                "不能作为触觉成功或失败的结构证据"
            )
        if not _text_ok(observed.get("system_setting")):
            problems.append("haptic observation observed.system_setting 缺失（触感/振动系统设置）")
        else:
            system_setting = str(observed.get("system_setting"))
    # 冻结策略 / 记录预期 → 应有触感结果
    selected_policy = None
    if isinstance(policies, list) and policies:
        pid = _text(data.get("policy_id"))
        if pid:
            selected_policy = next((p for p in policies if isinstance(p, dict)
                                    and _text(p.get("id")) == pid), None)
            if selected_policy is None:
                problems.append(f"haptic observation policy_id={pid!r} 不在冻结 haptic_spec.policies 中")
        elif len(policies) == 1 and isinstance(policies[0], dict):
            selected_policy = policies[0]
        else:
            problems.append("存在多条冻结触觉策略时必须写 policy_id 指明适用策略")
    if selected_policy is not None:
        ptrigs = _policy_triggers(selected_policy)
        if not ptrigs:
            problems.append("冻结触觉策略缺少 trigger，无法核对该观察是否属于策略触发动作")
        elif trigger and " ".join(trigger.lower().split()) not in ptrigs:
            problems.append(
                f"haptic observation trigger={trigger!r} 与冻结策略触发动作 {ptrigs} 不匹配；"
                "策略错触发不能获得成功"
            )
    expected_from_record = _expected_perceived_from_record(expected_raw)
    if expected_from_record is None and _has_value(expected_raw):
        problems.append(
            "haptic observation expected 必须是布尔值、含 perceived/trigger/suppress 的对象"
            "或明确触发/抑制文本；未知预期不能获得成功"
        )
    expected_perceived: bool | None = expected_from_record
    setting_state = _system_setting_state(system_setting) if system_setting else None
    if system_setting and setting_state is None:
        problems.append(
            f"haptic observation observed.system_setting={system_setting!r} 未知；"
            "未知系统设置不能获得成功"
        )
    if selected_policy is not None:
        kind = _text(selected_policy.get("kind"))
        if kind not in ("confirmation", "selection", "completion", "error", "quiet"):
            problems.append(f"冻结触觉策略 kind={kind!r} 无效")
        policy_expect = kind != "quiet"
        if policy_expect and selected_policy.get("respects_system_setting") is True \
                and setting_state is False:
            policy_expect = False
        if expected_from_record is not None and expected_from_record != policy_expect:
            problems.append(
                "haptic observation expected 与冻结触觉策略/系统设置应得结果冲突："
                f"记录={expected_from_record} 策略期望={policy_expect}"
            )
        expected_perceived = policy_expect
    computed = bool(perceived is not None and expected_perceived is not None
                    and perceived is expected_perceived)
    if "passed" in data:
        if not isinstance(data["passed"], bool):
            problems.append("haptic observation passed 必须是布尔值")
        elif data["passed"] != computed:
            problems.append("haptic observation passed 与观察/期望结果冲突")
    if "ok" in data:
        if not isinstance(data["ok"], bool):
            problems.append("haptic observation ok 必须是布尔值")
        elif computed and data["ok"] is not True:
            problems.append("haptic observation ok=false 与观察结果冲突")
        elif not computed and data["ok"] is True:
            problems.append("haptic observation ok=true 但观察未满足期望，不能覆盖")
    passed = bool(computed and not problems)
    if require_pass and not passed:
        problems.append("haptic observation 未通过（PASS 证据需要真实设备观察满足冻结策略）")
    return {
        "ok": not problems,
        "passed": passed,
        "problems": problems,
        "target_pair": {"scope": target_scope, "observable": observable} if matched and not problems else None,
        "expected_perceived": expected_perceived,
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="校验单个证据文件的轻量事实")
    ap.add_argument("path")
    ap.add_argument("--kind", choices=("image", "recording"), default="image")
    args = ap.parse_args()
    res = probe_image(Path(args.path)) if args.kind == "image" else probe_recording(Path(args.path))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit(0 if res.get("valid") else 1)
