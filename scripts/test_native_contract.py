#!/usr/bin/env python3
"""DesignWise 4.2 Native Design Contract 校验测试（4.1 引入了契约校验，4.2 增加 P1-7/8 可选策略与动态行为证据门）。

覆盖：十域契约、渐进建立、SG3-A/B 独立性、SG4 冻结与条件阻断、
SG5 Intent-to-Code / 偏差 / token-only 识别、SG6 七维并行状态轴、
原生证据能力矩阵、候选绑定与 coverage conclusion 阻断，以及 STILL
历史缺陷的回归夹具（未改动页面不得因 token/颜色替换被记为完成）。
"""
from __future__ import annotations

import base64
import copy
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import native_contract as nc  # noqa: E402

BUILD = "apk:sha256:7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7"
STILL_HISTORY_DIR = os.environ.get("DESIGNWISE_STILL_HISTORY", "").strip()


def make_png(rgba=(0x20, 0x40, 0x80, 0xFF), width=200, height=200):
    """生成可解码的纯色 PNG（不依赖 Pillow），默认 200x200 供 region 定位。"""
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    row = b"\x00" + bytes(rgba) * width
    raw = row * height
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


TINY_MP4_B64 = (
    "AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAANdbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAC7gAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAod0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAC7gAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAABAAAAAQAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAu4AACAAAABAAAAAAH/bWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAAAwABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAABqm1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAAWpzdGJsAAAAvnN0c2QAAAAAAAAAAQAAAK5hdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAABAAEABIAAAASAAAAAAAAAABFUxhdmM2MC4zMS4xMDIgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAANGF2Y0MBZAAK/+EAF2dkAAqs2V7ARAAAAwAEAAADAAg8SJZYAQAGaOvjyyLA/fj4AAAAABBwYXNwAAAAAQAAAAEAAAAUYnRydAAAAAAAAAeyAAAHsgAAABhzdHRzAAAAAAAAAAEAAAADAABAAAAAABRzdHNzAAAAAAAAAAEAAAABAAAAKGN0dHMAAAAAAAAAAwAAAAEAAIAAAAAAAQAAwAAAAAABAABAAAAAABxzdHNjAAAAAAAAAAEAAAABAAAAAwAAAAEAAAAgc3RzegAAAAAAAAAAAAAAAwAAAssAAAAMAAAADAAAABRzdGNvAAAAAAAAAAEAAAONAAAAYnVkdGEAAABabWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAbWRpcmFwcGwAAAAAAAAAAAAAAAAtaWxzdAAAACWpdG9vAAAAHWRhdGEAAAABAAAAAExhdmY2MC4xNi4xMDAAAAAIZnJlZQAAAuttZGF0AAACrQYF//+p3EXpvebZSLeWLNgg2SPu73gyNjQgLSBjb3JlIDE2NCByMzEwOCAzMWUxOWY5IC0gSC4yNjQvTVBFRy00IEFWQyBjb2RlYyAtIENvcHlsZWZ0IDIwMDMtMjAyMyAtIGh0dHA6Ly93d3cudmlkZW9sYW4ub3JnL3gyNjQuaHRtbCAtIG9wdGlvbnM6IGNhYmFjPTEgcmVmPTMgZGVibG9jaz0xOjA6MCBhbmFseXNlPTB4MzoweDExMyBtZT1oZXggc3VibWU9NyBwc3k9MSBwc3lfcmQ9MS4wMDowLjAwIG1peGVkX3JlZj0xIG1lX3JhbmdlPTE2IGNocm9tYV9tZT0xIHRyZWxsaXM9MSA4eDhkY3Q9MSBjcW09MCBkZWFkem9uZT0yMSwxMSBmYXN0X3Bza2lwPTEgY2hyb21hX3FwX29mZnNldD0tMiB0aHJlYWRzPTEgbG9va2FoZWFkX3RocmVhZHM9MSBzbGljZWRfdGhyZWFkcz0wIG5yPTAgZGVjaW1hdGU9MSBpbnRlcmxhY2VkPTAgYmx1cmF5X2NvbXBhdD0wIGNvbnN0cmFpbmVkX2ludHJhPTAgYmZyYW1lcz0zIGJfcHlyYW1pZD0yIGJfYWRhcHQ9MSBiX2JpYXM9MCBkaXJlY3Q9MSB3ZWlnaHRiPTEgb3Blbl9nb3A9MCB3ZWlnaHRwPTIga2V5aW50PTI1MCBrZXlpbnRfbWluPTEgc2NlbmVjdXQ9NDAgaW50cmFfcmVmcmVzaD0wIHJjX2xvb2thaGVhZD00MCByYz1jcmYgbWJ0cmVlPTEgY3JmPTIzLjAgcWNvbXA9MC42MCBxcG1pbj0wIHFwbWF4PTY5IHFwc3RlcD00IGlwX3JhdGlvPTEuNDAgYXE9MToxLjAwAIAAAAAWZYiEABf//u6CvgU2zRA/Bywqy8n5wQAAAAhBmiJsQV/+8AAAAAgBnkF5BX+SgQ=="
)


DYNAMIC_MP4_B64 = (
    "AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAAIZnJlZQAAAuBtZGF0AAACUwYF//9P3EXpvebZSLeWLNgg2SPu73gyNjQgLSBjb3JlIDE2NCByMzEwOCAzMWUxOWY5IC0gSC4yNjQvTVBFRy00IEFWQyBjb2RlYyAtIENvcHlsZWZ0IDIwMDMtMjAyMyAtIGh0dHA6Ly93d3cudmlkZW9sYW4ub3JnL3gyNjQuaHRtbCAtIG9wdGlvbnM6IGNhYmFjPTAgcmVmPTEgZGVibG9jaz0wOjA6MCBhbmFseXNlPTA6MCBtZT1kaWEgc3VibWU9MCBwc3k9MSBwc3lfcmQ9MS4wMDowLjAwIG1peGVkX3JlZj0wIG1lX3JhbmdlPTE2IGNocm9tYV9tZT0xIHRyZWxsaXM9MCA4eDhkY3Q9MCBjcW09MCBkZWFkem9uZT0yMSwxMSBmYXN0X3Bza2lwPTEgY2hyb21hX3FwX29mZnNldD0wIHRocmVhZHM9MSBsb29rYWhlYWRfdGhyZWFkcz0xIHNsaWNlZF90aHJlYWRzPTAgbnI9MCBkZWNpbWF0ZT0xIGludGVybGFjZWQ9MCBibHVyYXlfY29tcGF0PTAgY29uc3RyYWluZWRfaW50cmE9MCBiZnJhbWVzPTAgd2VpZ2h0cD0wIGtleWludD0yNTAga2V5aW50X21pbj0xIHNjZW5lY3V0PTAgaW50cmFfcmVmcmVzaD0wIHJjPWNyZiBtYnRyZWU9MCBjcmY9MjMuMCBxY29tcD0wLjYwIHFwbWluPTAgcXBtYXg9NjkgcXBzdGVwPTQgaXBfcmF0aW89MS40MCBhcT0wAIAAAAATZYiEOhGKAAIY8cAAQPY4AAh5YAAAAAxBmiAUr1HAxwABszwAAABWQZpAE68KRQABEfigACI/FAAER+KAAIj8UAARH4oAAiPxQABEfigACI/FAAER+KAAIj8UAARH4oAAiPxQABEfigACI/FAAER+KAAIj8cAAZJo4AAjTYAAAAMtbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAC7gAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAld0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAC7gAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAABAAAAAQAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAu4AAAAAAABAAAAAAHPbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAAAwABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAABem1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAATpzdGJsAAAAtnN0c2QAAAAAAAAAAQAAAKZhdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAABAAEABIAAAASAAAAAAAAAABFUxhdmM2MC4zMS4xMDIgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAALGF2Y0MBQsAK/+EAFWdCwAraewEQAAADABAAAAMAIPEiagEABGjOD8gAAAAQcGFzcAAAAAEAAAABAAAAFGJ0cnQAAAAAAAAHlQAAB5UAAAAYc3R0cwAAAAAAAAABAAAAAwAAQAAAAAAUc3RzcwAAAAAAAAABAAAAAQAAABxzdHNjAAAAAAAAAAEAAAABAAAAAwAAAAEAAAAgc3RzegAAAAAAAAAAAAAAAwAAAm4AAAAQAAAAWgAAABRzdGNvAAAAAAAAAAEAAAAwAAAAYnVkdGEAAABabWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAbWRpcmFwcGwAAAAAAAAAAAAAAAAtaWxzdAAAACWpdG9vAAAAHWRhdGEAAAABAAAAAExhdmY2MC4xNi4xMDA="
)

def make_mp4():
    # 三帧不同颜色的真实动态视频（16x16, 3 帧），供动态证据与关键帧校验。
    return base64.b64decode(DYNAMIC_MP4_B64.replace(" ", ""))


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.checked = []

    def error(self, code, where, message):
        self.errors.append({"code": code, "where": where, "message": message})

    def warn(self, code, where, message):
        self.warnings.append({"code": code, "where": where, "message": message})

    def mark(self, item):
        self.checked.append(item)

    def codes(self):
        return [e["code"] for e in self.errors]


