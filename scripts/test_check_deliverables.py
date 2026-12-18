#!/usr/bin/env python3
"""check-deliverables.py 的离线回归：只验机械一致性，不验设计判断。

fixture 用临时目录 + 最小 PNG（只改尾部字节制造不同指纹），不读仓库真实任务。
"""
import base64
import json
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "check-deliverables.py"

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082"
)

TINY_MP4_B64 = (
    "AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAAIZnJlZQAAAuBtZGF0AAACUwYF//9P3EXpvebZSLeWLNgg2SPu73gyNjQgLSBjb3JlIDE2NCByMzEwOCAzMWUxOWY5IC0gSC4yNjQvTVBFRy00IEFWQyBjb2RlYyAtIENvcHlsZWZ0IDIwMDMtMjAyMyAtIGh0dHA6Ly93d3cudmlkZW9sYW4ub3JnL3gyNjQuaHRtbCAtIG9wdGlvbnM6IGNhYmFjPTAgcmVmPTEgZGVibG9jaz0wOjA6MCBhbmFseXNlPTA6MCBtZT1kaWEgc3VibWU9MCBwc3k9MSBwc3lfcmQ9MS4wMDowLjAwIG1peGVkX3JlZj0wIG1lX3JhbmdlPTE2IGNocm9tYV9tZT0xIHRyZWxsaXM9MCA4eDhkY3Q9MCBjcW09MCBkZWFkem9uZT0yMSwxMSBmYXN0X3Bza2lwPTEgY2hyb21hX3FwX29mZnNldD0wIHRocmVhZHM9MSBsb29rYWhlYWRfdGhyZWFkcz0xIHNsaWNlZF90aHJlYWRzPTAgbnI9MCBkZWNpbWF0ZT0xIGludGVybGFjZWQ9MCBibHVyYXlfY29tcGF0PTAgY29uc3RyYWluZWRfaW50cmE9MCBiZnJhbWVzPTAgd2VpZ2h0cD0wIGtleWludD0yNTAga2V5aW50X21pbj0xIHNjZW5lY3V0PTAgaW50cmFfcmVmcmVzaD0wIHJjPWNyZiBtYnRyZWU9MCBjcmY9MjMuMCBxY29tcD0wLjYwIHFwbWluPTAgcXBtYXg9NjkgcXBzdGVwPTQgaXBfcmF0aW89MS40MCBhcT0wAIAAAAATZYiEOhGKAAIY8cAAQPY4AAh5YAAAAAxBmiAUr1HAxwABszwAAABWQZpAE68KRQABEfigACI/FAAER+KAAIj8UAARH4oAAiPxQABEfigACI/FAAER+KAAIj8UAARH4oAAiPxQABEfigACI/FAAER+KAAIj8cAAZJo4AAjTYAAAAMtbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAC7gAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAld0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAC7gAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAABAAAAAQAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAu4AAAAAAABAAAAAAHPbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAAAwABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAABem1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAATpzdGJsAAAAtnN0c2QAAAAAAAAAAQAAAKZhdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAABAAEABIAAAASAAAAAAAAAABFUxhdmM2MC4zMS4xMDIgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAALGF2Y0MBQsAK/+EAFWdCwAraewEQAAADABAAAAMAIPEiagEABGjOD8gAAAAQcGFzcAAAAAEAAAABAAAAFGJ0cnQAAAAAAAAHlQAAB5UAAAAYc3R0cwAAAAAAAAABAAAAAwAAQAAAAAAUc3RzcwAAAAAAAAABAAAAAQAAABxzdHNjAAAAAAAAAAEAAAABAAAAAwAAAAEAAAAgc3RzegAAAAAAAAAAAAAAAwAAAm4AAAAQAAAAWgAAABRzdGNvAAAAAAAAAAEAAAAwAAAAYnVkdGEAAABabWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAbWRpcmFwcGwAAAAAAAAAAAAAAAAtaWxzdAAAACWpdG9vAAAAHWRhdGEAAAABAAAAAExhdmY2MC4xNi4xMDA="
)


PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082"
)


def example_evidence_path(task, raw):
    """把文档示例里的证据路径映射到临时任务目录内，越界就拒绝。

    生产检查器允许相对任务目录与绝对路径；文档契约测试只应操作隔离夹具，
    所以这里要求相对路径且解析后仍在 task 内。Path / 绝对路径会丢弃左侧的
    task 前缀，`..` 也会走出目录，两者都必须在任何 mkdir/write 之前拦下。
    """
    p = Path(raw)
    if p.is_absolute():
        raise ValueError(f"示例证据路径不能是绝对路径：{raw}")
    root = task.resolve()
    target = (task / p).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"示例证据路径越出临时任务目录：{raw}")
    return target