def base_contract():
    rules = {
        "page_component_mapping": {"P01": "首页结构映射设计意图"},
        "state_matrix": {"P01": {"default": "正常读数", "empty": "空状态说明"}},
        "interaction_behavior": {"P02": {"tap": "切换周期并更新指标"}},
        "navigation_back": {"P01": {"back": "系统返回退出并保留状态"}},
        "motion_spec": {"P01": {"enter": "平台默认转场，无自定义时长"}},
        "haptic_spec": {"P02": {"press": "轻触反馈，仅用于主要确认动作"}},
        "typography_a11y": {"P01": {"scale": "1.6 不截断", "contrast": "正文 >= 4.5:1"}},
        "platform_adaptation": {"P01": {"insets": "系统栏安全区适配"}},
        "custom_component_intent": {"P01": {"ring": "环形进度是品牌主读数组件"}},
        "acceptance_evidence": {"P01": "每条 Intent 绑定最终候选真机证据"},
    }
    intents = [
        {
            "id": "I-HOME",
            "core": True,
            "scope": ["P01"],
            "type": "page",
            "coverage_domains": ["page_component_mapping", "state_matrix",
                                 "typography_a11y", "platform_adaptation",
                                 "custom_component_intent"],
            "task": "首页首眼可见核心读数与主操作",
            "invariants": ["核心读数不被系统栏遮挡"],
            "observable_pass": ["默认态可见核心读数", "1.6 字号不截断"],
            "required_change": "structure",
            "forbidden_substitutions": ["不得用通用列表堆叠代替读数主角"],
            "evidence_requirements": [
                {"claim": "默认态原生结构成立", "required_types": ["device_screenshot"]},
            ],
            "overrides": {},
            "na": {},
            "requires_motion_demo": False,
        },
        {
            "id": "I-STATS",
            "core": True,
            "scope": ["P02"],
            "type": "page",
            "coverage_domains": ["page_component_mapping", "state_matrix",
                                 "interaction_behavior", "haptic_spec",
                                 "navigation_back"],
            "task": "统计页展示周期-指标-趋势-概览并支持切换与返回",
            "invariants": ["周期切换真实更新数据与状态", "返回保留当前周期"],
            "observable_pass": ["点击周期后指标与趋势同步变化",
                                "返回首页后重新进入仍保留周期",
                                "按压周期切换触发轻触反馈且尊重系统设置"],
            "required_change": "structure_and_behavior",
            "forbidden_substitutions": ["不得用旧布局换色代替统计结构重建"],
            "evidence_requirements": [
                {"claim": "周期切换真实生效",
                 "required_types": ["runtime_observation", "screen_recording"],
                 "targets": [{"scope": "P02",
                              "observable": "点击周期后指标与趋势同步变化"}]},
            ],
            "overrides": {},
            "na": {},
            "requires_motion_demo": True,
        },
    ]
    home_obs = ["默认态可见核心读数", "1.6 字号不截断"]
    stats_obs = ["点击周期后指标与趋势同步变化",
                 "返回首页后重新进入仍保留周期",
                 "按压周期切换触发轻触反馈且尊重系统设置"]
    home_targets = [
        {"scope": "P01", "observable": home_obs[0],
         "region": {"x": 0, "y": 0, "w": 200, "h": 100}},
        {"scope": "P01", "observable": home_obs[1],
         "region": {"x": 0, "y": 100, "w": 200, "h": 100}},
    ]
    stats_targets = [
        {"scope": "P02", "observable": stats_obs[0],
         "region": {"x": 0, "y": 0, "w": 200, "h": 60}},
        {"scope": "P02", "observable": stats_obs[1],
         "region": {"x": 0, "y": 60, "w": 200, "h": 70}},
        {"scope": "P02", "observable": stats_obs[2],
         "region": {"x": 0, "y": 130, "w": 200, "h": 70}},
    ]
    home_rec_targets = [
        {"scope": "P01", "observable": home_obs[0], "frame_range": [0]},
        {"scope": "P01", "observable": home_obs[1], "frame_range": [1]},
    ]
    stats_rec_targets = [
        {"scope": "P02", "observable": stats_obs[0], "frame_range": [0]},
        {"scope": "P02", "observable": stats_obs[1], "frame_range": [1]},
        {"scope": "P02", "observable": stats_obs[2], "frame_range": [2]},
    ]
    evidence_static = {
        "type": "device_screenshot", "path": "evidence/home.png", "state": "P01 default",
        "device": "MI 6 Android 9", "candidate": BUILD, "targets": home_targets,
    }
    evidence_recording = {
        "type": "screen_recording", "path": "evidence/home.mp4",
        "state": "P01 launch", "trigger": "launch app", "device": "MI 6 Android 9",
        "candidate": BUILD, "targets": home_rec_targets,
    }
    evidence_obs = {
        "type": "runtime_observation", "path": "evidence/home-obs.json",
        "state": "P01 default", "device": "MI 6 Android 9", "candidate": BUILD,
        "targets": [{"scope": "P01", "observable": home_obs[0]}],
    }
    evidence_stats_static = {
        "type": "device_screenshot", "path": "evidence/stats.png", "state": "P02 7d/30d",
        "device": "MI 6 Android 9", "candidate": BUILD, "targets": stats_targets,
    }
    evidence_stats_recording = {
        "type": "screen_recording", "path": "evidence/stats.mp4",
        "state": "P02 cycle switch", "trigger": "tap cycle toggle",
        "device": "MI 6 Android 9", "candidate": BUILD, "targets": stats_rec_targets,
    }
    evidence_stats_obs = {
        "type": "runtime_observation", "path": "evidence/stats-obs.json",
        "state": "P02 switch/back", "device": "MI 6 Android 9", "candidate": BUILD,
        "targets": [{"scope": "P02", "observable": stats_obs[0]}],
    }
    evidence_haptic = {
        "type": "haptic_observation", "path": "evidence/haptic.json",
        "state": "P02 press", "device": "MI 6 Android 9", "candidate": BUILD,
        "targets": [{"scope": "P02", "observable": stats_obs[2]}],
    }
    return {
        "schema": "designwise-native-contract/v2",
        "contract_version": "2.0.0",
        "status": "frozen",
        "platform": "android",
        "direction_ref": "direction-approved.md",
        "scope": ["P01", "P02"],
        "metadata": {
            "device_baseline": ["MI 6 1080x1920 Android 9"],
            "target_versions": ["Android 9+ API 28"],
        },
        "references": {"docs": ["handoff/README.md"]},
        "shared_rules": rules,
        "intents": intents,
        "reviews": {
            "sg3_a": {"status": "pass", "evidence": "prototype-notes.md#SG3-A"},
            "sg3_b": {"status": "pass", "evidence": "prototype-notes.md#SG3-B"},
        },
        "implementation": {
            "candidate": BUILD,
            "mappings": [
                {"intent_id": "I-HOME",
                 "implementation_location": "res/layout/fragment_home.xml",
                 "code_refs": [
                     {"path": "app/src/main/res/layout/fragment_home.xml",
                      "anchor": "HomeRoot"}],
                 "change_type": "new",
                 "changed_scopes": ["layout", "component"],
                 "mechanism": "按设计重建首页结构与读数组件",
                 "preservation": "preserved"},
                {"intent_id": "I-STATS",
                 "implementation_location": "res/layout/fragment_stats.xml",
                 "code_refs": [
                     {"path": "app/src/main/res/layout/fragment_stats.xml",
                      "anchor": "StatsRoot"}],
                 "change_type": "new",
                 "changed_scopes": ["layout", "component", "interaction", "haptic"],
                 "mechanism": "重建周期切换与统计结构并接入真实数据",
                 "preservation": "preserved"},
            ],
            "deviations": [],
        },
        "acceptance": {
            "records": [
                {"id": "A-HOME", "intent_id": "I-HOME",
                 "dimensions": ["Visual Craft", "Component Craft", "Accessibility",
                                "Device Adaptation", "Native Feel", "Interaction Craft",
                                "Motion Craft"],
                 "design_spec_defined": "defined",
                 "html_prototype_verified": "verified",
                 "native_implementation_completed": "done",
                 "device_verified": "verified",
                 "result": "PASS",
                 "evidence": [evidence_static, evidence_recording, evidence_obs]},
                {"id": "A-STATS", "intent_id": "I-STATS",
                 "dimensions": ["Motion Craft"],
                 "design_spec_defined": "defined",
                 "html_prototype_verified": "verified",
                 "native_implementation_completed": "done",
                 "device_verified": "verified",
                 "result": "PASS",
                 "evidence": [evidence_stats_static, evidence_stats_recording,
                              evidence_stats_obs, evidence_haptic]},
            ],
            "dimension_na": {},
        },
    }


class NativeContractTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dw-native-")
        self.task = Path(self.tmp.name) / "task"
        self.task.mkdir()
        ev = self.task / "evidence"
        ev.mkdir()
        (ev / "home.png").write_bytes(make_png((0x20, 0x40, 0x80, 0xFF)))
        (ev / "stats.png").write_bytes(make_png((0x90, 0x30, 0x20, 0xFF)))
        (ev / "home.mp4").write_bytes(make_mp4())
        (ev / "stats.mp4").write_bytes(make_mp4())
        (ev / "home-obs.json").write_text(json.dumps({
            "schema": "designwise-runtime-observation/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "scenario": "P01 default 1.0x", "target_scope": "P01",
            "observable": "默认态可见核心读数",
            "operation": {"type": "launch", "target": "P01.home"},
            "expected": "P01 default: visible; not clipped",
            "observed": "P01 default screen: visible; not clipped",
            "before": {"P01.screen": "P01 launcher"},
            "after": {"P01.screen": "P01 default", "P01.reading": "visible",
                      "P01.font_1.6": "not clipped"},
            "assertions": [
                {"target": "P01.reading", "expected": "visible", "observed": "visible", "passed": True},
                {"target": "P01.font_1.6", "expected": "not clipped",
                 "observed": "not clipped", "passed": True},
            ],
            "allPass": True,
        }, ensure_ascii=False), encoding="utf-8")
        (ev / "stats-obs.json").write_text(json.dumps({
            "schema": "designwise-runtime-observation/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "scenario": "P02 cycle switch", "target_scope": "P02",
            "observable": "点击周期后指标与趋势同步变化",
            "operation": {"type": "tap", "target": "P02.cycle_toggle", "value": "30d"},
            "expected": "P02 30d metric 42 updated",
            "observed": "P02 30d metric 42 updated",
            "before": {"P02.period": "7d", "P02.metric": 10},
            "after": {"P02.period": "30d", "P02.metric": 42, "P02.trend": "updated",
                      "P02.back_state": "30d"},
            "assertions": [
                {"target": "P02.metric", "expected": 42, "observed": 42, "passed": True},
                {"target": "P02.trend", "expected": "updated", "observed": "updated", "passed": True},
                {"target": "P02.back_state", "expected": "30d", "observed": "30d", "passed": True},
            ],
            "allPass": True,
        }, ensure_ascii=False), encoding="utf-8")
        (ev / "haptic.json").write_text(json.dumps({
            "schema": "designwise-haptic-observation/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "scenario": "P02 cycle switch press", "target_scope": "P02",
            "observable": "按压周期切换触发轻触反馈且尊重系统设置",
            "trigger": "切换周期并成功刷新数据",
            "expected": "轻触反馈一次",
            "observed": {"perceived": True, "method": "真机手持感知轻触确认",
                         "system_setting": "on"},
            "passed": True,
        }, ensure_ascii=False), encoding="utf-8")
        # 真实工程现场 + 提交基线：源码文件在基线后新增，供 Intent-to-Code 交叉核验。
        self.project = Path(self.tmp.name) / "project"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"],
                       cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.name", "test"], cwd=self.project, check=True)
        (self.project / "README.md").write_text("baseline\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.project, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "baseline"], cwd=self.project, check=True)
        self.base_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.project, check=True,
            capture_output=True, text=True).stdout.strip()
        layout = self.project / "app" / "src" / "main" / "res" / "layout"
        layout.mkdir(parents=True)
        (layout / "fragment_home.xml").write_text(
            "<HomeRoot><Reading/></HomeRoot>\n", encoding="utf-8")
        (layout / "fragment_stats.xml").write_text(
            "<StatsRoot><CycleToggle/><Trend/></StatsRoot>\n", encoding="utf-8")
        (self.task / "handoff" / "baselines" / "motion").mkdir(parents=True)
        (self.task / "handoff" / "baselines" / "motion" / "stats-switch.md").write_text(
            "# P02 周期切换动效参考\n", encoding="utf-8")
        (self.task / "coverage.json").write_text(
            json.dumps({"schema": "designwise-coverage/v1", "conclusion": "partial",
                        "build": {"id": BUILD}, "items": [{"id": "P01"}, {"id": "P02"}]}),
            encoding="utf-8")
        self.contract = base_contract()
        self.contract["implementation"]["project_root"] = "../project"
        self.contract["implementation"]["baseline_ref"] = self.base_commit
        # A-STATS 的 dimensions 允许包含未知维度？这里修正为合法七维之一
        self.contract["acceptance"]["records"][1]["dimensions"] = ["Motion Craft"]

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, stage=6, mutate=None, contract=None):
        data = copy.deepcopy(contract if contract is not None else self.contract)
        if mutate:
            mutate(data)
        self.write_contract(data)
        rep = Report()
        nc.check_native_contract(ROOT, self.task, stage, rep)
        return rep

    def write_contract(self, data):
        path = self.task / "handoff" / "native-contract.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _commit_project_files(self, files: dict[str, str]) -> str:
        for rel, content in files.items():
            fp = self.project / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.project, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=self.project, check=True)
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.project, check=True,
            capture_output=True, text=True).stdout.strip()

    def _commit_all_current_project(self) -> str:
        subprocess.run(["git", "add", "-A"], cwd=self.project, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=self.project, check=True)
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.project, check=True,
            capture_output=True, text=True).stdout.strip()

    def assertCode(self, rep, code):
        self.assertIn(code, rep.codes(), rep.errors)

    # --- base ---
    def test_01_valid_contract_passes_all_stages(self):
        for stage in (4, 5, 6):
            with self.subTest(stage=stage):
                rep = self.run_check(stage)
                self.assertEqual(rep.errors, [], rep.errors)

    def test_02_missing_contract_blocks_stage4_plus(self):
        rep = Report()
        nc.check_native_contract(ROOT, self.task, 4, rep)
        self.assertIn("native-contract-missing", rep.codes())
        rep0 = Report()
        nc.check_native_contract(ROOT, self.task, 3, rep0)
        self.assertEqual(rep0.errors, [])

    def test_03_schema_and_field_invalid(self):
        rep = self.run_check(4, lambda d: d.update({"schema": "wrong"}))
        self.assertCode(rep, "native-contract-schema")
        rep = self.run_check(4, lambda d: d.pop("direction_ref"))
        self.assertCode(rep, "native-contract-field-missing")

    def test_04_na_requires_specific_reason(self):
        def bad(d):
            d["shared_rules"]["haptic_spec"] = {
                "status": "not_applicable", "reason": "不适用"}
        rep = self.run_check(4, bad)
        self.assertCode(rep, "native-contract-na-reason-missing")
        def bad2(d):
            d["intents"][0]["na"]["haptic_spec"] = "无"
        rep = self.run_check(4, bad2)
        self.assertCode(rep, "native-contract-na-reason-missing")

    def test_05_stage4_requires_all_domains(self):
        def remove_domains(d):
            d["shared_rules"].pop("haptic_spec")
            for intent in d["intents"]:
                intent["coverage_domains"] = [
                    x for x in intent["coverage_domains"] if x != "haptic_spec"]
        rep3 = self.run_check(3, remove_domains)
        self.assertEqual(rep3.errors, [])
        rep4 = self.run_check(4, remove_domains)
        self.assertCode(rep4, "native-contract-domain-missing")

    def test_06_rule_refs_invalid(self):
        def bad(d):
            d["intents"][0]["rule_refs"] = ["shared_rules.nope"]
        rep = self.run_check(4, bad)
        self.assertCode(rep, "native-contract-ref-invalid")
        def bad2(d):
            d["intents"][0]["rule_refs"] = ["intent:I-NO"]
        rep = self.run_check(4, bad2)
        self.assertCode(rep, "native-contract-ref-invalid")

    def test_07_motion_demo_decision_is_explicit(self):
        rep = self.run_check(4, lambda d: d["intents"][0].pop("requires_motion_demo"))
        self.assertCode(rep, "native-contract-intent-field")
        # true 时 SG4 草稿只声明义务不阻断；SG5 冻结前缺 baselines/motion 才阻断
        import shutil
        shutil.rmtree(self.task / "handoff" / "baselines" / "motion")
        true_demo = lambda d: d["intents"][0].update({"requires_motion_demo": True})
        rep = self.run_check(4, true_demo)
        self.assertNotIn("native-contract-motion-demo-missing", rep.codes())
        rep5 = self.run_check(5, true_demo)
        self.assertCode(rep5, "native-contract-motion-demo-missing")
        # 空文件不算物化演示基线
        mdir = self.task / "handoff" / "baselines" / "motion"
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / "empty.md").write_text("", encoding="utf-8")
        rep5 = self.run_check(5, true_demo)
        self.assertCode(rep5, "native-contract-motion-demo-missing")
        # 冲突：motion_spec N/A 但 requires_motion_demo true
        def conflict(d):
            d["intents"][0]["requires_motion_demo"] = True
            d["shared_rules"]["motion_spec"] = {
                "status": "not_applicable", "reason": "该页面无转场需求"}
        rep = self.run_check(4, conflict)
        self.assertCode(rep, "native-contract-motion-demo-conflict")

    # --- SG5 两视角 ---
    def test_08_sg5_a_and_b_are_separate(self):
        rep = self.run_check(5, lambda d: d["reviews"].pop("sg3_b"))
        self.assertCode(rep, "native-contract-sg3-missing")
        # A pass 不能替代 B；SG5 必须 B pass（字段名兼容 sg3_a/sg3_b）
        def b_fail(d):
            d["reviews"]["sg3_b"]["status"] = "partial"
        rep = self.run_check(4, b_fail)
        self.assertNotIn("native-contract-sg3-b-not-pass", rep.codes())
        rep5 = self.run_check(5, b_fail)
        self.assertCode(rep5, "native-contract-sg3-b-not-pass")

    def test_09_sg5_freeze_required(self):
        rep = self.run_check(4, lambda d: d.update({"status": "reviewed"}))
        self.assertNotIn("native-contract-freeze-required", rep.codes())
        rep5 = self.run_check(5, lambda d: d.update({"status": "reviewed"}))
        self.assertCode(rep5, "native-contract-freeze-required")

    # --- SG5 mapping ---
    def test_10_core_mapping_required(self):
        rep = self.run_check(5, lambda d: d["implementation"]["mappings"].pop(1))
        self.assertCode(rep, "native-contract-mapping-missing")

    def test_11_token_only_and_scope_required_for_structure(self):
        def token_only(d):
            d["implementation"]["mappings"][0]["changed_scopes"] = ["token", "color", "radius"]
        rep = self.run_check(5, token_only)
        self.assertCode(rep, "native-contract-token-only-change")
        self.assertCode(rep, "native-contract-required-change-scope-missing")
        def copy_only(d):
            d["implementation"]["mappings"][0]["changed_scopes"] = ["copy", "font"]
        rep = self.run_check(5, copy_only)
        self.assertCode(rep, "native-contract-required-change-scope-missing")

    def test_12_reused_requires_justification(self):
        def reused(d):
            d["implementation"]["mappings"][0]["change_type"] = "reused"
        rep = self.run_check(5, reused)
        self.assertCode(rep, "native-contract-reuse-justification-missing")
        def reused_ok(d):
            d["implementation"]["mappings"][0]["change_type"] = "reused"
            d["implementation"]["mappings"][0]["reuse_justification"] = (
                "平台列表惯例可读性更好，布局结构已按 Intent 重排")
        rep = self.run_check(5, reused_ok)
        self.assertNotIn("native-contract-reuse-justification-missing", rep.codes())

    def test_13_mapping_preservation_and_deviation_links(self):
        def not_preserved(d):
            d["implementation"]["mappings"][0]["preservation"] = "not_preserved"
        rep = self.run_check(5, not_preserved)
        self.assertCode(rep, "native-contract-intent-not-preserved")
        def adapted_missing(d):
            d["implementation"]["mappings"][0]["preservation"] = "adapted_with_deviation"
        rep = self.run_check(5, adapted_missing)
        self.assertCode(rep, "native-contract-mapping-field")
        def adapted_bad_ref(d):
            mp = d["implementation"]["mappings"][0]
            mp["preservation"] = "adapted_with_deviation"
            mp["deviation_ids"] = ["D-NO"]
        rep = self.run_check(5, adapted_bad_ref)
        self.assertCode(rep, "native-contract-ref-invalid")

    def test_14_deviation_dispositions(self):
        base = {"id": "D1", "intent_id": "I-HOME", "description": "系统返回键优先行为",
                "reason": "平台返回习惯要求先回到首页", "disposition": "allowed_variation"}
        def add(d, **kw):
            base2 = dict(base)
            base2.update(kw)
            d["implementation"]["deviations"].append(base2)
        rep = self.run_check(5, lambda d: add(d))
        self.assertCode(rep, "native-contract-deviation-invalid")
        rep = self.run_check(5, lambda d: add(d, justification="Android 返回惯例"))
        self.assertNotIn("native-contract-deviation-invalid", rep.codes())
        rep = self.run_check(6, lambda d: add(d, disposition="defect", status="open"))
        self.assertCode(rep, "native-contract-open-deviation")
        rep = self.run_check(6, lambda d: add(d, disposition="defect", status="resolved"))
        self.assertCode(rep, "native-contract-deviation-invalid")
        rep = self.run_check(6, lambda d: add(d, disposition="defect", status="resolved",
                                             resolution="修复并复验"))
        self.assertNotIn("native-contract-deviation-invalid", rep.codes())

    # --- SG6 acceptance ---
    def test_15_each_intent_and_dimensions_must_be_recorded(self):
        rep = self.run_check(6, lambda d: d["acceptance"]["records"].pop())
        self.assertCode(rep, "native-contract-acceptance-missing")
        def only_visual(d):
            d["acceptance"]["records"][0]["dimensions"] = ["Visual Craft"]
            d["acceptance"]["records"][1]["dimensions"] = ["Visual Craft"]
        rep = self.run_check(6, only_visual)
        self.assertCode(rep, "native-contract-dimension-missing")
        # dimension_na 也需具体理由
        def dim_na(d):
            only_visual(d)
            d["acceptance"]["dimension_na"] = {
                dim: "N/A" for dim in nc.DIMENSIONS if dim != "Visual Craft"}
        rep = self.run_check(6, dim_na)
        self.assertCode(rep, "native-contract-na-reason-missing")

    def test_16_device_verified_fail_is_legal(self):
        def fail(d):
            rec = d["acceptance"]["records"][0]
            rec.update({"result": "FAIL", "reason": "真机截图显示读数被系统栏遮挡",
                        "runtime_observation": True})
        rep = self.run_check(6, fail)
        self.assertNotIn("native-contract-result-inconsistent", rep.codes())
        self.assertNotIn("native-contract-evidence-missing", rep.codes())
        def fail_no_evidence(d):
            rec = d["acceptance"]["records"][0]
            rec.update({"result": "FAIL", "reason": "发现缺陷", "evidence": []})
        rep = self.run_check(6, fail_no_evidence)
        self.assertCode(rep, "native-contract-evidence-missing")

    def test_17_pass_requires_device_and_native_and_evidence(self):
        def no_device(d):
            d["acceptance"]["records"][0]["device_verified"] = "not_verified"
        rep = self.run_check(6, no_device)
        self.assertCode(rep, "native-contract-result-inconsistent")
        def no_evidence(d):
            d["acceptance"]["records"][0]["evidence"] = []
        rep = self.run_check(6, no_evidence)
        self.assertCode(rep, "native-contract-evidence-missing")
        def no_native(d):
            d["acceptance"]["records"][0]["native_implementation_completed"] = "partial"
        rep = self.run_check(6, no_native)
        self.assertCode(rep, "native-contract-result-inconsistent")

    def test_18_not_tested_and_not_verified_need_reason(self):
        def nt(d):
            rec = d["acceptance"]["records"][0]
            rec.update({"result": "NOT_TESTED", "device_verified": "not_tested",
                        "native_implementation_completed": "done"})
        rep = self.run_check(6, nt)
        self.assertCode(rep, "native-contract-acceptance-field")
        def nt_ok(d):
            nt(d)
            d["acceptance"]["records"][0]["reason"] = "当前无真机，待 MI 6 在线补测"
        rep = self.run_check(6, nt_ok)
        self.assertNotIn("native-contract-acceptance-field", rep.codes())

    def test_19_html_and_static_evidence_rejected(self):
        def html(d):
            ev = d["acceptance"]["records"][0]["evidence"][0]
            ev["type"] = "html_screenshot"
            ev["path"] = "prototype/shot.png"
        rep = self.run_check(6, html)
        self.assertCode(rep, "native-contract-html-not-native-evidence")
        def req_html(d):
            d["intents"][0]["evidence_requirements"] = [
                {"claim": "HTML 截图", "required_types": ["html_screenshot"]}]
        rep = self.run_check(4, req_html)
        self.assertCode(rep, "native-contract-html-not-native-evidence")

    def test_20_motion_haptic_interaction_need_right_evidence_types(self):
        # 只给静态截图，Motion Craft 维 PASS 不成立
        def static_only(d):
            for rec in d["acceptance"]["records"]:
                rec["evidence"] = [copy.deepcopy(rec["evidence"][0])]
        rep = self.run_check(6, static_only)
        self.assertCode(rep, "native-contract-required-evidence-missing")
        # 去掉 haptic_observation，haptic_spec 覆盖域与 haptic evidence 要求阻断
        def no_haptic(d):
            rec = d["acceptance"]["records"][1]
            rec["evidence"] = [e for e in rec["evidence"] if e["type"] != "haptic_observation"]
        rep = self.run_check(6, no_haptic)
        self.assertCode(rep, "native-contract-required-evidence-missing")
        # 视觉/组件/无障碍/适配维度不能只靠 runtime_observation 证明
        def visual_obs_only(d):
            rec = d["acceptance"]["records"][0]
            rec["dimensions"] = ["Visual Craft"]
            rec["evidence_requirements"] = []
            d["intents"][0]["evidence_requirements"] = [
                {"claim": "运行观察", "required_types": ["runtime_observation"]}]
            rec["evidence"] = [copy.deepcopy(rec["evidence"][2])]
        rep = self.run_check(6, visual_obs_only)
        self.assertCode(rep, "native-contract-required-evidence-missing")

    def test_21_runtime_observation_must_be_successful(self):
        def bad_obs(d):
            (self.task / "evidence" / "home-obs.json").write_text(
                json.dumps({"allPass": False}), encoding="utf-8")
        rep = self.run_check(6, bad_obs)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")

    def test_22_evidence_candidate_and_file_binding(self):
        def wrong_candidate(d):
            d["acceptance"]["records"][0]["evidence"][0]["candidate"] = "apk:sha256:" + "0" * 64
        rep = self.run_check(6, wrong_candidate)
        self.assertCode(rep, "native-contract-evidence-candidate-mismatch")
        def missing_file(d):
            d["acceptance"]["records"][0]["evidence"][0]["path"] = "evidence/nope.png"
        rep = self.run_check(6, missing_file)
        self.assertCode(rep, "native-contract-evidence-missing")
        def escape(d):
            d["acceptance"]["records"][0]["evidence"][0]["path"] = "../../etc/passwd"
        rep = self.run_check(6, escape)
        self.assertCode(rep, "native-contract-evidence-missing")
        def wrong_impl_candidate(d):
            d["implementation"]["candidate"] = "apk:sha256:" + "1" * 64
        rep = self.run_check(6, wrong_impl_candidate)
        self.assertCode(rep, "native-contract-evidence-candidate-mismatch")
        def empty_state(d):
            d["acceptance"]["records"][0]["evidence"][0]["state"] = ""
        rep = self.run_check(6, empty_state)
        self.assertCode(rep, "native-contract-evidence-invalid")

    def test_22b_sg5_impl_candidate_bound_and_sg6_keeps_final_binding(self):
        """SG5 起 implementation.candidate 必须非空且等于 coverage.build.id；
        SG6 换构建后旧实现/验收证据仍被拒绝。"""
        def empty_impl(d):
            d["implementation"]["candidate"] = ""

        for stage in (5, 6):
            with self.subTest(case="empty", stage=stage):
                rep = self.run_check(stage, empty_impl)
                self.assertCode(rep, "native-contract-field-missing")
        for stage in (5, 6):
            with self.subTest(case="mismatch", stage=stage):
                rep = self.run_check(stage, lambda d: d["implementation"].update(
                    {"candidate": "apk:sha256:" + "2" * 64}))
                self.assertCode(rep, "native-contract-evidence-candidate-mismatch")
        # SG6 换最终构建（coverage.build.id 变化）时旧 acceptance 证据候选不匹配仍阻断
        cov = self.task / "coverage.json"
        c = json.loads(cov.read_text(encoding="utf-8"))
        c["build"]["id"] = "apk:sha256:" + "3" * 64
        cov.write_text(json.dumps(c), encoding="utf-8")
        def new_build(d):
            d["implementation"]["candidate"] = c["build"]["id"]
        rep = self.run_check(6, new_build)
        self.assertCode(rep, "native-contract-evidence-candidate-mismatch")

    def test_23_coverage_pass_cannot_override_core_fail(self):
        def fail_but_pass(d):
            rec = d["acceptance"]["records"][0]
            rec.update({"result": "FAIL", "reason": "真机发现缺陷"})
            d["implementation"]["candidate"] = BUILD
        cov = self.task / "coverage.json"
        c = json.loads(cov.read_text(encoding="utf-8"))
        c["conclusion"] = "pass"
        cov.write_text(json.dumps(c), encoding="utf-8")
        rep = self.run_check(6, fail_but_pass)
        self.assertCode(rep, "native-contract-conclusion-unsupported")

    def test_24_still_historical_regression_unchanged_pages_not_complete(self):
        """回归：STILL 的 stats/profile 0 改动不能仅靠换色/token 记为设计完成。"""
        def still_like(d):
            d["implementation"]["mappings"][1] = {
                "intent_id": "I-STATS",
                "implementation_location": ["values/ds_colors.xml", "res/layout/fragment_stats.xml"],
                "change_type": "reused",
                "reuse_justification": "旧布局可继续使用",
                "changed_scopes": ["color", "token", "radius"],
                "mechanism": "将旧 Night Atlas 名称映射到 STILL 色板",
                "preservation": "preserved",
            }
        rep = self.run_check(6, still_like)
        self.assertCode(rep, "native-contract-token-only-change")
        self.assertCode(rep, "native-contract-required-change-scope-missing")
        # 遗漏或伪造未实测：真实旧证据无 screen_recording/haptic 等原生动态证据
        def still_missing_evidence(d):
            rec = d["acceptance"]["records"][1]
            rec["result"] = "NOT_VERIFIED"
            rec["device_verified"] = "not_verified"
            rec["reason"] = "仅有静态截图，无转场与触感验证"
            rec["evidence"] = [rec["evidence"][0]]
        rep = self.run_check(6, still_missing_evidence)
        self.assertNotIn("native-contract-result-inconsistent", rep.codes())

    # --- 4.2 P1-7 / P1-8 可选策略与动态行为证据 ---
    def _valid_motion_policy(self):
        return {
            "id": "M-STATS-SWITCH",
            "purpose": "周期切换后明确反馈当前选择，避免数据跳变误读",
            "trigger": "点击统计周期分段控件",
            "from_state": "旧周期选中，旧周期指标与趋势可见",
            "to_state": "新周期选中，指标/趋势/概览同步刷新",
            "timing": {
                "mode": "platform_default",
                "reason": "使用 Android 标准选择控件节奏，品牌无自定义动效需求",
            },
            "interrupt": "连续快速切换只保留最后一次有效选择，不排队叠加动画",
            "lifecycle": "切后台再回前台直接落到当前真实周期，不补播旧转场",
            "reduced_motion": "系统开启减少动态时立即更新选中与数值，不做位移缩放",
            "platform_default_applicability": "平台默认选择反馈适用，不另造品牌动效",
            "verification": "最终候选真机 screen_recording 关键帧与 runtime_observation",
        }

    def _valid_haptic_policy(self):
        return {
            "id": "H-STATS-SELECT",
            "trigger": "切换周期并成功刷新数据",
            "kind": "selection",
            "respects_system_setting": True,
            "no_hardware_behavior": "无触觉硬件或系统触感关闭时只保留视觉与无障碍播报，不持续震动",
            "verification": "真机开启/关闭系统触感各观察一次并记录 haptic_observation",
        }

    def test_27_platform_default_and_valid_policies_are_not_misjudged(self):
        def add_valid(d):
            d["shared_rules"]["motion_spec"] = {
                "P01": "平台默认转场",
                "policies": [self._valid_motion_policy()],
            }
            d["shared_rules"]["haptic_spec"] = {
                "P02": "选择确认轻触，其余保持安静",
                "policies": [self._valid_haptic_policy()],
            }
        rep = self.run_check(6, add_valid)
        self.assertEqual(rep.errors, [], rep.errors)

    def test_28_plain_legacy_policies_omitted_still_valid(self):
        # 不逐动作建档时应能省略 policies，不退化成强制逐动作 JSON。
        rep = self.run_check(4)
        self.assertEqual(rep.errors, [], rep.errors)
        self.assertNotIn("policies", self.contract["shared_rules"]["motion_spec"])

    def test_29_motion_policy_missing_fields_or_duplicate_rejected(self):
        def bad_custom(d):
            p = self._valid_motion_policy()
            p["timing"] = {"mode": "custom"}
            d["shared_rules"]["motion_spec"] = {"P01": "x", "policies": [p]}
        rep = self.run_check(4, bad_custom)
        self.assertCode(rep, "native-contract-motion-policy-field")

        def bad_default_reason(d):
            p = self._valid_motion_policy()
            p["timing"] = {"mode": "platform_default", "reason": ""}
            d["shared_rules"]["motion_spec"] = {"P01": "x", "policies": [p]}
        rep = self.run_check(4, bad_default_reason)
        self.assertCode(rep, "native-contract-motion-policy-field")

        def duplicate(d):
            p1 = self._valid_motion_policy()
            p2 = self._valid_motion_policy()
            d["shared_rules"]["motion_spec"] = {"P01": "x", "policies": [p1, p2]}
        rep = self.run_check(4, duplicate)
        self.assertCode(rep, "native-contract-motion-policy-duplicate")

        def empty(d):
            d["shared_rules"]["motion_spec"] = {"P01": "x", "policies": []}
        rep = self.run_check(4, empty)
        self.assertCode(rep, "native-contract-motion-policy-invalid")

    def test_30_haptic_policy_respect_and_hardware_fallback_required(self):
        def bad_respect(d):
            p = self._valid_haptic_policy()
            p["respects_system_setting"] = False
            d["shared_rules"]["haptic_spec"] = {"P02": "x", "policies": [p]}
        rep = self.run_check(4, bad_respect)
        self.assertCode(rep, "native-contract-haptic-policy-field")

        def no_fallback(d):
            p = self._valid_haptic_policy()
            p["no_hardware_behavior"] = ""
            d["shared_rules"]["haptic_spec"] = {"P02": "x", "policies": [p]}
        rep = self.run_check(4, no_fallback)
        self.assertCode(rep, "native-contract-haptic-policy-field")

        def bad_kind(d):
            p = self._valid_haptic_policy()
            p["kind"] = "vibrate_everything"
            d["shared_rules"]["haptic_spec"] = {"P02": "x", "policies": [p]}
        rep = self.run_check(4, bad_kind)
        self.assertCode(rep, "native-contract-haptic-policy-field")

    def test_31_policies_are_also_checked_in_intent_overrides(self):
        def bad_override(d):
            p = self._valid_haptic_policy()
            p["respects_system_setting"] = False
            d["intents"][1]["overrides"] = {
                "haptic_spec": {"P02": "override", "policies": [p]}
            }
        rep = self.run_check(4, bad_override)
        self.assertCode(rep, "native-contract-haptic-policy-field")

    def test_32_behavior_pass_rejects_static_only_evidence(self):
        def static_only(d):
            intent = d["intents"][1]
            intent["evidence_requirements"] = []
            rec = d["acceptance"]["records"][1]
            rec["dimensions"] = ["Visual Craft"]
            rec["evidence"] = [{
                "type": "device_screenshot", "path": "evidence/home.png",
                "state": "P02 selected", "device": "MI 6 Android 9", "candidate": BUILD,
            }]
        rep = self.run_check(6, static_only)
        self.assertCode(rep, "native-contract-required-evidence-missing")
        self.assertTrue(any("动态原生证据" in e["message"] for e in rep.errors), rep.errors)

    def test_33_behavior_pass_accepts_real_dynamic_evidence(self):
        back_obs = {
            "schema": "designwise-runtime-observation/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "scenario": "P02 back and reenter retains period", "target_scope": "P02",
            "observable": "返回首页后重新进入仍保留周期",
            "operation": {"type": "back", "target": "P02.system_back"},
            "expected": "P02 返回后重新进入仍保留 30d 周期",
            "observed": "P02 重新进入统计页仍为 30d 周期（P01 返回路径）",
            "before": {"P02.page": "P02", "P02.period": "30d"},
            "after": {"P02.page": "P02",
                      "P02.period": "30d", "P02.reentered": "30d"},
            "assertions": [
                {"target": "P02.period_retained", "expected": "30d",
                 "observed": "30d", "passed": True},
            ],
            "allPass": True,
        }
        (self.task / "evidence" / "stats-back-obs.json").write_text(
            json.dumps(back_obs, ensure_ascii=False), encoding="utf-8")

        def dynamic(d):
            intent = d["intents"][1]
            intent["evidence_requirements"] = [
                {"claim": "周期切换真实生效", "required_types": ["runtime_observation"],
                 "targets": [
                     {"scope": "P02", "observable": "点击周期后指标与趋势同步变化"},
                     {"scope": "P02", "observable": "返回首页后重新进入仍保留周期"},
                 ]},
            ]
            rec = d["acceptance"]["records"][1]
            rec["dimensions"] = ["Visual Craft"]
            # 截图证明视觉帧，两个运行观察分别证明切换与返回保留，触觉观察证明按压；
            # 不依赖录屏也能满足动态证据门，但每个冻结目标都要有自己的动态证据。
            rec["evidence"] = [ev for ev in rec["evidence"]
                               if ev["type"] in ("device_screenshot", "runtime_observation",
                                                 "haptic_observation")]
            rec["evidence"].append({
                "type": "runtime_observation",
                "path": "evidence/stats-back-obs.json",
                "state": "P02 back reenter", "device": "MI 6 Android 9",
                "candidate": BUILD,
                "targets": [{"scope": "P02", "observable": "返回首页后重新进入仍保留周期"}],
            })
        rep = self.run_check(6, dynamic)
        self.assertEqual(rep.errors, [], rep.errors)

    @unittest.skipUnless(
        bool(STILL_HISTORY_DIR) and Path(STILL_HISTORY_DIR).is_dir(),
        "未设置 DESIGNWISE_STILL_HISTORY 或目录不存在；仅跑合成回归夹具，设置后可只读回归真实 STILL 历史材料",
    )
    def test_26_real_still_history_is_not_native_complete(self):
        """只读回归真实 STILL 历史材料：没有 Native Contract 时不能被视为原生设计完成。"""
        task = Path(STILL_HISTORY_DIR)
        self.assertFalse((task / "handoff" / "native-contract.json").exists())
        cov = json.loads((task / "coverage.json").read_text(encoding="utf-8"))
        self.assertEqual(cov.get("build", {}).get("id"),
                         "apk:sha256:7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7")
        self.assertEqual(cov.get("conclusion"), "partial")
        rep = Report()
        nc.check_native_contract(ROOT, task, 6, rep)
        self.assertIn("native-contract-missing", rep.codes())


    # --- V7 F15/F16: SG5 原生目标统一选择与代表范围 ---
    def test_27_sg5_native_review_targets_canonical_selection(self):
        """统一选目标：显式代表集纳入页面/弹层/状态；纯 HTML 代表不能替代；仅状态不能空过。"""
        items = [
            {"id": "P1", "kind": "page", "prototype": "deferred-native", "native": "done"},
            {"id": "X6", "kind": "overlay", "prototype": "deferred-native", "native": "done"},
            {"id": "P2", "kind": "page", "prototype": "rendered", "native": "not-applicable"},
        ]
        res = nc.sg5_native_review_targets({
            "items": items,
            "design_validation": {"representative": ["P1", "X6"]},
        })
        self.assertEqual(res["applicable"], ["P1", "X6"])
        self.assertEqual(res["targets"], ["P1", "X6"])
        self.assertEqual(res["problem"], "")

        mixed_html_only = nc.sg5_native_review_targets({
            "items": items,
            "design_validation": {"representative": ["P2"]},
        })
        self.assertEqual(mixed_html_only["targets"], [])
        self.assertIn("纯 HTML 代表项不能替代原生代表目标",
                      mixed_html_only["problem"])
        self.assertIn("X6", mixed_html_only["problem"])

        only_state = nc.sg5_native_review_targets({
            "items": [{"id": "X6", "kind": "state", "prototype": "rendered",
                       "native": "done"}],
        })
        self.assertEqual(only_state["targets"], ["X6"])
        self.assertEqual(only_state["problem"], "")

        fallback_pages = nc.sg5_native_review_targets({"items": items})
        self.assertEqual(fallback_pages["targets"], ["P1"])
        pure_expr = nc.sg5_native_review_targets({
            "items": [{"id": "P1", "kind": "page", "prototype": "rendered",
                       "native": "not-applicable"}],
        })
        self.assertEqual(pure_expr["applicable"], [])
        self.assertEqual(pure_expr["targets"], [])
        self.assertEqual(pure_expr["problem"], "")

    def test_28_sg5_mapping_target_matches_coverage_targets_and_sg6_keeps_all(self):
        """SG5 契约映射/源码核验只要求当前代表目标对应核心 Intent；SG6 仍要求全部核心 Intent。"""
        cov = {
            "schema": "designwise-coverage/v1", "scope": "multi-page",
            "build": {"id": BUILD}, "conclusion": "partial",
            "items": [
                {"id": "P01", "kind": "page", "prototype": "deferred-native",
                 "native": "done"},
                {"id": "P02", "kind": "page", "prototype": "rendered",
                 "native": "not-applicable"},
            ],
            "design_validation": {
                "medium": "mixed", "core": ["P01"], "representative": ["P01"],
                "evidence": [{"item": "P01", "kind": "native",
                              "path": "evidence/home-obs.json", "build": BUILD}],
            },
        }
        (self.task / "coverage.json").write_text(
            json.dumps(cov, ensure_ascii=False), encoding="utf-8")

        def drop_stats_mapping(d):
            d["implementation"]["mappings"] = [
                mp for mp in d["implementation"]["mappings"]
                if mp["intent_id"] != "I-STATS"
            ]

        rep5 = self.run_check(5, drop_stats_mapping)
        self.assertNotIn("native-contract-mapping-missing", rep5.codes(), rep5)
        rep6 = self.run_check(6, drop_stats_mapping)
        self.assertIn("native-contract-mapping-missing", rep6.codes(), rep6)

    # --- 5.0 P0-2/P0-3/P0-4 正反例 ---
    def test_34_engineering_crosscheck_source_facts(self):
        # 基线已含两个页面与 colors；之后只改 colors 资源却声明结构重建 -> 皮肤资源拒绝
        baseline = self._commit_project_files({
            "app/src/main/res/layout/fragment_home.xml": "<HomeRoot><Reading/></HomeRoot>\n",
            "app/src/main/res/layout/fragment_stats.xml": "<StatsRoot><CycleToggle/></StatsRoot>\n",
            "app/src/main/res/values/colors.xml": "<resources><color name=\"primary\">#111111</color></resources>\n",
        })
        (self.project / "app/src/main/res/values/colors.xml").write_text(
            "<resources><color name=\"primary\">#222222</color></resources>\n", encoding="utf-8")
        def skin_only(d):
            d["implementation"]["baseline_ref"] = baseline
            for mp in d["implementation"]["mappings"]:
                mp["change_type"] = "adjusted"
                mp["code_refs"] = [{"path": "app/src/main/res/values/colors.xml",
                                    "anchor": "primary"}]
                mp["changed_scopes"] = ["layout", "component", "color"]
                mp["changed_scopes"] = list(dict.fromkeys(
                    mp["changed_scopes"] + (["interaction", "haptic"] if mp["intent_id"] == "I-STATS" else [])))
        rep = self.run_check(6, skin_only)
        self.assertCode(rep, "native-contract-skin-only-source-change")
        # 声明 adjusted 但源码文件未变 -> change-not-observed-in-source
        def unchanged(d):
            d["implementation"]["baseline_ref"] = baseline
            d["implementation"]["mappings"][0]["change_type"] = "adjusted"
            d["implementation"]["mappings"][0]["code_refs"] = [
                {"path": "app/src/main/res/layout/fragment_home.xml", "anchor": "HomeRoot"}]
        rep = self.run_check(5, unchanged)
        self.assertCode(rep, "native-contract-change-not-observed-in-source")
        # 声明 new 但基线已有文件 -> change-type-mismatch
        def new_but_exists(d):
            d["implementation"]["baseline_ref"] = baseline
            d["implementation"]["mappings"][0]["code_refs"] = [
                {"path": "app/src/main/res/layout/fragment_home.xml", "anchor": "HomeRoot"}]
        rep = self.run_check(5, new_but_exists)
        self.assertCode(rep, "native-contract-change-type-mismatch")
        # 不存在/无关路径 -> code-ref-missing
        def missing_ref(d):
            d["implementation"]["mappings"][0]["code_refs"] = [
                {"path": "app/src/main/res/layout/does_not_exist.xml", "anchor": "X"}]
        rep = self.run_check(5, missing_ref)
        self.assertCode(rep, "native-contract-code-ref-missing")
        # 缺少工程现场/基线 -> 诚实拒绝，不伪造成功
        def no_site(d):
            d["implementation"].pop("project_root")
        rep = self.run_check(5, no_site)
        self.assertCode(rep, "native-contract-engineering-site-missing")

    def test_35_shared_component_rebuild_and_legit_reuse(self):
        # 页面文件未改，但共享组件真实重建：adjusted 映射指向变化的共享组件 -> 通过
        baseline = self._commit_project_files({
            "app/src/main/res/layout/fragment_home.xml": "<HomeRoot><Reading/></HomeRoot>\n",
            "app/src/main/res/layout/fragment_stats.xml": "<StatsRoot><CycleToggle/></StatsRoot>\n",
            "app/src/main/java/com/example/shared/ReadingCard.kt":
                '@Composable fun ReadingCard() { Text("v1") }\n',
        })
        (self.project / "app/src/main/java/com/example/shared/ReadingCard.kt").write_text(
            '@Composable fun ReadingCard() { Card { Column { Text("v2") } } }\n',
            encoding="utf-8")
        (self.project / "app/src/main/res/layout/fragment_stats.xml").write_text(
            "<StatsRoot><CycleToggleV2/></StatsRoot>\n", encoding="utf-8")
        shared_kt = "app/src/main/java/com/example/shared/ReadingCard.kt"
        def shared(d):
            d["implementation"]["baseline_ref"] = baseline
            d["implementation"]["mappings"][0].update({
                "change_type": "adjusted",
                "implementation_location": [
                    "app/src/main/res/layout/fragment_home.xml", shared_kt],
                "code_refs": [
                    {"path": "app/src/main/res/layout/fragment_home.xml", "anchor": "HomeRoot"},
                    {"path": shared_kt, "symbol": "ReadingCard"},
                ],
            })
            d["implementation"]["mappings"][1].update({
                "change_type": "adjusted",
                "implementation_location": [
                    "app/src/main/res/layout/fragment_stats.xml", shared_kt],
                "code_refs": [
                    {"path": "app/src/main/res/layout/fragment_stats.xml", "anchor": "StatsRoot"},
                    {"path": shared_kt, "symbol": "ReadingCard"},
                ],
            })
        rep = self.run_check(6, shared)
        self.assertEqual(rep.errors, [], rep.errors)

        # 合法 reuse：文件在基线中且未改，需理由，required_change=none
        (self.project / "app/src/main/res/layout/fragment_stats.xml").write_text(
            "<StatsRoot><CycleToggle/></StatsRoot>\n", encoding="utf-8")
        def legit_reuse(d):
            d["implementation"]["baseline_ref"] = baseline
            for intent in d["intents"]:
                intent["required_change"] = "none"
            for idx, mp in enumerate(d["implementation"]["mappings"]):
                layout = ("app/src/main/res/layout/fragment_home.xml"
                          if idx == 0 else "app/src/main/res/layout/fragment_stats.xml")
                anchor = "HomeRoot" if idx == 0 else "StatsRoot"
                mp.update({
                    "change_type": "reused",
                    "reuse_justification": "平台既有结构经评审已满足该意图，保留不修改",
                    "changed_scopes": ["copy"],
                    "code_refs": [{"path": layout, "anchor": anchor}],
                })
        rep = self.run_check(6, legit_reuse)
        self.assertEqual(rep.errors, [], rep.errors)

        # 平台差异有解释：adapted_with_deviation + allowed_variation 允许
        (self.project / "app/src/main/res/layout/fragment_home.xml").write_text(
            "<HomeRoot><ReadingV2/></HomeRoot>\n", encoding="utf-8")
        (self.project / "app/src/main/res/layout/fragment_stats.xml").write_text(
            "<StatsRoot><CycleToggleV2/></StatsRoot>\n", encoding="utf-8")
        def platform_diff(d):
            d["implementation"]["baseline_ref"] = baseline
            d["implementation"]["mappings"][0].update({
                "change_type": "adjusted",
                "preservation": "adapted_with_deviation",
                "deviation_ids": ["D-PLATFORM"],
                "code_refs": [{"path": "app/src/main/res/layout/fragment_home.xml",
                               "anchor": "HomeRoot"}],
            })
            d["implementation"]["mappings"][1].update({
                "change_type": "adjusted",
                "code_refs": [{"path": "app/src/main/res/layout/fragment_stats.xml",
                               "anchor": "StatsRoot"}],
            })
            d["implementation"]["deviations"].append({
                "id": "D-PLATFORM", "intent_id": "I-HOME",
                "description": "首页系统栏避让按 Android EdgeToEdge 惯例处理",
                "reason": "平台安全区行为要求", "disposition": "allowed_variation",
                "justification": "Android 平台规范，不改变核心读数首要层级",
            })
        rep = self.run_check(6, platform_diff)
        self.assertEqual(rep.errors, [], rep.errors)

    def test_36_target_binding_and_observable_coverage(self):
        obs_home = (self.task / "evidence" / "home-obs.json").read_bytes()
        obs_stats = (self.task / "evidence" / "stats-obs.json").read_bytes()
        # 首页 Intent 使用统计页目标/证据 -> target mismatch
        def wrong_scope(d):
            rec = d["acceptance"]["records"][0]
            rec["evidence"][0]["targets"] = [
                {"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}]
        rep = self.run_check(6, wrong_scope)
        self.assertCode(rep, "native-contract-evidence-target-mismatch")
        # 缺少 targets -> target-missing
        def missing_targets(d):
            d["acceptance"]["records"][0]["evidence"][0].pop("targets")
        rep = self.run_check(6, missing_targets)
        self.assertCode(rep, "native-contract-evidence-target-missing")
        # 冻结 observable 未覆盖 -> observable-uncovered
        def uncovered(d):
            rec = d["acceptance"]["records"][0]
            for ev in rec["evidence"]:
                ev["targets"] = [{"scope": "P01", "observable": "默认态可见核心读数"}]
        rep = self.run_check(6, uncovered)
        self.assertCode(rep, "native-contract-observable-uncovered")
        # 外层 candidate 正确但内层 runtime candidate/device 是旧候选/错误设备 -> runtime invalid
        def inner_stale(d):
            path = self.task / "evidence" / "home-obs.json"
            path.write_bytes(obs_home)
            data = json.loads(path.read_text(encoding="utf-8"))
            data["candidate"] = "apk:sha256:" + "9" * 64
            path.write_text(json.dumps(data), encoding="utf-8")
        rep = self.run_check(6, inner_stale)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        def wrong_device(d):
            path = self.task / "evidence" / "home-obs.json"
            path.write_bytes(obs_home)
            data = json.loads(path.read_text(encoding="utf-8"))
            data["device"] = "Pixel 8 Android 14"
            path.write_text(json.dumps(data), encoding="utf-8")
        rep = self.run_check(6, wrong_device)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        # 统计页用首页 runtime 记录（inner target_scope/observable 不匹配） -> invalid
        def stats_uses_home_obs(d):
            (self.task / "evidence" / "home-obs.json").write_bytes(obs_home)
            (self.task / "evidence" / "stats-obs.json").write_bytes(obs_home)
        rep = self.run_check(6, stats_uses_home_obs)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        # 首页证据错误指向统计页 runtime 记录 -> 内部目标绑定拒绝
        def home_uses_stats_evidence(d):
            (self.task / "evidence" / "home-obs.json").write_bytes(obs_home)
            (self.task / "evidence" / "stats-obs.json").write_bytes(obs_stats)
            rec = d["acceptance"]["records"][0]
            for ev in rec["evidence"]:
                if ev["type"] == "runtime_observation":
                    ev["path"] = "evidence/stats-obs.json"
        rep = self.run_check(6, home_uses_stats_evidence)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")

    def test_37_dynamic_media_keyframes_haptic_and_contradictions(self):
        obs_home = (self.task / "evidence" / "home-obs.json").read_bytes()
        obs_stats = (self.task / "evidence" / "stats-obs.json").read_bytes()
        png_home = (self.task / "evidence" / "home.png").read_bytes()
        png_stats = (self.task / "evidence" / "stats.png").read_bytes()
        mp4_home = (self.task / "evidence" / "home.mp4").read_bytes()
        haptic_bytes = (self.task / "evidence" / "haptic.json").read_bytes()
        def reset():
            (self.task / "evidence" / "home-obs.json").write_bytes(obs_home)
            (self.task / "evidence" / "stats-obs.json").write_bytes(obs_stats)
            (self.task / "evidence" / "home.png").write_bytes(png_home)
            (self.task / "evidence" / "stats.png").write_bytes(png_stats)
            (self.task / "evidence" / "home.mp4").write_bytes(mp4_home)
            (self.task / "evidence" / "haptic.json").write_bytes(haptic_bytes)
        # 只给 allPass=true 的空 runtime JSON -> 拒绝
        def empty_success(d):
            (self.task / "evidence" / "home-obs.json").write_text(
                json.dumps({"allPass": True}), encoding="utf-8")
        rep = self.run_check(6, empty_success)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        # 局部失败但 allPass=true 互相矛盾 -> 拒绝
        def contradiction(d):
            reset()
            path = self.task / "evidence" / "home-obs.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["assertions"][0]["passed"] = False
            data["allPass"] = True
            path.write_text(json.dumps(data), encoding="utf-8")
        rep = self.run_check(6, contradiction)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        # tap 操作前后状态相同 -> 不能证明状态变化
        def no_change(d):
            reset()
            path = self.task / "evidence" / "stats-obs.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["after"] = dict(data["before"])
            path.write_text(json.dumps(data), encoding="utf-8")
        rep = self.run_check(6, no_change)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")
        # 无效 PNG/录屏容器 -> 轻量媒体事实拒绝
        def bad_png(d):
            reset()
            (self.task / "evidence" / "home.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        rep = self.run_check(6, bad_png)
        self.assertCode(rep, "native-contract-evidence-media-invalid")
        def bad_recording(d):
            reset()
            (self.task / "evidence" / "home.mp4").write_bytes(b"fake recording")
        rep = self.run_check(6, bad_recording)
        self.assertCode(rep, "native-contract-evidence-media-invalid")
        # 触觉必须是真实设备结构化观察：纯文本/模拟器拒绝
        def plain_haptic(d):
            reset()
            (self.task / "evidence" / "haptic.json").write_text("press -> light haptic observed",
                                                               encoding="utf-8")
        rep = self.run_check(6, plain_haptic)
        self.assertCode(rep, "native-contract-haptic-evidence-invalid")
        def emulator_haptic(d):
            reset()
            path = self.task / "evidence" / "haptic.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["device"] = "Android Emulator AVD"
            path.write_text(json.dumps(data), encoding="utf-8")
        rep = self.run_check(6, emulator_haptic)
        self.assertCode(rep, "native-contract-haptic-evidence-invalid")
        # 有效关键帧清单 -> 通过；相同帧哈希/前后状态相同 -> 拒绝
        kf = self.task / "evidence" / "home-kf.json"
        home_png = self.task / "evidence" / "home.png"
        stats_png = self.task / "evidence" / "stats.png"
        manifest = {
            "schema": "designwise-motion-keyframes/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "trigger": "launch transition", "target_scope": "P01",
            "observable": "默认态可见核心读数",
            "before_state": "splash", "after_state": "home default",
            "motion_observed": True,
            "frames": [
                {"at_ms": 0, "path": "evidence/home.png",
                 "sha256": nc.ef.sha256_file(home_png), "state": "before"},
                {"at_ms": 180, "path": "evidence/stats.png",
                 "sha256": nc.ef.sha256_file(stats_png), "state": "after"},
            ],
        }
        def use_kf(d, manifest_data=None):
            reset()
            kf.write_text(json.dumps(manifest_data if manifest_data is not None else manifest),
                          encoding="utf-8")
            rec = d["acceptance"]["records"][0]
            rec["evidence"].append({
                "type": "motion_keyframes", "path": "evidence/home-kf.json",
                "state": "P01 transition", "device": "MI 6 Android 9",
                "candidate": BUILD,
                "targets": [{"scope": "P01", "observable": "默认态可见核心读数"}],
            })
        rep = self.run_check(6, use_kf)
        self.assertEqual(rep.errors, [], rep.errors)
        def identical_frames(d):
            m = copy.deepcopy(manifest)
            m["frames"][1]["path"] = "evidence/home.png"
            m["frames"][1]["sha256"] = nc.ef.sha256_file(home_png)
            use_kf(d, m)
        rep = self.run_check(6, identical_frames)
        self.assertCode(rep, "native-contract-motion-evidence-invalid")
        def same_states(d):
            m = copy.deepcopy(manifest)
            m["after_state"] = m["before_state"]
            use_kf(d, m)
        rep = self.run_check(6, same_states)
        self.assertCode(rep, "native-contract-motion-evidence-invalid")

    def test_38_evidence_legal_reuse_and_failed_real_result(self):
        # 同一真实录屏证据按时间段/目标复用需定位；无定位拒绝，有 time_range 允许
        def reuse_without_locator(d):
            rec = d["acceptance"]["records"][1]
            rec["evidence"].append({
                "type": "screen_recording", "path": "evidence/stats.mp4",
                "state": "P02 cycle switch 2", "trigger": "tap cycle toggle again",
                "device": "MI 6 Android 9", "candidate": BUILD,
                "targets": [{"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}],
            })
        rep = self.run_check(6, reuse_without_locator)
        self.assertCode(rep, "native-contract-evidence-reuse-unlocated")
        def reuse_with_locator(d):
            rec = d["acceptance"]["records"][1]
            for ev in rec["evidence"]:
                if ev.get("type") == "screen_recording":
                    ev["time_range"] = {"start_ms": 0, "end_ms": 1200}
            rec["evidence"].append({
                "type": "screen_recording", "path": "evidence/stats.mp4",
                "state": "P02 cycle switch 2", "trigger": "tap cycle toggle again",
                "device": "MI 6 Android 9", "candidate": BUILD,
                "time_range": {"start_ms": 1200, "end_ms": 2400},
                "targets": [{"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}],
            })
        rep = self.run_check(6, reuse_with_locator)
        self.assertEqual(rep.errors, [], rep.errors)
        # 已验证但真实结果 FAIL 合法：断言失败 + record FAIL，不应被当作 PASS
        def failed_evidence(d):
            path = self.task / "evidence" / "stats-obs-fail.json"
            data = json.loads((self.task / "evidence" / "stats-obs.json").read_text(encoding="utf-8"))
            data["assertions"] = [{"target": "P02.metric", "expected": 42,
                                   "observed": 10, "passed": False}]
            data["observed"] = "P02 30d metric 10 observed; 42 updated"
            data["allPass"] = False
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            d["acceptance"]["records"][1]["evidence"] = [
                ev for ev in d["acceptance"]["records"][1]["evidence"]
                if ev.get("path") != "evidence/stats-obs.json"
            ]
            d["acceptance"]["records"][1]["evidence"].append({
                "type": "runtime_observation", "path": "evidence/stats-obs-fail.json",
                "state": "P02 switch failed", "device": "MI 6 Android 9",
                "candidate": BUILD,
                "targets": [{"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}],
            })
            hpath = self.task / "evidence" / "haptic.json"
            hdata = json.loads(hpath.read_text(encoding="utf-8"))
            hdata["observed"]["perceived"] = False
            hdata["passed"] = False
            hpath.write_text(json.dumps(hdata), encoding="utf-8")
            rec = d["acceptance"]["records"][1]
            rec.update({"result": "FAIL", "reason": "真机周期切换后数值未更新且无触觉反馈"})
        rep = self.run_check(6, failed_evidence)
        self.assertNotIn("native-contract-result-inconsistent", rep.codes())
        self.assertNotIn("native-contract-runtime-evidence-invalid", rep.codes())
        self.assertNotIn("native-contract-haptic-evidence-invalid", rep.codes())

    def test_39_legacy_v1_read_only_and_still_isolated_fixture(self):
        # v1 在当前策略下拒绝；显式 legacy_v1=True 仅只读解释，不给 5.0 新验收背书
        legacy = copy.deepcopy(self.contract)
        legacy["schema"] = "designwise-native-contract/v1"
        legacy["contract_version"] = "1.0.0"
        self.write_contract(legacy)
        rep = Report()
        nc.check_native_contract(ROOT, self.task, 6, rep)
        self.assertCode(rep, "native-contract-legacy-v1")
        rep2 = Report()
        nc.check_native_contract(ROOT, self.task, 6, rep2, legacy_v1=True)
        self.assertIn("native-contract-legacy-read-only", [w["code"] for w in rep2.warnings])
        self.assertEqual(rep2.errors, [], rep2.errors)

        # 隔离 STILL 夹具：契约完全填满但实际体验失败（仅换色/断言失败/混入旧候选）
        baseline = self._commit_project_files({
            "app/src/main/res/layout/fragment_home.xml": "<HomeRoot><Reading/></HomeRoot>\n",
            "app/src/main/res/layout/fragment_stats.xml": "<StatsRoot><CycleToggle/></StatsRoot>\n",
            "app/src/main/res/values/colors.xml": "<resources><color name=\"primary\">#111111</color></resources>\n",
        })
        (self.project / "app/src/main/res/values/colors.xml").write_text(
            "<resources><color name=\"primary\">#333333</color></resources>\n", encoding="utf-8")
        path = self.task / "evidence" / "stats-obs.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["assertions"][0]["passed"] = False
        data["allPass"] = True
        path.write_text(json.dumps(data), encoding="utf-8")
        def still_like(d):
            d["implementation"]["baseline_ref"] = baseline
            for mp in d["implementation"]["mappings"]:
                mp["change_type"] = "adjusted"
                mp["code_refs"] = [{"path": "app/src/main/res/values/colors.xml",
                                    "anchor": "primary"}]
                mp["changed_scopes"] = ["layout", "component", "color", "token"]
            d["acceptance"]["records"][1]["evidence"][0]["candidate"] = "apk:sha256:" + "7" * 64
        rep3 = self.run_check(6, still_like)
        self.assertCode(rep3, "native-contract-skin-only-source-change")
        self.assertCode(rep3, "native-contract-runtime-evidence-invalid")
        self.assertCode(rep3, "native-contract-evidence-candidate-mismatch")

    def test_40_evidence_facts_legacy_assertion_failure_not_overridden(self):
        # 统一校验：整体失败或存在局部失败断言时，不能由其他 success 字段覆盖
        res = nc.ef.validate_runtime_record_data({
            "allPass": True,
            "reports": [{"pass": True, "interactions": [
                {"click": "#a", "expect": ".open", "ok": True, "newErrors": 0},
                {"click": "#b", "expect": ".closed", "ok": False, "newErrors": 0},
            ]}],
        }, want="action", assertion="#a")
        self.assertIn("失败断言", res)
        res2 = nc.ef.validate_runtime_record_data({
            "allPass": True,
            "interactions": [{"click": "", "expect": "", "ok": True, "newErrors": 0}],
        }, want="action")
        self.assertIn("可定位的目标", res2)
        res3 = nc.ef.validate_runtime_record_data({
            "pass": False,
            "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
        }, want="action")
        self.assertIn("不是成功记录", res3)

    def test_41_target_pair_coverage_scope_and_overclaim(self):
        # 单条结构化记录声明两个目标：只证明内部目标对，额外目标不能被认领
        def overclaim(d):
            intent = d["intents"][1]
            intent["evidence_requirements"] = [
                {"claim": "周期切换真实生效", "required_types": ["runtime_observation"]},
            ]
            rec = d["acceptance"]["records"][1]
            rec["dimensions"] = ["Motion Craft"]
            obs_ev = copy.deepcopy(next(ev for ev in rec["evidence"]
                                        if ev["type"] == "runtime_observation"))
            obs_ev["targets"] = [
                {"scope": "P02", "observable": "点击周期后指标与趋势同步变化"},
                {"scope": "P02", "observable": "返回首页后重新进入仍保留周期"},
            ]
            rec["evidence"] = [obs_ev]
        rep = self.run_check(6, overclaim)
        self.assertCode(rep, "native-contract-evidence-target-mismatch")
        self.assertCode(rep, "native-contract-observable-uncovered")
        uncovered = [e["message"] for e in rep.errors
                     if e["code"] == "native-contract-observable-uncovered"]
        self.assertTrue(any("返回首页后重新进入仍保留周期" in m for m in uncovered), uncovered)

        # 相同 observable 文本在不同 scope 下不能互相覆盖：P02 的目标对不满足 P01 义务
        obs_path = self.task / "evidence" / "home-obs.json"
        def scope_swap(d):
            intent = d["intents"][0]
            intent["scope"] = ["P01", "P02"]
            rec = d["acceptance"]["records"][0]
            rec["dimensions"] = ["Motion Craft"]
            data = {
                "schema": "designwise-runtime-observation/v1",
                "candidate": BUILD, "device": "MI 6 Android 9",
                "scenario": "P02 default 1.0x", "target_scope": "P02",
                "observable": "默认态可见核心读数",
                "operation": {"type": "launch", "target": "MainActivity"},
                "expected": "P02 默认态可见核心读数",
                "observed": "P02 默认态可见核心读数",
                "before": {"screen": "launcher"}, "after": {"screen": "P02 default"},
                "assertions": [{"target": "P02.reading", "expected": "visible",
                                "observed": "visible", "passed": True}],
                "allPass": True,
            }
            obs_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            rec["evidence"] = [{
                "type": "runtime_observation", "path": "evidence/home-obs.json",
                "state": "P02 default", "device": "MI 6 Android 9", "candidate": BUILD,
                "targets": [{"scope": "P02", "observable": "默认态可见核心读数"}],
            }]
        rep2 = self.run_check(6, scope_swap)
        uncovered2 = [e["message"] for e in rep2.errors
                      if e["code"] == "native-contract-observable-uncovered"]
        self.assertTrue(any("P01::默认态可见核心读数" in m for m in uncovered2), uncovered2)

    def test_42_static_dynamic_cross_target_not_substitutable(self):
        def mixed(d):
            rec = d["acceptance"]["records"][1]
            rec["dimensions"] = ["Motion Craft"]
            rec["evidence"] = [ev for ev in rec["evidence"]
                               if ev["type"] in ("device_screenshot", "haptic_observation")]
        rep = self.run_check(6, mixed)
        messages = [e["message"] for e in rep.errors
                    if e["code"] == "native-contract-required-evidence-missing"]
        dyn = [m for m in messages if "动态原生证据" in m]
        self.assertTrue(dyn, messages)
        self.assertTrue(
            any("P02::点击周期后指标与趋势同步变化" in m
                and "P02::返回首页后重新进入仍保留周期" in m
                and "P02::按压周期切换触发轻触反馈且尊重系统设置" not in m
                for m in dyn), dyn)

    def test_43_per_target_locator_legal_and_invalid(self):
        def valid_ranges(d):
            rec = d["acceptance"]["records"][1]
            rec_ev = next(ev for ev in rec["evidence"] if ev["type"] == "screen_recording")
            rec_ev.pop("locator", None)
            ranges = {
                "点击周期后指标与趋势同步变化": {"start_ms": 0, "end_ms": 1000},
                "返回首页后重新进入仍保留周期": {"start_ms": 1000, "end_ms": 2000},
                "按压周期切换触发轻触反馈且尊重系统设置": {"start_ms": 2000, "end_ms": 2800},
            }
            for t in rec_ev["targets"]:
                t.pop("locator", None)
                t["time_range"] = ranges[t["observable"]]
        rep = self.run_check(6, valid_ranges)
        self.assertEqual(rep.errors, [], rep.errors)

        def out_of_range(d):
            rec = d["acceptance"]["records"][1]
            rec_ev = next(ev for ev in rec["evidence"] if ev["type"] == "screen_recording")
            rec_ev.pop("locator", None)
            for t in rec_ev["targets"]:
                t.pop("locator", None)
                t["time_range"] = {"start_ms": 0, "end_ms": 9000}
        rep_bad = self.run_check(6, out_of_range)
        self.assertCode(rep_bad, "native-contract-evidence-locator-invalid")

        def empty_locator(d):
            rec = d["acceptance"]["records"][1]
            rec_ev = next(ev for ev in rec["evidence"] if ev["type"] == "screen_recording")
            rec_ev.pop("locator", None)
            for t in rec_ev["targets"]:
                t["locator"] = ""
        rep_empty = self.run_check(6, empty_locator)
        self.assertCode(rep_empty, "native-contract-evidence-locator-invalid")

        def no_locator(d):
            rec = d["acceptance"]["records"][1]
            rec_ev = next(ev for ev in rec["evidence"] if ev["type"] == "screen_recording")
            for k in ("locator", "time_range", "segment", "clip", "frame_range",
                      "keyframes", "assertion", "time_segment", "region"):
                rec_ev.pop(k, None)
            for t in rec_ev["targets"]:
                for k in ("locator", "time_range", "segment", "clip", "frame_range",
                          "keyframes", "assertion", "time_segment", "region"):
                    t.pop(k, None)
        rep_missing = self.run_check(6, no_locator)
        self.assertCode(rep_missing, "native-contract-evidence-reuse-unlocated")

    def test_44_same_target_failure_cannot_be_masked_in_pass(self):
        def add_failing(d):
            rec = d["acceptance"]["records"][1]
            src = json.loads((self.task / "evidence" / "stats-obs.json").read_text(encoding="utf-8"))
            src["assertions"] = [{"target": "P02.metric", "expected": 42,
                                  "observed": 10, "passed": False}]
            src["observed"] = "P02 30d metric 10 observed; 42 updated"
            src["allPass"] = False
            (self.task / "evidence" / "stats-obs-fail.json").write_text(
                json.dumps(src, ensure_ascii=False), encoding="utf-8")
            rec["evidence"].append({
                "type": "runtime_observation", "path": "evidence/stats-obs-fail.json",
                "state": "P02 switch failed", "device": "MI 6 Android 9",
                "candidate": BUILD,
                "targets": [{"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}],
            })
        rep = self.run_check(6, add_failing)
        self.assertCode(rep, "native-contract-evidence-outcome-conflict")
        self.assertIn("native-contract-evidence-outcome-conflict", rep.codes())

        def fail_record(d):
            add_failing(d)
            rec = d["acceptance"]["records"][1]
            rec.update({"result": "FAIL", "reason": "周期切换后指标未更新"})
        rep_fail = self.run_check(6, fail_record)
        self.assertNotIn("native-contract-evidence-outcome-conflict", rep_fail.codes())
        self.assertEqual(rep_fail.errors, [], rep_fail.errors)

    def test_f1_locator_semantics_and_requirement_binding(self):
        def home_ev(d, idx):
            return d["acceptance"]["records"][0]["evidence"][idx]

        def stats_rec_ev(d):
            return next(e for e in d["acceptance"]["records"][1]["evidence"]
                        if e["type"] == "screen_recording")

        invalid_mutations = []
        def add_invalid(fn):
            invalid_mutations.append(fn)
        def m_shot_text(d):
            home_ev(d, 0)["locator"] = "画面首屏区域"
        add_invalid(m_shot_text)
        def m_shot_time_range(d):
            home_ev(d, 0)["targets"][0]["time_range"] = {"start_ms": 0, "end_ms": 1000}
        add_invalid(m_shot_time_range)
        def m_rec_segment_string(d):
            stats_rec_ev(d)["segment"] = "0-1s"
        add_invalid(m_rec_segment_string)
        def m_rec_text_locator(d):
            stats_rec_ev(d)["locator"] = "周期切换区间"
        add_invalid(m_rec_text_locator)
        def m_rec_frame_string(d):
            stats_rec_ev(d)["targets"][0].pop("frame_range", None)
            stats_rec_ev(d)["targets"][0]["frame_range"] = "0-1"
        add_invalid(m_rec_frame_string)
        def m_rec_keyframes_bad(d):
            stats_rec_ev(d)["targets"][0].pop("frame_range", None)
            stats_rec_ev(d)["targets"][0]["keyframes"] = ["bad"]
        add_invalid(m_rec_keyframes_bad)
        def m_rec_keyframes_oob(d):
            stats_rec_ev(d)["targets"][0].pop("frame_range", None)
            stats_rec_ev(d)["targets"][0]["keyframes"] = [99]
        add_invalid(m_rec_keyframes_oob)
        def m_rec_keyframes_empty(d):
            stats_rec_ev(d)["targets"][0].pop("frame_range", None)
            stats_rec_ev(d)["targets"][0]["keyframes"] = []
        add_invalid(m_rec_keyframes_empty)
        def m_rec_region(d):
            stats_rec_ev(d)["targets"][0].pop("frame_range", None)
            stats_rec_ev(d)["targets"][0]["region"] = {"x": 0, "y": 0, "w": 10, "h": 10}
        add_invalid(m_rec_region)
        for mut in invalid_mutations:
            rep = self.run_check(6, mut)
            self.assertCode(rep, "native-contract-evidence-locator-invalid")

        # 合法录屏复用：真实帧号 keyframes / 分段 segment 均可，且无需拆文件
        def legal_keyframes(d):
            ev = stats_rec_ev(d)
            for t, kf in zip(ev["targets"], ([0], [1], [2])):
                t.pop("frame_range", None)
                t["keyframes"] = kf
        rep_kf = self.run_check(6, legal_keyframes)
        self.assertEqual(rep_kf.errors, [], rep_kf.errors)

        def legal_segments(d):
            ev = stats_rec_ev(d)
            segs = [{"start_ms": 0, "end_ms": 1000},
                    {"start_ms": 1000, "end_ms": 2000},
                    {"start_ms": 2000, "end_ms": 2800}]
            for t, seg in zip(ev["targets"], segs):
                t.pop("frame_range", None)
                t["segment"] = seg
        rep_seg = self.run_check(6, legal_segments)
        self.assertEqual(rep_seg.errors, [], rep_seg.errors)

        # 仅部分 scope/observable 组合适用：显式 target_pairs，且单目标无需区域/帧拆分
        def partial_single(d):
            intent = d["intents"][0]
            obs = "默认态可见核心读数"
            intent["target_pairs"] = [{"scope": "P01", "observable": obs}]
            for ev in d["acceptance"]["records"][0]["evidence"]:
                ev["targets"] = [{"scope": "P01", "observable": obs}]
        rep_partial = self.run_check(6, partial_single)
        self.assertEqual(rep_partial.errors, [], rep_partial.errors)

        def partial_bad(d):
            d["intents"][0]["target_pairs"] = [
                {"scope": "P01", "observable": "不存在的目标"}]
        rep_pb = self.run_check(4, partial_bad)
        self.assertCode(rep_pb, "native-contract-target-pairs-invalid")

        # 两个目标各自要求不同证据类型：按绑定目标核销，交换/错目标不能通过
        pair0 = {"scope": "P02", "observable": "点击周期后指标与趋势同步变化"}
        pair1 = {"scope": "P02", "observable": "返回首页后重新进入仍保留周期"}
        def req_ok(d):
            d["intents"][1]["evidence_requirements"] = [
                {"claim": "A", "required_types": ["runtime_observation"], "targets": [pair0]},
                {"claim": "B", "required_types": ["screen_recording"], "targets": [pair1]},
            ]
        rep_ok = self.run_check(6, req_ok)
        self.assertEqual(rep_ok.errors, [], rep_ok.errors)

        def req_swapped(d):
            d["intents"][1]["evidence_requirements"] = [
                {"claim": "A", "required_types": ["screen_recording"], "targets": [pair0]},
                {"claim": "B", "required_types": ["runtime_observation"], "targets": [pair1]},
            ]
        rep_swap = self.run_check(6, req_swapped)
        self.assertCode(rep_swap, "native-contract-required-evidence-missing")
        self.assertTrue(any("返回首页后重新进入仍保留周期" in e["message"]
                            for e in rep_swap.errors), rep_swap.errors)

        def req_other_target_runtime(d):
            d["intents"][1]["evidence_requirements"] = [
                {"claim": "B", "required_types": ["runtime_observation"], "targets": [pair1]},
            ]
        rep_other = self.run_check(6, req_other_target_runtime)
        self.assertCode(rep_other, "native-contract-required-evidence-missing")

        def req_wrong_claim_target(d):
            d["intents"][1]["evidence_requirements"] = [
                {"claim": "wrong", "required_types": ["runtime_observation"],
                 "targets": [{"scope": "P02", "observable": "不存在的目标"}]},
            ]
        rep_wrong = self.run_check(4, req_wrong_claim_target)
        self.assertCode(rep_wrong, "native-contract-required-evidence-target-invalid")

        def req_wrong_operation(d):
            d["intents"][1]["evidence_requirements"] = [
                {"claim": "A", "required_types": ["runtime_observation"], "targets": [pair0],
                 "operation_targets": ["P02.other_button"]},
            ]
        rep_op = self.run_check(6, req_wrong_operation)
        self.assertCode(rep_op, "native-contract-runtime-evidence-invalid")

    def test_f3_static_video_and_motion_failure_semantics(self):
        # 静态重复帧录屏不能证明动态义务
        mp4_path = self.task / "evidence" / "home.mp4"
        dyn = mp4_path.read_bytes()
        static = base64.b64decode(TINY_MP4_B64)
        def static_video(d):
            mp4_path.write_bytes(static)
        rep_static = self.run_check(6, static_video)
        self.assertCode(rep_static, "native-contract-evidence-media-invalid")
        mp4_path.write_bytes(dyn)
        # 完整但 motion_observed=false 的记录：结构有效 FAIL，不能支撑 PASS
        kf = self.task / "evidence" / "home-kf-fail.json"
        home_png = self.task / "evidence" / "home.png"
        stats_png = self.task / "evidence" / "stats.png"
        manifest = {
            "schema": "designwise-motion-keyframes/v1",
            "candidate": BUILD, "device": "MI 6 Android 9",
            "trigger": "launch transition", "target_scope": "P01",
            "observable": "默认态可见核心读数",
            "before_state": "splash", "after_state": "home",
            "motion_observed": False,
            "frames": [
                {"at_ms": 0, "path": "evidence/home.png",
                 "sha256": nc.ef.sha256_file(home_png), "state": "before"},
                {"at_ms": 180, "path": "evidence/stats.png",
                 "sha256": nc.ef.sha256_file(stats_png), "state": "after"},
            ],
        }
        def add_motion_fail(d):
            kf.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            d["acceptance"]["records"][0]["evidence"].append({
                "type": "motion_keyframes", "path": "evidence/home-kf-fail.json",
                "state": "P01 transition", "device": "MI 6 Android 9",
                "candidate": BUILD,
                "targets": [{"scope": "P01", "observable": "默认态可见核心读数"}],
            })
        rep_pass = self.run_check(6, add_motion_fail)
        self.assertCode(rep_pass, "native-contract-evidence-outcome-conflict")

        def motion_fail_record(d):
            add_motion_fail(d)
            rec = d["acceptance"]["records"][0]
            rec.update({"result": "FAIL", "reason": "真机未见预期转场动效"})
        rep_fail = self.run_check(6, motion_fail_record)
        self.assertNotIn("native-contract-evidence-outcome-conflict", rep_fail.codes())
        self.assertNotIn("native-contract-motion-evidence-invalid", rep_fail.codes())
        self.assertEqual(rep_fail.errors, [], rep_fail.errors)

    def test_45_missing_decoder_capability_blocks_pass(self):
        with mock.patch.object(nc.ef, "decode_image", return_value={
                "ok": False, "capability_missing": True,
                "problems": ["no decoder"], "decoder": None}):
            rep = self.run_check(6)
        self.assertCode(rep, "native-contract-evidence-media-invalid")
        self.assertTrue(rep.errors)

    def test_46_legacy_runtime_json_not_v2_evidence(self):
        path = self.task / "evidence" / "stats-obs.json"
        def legacy_payload(d):
            path.write_text(json.dumps({
                "allPass": True,
                "interactions": [{"click": "#toggle", "expect": ".30d",
                                  "ok": True, "newErrors": 0}],
            }, ensure_ascii=False), encoding="utf-8")
        rep = self.run_check(6, legacy_payload)
        self.assertCode(rep, "native-contract-runtime-evidence-invalid")

    def test_25_cli_integration_missing_contract_blocks(self):
        cli_task = self.task
        self.write_contract(self.contract)
        proc = subprocess.run(
            [sys.executable, str(HERE / "check-deliverables.py"),
             "--root", str(ROOT), "--task-dir", str(cli_task), "--stage", "4",
             "--skip-artifacts", "--json"],
            capture_output=True, text=True)
        data = json.loads(proc.stdout)
        # 该 fixture 没有 handoff 七件套/报告等，但契约自身不应报错
        self.assertNotIn("native-contract-missing", data["errors"] and
                         [e["code"] for e in data["errors"]] or [])
        (cli_task / "handoff" / "native-contract.json").unlink()
        proc = subprocess.run(
            [sys.executable, str(HERE / "check-deliverables.py"),
             "--root", str(ROOT), "--task-dir", str(cli_task), "--stage", "4",
             "--skip-artifacts", "--json"],
            capture_output=True, text=True)
        data = json.loads(proc.stdout)
        self.assertIn("native-contract-missing", [e["code"] for e in data["errors"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