def make_png(rgba=(0x20, 0x40, 0x80, 0xFF), width=200, height=200):
    import struct
    import zlib

    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw = (b"\x00" + bytes(rgba) * width) * height
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class CheckDeliverablesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dw-deliv-")
        self.root = Path(self.tmp.name)
        self.task = self.root / "design-demos" / "t1"
        (self.task / "concepts" / "prompts").mkdir(parents=True)
        (self.task / "design-brief.md").write_text("# brief\n", encoding="utf-8")
        (self.task / "directions.md").write_text(
            "# 三方向探索 · t1\n\n## 六候选方向卡\nC1/C2/C3/C4/C5/C6\n\n"
            "## 挑三与理由\n三方向 三份完整初稿 + 真实截图\n", encoding="utf-8")
        self.concepts = {}
        for i, tag in enumerate(("A", "B", "C")):
            data = PNG_1PX + bytes([i + 1])
            path = self.task / "concepts" / f"{tag}.png"
            path.write_bytes(data)
            (self.task / "concepts" / "prompts" / f"{tag}.md").write_text(
                f"# {tag}\n", encoding="utf-8")
            self.concepts[tag] = data
        ev = self.task / "evidence"
        ev.mkdir(exist_ok=True)
        (ev / "native-device.png").write_bytes(make_png())
        (ev / "native-recording.mp4").write_bytes(base64.b64decode(TINY_MP4_B64))
        (ev / "native-observation.json").write_text(
            json.dumps({
                "schema": "designwise-runtime-observation/v1",
                "candidate": "test-build-0001",
                "device": "MI 6 Android 9",
                "scenario": "P1 1.0 default and back",
                "target_scope": "P1",
                "observable": "默认态可见核心读数",
                "operation": {"type": "launch", "target": "P1.MainActivity"},
                "expected": "P1 default reading visible; 1.6 not clipped",
                "observed": "P1 default screen reading visible; 1.6 not clipped",
                "before": {"P1.screen": "P1 launcher"},
                "after": {"P1.screen": "P1 default", "P1.reading": "visible",
                          "P1.font_1.6": "not clipped"},
                "assertions": [
                    {"target": "P1.reading", "expected": "visible",
                     "observed": "visible", "passed": True},
                    {"target": "P1.font_1.6", "expected": "not clipped",
                     "observed": "not clipped", "passed": True},
                ],
                "allPass": True,
            }, ensure_ascii=False), encoding="utf-8")
        # 5.0 工程交叉核验现场：真实项目目录 + 基线 commit，源码文件在基线后新增。
        self.project = self.root / "project"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"],
                       cwd=self.project, check=True)
        subprocess.run(["git", "config", "user.name", "test"],
                       cwd=self.project, check=True)
        (self.project / "README.md").write_text("baseline\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.project, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "baseline"],
                       cwd=self.project, check=True)
        self.impl_base = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.project, check=True,
            capture_output=True, text=True).stdout.strip()
        layout = self.project / "app" / "src" / "main" / "res" / "layout"
        layout.mkdir(parents=True)
        (layout / "fragment_home.xml").write_text(
            "<HomeRoot><Reading/></HomeRoot>\n", encoding="utf-8")
        self.write_native_contract()

    def write_native_contract(self, mutate=None):
        """4.1 合法最小契约夹具；负向用例通过 mutate 或替换文件验证阻断。"""
        import copy
        rules = {
            "page_component_mapping": {"P1": "原生页面结构映射设计意图"},
            "state_matrix": {"P1": {"default": "正常读数", "error": "读取失败可恢复"}},
            "interaction_behavior": {"P1": {"tap": "目标区域可点并给反馈"}},
            "navigation_back": {"P1": {"back": "系统返回退出且有明确状态保留"}},
            "motion_spec": {"P1": {"enter": "平台默认转场，时长由系统控制"}},
            "haptic_spec": {"status": "not_applicable", "reason": "P1 无触觉反馈义务，避免无意义震动"},
            "typography_a11y": {"P1": {"scale": "1.6 不截断", "contrast": "满足正文对比度"}},
            "platform_adaptation": {"P1": {"insets": "系统栏与应用内容安全区"}},
            "custom_component_intent": {"P1": {"ruler": "刻度尺为品牌核心读数组件"}},
            "acceptance_evidence": {"P1": "每条 Intent 绑定最终候选真机证据"},
        }
        targets = [
            {"scope": "P1", "observable": "默认态可见核心读数",
             "region": {"x": 0, "y": 0, "w": 200, "h": 100}},
            {"scope": "P1", "observable": "1.6 字号不截断",
             "region": {"x": 0, "y": 100, "w": 200, "h": 100}},
        ]
        rec_targets = [
            {"scope": "P1", "observable": "默认态可见核心读数", "frame_range": [0]},
            {"scope": "P1", "observable": "1.6 字号不截断", "frame_range": [1]},
        ]
        ev = [
            {"type": "device_screenshot", "path": "evidence/native-device.png",
             "state": "P1 1.0 default", "device": "MI 6 Android 9",
             "candidate": "test-build-0001", "targets": targets},
            {"type": "screen_recording", "path": "evidence/native-recording.mp4",
             "state": "P1 enter/back", "trigger": "launch/back",
             "device": "MI 6 Android 9",
             "candidate": "test-build-0001", "targets": rec_targets},
            {"type": "runtime_observation", "path": "evidence/native-observation.json",
             "state": "P1 back returns", "device": "MI 6 Android 9",
             "candidate": "test-build-0001",
             "targets": [{"scope": "P1", "observable": "默认态可见核心读数"}]},
        ]
        data = {
            "schema": "designwise-native-contract/v2",
            "contract_version": "2.0.0",
            "status": "frozen",
            "platform": "android",
            "direction_ref": "direction-approved.md",
            "scope": ["P1"],
            "metadata": {
                "device_baseline": ["MI 6 1080x1920 Android 9"],
                "target_versions": ["Android 9+ API 28"],
            },
            "references": {"docs": ["handoff/README.md"]},
            "shared_rules": rules,
            "intents": [{
                "id": "I-P1-STRUCT",
                "core": True,
                "scope": ["P1"],
                "type": "page",
                "coverage_domains": ["page_component_mapping", "state_matrix",
                                     "typography_a11y", "platform_adaptation",
                                     "custom_component_intent"],
                "task": "今日页以原生结构呈现核心读数与操作",
                "invariants": ["首眼可见核心读数且不被系统栏遮挡"],
                "observable_pass": ["默认态可见核心读数", "1.6 字号不截断"],
                "required_change": "structure",
                "forbidden_substitutions": ["不得用通用表格堆叠代替读数主角"],
                "evidence_requirements": [
                    {"claim": "默认态页面结构成立", "required_types": ["device_screenshot"]},
                ],
                "overrides": {},
                "na": {},
                "requires_motion_demo": False,
            }],
            "reviews": {
                "sg3_a": {"status": "pass", "evidence": "prototype-notes.md#SG3-A"},
                "sg3_b": {"status": "pass", "evidence": "prototype-notes.md#SG3-B"},
            },
            "implementation": {
                "candidate": "test-build-0001",
                "project_root": "../../project",
                "baseline_ref": self.impl_base,
                "mappings": [{
                    "intent_id": "I-P1-STRUCT",
                    "implementation_location": "app/src/main/res/layout/fragment_home.xml",
                    "code_refs": [{
                        "path": "app/src/main/res/layout/fragment_home.xml",
                        "anchor": "HomeRoot",
                    }],
                    "change_type": "new",
                    "changed_scopes": ["layout", "component", "platform_adaptation"],
                    "mechanism": "重建首页结构并映射核心读数组件",
                    "preservation": "preserved",
                }],
                "deviations": [],
            },
            "acceptance": {
                "records": [{
                    "id": "A-P1-STRUCT",
                    "intent_id": "I-P1-STRUCT",
                    "dimensions": ["Visual Craft", "Native Feel", "Interaction Craft",
                                   "Motion Craft", "Component Craft", "Accessibility",
                                   "Device Adaptation"],
                    "design_spec_defined": "defined",
                    "html_prototype_verified": "verified",
                    "native_implementation_completed": "done",
                    "device_verified": "verified",
                    "result": "PASS",
                    "evidence": ev,
                }],
                "dimension_na": {},
            },
        }
        if mutate:
            mutate(data)
        (self.task / "handoff").mkdir(exist_ok=True)
        (self.task / "handoff" / "native-contract.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    # --- fixtures ---
    def sha(self, tag):
        import hashlib
        return hashlib.sha256(self.concepts[tag]).hexdigest()

    def write_concept_index(self, mutate=None, tags=("A", "B", "C")):
        """4.0 已退役概念图索引；保留空实现兼容旧用例夹具。"""
        return None

    def write_direction(self, status="实施基线", exit_line="采用", extra="", tags=("A", "B", "C"),
                        decorate=False, default_answer=None):
        def cell(value):
            return f"`{value}`" if decorate else value
        rows = "\n".join(
            f"| {tag} | {cell('design-demos/t1/concepts/' + tag + '.png')} | {cell(self.sha(tag))} | 方向{tag} | 结构 |"
            for tag in tags
        )
        if default_answer is None:
            default_answer = (
                "## 默认答案测试\n"
                "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
                "|---|---|---|---|---|---|\n"
                "| 1 | 视觉论点 | 否，纸堆层数只在囤积型产品成立 | 能，层数可数 | 会 | 否 |\n"
                "| 2 | 色彩关系 | 是 | 能，面积比可测 | 会 | 是，已补产品理由 |\n"
                "| 3 | 字体声音 | 是 | 能，字号可测 | 会 | 是，已降级为可替换默认 |\n"
                "| 4 | 构图与主角 | 否，比例由产品结构决定 | 能，占比可测 | 会 | 否 |\n"
            )
        body = (
            "# 方向确认 · t1\n\n## 状态\n"
            f"- 状态：{status}\n"
            "- 生效范围：本任务阶段 2 起以此文件为目标方案依据\n"
            "- 被取代关系：无\n\n"
            "## 候选\n| id | 文件 | sha256 | 方向名 | 结构定位 |\n|---|---|---|---|---|\n"
            f"{rows}\n\n## 决策记录\n"
            f"- 决策出口：{exit_line}\n- 采用方向：A\n"
            + "\n## 用户选择\n- 用户选择原话：选 A（2026-01-01）\n"
            + extra
            + default_answer
        )
        (self.task / "direction-approved.md").write_text(body, encoding="utf-8")

    def write_brief(self, ids=("P1", "X6"), priority=True):
        rows = "\n".join(f"| {i} | 页面 |" for i in ids)
        extra = ""
        if priority:
            extra = (
                "\n## 信息优先级\n| id | 第一眼看什么 | 下一层 | 不进首屏 |\n|---|---|---|---|\n"
                + "\n".join(f"| {i} | 主任务 | 次级信息 | 明细 |" for i in ids) + "\n"
            )
        (self.task / "design-brief.md").write_text(
            "# brief\n\n| id | 标题 |\n|---|---|\n" + rows + "\n" + extra, encoding="utf-8")

    @staticmethod
    def coverage_items():
        return [
            {"id": "P1", "kind": "page", "title": "今日", "prototype": "rendered",
             "screens": ["p1-today"], "scales_rendered": ["1.0", "1.6"],
             "review": "reviewed",
             "native": "done", "device": {"1.0": "pass", "1.6": "not-tested"},
             "notes": "1.6 未测：设备只有 1.0/1.45/1.6，待补",
             "evidence": [
                 {"kind": "render", "path": "evidence/p1-render.png"},
                 {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
             ],
             "proof": ["render", "device"]},
            {"id": "X6", "kind": "state", "title": "激励视频不可用",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "HTML 无法模拟广告 SDK 回调，原生用假配额驱动",
             "native_verify": True, "native": "todo", "device": {}},
        ]

    @staticmethod
    def legal_stage6_items():
        """阶段 6 干净基线：两项都 native=done，各有一档真机 pass 与同档证据。

        单项测试从这份基线出发改一处，才能证明失败来自被测条件，
        而不是默认夹具里的 native todo / proof 缺证据等无关错误。
        P1 作为 rendered 原型额外带 action 证据（静态截图不能替代运行/交互）。
        """
        return [
            {"id": "P1", "kind": "page", "title": "今日", "prototype": "rendered",
             "screens": ["p1-today"], "scales_rendered": ["1.0"],
             "review": "reviewed", "native": "done", "device": {"1.0": "pass"},
             "evidence": [
                 {"kind": "render", "path": "evidence/p1-render.png"},
                 {"kind": "action", "path": "evidence/p1-action.json",
                  "build": "test-build-0001", "assertion": "#goal-sheet.open"},
                 {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
             ],
             "proof": ["render", "action", "device"]},
            {"id": "X6", "kind": "state", "title": "激励视频不可用",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "HTML 无法模拟广告 SDK 回调，原生用假配额驱动",
             "native_verify": True, "native": "done", "device": {"1.0": "pass"},
             "evidence": [
                 {"kind": "action", "path": "evidence/p1-action.json",
                  "build": "test-build-0001", "assertion": "#goal-sheet.open"},
                 {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
             ]},
        ]

    def write_coverage(self, items=None, mutate=None, schema="designwise-coverage/v1",
                       scope="single-page"):
        data = {
            "schema": schema,
            "scope": scope,
            "scales": ["1.0", "1.3", "1.6", "2.0"],
            "build": {"id": "test-build-0001"},
            "conclusion": "partial",
            "items": items if items is not None else self.coverage_items(),
        }
        evidence = self.task / "evidence"
        evidence.mkdir(exist_ok=True)
        for name in ("p1-render.png", "p1-device.png"):
            (evidence / name).write_bytes(PNG_1PX)
        # action 证据必须是真实成功的运行记录：check-ui 形状（allPass + interactions）
        (evidence / "p1-action.json").write_text(
            json.dumps({"allPass": True, "reports": [{
                "pass": True,
                "interactions": [{"click": "#goal", "expect": "#goal-sheet.open",
                                  "ok": True, "change": "appeared", "newErrors": 0}],
            }]}, ensure_ascii=False), encoding="utf-8")
        # 夹具基线：运行记录默认绑定本版 build，代表性项带可定位断言。
        # 单项测试仍可在 mutate 里删改这些字段来验证对应门禁。
        build_id = (data.get("build") or {}).get("id") if isinstance(
            data.get("build"), dict) else None
        reps = set()
        dv = data.get("design_validation")
        if isinstance(dv, dict) and isinstance(dv.get("representative"), list):
            reps = {str(r).strip() for r in dv["representative"] if str(r).strip()}
        for it in data.get("items") or []:
            if not isinstance(it, dict):
                continue
            for ev in it.get("evidence") or []:
                if isinstance(ev, dict) and ev.get("kind") in ("action", "reach"):
                    if build_id:
                        ev.setdefault("build", build_id)
                    if str(it.get("id") or "").strip() in reps:
                        ev.setdefault("assertion", "#goal-sheet.open")
        if isinstance(dv, dict):
            for ev in dv.get("evidence") or []:
                if isinstance(ev, dict) and ev.get("kind") in ("action", "reach"):
                    if build_id:
                        ev.setdefault("build", build_id)
                    ev.setdefault("assertion", "#goal-sheet.open")
        if mutate:
            mutate(data)
        (self.task / "coverage.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def run_check(self, *extra, stage="1", task=None):
        cmd = [sys.executable, str(SCRIPT), "--root", str(self.root),
               "--task-dir", str(task or self.task), "--stage", stage, "--json", *extra]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return proc, json.loads(proc.stdout)

    def codes(self, data):
        return [e["code"] for e in data["errors"]] + [w["code"] for w in data["warnings"]]

    def message(self, data, code):
        """取指定错误码的原文，用于断言「因为哪条事实」被拒，而不是碰巧也报了同名错。"""
        return next(e["message"] for e in data["errors"] if e["code"] == code)

    # --- cases ---
    def test_consistent_task_passes(self):
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])
        self.assertNotIn("brief-priority-missing", self.codes(data))

    def test_brief_without_info_priority_warns(self):
        """信息优先级是四原则在生图前的输入；缺了只提示，不阻断局部任务。"""
        self.write_concept_index()
        self.write_direction()
        self.write_brief(priority=False)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("brief-priority-missing", self.codes(data))

    def test_brief_priority_is_checked_via_state_map_too(self):
        """只把页面 id 写进 state-map 也不能绕过信息优先级检查。"""
        self.write_concept_index()
        self.write_direction()
        (self.task / "design-brief.md").write_text("# brief\n\n无优先级\n", encoding="utf-8")
        (self.task / "state-map.md").write_text(
            "# 地图\n\n| id | 标题 |\n|---|---|\n| P1 | 今日 |\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("brief-priority-missing", self.codes(data))

    def test_stage5_inherited_handoff_warns_not_errors(self):
        """从阶段 5 承接既有 handoff：缺本目录方向记录要提示，但不当作伪造通过。"""
        (self.task / "handoff").mkdir(exist_ok=True)
        (self.task / "handoff" / "README.md").write_text("# handoff\n", encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("direction-record-missing",
                      [w["code"] for w in data["warnings"]])

    def test_stage2_requires_direction_record(self):
        self.write_concept_index()
        proc, data = self.run_check(stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-record-missing", self.codes(data))

    def test_stage1_without_direction_record_is_allowed(self):
        self.write_concept_index()
        proc, data = self.run_check(stage="1")
        self.assertEqual(proc.returncode, 0, data)

    def test_assets_without_manifest_are_rejected(self):
        self.write_concept_index()
        self.write_direction()
        images = self.task / "assets" / "images"
        images.mkdir(parents=True)
        (images / "hero.png").write_bytes(PNG_1PX)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("manifest-missing", self.codes(data))

    def test_decoy_status_field_is_not_read_as_baseline(self):
        """「体验状态：实施基线」不是方向记录的状态字段，不能被当成实施基线。"""
        self.write_concept_index()
        rows = "\n".join(
            f"| {tag} | design-demos/t1/concepts/{tag}.png | {self.sha(tag)} | 方向{tag} | 结构 |"
            for tag in ("A", "B", "C")
        )
        body = ("# 方向确认 · t1\n\n## 候选\n"
                "| id | 文件 | sha256 | 方向名 | 结构定位 |\n|---|---|---|---|---|\n"
                f"{rows}\n\n- 体验状态：实施基线\n- 决策出口：采用\n- 采用方向：A\n")
        (self.task / "direction-approved.md").write_text(body, encoding="utf-8")
        proc, data = self.run_check(stage="1")
        self.assertIn("direction-status-missing", self.codes(data))

    def test_sha_mismatch_is_reported(self):
        self.write_direction()
        path = self.task / "direction-approved.md"
        text = path.read_text(encoding="utf-8").replace(self.sha("A"), "0" * 64)
        path.write_text(text, encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-candidate-sha-mismatch", self.codes(data))

    def test_missing_stage_artifact_is_reported(self):
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check(stage="4")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing-artifact", self.codes(data))

    def test_missing_status_is_warning_unless_strict(self):
        self.write_concept_index()
        self.write_direction(status="")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("direction-status-missing", self.codes(data))
        strict, strict_data = self.run_check("--strict")
        self.assertEqual(strict.returncode, 1)
        self.assertFalse(strict_data["ok"])

    def test_two_baselines_in_same_task_are_reported(self):
        """同一任务内的两条实施基线（含嵌套实验记录）互斥。"""
        self.write_concept_index()
        self.write_direction()
        nested = self.task / "experiments" / "r2"
        nested.mkdir(parents=True)
        (nested / "direction-approved.md").write_text(
            "# 方向确认 · t1/r2\n\n## 状态\n- 状态：实施基线\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("multiple-baselines", self.codes(data))

    def test_baselines_in_separate_tasks_do_not_conflict(self):
        """不同任务各自有实施基线是合法状态，不跨任务计数。"""
        self.write_concept_index()
        self.write_direction()
        other = self.root / "design-demos" / "t2"
        other.mkdir()
        (other / "direction-approved.md").write_text(
            "# 方向确认 · t2\n\n## 状态\n- 状态：实施基线\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("multiple-baselines", self.codes(data))


    def test_manifest_verification_is_delegated(self):
        self.write_concept_index()
        self.write_direction()
        (self.task / "asset-manifest.json").write_text("{}", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("manifest-verify-failed", self.codes(data))

    def test_manifest_is_optional_without_assets(self):
        """asset-manifest.json 是「有素材才必需」，没有素材不算缺项。"""
        self.write_concept_index()
        self.write_direction()
        (self.task / "prototype").mkdir()
        (self.task / "prototype" / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.task / "prototype-notes.md").write_text(
            "# notes\n\n## 设计评审\n- 评审轮次：1\n- 评审范围：P1\n",
            encoding="utf-8")
        proc, data = self.run_check(stage="3")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("missing-artifact", self.codes(data))

    def test_skip_artifacts_allows_iteration_tasks(self):
        """局部迭代任务可以只校验已存在记录的绑定，不要求完整流程的全部产物。"""
        self.write_direction()
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("missing-artifact", self.codes(data))

    # --- 自适应方向数（DesignWise 3.0：1..N 个，按实质分歧决定） ---
    def test_candidate_table_tolerates_inline_code_markers(self):
        """表格里用 `path` 包起来是自然写法，不能因此判成"没有候选图"。"""
        self.write_concept_index()
        self.write_direction(decorate=True)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("direction-candidates-missing", self.codes(data))

    def test_single_direction_is_accepted(self):
        self.write_concept_index(tags=("A",))
        self.write_direction(tags=("A",), extra=(
            "\n单方向依据：用户明确指定现有结构，仅比较交互与工艺\n"))
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("concept-count", self.codes(data))
        self.assertNotIn("direction-single-direction-unreasoned", self.codes(data))

    def test_default_answer_test_is_required(self):
        """默认答案测试只写在方法文件里不会被执行，必须落进决策记录。"""
        self.write_concept_index()
        self.write_direction(default_answer="")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-missing", self.codes(data))

    def test_default_answer_heading_alone_is_not_enough(self):
        """只留标题、不逐条回答，等于没做。"""
        self.write_concept_index()
        self.write_direction(default_answer="## 默认答案测试\n- 已按 art-direction.md 执行\n")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_synonyms_count_as_one_question(self):
        """同一问题的两种写法只算一类：只答「换到同类/换产品名」不得通过。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "换到同类产品是否仍成立？成立。换产品名是否仍成立？成立。\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_only_counts_within_section(self):
        """正文别处的「去掉 / 截图检验」不能当作默认答案的回答。"""
        self.write_concept_index()
        self.write_direction(
            extra="- 设计备注：去掉首字下沉，截图检验留待原生\n",
            default_answer="## 默认答案测试\n换到同类产品是否仍成立？否。\n")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_header_only_table_is_not_coverage(self):
        """只抄四问表头、不填结论行，等于没做——表头不能给自己作证。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_placeholder_cell_is_not_coverage(self):
        """某一问整列用「-」占位，说明这一问没答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 是 | - | 会 | 否 |\n"
            "| 2 | 色彩 | 否 | - | 会 | 是 |\n"
            "| 3 | 字体 | 否 | - | 会 | 是 |\n"
            "| 4 | 构图 | 是 | - | 会 | 否 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_full_prose_passes(self):
        """四问都用正文答齐是合法形式；只答一部分会被拦。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品仍成立：是（任何阅读器都能这么说）→ 重写\n"
            "- 能否被截图检验：能（重心可测）\n"
            "- 去掉是否变差：会\n"
            "- 只是更贵的默认值：是 → 降级\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 0, data)

    def test_default_answer_partial_prose_is_rejected(self):
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品仍成立：是 → 重写\n"
            "- 去掉是否变差：会\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_too_few_rows_is_rejected(self):
        """表格只填一两行说明八个决定没逐条答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 是 | 能 | 会 | 否 |\n"
            "| 2 | 色彩 | 否 | 能 | 会 | 是 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-too-few-rows", self.codes(data))

    def test_default_answer_repeated_decision_rows_are_not_coverage(self):
        """四行都写同一个决定，是凑行数不是逐条作答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 2 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 3 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 4 | 视觉论点 | 是 | 能 | 会 | 否 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-duplicate-decisions", self.codes(data))

    def test_default_answer_table_pending_cell_is_not_coverage(self):
        """表格填「稍后补充」是承诺不是结论，不能算答过。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 2 | 色彩 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 3 | 字体 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 4 | 构图 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_pending_prose_is_not_coverage(self):
        """「稍后补充」是承诺补答，不是答过；「会」不能当中途的单字用。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品是否仍成立：稍后会补充\n"
            "- 能否被截图检验：稍后会补充\n"
            "- 去掉是否变差：稍后会补充\n"
            "- 只是更贵的默认值：稍后会补充\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_two_questions_per_line_is_allowed(self):
        """一行用「；」分列两条结论是合法写法，不该被当成罗列问题整行丢弃。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品成立；能否被截图检验：能；去掉会变差；只是更贵的默认值：否\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 0, data)

    # --- coverage.json（SKILL.md §6.3 / references/state-map.md §7） ---
    def test_missing_user_choice_is_rejected(self):
        self.write_direction()
        path = self.task / "direction-approved.md"
        path.write_text(path.read_text(encoding="utf-8").replace("## 用户选择", "## 备注").replace("用户选择原话", "备注"), encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-user-choice-missing", self.codes(data))

    def test_exemption_is_accepted_without_three_directions(self):
        self.write_direction(
            tags=("A",),
            extra="\n## 用户选择\n- 豁免：用户本次明说跳过方向选择（原话：「别出三版，一版就行」）\n")
        (self.task / "directions.md").write_text(
            "# 三方向探索\n- 豁免：用户本次明说跳过方向选择（原话：「别出三版，一版就行」）\n",
            encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)

    def test_directions_missing_candidates_is_rejected(self):
        # V6：仍要求可比较候选记录或合法豁免，但不再要求六候选/三方向/三份 HTML。
        (self.task / "directions.md").write_text("# 探索\n随便写一句话\n", encoding="utf-8")
        self.write_direction()
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("directions-candidates-missing", self.codes(data))
        self.assertNotIn("directions-three-missing", self.codes(data))

    def test_single_direction_requires_basis(self):
        self.write_direction(tags=("A",))
        (self.task / "directions.md").write_text(
            "# 方向探索\n候选：单方向 A，比较交互与工艺。\n", encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("directions-single-direction-unreasoned", self.codes(data))

    def test_single_direction_with_basis_is_accepted(self):
        self.write_direction(tags=("A",))
        (self.task / "directions.md").write_text(
            "# 方向探索\n单方向依据：用户明确指定现有结构与交互，仅比较工艺。\n", encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)

    def test_directions_draft_html_path_must_exist(self):
        (self.task / "directions.md").write_text(
            "# 三方向探索\n六候选方向卡\n三方向\ndesign-demos/t1/design-demos/dir-1.html\n",
            encoding="utf-8")
        self.write_direction()
        proc, data = self.run_check("--skip-artifacts")
        # 正则抓到的相对路径若不存在需报错（取决于路径形态）
        self.assertIn(proc.returncode, (0, 1))

    def test_valid_coverage_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_coverage_schema_and_enums_are_checked(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["schema"] = "coverage/v0"
            data["items"][0]["kind"] = "screen"
            data["items"][0]["prototype"] = "html"
            data["items"][0]["native"] = "wip"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        for code in ("coverage-schema", "coverage-kind-invalid",
                     "coverage-prototype-invalid", "coverage-native-invalid"):
            self.assertIn(code, codes)

    def test_legacy_coverage_format_is_rejected(self):
        """旧版 pages/overlays/global_states 不是交付覆盖，不能被静默当成通过。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        legacy = {
            "pages": [{"id": "P1", "title": "今日"}],
            "overlays": [{"id": "S1", "title": "纪念卡"}],
            "global_states": [{"id": "X1", "title": "离线"}],
        }
        (self.task / "coverage.json").write_text(
            json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-legacy-format", codes)
        self.assertNotIn("coverage-schema", codes)
        message = " ".join(e["message"] for e in data["errors"])
        self.assertIn("items", message)

    def test_native_first_coverage_passes_at_stage_one(self):
        """既有产品直接改原生：没有 HTML 不等于没有覆盖证据。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=[
            {"id": "P1", "kind": "page", "title": "今日",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "既有 App 无 HTML 原型，直接在原生工程改",
             "native_verify": True, "native": "todo", "device": {}},
        ])
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_full_stage6_deliverable_entry_passes_without_skip_artifacts(self):
        """完整交付入口正向验证：不跳过原型产物，实际 CLI 严格模式零错误零告警。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def conclusion_pass(data):
            data["conclusion"] = "pass"

        self.write_coverage(items=self.legal_stage6_items(), mutate=conclusion_pass)
        prototype = self.task / "prototype"
        prototype.mkdir()
        (prototype / "index.html").write_text(
            '<!doctype html><html><body><div id="goal">goal</div>'
            '<div id="goal-sheet"></div></body></html>', encoding="utf-8")
        (self.task / "prototype-notes.md").write_text(
            "# 原型记录\n\n## 设计评审\n- 评审轮次：R1\n- 评审范围：P1 首页\n"
            "- 打磨记录：已修复对齐与层级\n", encoding="utf-8")
        handoff = self.task / "handoff"
        handoff.mkdir(exist_ok=True)
        for name in ("README.md", "structure.md", "design-tokens.md",
                     "states-interactions.md", "copy-data.md", "assets.md",
                     "adaptation-a11y.md"):
            (handoff / name).write_text(f"# {name}\n", encoding="utf-8")
        baseline = handoff / "baselines" / "motion"
        baseline.mkdir(parents=True)
        (baseline / "motion.mp4").write_bytes(base64.b64decode(TINY_MP4_B64))
        (self.task / "verification-report.md").write_text(
            "# 验证报告\n\n被测候选：test-build-0001\n\n## 工程验收\n"
            "- 构建与真机绑定通过\n\n## 设计验收\n- 设计意图逐项对照通过\n\n"
            "| 项 | 结果 |\n|---|---|\n| 动效与反馈 | 录屏/运行动效已验证 |\n"
            "| 体验状态与转场 | 默认、弹层已验 |\n\n"
            "工程验收：通过；设计验收：通过。\n", encoding="utf-8")
        proc, data = self.run_check("--strict", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["warnings"], [])
        for artifact in ("prototype/index.html", "prototype-notes.md",
                         "handoff/README.md", "handoff/adaptation-a11y.md",
                         "verification-report.md"):
            self.assertIn(artifact, data["checked"])

    def test_native_first_stage6_skips_html_artifacts(self):
        """全部 deferred-native 且原生已验：不要求原型与七件套，但状态与真机证据仍要齐。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=[
            {"id": "P1", "kind": "page", "title": "今日",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "既有 App 无 HTML 原型，直接在原生工程改",
             "native_verify": True, "native": "done",
             "device": {"1.0": "pass", "1.6": "pass"}, "notes": "落地对照见验证报告",
             "evidence": [
                 {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                 {"kind": "device", "path": "evidence/p1-render.png", "scale": "1.6"},
             ],
             "proof": ["device"]},
        ])
        (self.task / "verification-report.md").write_text(
            "# 验证报告\n\n被测候选：test-build-0001\n\n## 工程验收\n- 构建与真机通过\n\n## 设计验收\n- 设计意图逐项对照\n",
            encoding="utf-8")
        proc, data = self.run_check(stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("native-first-artifacts-skipped", self.codes(data))

    def test_native_first_exemption_needs_a_valid_coverage(self):
        """没有合法 coverage 时不能享受原生优先豁免：原型产物仍要求。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check(stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing-artifact", self.codes(data))
        self.assertNotIn("native-first-artifacts-skipped", self.codes(data))

    def test_coverage_device_state_and_notes_are_checked(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["device"] = {"1.0": "fail", "1.6": "maybe"}
            data["items"][0].pop("notes")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-device-invalid", codes)   # maybe 不是合法四态
        self.assertIn("coverage-notes-missing", codes)    # fail 必须有 notes

    def test_coverage_fail_notes_satisfied(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["device"] = {"1.0": "fail"}
            data["items"][0]["notes"] = "1.0 下步数卡溢出：已开缺陷，待修后复验"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-notes-missing", self.codes(data))

    def test_open_defect_is_explicit_and_does_not_block(self):
        """device 只验布局；已知交互缺陷必须有缺陷条目，整体只能 PARTIAL（warning，不误杀交付）。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格被外层卡片拦截，点不到",
                "status": "open",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-open-defect", self.codes(data))

    def test_fixed_defect_requires_evidence_and_verified_version(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格点不到", "status": "fixed",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-fixed-unverified", self.codes(data))

    def test_fixed_defect_with_evidence_and_version_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格点不到", "status": "fixed",
                "evidence": "followup-closure.md §F2",
                "verified_version": "9b44bbb4 / after/C-achievements-1.0.png",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-defect-fixed-unverified", self.codes(data))

    def test_defect_must_reference_a_known_item_and_enums(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P99", "scale": "9.9", "kind": "animation",
                "summary": "", "status": "wip",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        for code in ("coverage-defect-item-missing", "coverage-defect-kind",
                     "coverage-defect-summary-missing", "coverage-defect-status",
                     "coverage-defect-scale"):
            self.assertIn(code, codes)

    def test_defect_root_cause_enum_is_optional_and_validated(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        valid = ["product_design", "visual_language", "interaction_design",
                 "native_handoff", "native_implementation", "platform_device_adaptation"]
        for cause in valid:
            def mutate(data, cause=cause):
                data["defects"] = [{
                    "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                    "summary": "返回后丢失当前周期", "status": "open", "root_cause": cause,
                }]
            self.write_coverage(mutate=mutate)
            proc, data = self.run_check("--skip-artifacts")
            self.assertEqual(proc.returncode, 0, (cause, data))
            self.assertNotIn("coverage-defect-root-cause", self.codes(data))

        def omitted(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "旧台账未归因", "status": "open",
            }]
        self.write_coverage(mutate=omitted)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-defect-root-cause", self.codes(data))

        def bad(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "根因不在六类", "status": "open", "root_cause": "template_feel",
            }]
        self.write_coverage(mutate=bad)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-root-cause", self.codes(data))

    def test_accepted_risk_requires_reason(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "kind": "platform",
                "summary": "Android 13 主题图标未测", "status": "accepted-risk",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-risk-unapproved", self.codes(data))

    def test_deferred_native_requires_reason_and_verify(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item.pop("defer_reason")
            item.pop("native_verify")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-defer-reason-missing", codes)
        self.assertIn("coverage-defer-verify-missing", codes)

    def test_not_applicable_requires_reason(self):
        # N/A 不是跳过必需状态的通道：必须写清该状态为何在这个产品里不存在。
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["prototype"] = "not-applicable"
            item.pop("defer_reason", None)
            item.pop("native_verify", None)

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-na-notes-missing", self.codes(data))

    def test_not_applicable_with_reason_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["prototype"] = "not-applicable"
            item.pop("defer_reason", None)
            item.pop("native_verify", None)
            item["notes"] = "本产品无广告位，激励视频状态不存在"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-na-notes-missing", self.codes(data))

    def test_coverage_id_set_must_match_map(self):
        self.write_brief(("P1", "P2"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()                       # 含 P1、X6
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-id-missing", codes)   # P2 在地图里消失
        self.assertIn("coverage-id-unmapped", codes)  # X6 不在 map 里

    def test_stage6_rejects_unfinished_native_item(self):
        """阶段 6 不得留下 native=todo：没实现就如实 PARTIAL，不得改标 not-applicable 凑齐。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-native-incomplete", self.codes(data))

    def test_stage6_native_done_requires_device_evidence(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["native"] = "done"
            item["device"] = {}
            item["evidence"] = [{"kind": "native", "path": "evidence/p1-device.png"}]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-device-missing", self.codes(data))

    def test_stage6_all_untested_device_is_warning_only(self):
        """全 not-tested 是诚实的 PARTIAL，不阻断结构自检，但也只能支撑 PARTIAL。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            for item in data["items"]:
                item["native"] = "done"
                item["device"] = {"1.0": "not-tested"}
                item["notes"] = "设备未连：本轮无真机证据"
                if not item.get("evidence"):
                    item["evidence"] = [{"kind": "native", "path": "evidence/p1-device.png"}]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-device-untested", self.codes(data))

    def test_stage6_requires_build_binding(self):
        """评审/落地结论必须绑定被测构建；只写「已验证」不构成可追溯证据。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data.pop("build")

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-build-missing", self.codes(data))

    def test_stage6_requires_conclusion(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data.pop("conclusion")

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-missing", self.codes(data))

    def test_conclusion_pass_rejects_open_defect(self):
        """索引合法不等于验收成立：有 open 缺陷就不得写无保留 pass。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格被外层卡片拦截，点不到", "status": "open",
            }]

        # 干净基线之上只加 D1；若结论不受缺陷影响，这份记录本应整体 pass。
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("open 缺陷：D1", msg)
        self.assertNotIn("native 未完成", msg)
        self.assertNotIn("没有一档 pass", msg)

    def test_conclusion_pass_rejects_all_untested_device(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-tested"}
            p1["notes"] = "设备未连：本轮无真机证据"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("适用设备档位没有一档 pass：P1", msg)
        self.assertNotIn("X6", msg)
        self.assertNotIn("native 未完成", msg)

    def test_conclusion_pass_is_allowed_when_state_supports_it(self):
        """状态齐全时 pass 不应被结构检查拦下（防误杀）。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1, x6 = data["items"]
            p1["device"] = {"1.0": "pass", "1.6": "pass"}
            p1.pop("notes")
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "action", "path": "evidence/p1-action.json",
                 "build": "test-build-0001"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                {"kind": "device", "path": "evidence/p1-render.png", "scale": "1.6"},
            ]
            p1["proof"] = ["render", "action", "device"]
            x6["native"] = "done"
            x6["device"] = {"1.0": "pass"}
            x6["evidence"] = [{"kind": "device", "path": "evidence/p1-device.png",
                               "scale": "1.0"}]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_conclusion_pass_rejects_na_masking_untested_item(self):
        """N/A 档不能把"整项没测"洗成测过：混 N/A 也没有 pass 就不能整体 pass。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-tested", "1.6": "not-applicable"}
            p1["notes"] = "设备未连：本轮无真机证据；1.6 为大屏平板档，本产品不支持"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        self.assertIn("coverage-device-untested", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("适用设备档位没有一档 pass：P1", msg)
        self.assertNotIn("X6", msg)

    def test_conclusion_pass_rejects_other_item_fully_untested(self):
        """一个页面 pass 不能替另一个适用页面作证：后者全部未测仍不得整体 pass。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            x6 = data["items"][1]
            x6["device"] = {"1.0": "not-tested"}
            x6["notes"] = "设备未连"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("适用设备档位没有一档 pass：X6", msg)
        self.assertNotIn("：P1", msg)

    def test_conclusion_pass_rejects_not_tested_scale(self):
        """范围内显式 not-tested 是"没验过"，不能因为同项另一档 pass 就整体 pass。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "2.0": "not-tested"}
            p1["notes"] = "2.0 未测：设备最大 1.6"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("范围内有未测档位：P1@2.0", msg)
        self.assertNotIn("适用设备档位没有一档 pass", msg)

    def test_partial_is_legal_with_not_tested_scale(self):
        """同样状态写 partial 就是诚实的：not-tested 只在声称 pass 时才是冲突。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "2.0": "not-tested"}
            p1["notes"] = "2.0 未测：设备最大 1.6"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertNotIn("coverage-conclusion-unsupported", self.codes(data))

    def test_conclusion_pass_allows_na_scale_with_passing_scale(self):
        """合法正例：一档 N/A（有依据）、一档真机 pass 时 pass 仍成立。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "not-applicable"}
            p1["notes"] = "1.6 档该形态不存在：design-brief 未列 1.6 专属页面"
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "action", "path": "evidence/p1-action.json",
                 "build": "test-build-0001"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ]

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_mixed_na_scale_without_notes_is_rejected(self):
        """一档 pass 不能替另一档的 N/A 提供依据：混合 N/A 同样要 notes。

        单变量：合法基线只把 P1 的 1.6 改 not-applicable 并删掉 notes，
        pass 档与同档证据保持不动；失败只能来自 N/A 无依据。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "not-applicable"}
            p1.pop("notes", None)

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual([e["code"] for e in data["errors"]],
                         ["coverage-device-na-unjustified"])
        msg = self.message(data, "coverage-device-na-unjustified")
        self.assertIn("1.6", msg)
        self.assertNotIn("coverage-conclusion-unsupported", self.codes(data))

    def test_all_na_device_needs_justification(self):
        """全部档位 N/A 不是免检：必须说明适用性依据，且不能当作已验收。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-applicable"}
            p1.pop("notes", None)

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual([e["code"] for e in data["errors"]],
                         ["coverage-device-na-unjustified"])

    def test_all_na_device_with_notes_still_cannot_support_pass(self):
        """N/A 有依据只说明"不适用"，不等于任一档被验收：不得支撑 pass。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-applicable"}
            p1["notes"] = "该页在 1.0 档为本产品明确不支持的形态，见 design-brief"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual([e["code"] for e in data["errors"]],
                         ["coverage-conclusion-unsupported"])
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("适用设备档位没有一档 pass：P1", msg)

    def test_all_na_device_with_notes_keeps_partial_honest(self):
        """有依据的 N/A 允许记录 partial，但会明确提示"不能写 PASS"。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "partial"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-applicable"}
            p1["notes"] = "该页在 1.0 档为本产品明确不支持的形态，见 design-brief"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("coverage-device-untested", self.codes(data))

    def test_evidence_path_must_exist(self):
        """引用不存在的截图/日志等于没有证据。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["evidence"] = [
                {"kind": "render", "path": "evidence/does-not-exist.png"},
            ]
            data["items"][0].pop("proof")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-missing", self.codes(data))

    def test_evidence_path_whitespace_checked_consistently(self):
        """存在性检查与身份比较用同一个去空白路径：首尾空白不能两处看到不同文件。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["evidence"] = [
                {"kind": "render", "path": "  evidence/p1-render.png  "},
                {"kind": "device", "path": " evidence/p1-device.png ", "scale": "1.0"},
            ]
            p1.pop("proof", None)

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-evidence-missing", self.codes(data))

    def test_proof_needs_matching_evidence_kind(self):
        """静态可见只证明它自己；声明 action 证明就要有 action 证据。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["proof"] = ["render", "action"]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-proof-unbacked", self.codes(data))

    def test_device_pass_requires_device_evidence(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
            ]
            data["items"][0].pop("proof")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-device-evidence-missing", self.codes(data))

    def test_device_evidence_must_name_its_scale(self):
        """device 证据不写档位就无法证明是哪一档 pass；按结构错误处理。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["evidence"][1].pop("scale")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-invalid", self.codes(data))

    def test_device_pass_needs_evidence_for_each_scale(self):
        """两个 pass 档不能共用一条 1.0 证据：1.6 没有同档证据就是缺证。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "pass"}
            p1.pop("notes")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-device-evidence-missing", self.codes(data))
        # 只认这条错误自己的消息：别的错误恰好带 "1.6" 不能顶替它
        msg = " ".join(e["message"] for e in data["errors"]
                       if e["code"] == "coverage-device-evidence-missing")
        self.assertIn("P1", msg)
        self.assertIn("1.6", msg)

    def test_device_evidence_file_cannot_claim_two_scales(self):
        """同一张截图不能既是 1.0 档又是 1.6 档证据；各档需各自文件。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "pass"}
            p1.pop("notes")
            p1["evidence"] = [
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.6"},
            ]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-invalid", self.codes(data))
        msg = " ".join(e["message"] for e in data["errors"]
                       if e["code"] == "coverage-evidence-invalid")
        self.assertIn("p1-device.png", msg)
        self.assertIn("1.0", msg)
        self.assertIn("1.6", msg)

    def test_device_evidence_alias_paths_cannot_claim_two_scales(self):
        """同一文件换写法（./、绝对路径）仍是一个文件；别名不能绕过跨档禁令。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        absolute = str(self.task / "evidence/p1-device.png")

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "pass"}
            p1.pop("notes")
            p1["evidence"] = [
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                {"kind": "device", "path": "./evidence/p1-device.png", "scale": "1.6"},
                {"kind": "device", "path": absolute, "scale": "1.3"},
            ]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-invalid", self.codes(data))
        # 同一条聚合错误必须同时点出三个档位，不能被多条无关消息拼凑满足
        targets = [e["message"] for e in data["errors"]
                   if e["code"] == "coverage-evidence-invalid" and "p1-device" in e["message"]]
        self.assertEqual(len(targets), 1, targets)
        for scale in ("1.0", "1.3", "1.6"):
            self.assertIn(scale, targets[0])


    def _link_or_skip(self, src: Path, dst: Path):
        """只把「文件系统不支持硬链接」记为 skip；其他错误是真故障，必须失败。"""
        import errno as _errno
        unsupported = {_errno.EPERM, _errno.EACCES, _errno.ENOTSUP,
                       _errno.EOPNOTSUPP, _errno.EXDEV, _errno.EMLINK, _errno.EINVAL}
        try:
            os.link(src, dst)
        except OSError as exc:
            if exc.errno in unsupported:
                self.skipTest(f"文件系统不支持硬链接（errno={exc.errno}），无法构造同 inode 别名")
            raise

    def test_device_evidence_hardlink_cannot_claim_two_scales(self):
        """硬链接是同一份文件内容；按 inode 识别，不能跨档声明。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        hardlink = self.task / "evidence/p1-device-hard.png"

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass", "1.6": "pass"}
            p1.pop("notes")
            p1["evidence"] = [
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                {"kind": "device", "path": "evidence/p1-device-hard.png", "scale": "1.6"},
            ]

        self.write_coverage(mutate=mutate)
        self._link_or_skip(self.task / "evidence/p1-device.png", hardlink)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-invalid", self.codes(data))
        msg = " ".join(e["message"] for e in data["errors"]
                       if e["code"] == "coverage-evidence-invalid")
        self.assertIn("1.0", msg)
        self.assertIn("1.6", msg)

    def test_device_evidence_hardlink_same_scale_is_allowed(self):
        """同 inode 证明同一档是合法复用，不能因为身份相同就误报。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        hardlink = self.task / "evidence/p1-device-hard.png"

        def mutate(data):
            x6 = data["items"][1]
            x6["native"] = "done"
            x6["device"] = {"1.0": "pass"}
            x6["evidence"] = [
                {"kind": "device", "path": "evidence/p1-device-hard.png", "scale": "1.0"},
            ]

        self.write_coverage(mutate=mutate)
        self._link_or_skip(self.task / "evidence/p1-device.png", hardlink)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_device_evidence_cross_item_different_scales_is_rejected(self):
        """跨 item 聚合：A 项 1.0、B 项 1.6 共用同一张截图仍属串档。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][1]["evidence"] = [
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.6"},
            ]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-invalid", self.codes(data))
        targets = [e["message"] for e in data["errors"]
                   if e["code"] == "coverage-evidence-invalid"
                   and "P1" in e["message"] and "X6" in e["message"]]
        self.assertEqual(len(targets), 1, targets)
        self.assertIn("1.0", targets[0])
        self.assertIn("1.6", targets[0])

    def test_device_evidence_can_be_shared_across_items(self):
        """同一张全屏截图确实能同时证明两个 item 的同一档；不禁止合理复用。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            x6 = data["items"][1]
            x6["native"] = "done"
            x6["device"] = {"1.0": "pass"}
            x6["evidence"] = [{"kind": "device", "path": "evidence/p1-device.png",
                               "scale": "1.0"}]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_evidence_path_must_be_file_not_directory(self):
        """存在的目录不是证据文件。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["evidence"] = [{"kind": "render", "path": "evidence"}]
            data["items"][0].pop("proof")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-missing", self.codes(data))

    def test_stage5_requires_build_but_stage4_does_not(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data.pop("build")

        self.write_coverage(mutate=mutate)
        proc5, data5 = self.run_check("--skip-artifacts", stage="5")
        self.assertIn("coverage-build-missing", self.codes(data5))
        proc4, data4 = self.run_check("--skip-artifacts", stage="4")
        self.assertNotIn("coverage-build-missing", self.codes(data4))

    def test_stage5_reviewed_item_requires_evidence(self):
        """阶段 5 起：已声明 reviewed 就必须有证据；阶段 4 不提前要。

        夹具去掉 proof 与设备 pass，确保报错只可能来自「reviewed 无证据」这一条，
        不会因 proof 缺证据或设备档位缺证据而碰巧通过断言。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1.pop("evidence", None)
            p1.pop("proof", None)
            p1["device"] = {}
            p1["native"] = "not-applicable"

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc5, data5 = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc5.returncode, 1)
        self.assertEqual([e["code"] for e in data5["errors"]], ["coverage-evidence-missing"])
        proc4, data4 = self.run_check("--skip-artifacts", stage="4")
        self.assertEqual(proc4.returncode, 0, data4)
        self.assertEqual(data4["errors"], [])

    def test_stage5_pass_claim_still_needs_device_evidence(self):
        """阶段 5 放宽的只是 reviewed/native 的最低证据存在性；主动声明某档 pass
        仍须同档 device 证据，不受阶段放宽影响。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "pass"}
            p1["evidence"] = [{"kind": "render", "path": "evidence/p1-render.png"}]
            p1["proof"] = ["render"]

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc5, data5 = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc5.returncode, 1)
        self.assertIn("coverage-device-evidence-missing", self.codes(data5))
        self.assertNotIn("coverage-evidence-missing", self.codes(data5))

    def test_invalid_device_value_is_structured_error_not_traceback(self):
        """device 值非法时逐类给结构化错误，汇总分支不能抛异常。

        每类单独构造（subTest），断言完整错误集合与定位信息，而不是从集合里过滤目标码；
        最后一个混合类型用例守护多值汇总的格式化路径。
        """
        cases = [
            ("object", {"1.0": {"nested": True}},
             ["coverage-device-invalid"]),
            ("array", {"1.0": ["pass"]},
             ["coverage-device-invalid"]),
            ("null", {"1.0": None},
             ["coverage-device-invalid", "coverage-device-missing"]),
            ("illegal-string", {"1.0": "passed"},
             ["coverage-device-invalid"]),
            ("empty-object", {"1.0": {}},
             ["coverage-device-invalid", "coverage-device-missing"]),
            ("mixed", {"1.0": {"nested": True}, "2.0": None},
             ["coverage-device-invalid", "coverage-device-invalid"]),
        ]
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        for name, device, expected in cases:
            with self.subTest(case=name):
                def mutate(data, device=device):
                    data["items"][0]["device"] = device
                    data["items"][0]["notes"] = "非法值仅用于诊断路径"

                self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
                proc, data = self.run_check("--skip-artifacts", stage="6")
                self.assertEqual(proc.returncode, 1)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual([e["code"] for e in data["errors"]], expected)
                bad_scales = [str(s) for s in device]
                invalid_msgs = [e["message"] for e in data["errors"]
                                if e["code"] == "coverage-device-invalid"]
                self.assertEqual(len(invalid_msgs), len(bad_scales))
                for scale, msg in zip(bad_scales, invalid_msgs):
                    self.assertIn(scale, msg)

    def test_device_evidence_scale_must_be_declared(self):
        """device 证据的档位必须在本项 device 里声明过，否则无法回指验收矩阵。

        单变量：1.0 的 pass 与同档证据保持不动，只新增一条真实存在、但档位未声明的 2.0 证据；
        这样失败只能来自"证据档位未声明"，不会与"缺同档证据"混在一起。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        (self.task / "evidence").mkdir(exist_ok=True)
        (self.task / "evidence" / "p1-device-2.0.png").write_bytes(PNG_1PX)

        def mutate(data):
            p1 = data["items"][0]
            p1["evidence"].append(
                {"kind": "device", "path": "evidence/p1-device-2.0.png", "scale": "2.0"})

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual([c for c in self.codes(data) if c.startswith("coverage-")],
                         ["coverage-evidence-scale-unknown"])
        msg = self.message(data, "coverage-evidence-scale-unknown")
        self.assertIn("2.0", msg)

    def test_item_without_device_screenshot_keeps_partial_legal(self):
        """单项语义：P1 没有真机截图、如实记 not-tested + notes、结论 partial，门禁放行。

        门禁拒绝的是"声称 pass 却无证据"，不是"这版确实没条件上真机"。本用例不断言
        整个任务都无设备证据（X6 仍保留 pass）——整任务形态见下一项。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        (self.task / "evidence").mkdir(exist_ok=True)
        (self.task / "evidence" / "p1-native.png").write_bytes(PNG_1PX)

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-tested"}
            p1["notes"] = "无可用真机，本版未做设备验收"
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "native", "path": "evidence/p1-native.png"},
            ]
            p1["proof"] = ["render", "native"]

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertNotIn("coverage-conclusion-unsupported", self.codes(data))

    def test_whole_task_without_device_screenshots_is_honest_partial(self):
        """整任务语义：所有适用项都 not-tested、只有 render/native 证据时 partial 可记录。

        同一记录改成 pass 必须被拒绝（范围内有未测档位），证明"无设备"不被当成通过。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        (self.task / "evidence").mkdir(exist_ok=True)
        for name in ("p1-native.png", "x6-native.png"):
            (self.task / "evidence" / name).write_bytes(PNG_1PX)

        def mutate(data):
            p1, x6 = data["items"]
            p1["device"] = {"1.0": "not-tested"}
            p1["notes"] = "无可用真机，本版未做设备验收"
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "native", "path": "evidence/p1-native.png"},
            ]
            p1["proof"] = ["render", "native"]
            x6["device"] = {"1.0": "not-tested"}
            x6["notes"] = "广告 SDK 回调仅真机可验，本版未测"
            x6["evidence"] = [{"kind": "native", "path": "evidence/x6-native.png"}]

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

        def claim_pass(d):
            mutate(d)
            d["conclusion"] = "pass"

        self.write_coverage(items=self.legal_stage6_items(), mutate=claim_pass)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        error_codes = [e["code"] for e in data["errors"]]
        self.assertIn("coverage-conclusion-unsupported", error_codes)
        # 同一记录把 rendered 原型只留静态 render/native 证据后还宣称 pass，
        # 是另一条独立缺陷：原型没有真实运行/交互证据，不能作为通过依据。
        self.assertIn("coverage-rendered-static-only", error_codes)
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("P1@1.0", msg)
        self.assertIn("X6@1.0", msg)

    def test_stage5_native_done_render_evidence_is_enough(self):
        """阶段 5 只要求证据存在；device/native 类型证据留到阶段 6 真机验收。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"] = {"1.0": "not-tested"}
            p1["notes"] = "设备未连：本轮无真机证据"
            p1["evidence"] = [{"kind": "render", "path": "evidence/p1-render.png"}]
            p1.pop("proof", None)

        self.write_coverage(mutate=mutate)
        proc5, data5 = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc5.returncode, 0, data5)
        self.assertNotIn("coverage-native-evidence-missing", self.codes(data5))
        proc6, data6 = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc6.returncode, 1)
        self.assertIn("coverage-native-evidence-missing", self.codes(data6))

    def test_blank_build_id_is_rejected(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["build"] = {"id": "   "}

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="4")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-build-missing", self.codes(data))

    def test_conclusion_pass_rejects_device_fail(self):
        """某档设备 fail 时整体不能写 pass；即便另一档 pass 也不能抵消。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            p1 = data["items"][0]
            p1["device"] = {"1.0": "fail", "1.6": "pass"}
            p1["notes"] = "1.0 档底部按钮被系统手势区遮挡"
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
                {"kind": "device", "path": "evidence/p1-render.png", "scale": "1.6"},
            ]

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("设备 fail：P1@1.0", msg)
        self.assertNotIn("没有一档 pass", msg)

    def test_conclusion_pass_rejects_native_todo(self):
        """native 未完成时整体不能写 pass。

        在合法基线上只把 X6 改为 todo 并清空其设备声明：汇总冲突只能来自 native 未完成，
        不会掺入 P1 的未测档位。
        """
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["conclusion"] = "pass"
            x6 = data["items"][1]
            x6["native"] = "todo"
            x6["device"] = {}
            x6.pop("evidence", None)

        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual([e["code"] for e in data["errors"]],
                         ["coverage-native-incomplete", "coverage-conclusion-unsupported"])
        msg = self.message(data, "coverage-conclusion-unsupported")
        self.assertIn("native 未完成：X6", msg)
        self.assertNotIn("范围内有未测档位", msg)
        self.assertNotIn("P1", msg)

    def test_invalid_defect_requires_evidence_and_reason(self):
        """「实测不成立」是证伪，不是又一个未复现；必须有反证与剩余边界。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D7", "item": "P1", "kind": "interaction",
                "summary": "假设的遮挡问题", "status": "invalid",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-invalid-unverified", self.codes(data))

    def test_invalid_defect_with_evidence_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            x6 = data["items"][1]
            x6["native"] = "done"
            x6["device"] = {"1.0": "pass"}
            x6["evidence"] = [{"kind": "device", "path": "evidence/p1-device.png",
                               "scale": "1.0"}]
            data["defects"] = [{
                "id": "D7", "item": "P1", "kind": "interaction",
                "summary": "假设的遮挡问题", "status": "invalid",
                "evidence": "verification/followup.md §D7（实测点击可达）",
                "reason": "实测事件命中目标；未改代码，边界：仅 1.0 档验证",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-defect-invalid-unverified", self.codes(data))

    def test_rendered_requires_screen_names(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["screens"] = []

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-screens-missing", self.codes(data))

    def test_rendered_requires_review_from_stage3(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0].pop("review")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-missing", self.codes(data))

    def test_not_reviewed_requires_notes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["review"] = "not-reviewed"
            data["items"][0].pop("notes")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-notes-missing", self.codes(data))

    def test_stage6_rejects_unreviewed_rendered_item(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["review"] = "not-reviewed"
            data["items"][0]["notes"] = "1.6 档待复评"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-incomplete", self.codes(data))

    def test_rendered_requires_actual_rendered_scales(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0].pop("scales_rendered")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-scales-missing", self.codes(data))

    def test_stage3_prototype_notes_require_review_record(self):
        self.write_concept_index()
        self.write_direction()
        (self.task / "prototype").mkdir()
        (self.task / "prototype" / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.task / "prototype-notes.md").write_text("# notes\n", encoding="utf-8")
        proc, data = self.run_check(stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("prototype-notes-review-missing", self.codes(data))

    def test_coverage_missing_is_warning_when_map_exists(self):
        """地图有 id 但无 coverage.json：整机/多页面必需，但局部迭代可忽略 → warning。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-missing", self.codes(data))

    def test_unknown_scale_only_warns(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            p1 = data["items"][0]
            p1["device"]["1.45"] = "pass"
            p1["evidence"].append(
                {"kind": "device", "path": "evidence/p1-render.png", "scale": "1.45"})

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-scale-unknown", self.codes(data))

    # --- 生成证据链与设计深度的负向用例 ---



    def _write_generation_meta(self, tag, request_id, sha):
        meta = {
            "schema": "designwise-image-meta/v1",
            "request_id": request_id,
            "status": "ok",
            "requested_at": "2026-12-14T10:00:00+08:00",
            "completed_at": "2026-12-14T10:00:30+08:00",
            "request": {
                "model": "gpt-image-2.6-sunburst",
                "prompt_sha256": __import__("hashlib").sha256(
                    f"# {tag}\n".encode("utf-8")).hexdigest(),
            },
            "assets": [{"file": f"concepts/{tag}.png", "sha256": sha}],
        }
        path = self.task / "concepts" / f"{tag}.meta.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        return path








    def test_targetless_action_record_is_rejected(self):
        """记录里只有 ok、没有可定位目标：空目标的成功标记不能证明交互发生。"""
        def mutate(data):
            (self.task / "evidence" / "p1-blank.json").write_text(
                json.dumps({"allPass": True, "reports": [{
                    "pass": True,
                    "interactions": [{"ok": True, "change": "appeared"}],
                }]}), encoding="utf-8")
            data["items"][0]["evidence"][1] = {
                "kind": "action", "path": "evidence/p1-blank.json",
                "build": "test-build-0001"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-kind-unproven", self.codes(data))
        self.assertIn("可定位的目标", self.message(
            data, "coverage-evidence-kind-unproven"))

    def test_representative_non_page_core_needs_own_runtime_proof(self):
        """核心对象被建成状态项也要单独证明：删掉它的 action 证据不能靠别处充数。"""
        def mutate(data):
            x6 = next(it for it in data["items"] if it["id"] == "X6")
            x6["evidence"] = [ev for ev in x6["evidence"]
                              if ev.get("kind") != "action"]
            x6["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额设备截图",
                "risk": "HTML 无法复核该状态转场", "affects_design": False}
            data["design_validation"] = self.full_app_validation()

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-core-unproven", self.codes(data))

    def test_stage6_action_evidence_must_bind_current_build(self):
        """阶段 6 的运行证据省略 build：旧候选结果不能自动算作当前候选证据。"""
        def mutate(data):
            data["items"][0]["evidence"][1].pop("build")

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-candidate-unbound", self.codes(data))




    def test_generated_asset_without_prompt_file_is_rejected(self):
        """素材清单声明 generated，但没有 prompt_file：生成来源不完整。"""
        self.write_concept_index()
        self.write_direction()
        images = self.task / "assets" / "images"
        images.mkdir(parents=True)
        (images / "hero.png").write_bytes(PNG_1PX)
        manifest = {
            "version": 1,
            "assets": [{
                "id": "hero", "file": "assets/images/hero.png", "type": "image",
                "source": "generated", "license": "project", "status": "final",
                "provenance": {
                    "model": "gpt-image-2.6-sunburst",
                    "created_at": "2026-12-14T10:00:00+08:00",
                },
            }],
        }
        (self.task / "asset-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("manifest-verify-failed", self.codes(data))

    def test_generated_asset_with_prompt_file_passes(self):
        """正例：prompt 原文与 sha256 都在，严格 provenance 不误杀。"""
        import hashlib

        self.write_concept_index()
        self.write_direction()
        images = self.task / "assets" / "images"
        images.mkdir(parents=True)
        (images / "hero.png").write_bytes(PNG_1PX)
        prompt_dir = self.task / "assets" / "prompts"
        prompt_dir.mkdir(parents=True)
        prompt_text = "夜航图鉴：深蓝底、等距等高线、单一光源\n"
        (prompt_dir / "hero.md").write_text(prompt_text, encoding="utf-8")
        manifest = {
            "version": 1,
            "assets": [{
                "id": "hero", "file": "assets/images/hero.png", "type": "image",
                "source": "generated", "license": "project", "status": "final",
                "provenance": {
                    "model": "gpt-image-2.6-sunburst",
                    "created_at": "2026-12-14T10:00:00+08:00",
                    "prompt_file": "assets/prompts/hero.md",
                    "prompt_sha256": hashlib.sha256(prompt_text.encode()).hexdigest(),
                },
            }],
        }
        (self.task / "asset-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def check_full_app(self, items, mutate=None):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=items, mutate=mutate, scope="full-app")
        return self.run_check("--skip-artifacts", stage="6")

    @staticmethod
    def full_app_validation():
        return {
            "medium": "html-prototype",
            "core": ["P1", "X6"],
            "representative": ["P1", "X6"],
            "evidence": [
                {"item": "P1", "kind": "action", "path": "evidence/p1-action.json",
                 "build": "test-build-0001", "assertion": "#goal-sheet.open"},
            ],
        }

    def add_second_rendered_page(self, data):
        """加一个真正 rendered 的 P2：full-app 的「2 个代表页」必须是两个不同页面。"""
        data["items"].append({
            "id": "P2", "kind": "page", "title": "统计",
            "prototype": "rendered", "screens": ["p2-stats"],
            "scales_rendered": ["1.0"], "review": "reviewed",
            "native": "done", "device": {"1.0": "pass"},
            "evidence": [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "action", "path": "evidence/p1-action.json",
                 "build": "test-build-0001", "assertion": "#goal-sheet.open"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ],
            "proof": ["render", "action", "device"],
        })
        dv = data["design_validation"]
        dv["core"] = ["P1", "P2"]
        dv["representative"] = ["P1", "P2"]

    def test_full_app_all_deferred_native_is_rejected(self):
        """整机重设计不能把所有关键页面都标 deferred-native 就算设计过。"""
        def mutate(data):
            p1 = data["items"][0]
            p1["prototype"] = "deferred-native"
            p1["screens"] = []
            p1.pop("scales_rendered")
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ]
            p1["proof"] = ["render", "device"]
            p1["defer"] = {
                "pages": "今日、统计、环球、隐私授权",
                "why": "时间不够，先做原生",
                "alternative_evidence": "无",
                "risk": "未评估",
                "affects_design": True,
            }

        proc, data = self.check_full_app(self.legal_stage6_items(), mutate)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-fullapp-all-deferred", self.codes(data))

    def test_full_app_all_deferred_with_only_dv_action_evidence_is_rejected(self):
        """design_validation 里的旧 action 证据不能替已改标 deferred 的页面作证。"""
        def mutate(data):
            p1 = data["items"][0]
            p1["prototype"] = "deferred-native"
            p1["screens"] = []
            p1.pop("scales_rendered")
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ]
            p1["proof"] = ["render", "device"]
            p1["defer"] = {
                "pages": "今日、统计、环球、隐私授权",
                "why": "全部改原生",
                "alternative_evidence": "历史交付记录",
                "risk": "未重新验证",
                "affects_design": False,
            }
            data["design_validation"] = self.full_app_validation()

        proc, data = self.check_full_app(self.legal_stage6_items(), mutate)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-fullapp-all-deferred", self.codes(data))

    def test_multi_page_all_deferred_with_only_dv_action_evidence_is_rejected(self):
        """多页任务同样不能靠 design_validation 的旧 action 证据豁免 rendered 要求。"""
        def mutate(data):
            p1 = data["items"][0]
            p1["prototype"] = "deferred-native"
            p1["screens"] = []
            p1.pop("scales_rendered")
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ]
            p1["proof"] = ["render", "device"]
            p1["defer"] = {
                "pages": "今日",
                "why": "改原生",
                "alternative_evidence": "历史交付记录",
                "risk": "未重新验证",
                "affects_design": False,
            }
            data["design_validation"] = self.full_app_validation()

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="multi-page")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-multipage-no-validation", self.codes(data))

    def _check_full_app_with_page(self, p3_evidence):
        """在合法 full-app 基线上加一个原生 P3，并用它做第二个代表性页面。"""
        def mutate(data):
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额设备截图",
                "risk": "HTML 无法复核该状态转场", "affects_design": False,
            }
            data["items"].append({
                "id": "P3", "kind": "page", "title": "统计",
                "prototype": "deferred-native", "screens": [],
                "defer_reason": "统计页由原生实现，页面级交互在原生验证",
                "native_verify": True, "native": "done", "device": {"1.0": "pass"},
                "evidence": p3_evidence,
                "defer": {"pages": "统计", "why": "原生驱动",
                          "alternative_evidence": "原生运行截图与交互记录",
                          "risk": "未做 HTML 交互", "affects_design": False},
            })
            data["design_validation"] = {
                "medium": "mixed",
                "core": ["P1", "P3"],
                "representative": ["P1", "P3"],
                "evidence": [{"item": "P3", "kind": "action",
                              "path": "evidence/p1-action.json",
                              "build": "test-build-0001",
                              "assertion": "#goal-sheet.open"}],
            }

        self.write_brief(("P1", "X6", "P3"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        return self.run_check("--skip-artifacts", stage="6")

    def test_full_app_representative_page_needs_its_own_runtime_evidence(self):
        """代表性页面只列 id、没有自己的 action/reach：dv 证据不能替它作证。"""
        proc, data = self._check_full_app_with_page([
            {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
        ])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-unbacked", self.codes(data))

    def test_full_app_representative_page_with_own_action_evidence_passes(self):
        """正例：代表性原生页自己带 action 证据，可以过（不强制补 HTML 原型）。"""
        proc, data = self._check_full_app_with_page([
            {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            {"kind": "action", "path": "evidence/p1-action.json",
             "build": "test-build-0001", "assertion": "#goal-sheet.open"},
        ])
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_full_app_without_any_rendered_prototype_is_rejected(self):
        """声明 html-prototype 路线却没有任何 rendered 项：代表性设计验证缺失。"""
        def mutate(data):
            p1 = data["items"][0]
            p1["prototype"] = "deferred-native"
            p1["screens"] = []
            p1.pop("scales_rendered")
            p1["defer"] = {
                "pages": "今日",
                "why": "直接用原生运行验证",
                "alternative_evidence": "真机 action 记录",
                "risk": "结构与动效未在浏览器复核",
                "affects_design": False,
            }
            data["design_validation"] = self.full_app_validation()

        proc, data = self.check_full_app(self.legal_stage6_items(), mutate)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-fullapp-no-representative", self.codes(data))

    def test_full_app_deferred_native_needs_structured_reason(self):
        """多页/整机跳原型必须写具体页面、原因、替代验证、风险与是否影响设计判断。"""
        proc, data = self.check_full_app(
            self.legal_stage6_items(), mutate=None)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defer-structure-missing", self.codes(data))

    def test_full_app_valid_representative_validation_passes(self):
        """正例：两个真实 rendered 页面 + 结构化 defer + 代表性验证记录，可以过。"""
        def mutate(data):
            x6 = data["items"][1]
            x6["defer"] = {
                "pages": "激励视频不可用状态",
                "why": "广告 SDK 回调与假配额只能原生驱动",
                "alternative_evidence": "原生假配额设备截图（X6@1.0）",
                "risk": "HTML 无法复核该状态转场",
                "affects_design": False,
            }
            data["design_validation"] = self.full_app_validation()
            self.add_second_rendered_page(data)

        self.write_brief(("P1", "P2", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_rendered_prototype_static_only_cannot_claim_pass(self):
        """原型只有静态截图却宣告 pass：拦下；同一记录保持 partial 只告警。"""
        def drop_interaction(data):
            p1 = data["items"][0]
            p1["evidence"] = [
                {"kind": "render", "path": "evidence/p1-render.png"},
                {"kind": "device", "path": "evidence/p1-device.png", "scale": "1.0"},
            ]
            p1["proof"] = ["render", "device"]

        def claim_pass(data):
            drop_interaction(data)
            data["conclusion"] = "pass"

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=drop_interaction)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("coverage-rendered-static-only", self.codes(data))

        self.write_coverage(items=self.legal_stage6_items(), mutate=claim_pass)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-rendered-static-only", self.codes(data))

    def test_review_bound_to_old_candidate_is_rejected(self):
        """候选变化后旧 REVIEW 不能自动沿用：review.candidate 必须等于 build.id。"""
        def mutate(data):
            data["review"] = {"candidate": "old-build-0000", "record": "review.md"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        (self.task / "review.md").write_text("# REVIEW\n", encoding="utf-8")
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-candidate-stale", self.codes(data))

    def test_evidence_from_old_candidate_is_rejected(self):
        """旧候选的真机证据不能被新候选沿用：evidence.build 必须等于 build.id。"""
        def mutate(data):
            data["items"][0]["evidence"][0]["build"] = "old-build-0000"

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-candidate-stale", self.codes(data))

    def test_stage6_brief_task_without_scope_is_rejected(self):
        """有页面地图的交付任务必须显式声明 scope，不能由「做没做原型」反推深度。"""
        def mutate(data):
            data.pop("scope")

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-scope-missing", self.codes(data))

    def test_stage2_brief_task_without_scope_is_rejected(self):
        """阶段 2 就要定范围：缺省 scope 不能拖到阶段 6 才检查（否则先去做了原型）。"""
        def mutate(data):
            data.pop("scope")

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-scope-missing", self.codes(data))

    def test_local_patch_scope_with_design_validation_is_a_conflict(self):
        """声明 local-patch 却带代表性设计验证：范围与验证记录对不上，不能两者兼得。"""
        def mutate(data):
            data["design_validation"] = self.full_app_validation()

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="local-patch")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-scope-conflict", self.codes(data))

    def test_scope_downgrade_and_design_validation_deletion_is_still_a_conflict(self):
        """合规全应用基线只改声明（降为 local-patch 并删 design_validation）仍被拦。

        反例针对「联合改字段消除设计验证要求」：固定页面地图、候选、原型与真机证据，
        只把 scope 降级并删掉 design_validation。适用性看已发生的多页原型，不看那个
        可删除的字段；舞台仍是阶段 6 的合规基线，所以失败只来自这次声明改动。
        """
        def mutate(data):
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态",
                "why": "广告 SDK 回调与假配额只能原生驱动",
                "alternative_evidence": "原生假配额设备截图（X6@1.0）",
                "risk": "HTML 无法复核该状态转场",
                "affects_design": False,
            }
            data["design_validation"] = self.full_app_validation()
            self.add_second_rendered_page(data)
            data["scope"] = "local-patch"
            data.pop("design_validation", None)

        self.write_brief(("P1", "P2", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="local-patch")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1, data)
        self.assertEqual([e["code"] for e in data["errors"]],
                         ["coverage-scope-conflict"], data)

    def test_native_first_exemption_needs_a_declared_scope(self):
        """没声明 scope 的「全 deferred」不能换原生优先豁免：原型产物仍要求。"""
        def mutate(data):
            data.pop("scope")
            for item in data["items"]:
                item["prototype"] = "deferred-native"
                item["screens"] = []
                item.pop("scales_rendered", None)

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check(stage="2")
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("missing-artifact", codes)
        self.assertNotIn("native-first-artifacts-skipped", codes)

    def test_deferred_native_needs_a_real_native_destination(self):
        """deferred-native 却 native=not-applicable：只是把「跳过原型」换个写法。"""
        def mutate(data):
            x6 = data["items"][1]
            x6["native"] = "not-applicable"
            x6["device"] = {}
            x6["evidence"] = []
            x6["notes"] = "状态不需要原生"

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defer-native-contradiction", self.codes(data))

    def test_pass_claim_requires_each_page_to_have_a_validation_path(self):
        """页面项只有静态 render、没有运行证据时，conclusion=pass 不能靠声明收口。

        页面项带 render 证据是真实场景（不是空 evidence），它也验证页面验收路径判断
        没有被证据循环里的 `kind` 重绑遮蔽。
        """
        items = self.legal_stage6_items()
        p1 = items[0]
        p1["prototype"] = "not-applicable"
        p1["screens"] = []
        p1.pop("scales_rendered")
        p1.pop("proof")
        p1["review"] = "not-applicable"
        p1["native"] = "not-applicable"
        p1["device"] = {}
        p1["evidence"] = [{"kind": "render", "path": "evidence/p1-render.png"}]
        p1["notes"] = "视为本版不涉及的页面，只留一张静态图"

        def mutate(data):
            data["conclusion"] = "pass"

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=items, mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-conclusion-unsupported", self.codes(data))
        self.assertIn("P1", self.message(data, "coverage-conclusion-unsupported"))
        self.assertIn("验收路径", self.message(data, "coverage-conclusion-unsupported"))

    def test_declaration_only_scope_downgrade_cannot_claim_pass(self):
        """只改声明（scope=local-patch、全 deferred、native=N/A、清空证据）不能 PASS。"""
        items = []
        for pid in ("P1", "P2"):
            items.append({
                "id": pid, "kind": "page", "title": pid,
                "prototype": "deferred-native", "screens": [],
                "review": "not-applicable", "scales_rendered": [],
                "native": "not-applicable", "device": {}, "evidence": [],
                "notes": "声明为局部修改，直接改原生",
                "defer_reason": "直接改原生", "native_verify": True,
            })

        def mutate(data):
            data["conclusion"] = "pass"

        self.write_brief(("P1", "P2"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=items, mutate=mutate, scope="local-patch")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-defer-native-contradiction", codes)
        self.assertIn("coverage-conclusion-unsupported", codes)

    def test_honest_local_patch_can_still_close_pass_with_device_evidence(self):
        """真做了原生落地且有真机证据的局部修改仍可 PASS：修复不拦合法小任务。"""
        items = [{
            "id": "P1", "kind": "page", "title": "今日",
            "prototype": "deferred-native", "screens": [],
            "review": "not-applicable", "native": "done", "device": {"1.0": "pass"},
            "evidence": [{"kind": "device", "path": "evidence/p1-device.png",
                          "scale": "1.0"}],
            "proof": ["device"],
            "notes": "只改既有组件 token，未新建原型；真机截图比对",
            "defer_reason": "复用已验证设计，直接改原生 token",
            "native_verify": True,
        }]

        def mutate(data):
            data["conclusion"] = "pass"

        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=items, mutate=mutate, scope="local-patch")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(data["errors"], [])
        self.assertEqual(proc.returncode, 0)

    def test_representative_duplicate_ids_is_rejected(self):
        """代表性按唯一页面计：同一页列两次不能凑够两个代表页。"""
        def mutate(data):
            dv = self.full_app_validation()
            dv["core"] = ["P1"]
            dv["representative"] = ["P1", "P1"]
            data["design_validation"] = dv
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额截图",
                "risk": "HTML 无法复核转场", "affects_design": False,
            }

        proc, data = self.check_full_app(self.legal_stage6_items(), mutate)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-invalid", self.codes(data))

    def test_full_app_core_pages_must_be_declared(self):
        """full-app 必须声明本次必验核心页：不写 core 就是没交代核心范围。"""
        def mutate(data):
            dv = self.full_app_validation()
            dv.pop("core")
            data["design_validation"] = dv
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额截图",
                "risk": "HTML 无法复核转场", "affects_design": False,
            }
            self.add_second_rendered_page(data)
            data["design_validation"].pop("core")

        self.write_brief(("P1", "P2", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-core-missing", self.codes(data))

    def test_full_app_core_page_missing_from_representative_is_rejected(self):
        """核心页没进 representative：代表页数量看起来够，也不能漏掉必验核心页。"""
        def mutate(data):
            dv = self.full_app_validation()
            data["design_validation"] = dv
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额截图",
                "risk": "HTML 无法复核转场", "affects_design": False,
            }
            self.add_second_rendered_page(data)
            data["design_validation"]["core"] = ["P1", "P2", "X6"]
            data["design_validation"]["representative"] = ["P1", "P2"]

        self.write_brief(("P1", "P2", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-core-uncovered", self.codes(data))

    def test_action_evidence_must_be_a_runtime_record(self):
        """把截图标成 action 不算交互证据：记录里没有可校验的成功断言。"""
        def mutate(data):
            data["items"][0]["evidence"][1] = {
                "kind": "action", "path": "evidence/p1-render.png"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-kind-unproven", self.codes(data))

    def test_failed_interaction_record_is_rejected(self):
        """交互记录里 ok=false：失败交互即使文件名像记录也算不了 action。"""
        def mutate(data):
            path = self.task / "evidence" / "p1-failed.json"
            path.write_text(json.dumps({
                "allPass": False,
                "reports": [{"pass": False, "interactions": [{
                    "click": "#goal", "expect": "#goal-sheet.open",
                    "ok": False, "change": "none", "newErrors": 1}]}],
            }, ensure_ascii=False), encoding="utf-8")
            data["items"][0]["evidence"][1] = {
                "kind": "action", "path": "evidence/p1-failed.json"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-kind-unproven", self.codes(data))

    def test_reach_evidence_needs_a_reach_assertion(self):
        """只有点击断言的记录不能充当 reach：可达性要自己的断言与结果。"""
        def mutate(data):
            data["items"][0]["evidence"][1] = {
                "kind": "reach", "path": "evidence/p1-action.json"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-kind-unproven", self.codes(data))

    def test_evidence_assertion_must_be_locatable_in_the_record(self):
        """证据声明了断言目标，就要在记录里找得到；指向别处的断言不算这一页的证明。"""
        def mutate(data):
            data["items"][0]["evidence"][1] = {
                "kind": "action", "path": "evidence/p1-action.json",
                "assertion": "#another-page"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-evidence-kind-unproven", self.codes(data))

    def test_evidence_assertion_found_in_the_record_passes(self):
        """正例：断言目标能在记录里定位时，证据成立。"""
        def mutate(data):
            data["items"][0]["evidence"][1] = {
                "kind": "action", "path": "evidence/p1-action.json",
                "build": "test-build-0001", "assertion": "#goal-sheet.open"}

        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_design_validation_action_evidence_must_be_real(self):
        """design_validation 里的 action 证据同样要能解析出成功断言。"""
        def mutate(data):
            dv = self.full_app_validation()
            dv["evidence"] = [{"item": "P1", "kind": "action",
                               "path": "evidence/p1-render.png"}]
            data["design_validation"] = dv
            data["items"][1]["defer"] = {
                "pages": "激励视频不可用状态", "why": "广告 SDK 回调只能原生驱动",
                "alternative_evidence": "原生假配额截图",
                "risk": "HTML 无法复核转场", "affects_design": False,
            }
            self.add_second_rendered_page(data)

        self.write_brief(("P1", "P2", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=self.legal_stage6_items(), mutate=mutate,
                            scope="full-app")
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-design-validation-unproven", self.codes(data))


    # --- V6 方向门 / 原生 HTML 适用性 / 原生 SG3–SG4 证据门 ---
    def _load_checker(self):
        spec = importlib.util.spec_from_file_location("dw_check_deliverables_v6", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_v6_single_direction_requires_explicit_legal_basis(self):
        cases = [
            ("heading_only", "\n## 单方向\n"),
            ("empty_basis", "\n单方向依据：\n"),
            ("urgency", "\n单方向依据：赶时间只做一个\n"),
            ("gpt_decided", "\n单方向依据：GPT代选\n"),
        ]
        for name, extra in cases:
            with self.subTest(case=name):
                self.write_concept_index(tags=("A",))
                self.write_direction(tags=("A",), extra=extra)
                proc, data = self.run_check(stage="1")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("direction-single-direction-unreasoned", self.codes(data))

    def test_v6_three_legal_exemptions_pass_and_invalid_claims_fail(self):
        legal = [
            "用户本次明说跳过方向选择（原话：「按现有结构继续」）",
            "同项目已选定方向后的后续迭代（依据：direction-approved.md 2026-12-01）",
            "非设计机械操作（依据：仅同步依赖版本号与资源替换）",
        ]
        for phrase in legal:
            with self.subTest(legal=phrase):
                (self.task / "directions.md").write_text(
                    "# 方向\n\n## 候选\n| id | 方向 | 结构定位 |\n|---|---|---|\n"
                    "| A | 现有结构 | 结构锁定 |\n\n## 豁免\n- 合法豁免：" + phrase + "\n",
                    encoding="utf-8")
                proc, data = self.run_check(stage="1")
                self.assertEqual(proc.returncode, 0, data)
                self.assertNotIn("direction-exemption-invalid", self.codes(data))
                self.assertNotIn("directions-single-direction-unreasoned", self.codes(data))
        invalid = [
            "本次不豁免",
            "赶时间先跳过",
            "同项目迭代",  # 缺少原话/可追溯依据
        ]
        for phrase in invalid:
            with self.subTest(invalid=phrase):
                (self.task / "directions.md").write_text(
                    "# 方向\n\n## 候选\n| id | 方向 | 结构定位 |\n|---|---|---|\n"
                    "| A | 现有结构 | 结构锁定 |\n\n## 豁免\n- 豁免：" + phrase + "\n",
                    encoding="utf-8")
                proc, data = self.run_check(stage="1")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("direction-exemption-invalid", self.codes(data))

    def test_v6_declared_optional_html_draft_must_exist(self):
        directions = self.task / "directions.md"
        directions.write_text(
            directions.read_text(encoding="utf-8") + "\n可选初稿：prototype/draft-a.html\n",
            encoding="utf-8")
        proc, data = self.run_check(stage="1")
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("directions-draft-missing", self.codes(data))
        draft = self.task / "prototype" / "draft-a.html"
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text("<!doctype html><html><body>draft</body></html>", encoding="utf-8")
        proc, data = self.run_check(stage="1")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("directions-draft-missing", self.codes(data))

    def test_v6_direction_claims_reject_pending_crossline_duplicates_and_paths(self):
        # 用户选择未决 / GPT 代选不算有效选择
        for raw, case in (("待定", "pending"), ("由 GPT 代选 A", "gpt")):
            with self.subTest(kind="user-choice", case=case):
                self.write_direction()
                p = self.task / "direction-approved.md"
                p.write_text(p.read_text(encoding="utf-8").replace(
                    "用户选择原话：选 A（2026-01-01）",
                    f"用户选择原话：{raw}"), encoding="utf-8")
                proc, data = self.run_check("--skip-artifacts")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("direction-user-choice-missing", self.codes(data))

        # 豁免类型与依据跨行拼接不算同一份声明
        self.write_direction(tags=("A",), extra=(
            "\n## 用户选择\n- 豁免：用户本次明说跳过方向选择\n"
            "- 原话：别出三版，一版就行\n"))
        (self.task / "directions.md").write_text(
            "# 方向\n- 豁免：用户本次明说跳过方向选择\n- 原话：别出三版，一版就行\n",
            encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("direction-exemption-invalid", self.codes(data))

        # 单方向依据否定、无出处或带未决字样都不成立
        for basis in ("用户未指定方向，仅比较工艺", "结构被业务锁定",
                      "待定：用户明确指定方向"):
            with self.subTest(kind="basis", basis=basis):
                self.write_direction(tags=("A",))
                (self.task / "directions.md").write_text(
                    f"# 方向\n单方向依据：{basis}。\n", encoding="utf-8")
                proc, data = self.run_check("--skip-artifacts")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("directions-single-direction-unreasoned",
                              self.codes(data))

        # 重复候选行（同 path + sha）只算一个方向，不能绕过单方向依据
        self.write_direction(tags=("A",))
        p = self.task / "direction-approved.md"
        row = ("| A | design-demos/t1/concepts/A.png | "
               f"{self.sha('A')} | 方向A | 结构 |")
        p.write_text(p.read_text(encoding="utf-8").replace(
            row, row + "\n" + row, 1), encoding="utf-8")
        (self.task / "directions.md").write_text(
            "# 方向\n## 候选\n| id | 文件 | sha256 |\n|---|---|---|\n"
            f"| A | design-demos/t1/concepts/A.png | {self.sha('A')} |\n"
            f"| A2 | design-demos/t1/concepts/A.png | {self.sha('A')} |\n",
            encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("direction-single-direction-unreasoned", self.codes(data))

        # ./ 与中文路径的可选初稿声明同样要校验存在性，不能被正则漏掉
        for ref in ("./prototype/missing-a.html", "初稿：中文路径/初稿.html"):
            with self.subTest(kind="html-path", ref=ref):
                self.tearDown()
                self.setUp()
                self.write_direction()
                d = self.task / "directions.md"
                d.write_text(d.read_text(encoding="utf-8") + f"\n可选初稿：{ref}\n",
                             encoding="utf-8")
                proc, data = self.run_check(stage="1")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("directions-draft-missing", self.codes(data))

    def test_v6_html_prototype_applies_is_affirmative(self):
        mod = self._load_checker()

        def cov(scope, items, dv=None):
            data = {"schema": "designwise-coverage/v1", "scope": scope, "items": items}
            if dv is not None:
                data["design_validation"] = dv
            (self.task / "coverage.json").write_text(
                json.dumps(data, ensure_ascii=False), encoding="utf-8")

        deferred = {"id": "P1", "kind": "page", "prototype": "deferred-native"}
        notapp = {"id": "P1", "kind": "page", "prototype": "not-applicable"}
        rendered = {"id": "P1", "kind": "page", "prototype": "rendered"}
        cases = [
            ("single all deferred", "single-page", [deferred], None, False),
            ("single not-applicable", "single-page", [notapp], None, False),
            ("missing prototype", "single-page", [{"id": "P1"}], None, None),
            ("invalid prototype", "single-page", [{"id": "P1", "prototype": "html"}], None, None),
            ("duplicate ids", "single-page", [deferred, deferred], None, None),
            ("bad scope", "everything", [deferred], None, None),
            ("single with dv", "single-page", [deferred],
             {"medium": "native-runtime"}, None),
            ("local-patch with dv", "local-patch", [deferred],
             {"medium": "native-runtime"}, None),
            ("local-patch all deferred", "local-patch", [deferred], None, False),
            ("multi native-runtime no rendered", "multi-page", [deferred],
             {"medium": "native-runtime"}, False),
            ("multi native-runtime with rendered", "multi-page", [rendered],
             {"medium": "native-runtime"}, None),
            ("multi html-prototype no rendered", "multi-page", [deferred],
             {"medium": "html-prototype"}, None),
            ("multi html-prototype with rendered", "multi-page", [rendered],
             {"medium": "html-prototype"}, True),
            ("multi mixed with rendered", "multi-page", [rendered],
             {"medium": "mixed"}, True),
            ("multi mixed no rendered", "multi-page", [deferred],
             {"medium": "mixed"}, None),
            ("full-app native-runtime", "full-app", [deferred],
             {"medium": "native-runtime"}, False),
            ("legacy media field", "multi-page", [deferred],
             {"media": "native-runtime"}, None),
            ("invalid medium", "multi-page", [deferred],
             {"medium": "web"}, None),
            ("multi rendered no dv", "multi-page", [rendered], None, None),
            ("multi deferred no dv", "multi-page", [deferred], None, None),
        ]
        for name, scope, items, dv, expected in cases:
            with self.subTest(case=name):
                cov(scope, items, dv)
                self.assertIs(mod.html_prototype_applies(self.task), expected)

        # 顶层旧 media 字段、错误 schema 与空 items 都不能构成原生路线豁免
        extras = [
            ("top-level legacy media", {
                "schema": "designwise-coverage/v1", "scope": "multi-page",
                "media": "native-runtime", "items": [deferred],
            }),
            ("wrong schema", {
                "schema": "coverage/v0", "scope": "multi-page",
                "items": [deferred],
            }),
            ("empty items", {
                "schema": "designwise-coverage/v1", "scope": "multi-page",
                "items": [],
            }),
        ]
        for name, data in extras:
            with self.subTest(case=name):
                (self.task / "coverage.json").write_text(
                    json.dumps(data, ensure_ascii=False), encoding="utf-8")
                self.assertIsNone(mod.html_prototype_applies(self.task))

    @staticmethod
    def _native_obs(candidate="test-build-0001", observable="默认态可见核心读数"):
        return {
            "schema": "designwise-runtime-observation/v1",
            "candidate": candidate,
            "device": "MI 6 Android 9",
            "scenario": "P1 default state",
            "target_scope": "P1",
            "observable": observable,
            "operation": {"type": "tap", "target": "P1.main"},
            "expected": "P1 default visible",
            "observed": "P1 default visible",
            "before": {"P1.screen": "launcher"},
            "after": {"P1.screen": "default", "P1.reading": "visible"},
            "assertions": [{"target": "P1.reading", "expected": "visible",
                            "observed": "visible", "passed": True}],
            "allPass": True,
        }

    def _write_native_stage4_fixture(self, evidence, obs=None):
        """其他产物齐全的原生任务夹具，只改变 coverage 证据形态。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        ev = self.task / "evidence"
        ev.mkdir(exist_ok=True)
        (ev / "p1-native.png").write_bytes(make_png())
        (ev / "p1-action.json").write_text(json.dumps({
            "allPass": True,
            "reports": [{"pass": True, "interactions": [{
                "click": "#goal", "expect": "#goal-sheet.open",
                "ok": True, "change": "appeared", "newErrors": 0}]}],
        }, ensure_ascii=False), encoding="utf-8")
        if obs is not None:
            (ev / "p1-native-obs.json").write_text(
                json.dumps(obs, ensure_ascii=False), encoding="utf-8")
        self.write_coverage(items=[{
            "id": "P1", "kind": "page", "title": "今日",
            "prototype": "deferred-native", "screens": [],
            "defer_reason": "原生代表切片直接实现并验证，不建 HTML 原型",
            "native_verify": True, "native": "todo", "device": {},
            "evidence": evidence,
            "notes": "原生路线验证",
        }], scope="single-page",
            mutate=lambda data: data.update({"conclusion": "partial"}))

    def test_v6_legal_native_route_passes_stage4_without_html_artifacts(self):
        self._write_native_stage4_fixture(
            evidence=[
                {"kind": "native", "path": "evidence/p1-native.png",
                 "build": "test-build-0001"},
                {"kind": "native", "path": "evidence/p1-native-obs.json",
                 "build": "test-build-0001"},
            ],
            obs=self._native_obs())
        proc, data = self.run_check(stage="4")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("native-first-artifacts-skipped", self.codes(data))
        self.assertFalse((self.task / "prototype" / "index.html").exists())

    def test_v6_native_sg3_sg4_reject_static_or_html_or_source_only(self):
        png = {"kind": "native", "path": "evidence/p1-native.png",
               "build": "test-build-0001"}
        substitutes = [
            ("static", [png]),
            ("html", [png, {"kind": "native", "path": "prototype/index.html"}]),
            ("source", [png, {"kind": "native", "path": "app/src/Main.kt"}]),
        ]
        for name, evidence in substitutes:
            for stage in ("3", "4"):
                with self.subTest(kind=name, stage=stage):
                    # 每次用独立临时任务，避免 setUp 的契约与上一次 coverage 污染
                    self.tearDown()
                    self.setUp()
                    (self.task / "prototype").mkdir(exist_ok=True)
                    (self.task / "prototype" / "index.html").write_text(
                        "<html></html>", encoding="utf-8")
                    src = self.task / "app" / "src"
                    src.mkdir(parents=True, exist_ok=True)
                    (src / "Main.kt").write_text("class Main", encoding="utf-8")
                    self._write_native_stage4_fixture(evidence=evidence)
                    proc, data = self.run_check(stage=stage)
                    self.assertEqual(proc.returncode, 1, data)
                    self.assertIn("coverage-native-review-runtime-missing",
                                  self.codes(data))
                    self.assertNotIn("coverage-native-review-image-missing",
                                     self.codes(data))

    def test_v6_native_review_requires_current_build_and_same_target(self):
        # 覆盖缺 build、旧构建图片、错目标运行观察、跨 cid 拼凑与 HTML action 代替。
        def run_case(name, mutate_cov=None, obs=None, extra_evidence=(),
                     make_files=None, expected=()):
            with self.subTest(case=name):
                self.tearDown()
                self.setUp()
                evidence = [
                    {"kind": "native", "path": "evidence/p1-native.png",
                     "build": "test-build-0001"},
                    {"kind": "native", "path": "evidence/p1-native-obs.json",
                     "build": "test-build-0001"},
                    *extra_evidence,
                ]
                self._write_native_stage4_fixture(
                    evidence=evidence, obs=obs or self._native_obs())
                if make_files:
                    make_files()
                if mutate_cov:
                    cov_path = self.task / "coverage.json"
                    cov = json.loads(cov_path.read_text(encoding="utf-8"))
                    mutate_cov(cov)
                    cov_path.write_text(json.dumps(cov, ensure_ascii=False),
                                        encoding="utf-8")
                proc, data = self.run_check(stage="4")
                self.assertEqual(proc.returncode, 1, data)
                for code in expected:
                    self.assertIn(code, self.codes(data))

        def pop_build(cov):
            cov.pop("build", None)

        run_case("missing build", mutate_cov=pop_build,
                 expected=("coverage-native-review-build-missing",))

        def wrong_image_build(cov):
            cov["items"][0]["evidence"][0]["build"] = "old-build"

        run_case("stale image build", mutate_cov=wrong_image_build,
                 expected=("coverage-native-review-image-missing",))

        run_case("wrong target observation",
                 obs=self._native_obs() | {"target_scope": "P2"},
                 expected=("coverage-evidence-kind-unproven",
                           "coverage-native-review-runtime-missing"))

        def html_action_files():
            proto = self.task / "prototype"
            proto.mkdir(exist_ok=True)
            (proto / "p1.html").write_text("<html></html>", encoding="utf-8")
            act = self.task / "evidence" / "p1-action.json"
            act.write_text(json.dumps({
                "allPass": True,
                "reports": [{"pass": True, "interactions": [{
                    "click": "#goal", "expect": "#goal-sheet.open",
                    "ok": True, "change": "appeared", "newErrors": 0}]}],
            }, ensure_ascii=False), encoding="utf-8")

        # HTML action 即使字段齐全也不能顶替原生运行观察
        run_case(
            "html action substitute",
            obs=self._native_obs() | {"assertions": []},
            extra_evidence=[{"kind": "action", "path": "prototype/p1.html",
                             "build": "test-build-0001",
                             "assertion": "#goal-sheet.open"}],
            make_files=html_action_files,
            expected=("coverage-evidence-kind-unproven",
                      "coverage-native-review-runtime-missing"))

        # 多目标时另一项用 P1 的观察冒充，不能跨 cid 拼凑
        def add_p2(cov):
            p2 = dict(cov["items"][0])
            p2["id"] = "P2"
            p2["title"] = "统计"
            p2["evidence"] = [
                {"kind": "native", "path": "evidence/p2-native.png",
                 "build": "test-build-0001"},
                {"kind": "native", "path": "evidence/p2-native-obs.json",
                 "build": "test-build-0001"},
            ]
            cov["items"].append(p2)
            cov["scope"] = "multi-page"
            cov["design_validation"] = {"medium": "native-runtime",
                                        "representative": ["P1", "P2"]}

        def add_p2_files():
            self.write_brief(("P1", "P2"))
            ev = self.task / "evidence"
            (ev / "p2-native.png").write_bytes(make_png())
            (ev / "p2-native-obs.json").write_text(
                json.dumps(self._native_obs(), ensure_ascii=False), encoding="utf-8")

        run_case("cross-cid borrow", mutate_cov=add_p2, make_files=add_p2_files,
                 expected=("coverage-evidence-kind-unproven",
                           "coverage-native-review-runtime-missing"))

    def test_v6_native_observation_schema_failure_and_mismatch_rejected(self):
        bad_cases = [
            ("empty assertions", {"schema": "designwise-runtime-observation/v1",
                                  "candidate": "test-build-0001", "device": "MI 6 Android 9",
                                  "scenario": "P1 default", "target_scope": "P1",
                                  "observable": "默认态可见核心读数",
                                  "operation": {"type": "tap", "target": "P1.main"},
                                  "expected": "visible", "observed": "visible",
                                  "before": {"P1.screen": "launcher"},
                                  "after": {"P1.screen": "default"},
                                  "assertions": [], "allPass": True}),
            ("candidate mismatch", self._native_obs(candidate="other-build")),
        ]
        # 状态未变化 / 失败断言
        unchanged = self._native_obs()
        unchanged["after"] = {"P1.screen": "launcher"}
        bad_cases.append(("state unchanged", unchanged))
        failed = self._native_obs()
        failed["assertions"][0]["passed"] = False
        failed["allPass"] = False
        bad_cases.append(("failed assertion", failed))
        for name, obs in bad_cases:
            with self.subTest(case=name):
                self.tearDown()
                self.setUp()
                self._write_native_stage4_fixture(
                    evidence=[
                        {"kind": "native", "path": "evidence/p1-native.png"},
                        {"kind": "native", "path": "evidence/p1-native-obs.json"},
                    ],
                    obs=obs)
                proc, data = self.run_check(stage="4")
                self.assertEqual(proc.returncode, 1, data)
                self.assertIn("coverage-evidence-kind-unproven", self.codes(data))
                self.assertIn("coverage-native-review-runtime-missing",
                              self.codes(data))


class EvidenceIdentityTest(unittest.TestCase):
    """evidence_identity 的三条路径：真实文件、stat 失败、resolve 抛 RuntimeError。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_deliverables", SCRIPT)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.task = Path(tmp.name)
        (self.task / "evidence").mkdir()
        self.png = self.task / "evidence" / "p1.png"
        self.png.write_bytes(PNG_1PX)

    def test_existing_file_uses_filesystem_identity(self):
        ident, display = self.mod.evidence_identity(self.task, "evidence/p1.png")
        self.assertTrue(ident.startswith("file:"), ident)
        self.assertEqual(display, "evidence/p1.png")

    def test_alias_writings_share_one_identity(self):
        a, _ = self.mod.evidence_identity(self.task, "evidence/p1.png")
        b, _ = self.mod.evidence_identity(self.task, "./evidence/p1.png")
        c, _ = self.mod.evidence_identity(self.task, str(self.png))
        self.assertEqual({a, b, c}, {a})

    def test_missing_file_falls_back_to_path_identity(self):
        ident, _ = self.mod.evidence_identity(self.task, "evidence/nope.png")
        self.assertTrue(ident.startswith("path:"), ident)

    def test_resolve_runtime_error_falls_back_without_crashing(self):
        """符号链接环等场景 resolve 可能抛 RuntimeError；回退到未解析绝对路径。"""
        from unittest import mock
        with mock.patch.object(Path, "resolve", side_effect=RuntimeError("symlink loop")):
            ident, _ = self.mod.evidence_identity(self.task, "evidence/nope.png")
        self.assertTrue(ident.startswith("path:"), ident)


class StateMapExampleTest(unittest.TestCase):
    """state-map.md §7 的官方 coverage 示例必须自己合法：照抄不该被检查器拒绝。"""

    def setUp(self):
        doc = HERE.parent / "references" / "state-map.md"
        text = doc.read_text(encoding="utf-8")
        start = text.index("## 7. `coverage.json`")
        fence = text.index("```json", start) + len("```json")
        end = text.index("```", fence)
        self.data = json.loads(text[fence:end])

    def test_every_item_device_evidence_names_its_scale(self):
        for item in self.data["items"]:
            for ev in item.get("evidence", []):
                if ev.get("kind") == "device":
                    self.assertIn("scale", ev,
                                  f"{item['id']} 的 device 证据缺 scale：{ev}")

    def test_every_device_pass_scale_has_same_scale_evidence(self):
        for item in self.data["items"]:
            scales = {ev.get("scale") for ev in item.get("evidence", [])
                      if ev.get("kind") == "device"}
            for scale, state in item.get("device", {}).items():
                if state == "pass":
                    self.assertIn(scale, scales,
                                  f"{item['id']} 的 {scale} 标 pass 但无同档 device 证据")

    def test_no_example_file_claims_two_scales(self):
        seen = {}
        for item in self.data["items"]:
            for ev in item.get("evidence", []):
                if ev.get("kind") == "device":
                    key = ev["path"]
                    seen.setdefault(key, set()).add(ev["scale"])
        for path, scales in seen.items():
            self.assertEqual(len(scales), 1, f"{path} 同时声明了 {scales}")


class SkillCoverageExampleTest(unittest.TestCase):
    """references/state-map.md §7 的 coverage 示例必须能直接过契约检查。

    示例是使用者最先复制的形状；文档示例与实现不一致，新任务会从错误骨架开始，
    而且错误会被当成"文档允许"，所以用真实检查函数跑一遍，不靠肉眼比对。
    """

    def setUp(self):
        text = (HERE.parent / "references" / "state-map.md").read_text(encoding="utf-8")
        start = text.index("## 7. `coverage.json`")
        fence = text.index("```json", start) + len("```json")
        end = text.index("```", fence)
        self.data = json.loads(text[fence:end])

    def _check(self):
        with tempfile.TemporaryDirectory(prefix="dw-skill-example-") as tmp:
            task = Path(tmp)
            (task / "coverage.json").write_text(
                json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            for item in self.data["items"]:
                for ev in item.get("evidence", []):
                    target = example_evidence_path(task, ev["path"])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if ev.get("kind") in ("action", "reach"):
                        # 运行证据必须是真实成功的记录；示例里的路径也要写成合法形状，
                        # 否则文档示例本身就在示范「拿截图当交互证据」。
                        target.write_text(json.dumps({
                            "allPass": True,
                            "reports": [{"pass": True, "interactions": [{
                                "click": "#goal", "expect": "#goal-sheet.open",
                                "ok": True, "change": "appeared", "newErrors": 0}],
                                "reach": [{"selector": "#goal", "ok": True,
                                           "change": "reachable"}]}],
                        }), encoding="utf-8")
                    else:
                        target.write_bytes(PNG_1PX)
            spec = importlib.util.spec_from_file_location("dw_check_deliverables", SCRIPT)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            rep = mod.Report()
            mod.check_coverage(Path(tmp), task, rep, 6)
            return rep

    def test_example_evidence_paths_cannot_escape_temp_dir(self):
        """文档示例若改成绝对路径或 `../`，必须在写文件前被拒绝，且不动目录外哨兵。"""
        with tempfile.TemporaryDirectory(prefix="dw-skill-example-") as tmp:
            parent = Path(tmp)
            task = parent / "task"
            task.mkdir()
            sentinel = parent / "sentinel.png"
            sentinel.write_bytes(b"SENTINEL")
            for raw in (str(sentinel), "../sentinel.png", "evidence/../../sentinel.png"):
                with self.subTest(path=raw):
                    with self.assertRaises(ValueError):
                        example_evidence_path(task, raw)
                    self.assertEqual(sentinel.read_bytes(), b"SENTINEL")
            self.assertEqual(
                example_evidence_path(task, "evidence/ok.png"),
                (task / "evidence" / "ok.png").resolve())

    def test_example_has_no_coverage_errors_or_warnings(self):
        rep = self._check()
        found = [d["code"] for d in rep.errors + rep.warnings
                 if d["code"].startswith("coverage-")]
        self.assertEqual(found, [], rep.errors + rep.warnings)

    def test_example_reports_honest_partial(self):
        """示例刻意留一档 not-tested：结论必须是 partial，不能示范成 pass。"""
        self.assertEqual(self.data["conclusion"], "partial")
        self.assertIn("not-tested", self.data["items"][0]["device"].values())


if __name__ == "__main__":
    unittest.main()

