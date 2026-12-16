#!/usr/bin/env python3
"""DesignWise 5.0 P0 反例与合法正例回归（证据事实 / 工程交叉核验 / 适配器边界）。"""
from __future__ import annotations

import base64
import copy
import json
import os
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import evidence_facts as ef  # noqa: E402
import impl_crosscheck as ic  # noqa: E402
import native_contract as nc  # noqa: E402
import test_native_contract as _tn  # noqa: E402

TINY_MP4_B64 = _tn.TINY_MP4_B64
FIVE_FRAME_MP4_B64 = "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"
make_png = _tn.make_png

BUILD = "apk:sha256:7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7"
AUDIO_ONLY_MP4_B64 = "AAAAHGZ0eXBpc29tAAACAGlzb21pc28ybXA0MQAAAzdtb292AAAAbG12aGQAAAAAAAAAAAAAAAAAAAPoAAAAyAABAAABAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAACYXRyYWsAAABcdGtoZAAAAAMAAAAAAAAAAAAAAAEAAAAAAAAAyAAAAAAAAAAAAAAAAQEAAAAAAQAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAACRlZHRzAAAAHGVsc3QAAAAAAAAAAQAAAMgAAAQAAAEAAAAAAdltZGlhAAAAIG1kaGQAAAAAAAAAAAAAAAAAAKxEAAAmdFXEAAAAAAAtaGRscgAAAAAAAAAAc291bgAAAAAAAAAAAAAAAFNvdW5kSGFuZGxlcgAAAAGEbWluZgAAABBzbWhkAAAAAAAAAAAAAAAkZGluZgAAABxkcmVmAAAAAAAAAAEAAAAMdXJsIAAAAAEAAAFIc3RibAAAAH5zdHNkAAAAAAAAAAEAAABubXA0YQAAAAAAAAABAAAAAAAAAAAAAQAQAAAAAKxEAAAAAAA2ZXNkcwAAAAADgICAJQABAASAgIAXQBUAAAAAAIX6AACF+gWAgIAFEghW5QAGgICAAQIAAAAUYnRydAAAAAAAAIX6AACF+gAAACBzdHRzAAAAAAAAAAIAAAAJAAAEAAAAAAEAAAJ0AAAAHHN0c2MAAAAAAAAAAQAAAAEAAAAKAAAAAQAAADxzdHN6AAAAAAAAAAAAAAAKAAAAmQAAAKEAAAA9AAAARgAAAE0AAABFAAAATgAAAGsAAABqAAAASwAAABRzdGNvAAAAAAAAAAEAAANjAAAAGnNncGQBAAAAcm9sbAAAAAIAAAAB//8AAAAcc2JncAAAAAByb2xsAAAAAQAAAAoAAAABAAAAYnVkdGEAAABabWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAbWRpcmFwcGwAAAAAAAAAAAAAAAAtaWxzdAAAACWpdG9vAAAAHWRhdGEAAAABAAAAAExhdmY2MC4xNi4xMDAAAAAIZnJlZQAAA8VtZGF03gIATGF2YzYwLjMxLjEwMgACYKVUkNpyMvPHp541XnLlquskR5SSL8wkG3cD8F6r2LvuGy2paR/j0vN73q/J4G1MVWNs1prz6yUmmqpiuYqjJpSyUslppSaMlClGSjJRJrQ2htDAxs2DAyJEDGzZs2iRIpTZs3FFFFFFFFFFFFFFFEiKKKKKKJERERIRFFERRRIiiiKKKKLgATiU2sldlFOrKdWS6c/z7cabPGr/+tfv1xrjV6//teP588a41ev/4vf+fPGutasN/rY0fRQYC6BMsIWfqdZvKY25wGc4DAzuEzAwM7hISDAzuEhIMDAzu4SErBgYGd3CQk5CbCXf4Qqw3U+cuV6UrelCb2ZuUJKkswaUJCSV4GlCQklecGNyhISVJZuDAxsJCSrHLxDUUUUGoooo17jN0G4BOvKLGteOe/2fv7fFumml6qXI45JJIupA7n986bs2Y2f3IZPgwz+4GT4MM/vCPj4MM/uBw+AM/uBk+AOAAQgykeKdCIdWrPn/6fx/6/9ZfF61kz4/PxPt+u3bukqoJgmmmxg9XqmmXNNMubKbCZdo2P5+vMSmPzXKZtv/Kfh1yxBs4AEGMooifQiHTCHRCHQtvX/9+//1+9zjXW51WevrO/jHfsrVVpixzTznOop51TzznnUJ5zqi5qm+lx586fleAc8WSeKZQLDEVss1QrFwAQoykgKNCIdWrPf/6/n/1/3u+NXLrjv196+f327fEyXiry8ANLLh33r9cssssssps2bxlxlVaq9YlNNVNKZD20O31AX4AQQyiJYxnpBDpmV7/9O/8f5muLu99Tn1998/Fc076OhUBLzHVOUxc1Hl4a9ev8tctbWzzbu1cq2WA2Z19rYdujV30/eWWCiyIuQTdMvAAQwykJYynoRDoRDohFoSDoR7/3+f/L73q9S4qJf6fvg7Mrg3AAkJCY1GfR8QXaAH0+n0+lH0+n0og1wPecF7cFB84YlYbG8KAbY2Txu06WLD3QeMwH8sYotCsG75FLOBe+tNWsanfSZB2N8BSDKTOhQOjIOhIWiIJXP7eP+98TVy5cXJLkcN3JxIu7BiMPgsUAMB7YgxGfsAFB6xDA8/AYtD1gCg9uAxGfsAHD1gDA8/AYtD7ABQetw9YAofHhtT8x9iHzH2LsjPcnePsOw28/2HYbAuAVAyixoSDqiCVvM861cuXclySS3DdpJEj4Duh/4f+De8Pw27oPmHuPg2eF9t33P8D3LI27oP8J9x8Gzw5Mzug7efQ/mSfMPcZDO8"


def _png_bytes(rgba, *, level=6, text=None):
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    raw = b"\x00" + bytes(rgba)
    out = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, level)))
    if text:
        out += chunk(b"tEXt", text.encode("ascii"))
    return out + chunk(b"IEND", b"")


def _bad_png_header_valid():
    """PNG 签名/IHDR/IEND 合法，但 IDAT 不可解码。"""
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", b"not-zlib-data")
            + chunk(b"IEND", b""))


class EvidenceFactsV5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, data):
        p = self.root / name
        if isinstance(data, bytes):
            p.write_bytes(data)
        else:
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return p

    # --- F6 legacy overall success ---
    def test_legacy_protocol_requires_overall_and_rejects_conflicts(self):
        missing = ef.validate_runtime_record_data({
            "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
        }, want="action")
        self.assertTrue(missing)
        self.assertIn("allPass/pass", missing)
        self.assertEqual(ef.validate_runtime_record_data({"allPass": True, "interactions": [
            {"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}]}, want="action"), "")
        self.assertEqual(ef.validate_runtime_record_data({"pass": True, "reach": [
            {"selector": "#main", "ok": True}]}, want="reach"), "")
        conflict = ef.validate_runtime_record_data({
            "allPass": False, "ok": True,
            "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
        }, want="action")
        self.assertIn("矛盾", conflict)
        failed = ef.validate_runtime_record_facts({
            "allPass": False,
            "assertions": [{"target": "P01.x", "passed": False}],
        })
        self.assertTrue(failed["ok"])
        self.assertFalse(failed["passed"])

    # --- F2 runtime observation chain ---
    def _obs(self, **over):
        data = {
            "schema": ef.RUNTIME_SCHEMA, "candidate": BUILD, "device": "MI 6 Android 9",
            "scenario": "P01 default switch", "target_scope": "P01",
            "observable": "默认态可见核心读数",
            "operation": {"type": "tap", "target": "P01.start_button"},
            "expected": "P01 active 42", "observed": "P01 active 42",
            "before": {"P01.state": "idle"}, "after": {"P01.state": "active"},
            "assertions": [{"target": "P01.reading", "expected": "42", "observed": "42",
                            "passed": True}],
            "allPass": True,
        }
        data.update(over)
        return data

    def _run_obs(self, data, require_pass=False, requirements=None):
        p = self._write("obs.json", data)
        return ef.validate_runtime_observation(
            p, candidate=BUILD, device="MI 6 Android 9",
            targets=[{"scope": "P01", "observable": "默认态可见核心读数"}],
            task_dir=self.root, require_pass=require_pass, requirements=requirements,
        )

    def test_runtime_observation_rejects_bad_operation_scope_and_conflicts(self):
        good = self._run_obs(self._obs())
        self.assertTrue(good["ok"] and good["passed"], good)
        self.assertEqual(good["target_pair"]["scope"], "P01")
        for override in (
            {"operation": {"type": "tap"}},
            {"operation": "tap start_button"},
            {"scenario": "XP01 default switch"},
            {"assertions": [{"target": "XP01.reading", "expected": "42",
                             "observed": "42", "passed": True}]},
            {"assertions": [{"target": "P01.reading", "expected": 42, "observed": 41,
                             "passed": True}]},
            {"assertions": [{"target": "P01.reading", "expected": "42", "observed": "41",
                             "passed": True, "comparator": "equals"}]},
            {"after": {"state": "idle"}},
        ):
            res = self._run_obs(self._obs(**override))
            self.assertFalse(res["ok"], (override, res))
        # 真实未变化 + 明确失败：结构有效可保存为 FAIL，但 require_pass 不通过
        fail = self._obs(allPass=False, expected="P01 42 idle",
                         observed="P01 idle", after={"P01.state": "idle"},
                         assertions=[{"target": "P01.reading", "expected": 42,
                                      "observed": "idle", "passed": False}])
        res_fail = self._run_obs(fail)
        self.assertTrue(res_fail["ok"], res_fail)
        self.assertFalse(res_fail["passed"])
        self.assertIsNotNone(res_fail["target_pair"])
        self.assertFalse(self._run_obs(fail, require_pass=True)["ok"])
        # 显式无变化期望可表达（非依靠操作名称猜测），但失败仍不能被成功字段覆盖
        explicit = self._run_obs(self._obs(after={"P01.state": "idle"},
                                           expect_state_change=False,
                                           expected="P01 idle", observed="P01 idle",
                                           assertions=[{"target": "P01.reading",
                                                        "expected": "idle",
                                                        "observed": "idle",
                                                        "passed": True}]))
        self.assertTrue(explicit["ok"], explicit)
        # 不可机械核对的自由文本 passed=true 不能独立产生 PASS
        free = self._run_obs(self._obs(assertions=[{
            "target": "P01.reading", "expected": "读数舒适", "observed": "看起来不错",
            "passed": True}]))
        self.assertFalse(free["ok"], free)
        # 同页错误动作对象（冻结义务只允许另一个控件）
        req = {"required_types": ["runtime_observation"],
               "targets": [{"scope": "P01", "observable": "默认态可见核心读数"}]}
        wrong_op = self._run_obs(self._obs(), requirements=[
            {**req, "operation_targets": ["P01.other_button"]}])
        self.assertFalse(wrong_op["ok"], wrong_op)
        # 同页错误状态（after 不等于冻结 expected_state）
        wrong_state = self._run_obs(self._obs(), requirements=[
            {**req, "expected_state": {"P01.state": "done"}}])
        self.assertFalse(wrong_state["ok"], wrong_state)
        # 冻结要求必须变化但记录显式声明不变 -> 冲突
        mode_conflict = self._run_obs(self._obs(expect_state_change=False), requirements=[
            {**req, "state_change": "required"}])
        self.assertFalse(mode_conflict["ok"], mode_conflict)
        # 顶层观察未反映局部断言 -> 矛盾
        top_conflict = self._run_obs(self._obs(
            observed="P01 active",
            assertions=[{"target": "P01.reading", "expected": "42",
                         "observed": "41", "passed": False}], allPass=False))
        self.assertFalse(top_conflict["ok"], top_conflict)

    # --- F6 mixed protocol facts ---
    def test_f6_mixed_action_reach_and_structured_failure_not_overridden(self):
        # action 成功但 reach 失败，总体 allPass=true -> 拒绝（即使 want=action）
        rec = {"allPass": True,
               "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
               "reach": [{"selector": "#done", "ok": False}]}
        res = ef.validate_runtime_record_facts(rec, want="action")
        self.assertFalse(res["ok"], res)
        self.assertIn("失败断言", "；".join(res["problems"]))
        res_rev = ef.validate_runtime_record_facts({
            "allPass": True,
            "interactions": [{"click": "#a", "expect": ".open", "ok": False, "newErrors": 0}],
            "reach": [{"selector": "#done", "ok": True}],
        }, want="reach")
        self.assertFalse(res_rev["ok"], res_rev)
        # legacy interactions 全成功 + 失败 structured assertions（含 reports 形状）
        mixed = {"allPass": True,
                 "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
                 "assertions": [{"target": "P01.reading", "passed": False}]}
        res_mixed = ef.validate_runtime_record_facts(mixed, want="action")
        self.assertFalse(res_mixed["ok"], res_mixed)
        self.assertFalse(res_mixed["passed"])
        reports_mixed = {"pass": True,
                         "reports": [{"ok": True, "interactions": [
                             {"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}],
                             "assertions": [{"target": "P01.reading", "passed": False}]}]}
        res_rep = ef.validate_runtime_record_facts(reports_mixed)
        self.assertFalse(res_rep["ok"], res_rep)
        # 合法 allPass / pass 保留，明确总体失败保留为结构有效 FAIL
        self.assertTrue(ef.validate_runtime_record_facts({
            "allPass": True,
            "reach": [{"selector": "#done", "ok": True}]}, want="reach")["passed"])
        self.assertTrue(ef.validate_runtime_record_facts({
            "pass": True,
            "interactions": [{"click": "#a", "expect": ".open", "ok": True, "newErrors": 0}]},
            want="action")["passed"])
        failed = ef.validate_runtime_record_facts({
            "allPass": False,
            "interactions": [{"click": "#a", "expect": ".open", "ok": False, "newErrors": 0}]},
            want="action")
        self.assertTrue(failed["ok"], failed)
        self.assertFalse(failed["passed"])

    # --- F3 media facts ---
    def test_media_header_range_and_decoder_capability(self):
        bad_png = self._write("bad.png", _bad_png_header_valid())
        prob = ef.probe_image(bad_png)
        self.assertFalse(prob["valid"], prob)
        self.assertTrue(prob.get("header_valid"))

        mp4 = self._write("tiny.mp4", base64.b64decode(TINY_MP4_B64))
        ok = ef.probe_recording(mp4)
        self.assertTrue(ok["valid"], ok)
        self.assertTrue(ef.probe_recording(mp4, {"start_ms": 0, "end_ms": 1200})["valid"])
        self.assertFalse(ef.probe_recording(mp4, {"start_ms": 0, "end_ms": 9000})["valid"])
        audio = self._write("audio.mp4", base64.b64decode(AUDIO_ONLY_MP4_B64))
        aprob = ef.probe_recording(audio)
        self.assertFalse(aprob["valid"], aprob)
        self.assertIn("no video track", " ".join(aprob["problems"]))
        fake = self._write("fake.mp4", b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2")
        self.assertFalse(ef.probe_recording(fake)["valid"])

        with mock.patch.object(ef, "decode_image", return_value={
                "ok": False, "capability_missing": True,
                "problems": ["no decoder"], "decoder": None}):
            cap = ef.probe_image(self._write("ok.png", make_png()))
            self.assertFalse(cap["valid"])
            self.assertTrue(cap.get("capability_missing"))

    def test_f3_dynamic_recording_static_repeat_zero_frames_and_endpoint(self):
        dyn = self._write("dyn.mp4", _tn.make_mp4())
        prob = ef.probe_recording(dyn)
        self.assertTrue(prob["valid"], prob)
        self.assertIs(prob.get("visual_change"), True, prob)
        self.assertEqual(prob.get("frame_count"), 3)
        self.assertTrue(ef.probe_recording(dyn, {"start_ms": 0, "end_ms": 1200})["valid"])
        self.assertTrue(ef.probe_recording(dyn, {"start_ms": 1200, "end_ms": 2400})["valid"])
        static = self._write("static.mp4", base64.b64decode(TINY_MP4_B64))
        sprob = ef.probe_recording(static)
        self.assertTrue(sprob["valid"], sprob)
        self.assertIs(sprob.get("visual_change"), False, sprob)
        # 模拟 ffmpeg 无任何输出帧（返回 0 字节） -> 不能作为有效录屏
        with mock.patch.object(ef, "_decode_recording_frames", return_value={
                "ok": False, "problem": "ffmpeg recording frame decode produced 0 bytes"}):
            self.assertFalse(ef.probe_recording(dyn)["valid"])
        # 五帧视频采样首/中/尾为 0/2/4，区间 1000-3000ms 端点帧 1/3 不在缓存；
        # 端点解码无输出时即使容器/采样帧合法也必须拒绝。
        five = self._write("five.mp4", base64.b64decode(FIVE_FRAME_MP4_B64))
        self.assertTrue(ef.probe_recording(five)["valid"])
        orig = ef._decode_recording_frames
        def flaky(ffmpeg, path, width, height, indices):
            if set(indices) == {1, 3}:
                return {"ok": False, "problem": "endpoint produced 0 bytes"}
            return orig(ffmpeg, path, width, height, indices)
        with mock.patch.object(ef, "_decode_recording_frames", side_effect=flaky):
            bad_endpoint = ef.probe_recording(five, {"start_ms": 1000, "end_ms": 3000})
            self.assertFalse(bad_endpoint["valid"], bad_endpoint)
            self.assertTrue(any("time_range" in p or "无有效" in p
                                for p in bad_endpoint["problems"]), bad_endpoint)
        # 无 ffprobe/ffmpeg 能力 -> capability_missing，不授予成功资格
        with mock.patch.object(ef, "_recording_tools", return_value=(None, None)):
            cap = ef.probe_recording(dyn)
            self.assertFalse(cap["valid"], cap)
            self.assertTrue(cap.get("capability_missing"), cap)

    def test_motion_keyframes_pixel_change_transient_and_unknown(self):
        red = self._write("red.png", _png_bytes((255, 0, 0, 255), level=1))
        red2 = self._write("red2.png", _png_bytes((255, 0, 0, 255), level=9,
                                                   text="same-pixels-different-bytes"))
        blue = self._write("blue.png", _png_bytes((0, 0, 255, 255)))
        self.assertNotEqual(red.read_bytes(), red2.read_bytes())
        targets = [{"scope": "P01", "observable": "默认态可见核心读数"}]

        def manifest(frames, **over):
            data = {
                "schema": ef.KEYFRAMES_SCHEMA, "candidate": BUILD,
                "device": "MI 6 Android 9", "trigger": "launch transition",
                "target_scope": "P01", "observable": "默认态可见核心读数",
                "before_state": "splash", "after_state": "home",
                "motion_observed": True, "motion_type": "transition",
                "frames": [{"at_ms": i * 100, "path": f.name,
                            "sha256": ef.sha256_file(f)} for i, f in enumerate(frames)],
            }
            data.update(over)
            return data

        p = self._write("m.json", manifest([red, blue]))
        res = ef.validate_motion_keyframes(p, candidate=BUILD, device="MI 6 Android 9",
                                           targets=targets, base_dir=self.root)
        self.assertTrue(res["ok"] and res["passed"], res)
        # 不同编码但像素相同 -> 不算动效
        p_same = self._write("same.json", manifest([red, red2]))
        self.assertFalse(ef.validate_motion_keyframes(
            p_same, candidate=BUILD, device="MI 6 Android 9",
            targets=targets, base_dir=self.root)["ok"])
        # 合法瞬态：首尾相同但中间帧变化
        p_trans = self._write("trans.json", manifest(
            [red, blue, red], motion_type="transient",
            before_state="idle", after_state="idle"))
        trans = ef.validate_motion_keyframes(p_trans, candidate=BUILD, device="MI 6 Android 9",
                                              targets=targets, base_dir=self.root)
        self.assertTrue(trans["ok"] and trans["passed"], trans)
        # 普通 transition 首尾状态相同仍拒绝
        p_bad_trans = self._write("bad-transition.json", manifest(
            [red, blue, red], motion_type="transition",
            before_state="idle", after_state="idle"))
        self.assertFalse(ef.validate_motion_keyframes(
            p_bad_trans, candidate=BUILD, device="MI 6 Android 9",
            targets=targets, base_dir=self.root)["ok"])
        # 完整记录但未观察到动效 -> 结构有效 FAIL，不能支持 PASS
        p_not_observed = self._write("not-observed.json", manifest(
            [red, red2], motion_observed=False, before_state="idle", after_state="home"))
        no_motion = ef.validate_motion_keyframes(
            p_not_observed, candidate=BUILD, device="MI 6 Android 9",
            targets=targets, base_dir=self.root)
        self.assertTrue(no_motion["ok"], no_motion)
        self.assertFalse(no_motion["passed"])
        self.assertIsNotNone(no_motion["target_pair"])
        self.assertFalse(ef.validate_motion_keyframes(
            p_not_observed, candidate=BUILD, device="MI 6 Android 9",
            targets=targets, base_dir=self.root, require_pass=True)["ok"])
        for name, bad in (
            ("missing_observed", manifest([red, blue], motion_observed=None)),
            ("bad_hash", manifest([red, blue])),
            ("bad_order", manifest([red, blue])),
            ("bad_region", manifest([red, blue], region={"x": 0, "y": 0, "w": 99, "h": 1})),
        ):
            if name == "missing_observed":
                bad.pop("motion_observed")
            if name == "bad_hash":
                bad["frames"][0]["sha256"] = "0" * 64
            if name == "bad_order":
                bad["frames"][1]["at_ms"] = 0
                bad["frames"][0]["at_ms"] = 100
            pp = self._write(name + ".json", bad)
            self.assertFalse(ef.validate_motion_keyframes(
                pp, candidate=BUILD, device="MI 6 Android 9",
                targets=targets, base_dir=self.root)["ok"], name)
        # 缺少解码器 -> capability_missing，不生成有效/目标结论
        with mock.patch.object(ef, "decode_image", return_value={
                "ok": False, "capability_missing": True,
                "problems": ["no decoder"], "decoder": None}):
            cap = ef.validate_motion_keyframes(p, candidate=BUILD, device="MI 6 Android 9",
                                               targets=targets, base_dir=self.root)
            self.assertFalse(cap["ok"])
            self.assertTrue(cap["capability_missing"])
            self.assertIsNone(cap["target_pair"])

    def test_haptic_policy_trigger_suppress_and_unknown(self):
        targets = [{"scope": "P02", "observable": "按压切换触发轻触反馈且尊重系统设置"}]

        def record(**over):
            data = {
                "schema": ef.HAPTIC_SCHEMA, "candidate": BUILD, "device": "MI 6 Android 9",
                "scenario": "P02 press cycle toggle", "target_scope": "P02",
                "observable": "按压切换触发轻触反馈且尊重系统设置",
                "trigger": "tap cycle toggle", "expected": True,
                "observed": {"perceived": True, "method": "真机手持感知",
                             "system_setting": "on"},
                "passed": True,
            }
            data.update(over)
            return data

        pol_confirm = {"id": "H-CONFIRM", "kind": "confirmation",
                       "trigger": "tap cycle toggle",
                       "respects_system_setting": True}
        pol_quiet = {"id": "H-QUIET", "kind": "quiet",
                     "trigger": "tap cycle toggle",
                     "respects_system_setting": True}
        p = self._write("h1.json", record())
        res = ef.validate_haptic_observation(p, candidate=BUILD, device="MI 6 Android 9",
                                             targets=targets, policies=[pol_confirm])
        self.assertTrue(res["ok"] and res["passed"], res)
        self.assertTrue(res["expected_perceived"])
        # 静默策略：期望不触发，观察也未见触感，应判通过而非一律要求感知为真
        q = self._write("h2.json", record(expected=False, observed={
            "perceived": False, "method": "真机手持确认", "system_setting": "on"}))
        rq = ef.validate_haptic_observation(q, candidate=BUILD, device="MI 6 Android 9",
                                           targets=targets, policies=[pol_quiet])
        self.assertTrue(rq["ok"] and rq["passed"], rq)
        self.assertFalse(rq["expected_perceived"])
        # 系统触感关闭且策略尊重设置 -> 应抑制
        off = self._write("h3.json", record(expected=False, observed={
            "perceived": False, "method": "真机手持确认", "system_setting": "off"}))
        roff = ef.validate_haptic_observation(off, candidate=BUILD, device="MI 6 Android 9",
                                             targets=targets, policies=[pol_confirm])
        self.assertTrue(roff["ok"] and roff["passed"], roff)
        # 应触发但观察不到 -> 有效 FAIL 事实，不通过 require_pass
        miss = self._write("h4.json", record(passed=False, observed={
            "perceived": False, "method": "真机手持确认", "system_setting": "on"}))
        rm = ef.validate_haptic_observation(miss, candidate=BUILD, device="MI 6 Android 9",
                                            targets=targets, policies=[pol_confirm])
        self.assertTrue(rm["ok"])
        self.assertFalse(rm["passed"])
        self.assertIsNotNone(rm["target_pair"])
        self.assertFalse(ef.validate_haptic_observation(
            miss, candidate=BUILD, device="MI 6 Android 9", targets=targets,
            policies=[pol_confirm], require_pass=True)["ok"])
        # 未知/缺失观察、模拟器、政策冲突、错触发、未知预期/设置不可算成功
        for name, data, policies in (
            ("unknown", record(observed={"perceived": None, "method": "无法感知",
                                         "system_setting": "on"}, passed=False), [pol_confirm]),
            ("emulator", record(device="Android Emulator AVD"), [pol_confirm]),
            ("conflict", record(expected=True, observed={"perceived": False,
                                                         "method": "真机", "system_setting": "off"}),
             [pol_confirm]),
            ("multi_no_id", record(), [pol_confirm, pol_quiet]),
            ("wrong_trigger", record(trigger="tap other_button"), [pol_confirm]),
            ("unknown_expected", record(expected="maybe haptic"), [pol_confirm]),
            ("unknown_setting", record(observed={"perceived": True, "method": "真机手持感知",
                                                 "system_setting": "maybe"}), [pol_confirm]),
            ("unobservable_method", record(observed={"perceived": True, "method": "无法感知",
                                                     "system_setting": "on"}), [pol_confirm]),
        ):
            pp = self._write(name + ".json", data)
            self.assertFalse(ef.validate_haptic_observation(
                pp, candidate=BUILD, device=str(data.get("device", "MI 6 Android 9")),
                targets=targets, policies=policies)["ok"], name)


class ImplCrosscheckV5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "project"
        self.task = self.root / "task"
        self.task.mkdir()
        self.project.mkdir()
        self._git("init", "-q")
        self._git("config", "user.email", "test@example.invalid")
        self._git("config", "user.name", "test")

    def tearDown(self):
        self.tmp.cleanup()

    def _git(self, *args):
        import subprocess
        return subprocess.run(["git", "-C", str(self.project), *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def _commit(self, files):
        for rel, content in files.items():
            p = self.project / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        return self._git("rev-parse", "HEAD")

    def _write_current(self, rel, content):
        p = self.project / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    def _check(self, baseline, mapping, *, core_required="structure"):
        class Rep:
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
        rep = Rep()
        contract = {"implementation": {"project_root": str(self.project),
                                       "baseline_ref": baseline}}
        intents = {"I": {"required_change": core_required}}
        facts = ic.crosscheck_implementation(
            self.task, contract, [mapping], intents, ["I"], 6, rep)
        return rep, facts

    def test_locator_semantics_structural_change_and_unit_new(self):
        path = "app/src/main/res/layout/fragment_home.xml"
        base = self._commit({path: "<HomeRoot>\n  <Old/>\n</HomeRoot>\n"})
        self._write_current(path, "<HomeRoot>\n  <New/>\n</HomeRoot>\n")
        mapping = {
            "intent_id": "I", "implementation_location": path,
            "change_type": "adjusted",
            "code_refs": [{"path": path, "anchor": "HomeRoot"}],
        }
        rep, facts = self._check(base, mapping)
        self.assertEqual(rep.errors, [], rep.errors)
        self.assertTrue(facts["verified"], facts)

        # 只改注释 / 纯样式属性 -> 不算结构实现
        kt = "app/src/main/java/com/example/ReadingCard.kt"
        base2 = self._commit({kt: '@Composable fun ReadingCard() { Text(color = Color.Red) }\n'})
        self._write_current(kt, '@Composable fun ReadingCard() { Text(color = Color.Blue) }\n')
        m2 = {"intent_id": "I", "implementation_location": kt, "change_type": "adjusted",
              "code_refs": [{"path": kt, "symbol": "ReadingCard"}]}
        rep2, _ = self._check(base2, m2)
        self.assertIn("native-contract-skin-only-source-change", rep2.codes())
        base3 = self._commit({kt: "fun ReadingCard() {\n  // v1\n  Text(\"A\")\n}\n"})
        self._write_current(kt, "fun ReadingCard() {\n  // v2\n  Text(\"A\")\n}\n")
        rep3, _ = self._check(base3, m2)
        self.assertIn("native-contract-skin-only-source-change", rep3.codes())

        # 同文件其他位置改动而声明位置未变 -> 未观察
        cur = "fun Screen() {\n  Text(\"A\")\n  Text(\"B\")\n}\nfun Other() {\n  Text(\"X\")\n}\n"
        base4 = self._commit({"app/src/main/java/com/example/Screen.kt": cur})
        self._write_current("app/src/main/java/com/example/Screen.kt",
                            cur.replace('Text("X")', 'Text("Y")'))
        m4 = {"intent_id": "I", "implementation_location": "app/src/main/java/com/example/Screen.kt",
              "change_type": "adjusted",
              "code_refs": [{"path": "app/src/main/java/com/example/Screen.kt", "line": 2}]}
        rep4, _ = self._check(base4, m4)
        self.assertIn("native-contract-change-not-observed-in-source", rep4.codes())

        # 已有文件中新增实现单元可声明 new；已存在单元声明 new 不行
        base5 = self._commit({"app/src/main/java/com/example/Units.kt":
                              'fun Old() { Text("v1") }\n'})
        self._write_current("app/src/main/java/com/example/Units.kt",
                            'fun Old() { Text("v1") }\nfun NewUnit() { Card { Text("new") } }\n')
        m5 = {"intent_id": "I", "implementation_location": "app/src/main/java/com/example/Units.kt",
              "change_type": "new",
              "code_refs": [{"path": "app/src/main/java/com/example/Units.kt",
                             "symbol": "NewUnit"}]}
        rep5, facts5 = self._check(base5, m5)
        self.assertEqual(rep5.errors, [], rep5.errors)
        self.assertTrue(facts5["verified"], facts5)
        m5b = copy.deepcopy(m5)
        m5b["code_refs"][0]["symbol"] = "Old"
        rep5b, _ = self._check(base5, m5b)
        self.assertIn("native-contract-change-type-mismatch", rep5b.codes())

    def test_substring_comment_and_combined_locator_rejected(self):
        base = self._commit({
            "app/src/main/java/com/example/A.kt":
                "// ReadingCard\nfun ReadingCardV2() { Text(\"x\") }\nfun Real() {\n  Text(\"a\")\n}\n",
        })
        self._write_current("app/src/main/java/com/example/A.kt",
                            "// ReadingCard\nfun ReadingCardV2() { Text(\"y\") }\nfun Real() {\n  Text(\"b\")\n}\n")
        for obj in (
            {"symbol": "ReadingCard"},
            {"line": 1},
            {"line": 3, "symbol": "ReadingCardV2"},
        ):
            m = {"intent_id": "I", "implementation_location": "app/src/main/java/com/example/A.kt",
                 "change_type": "adjusted",
                 "code_refs": [{"path": "app/src/main/java/com/example/A.kt", **obj}]}
            rep, _ = self._check(base, m)
            self.assertIn("native-contract-code-ref-unresolved", rep.codes(), (obj, rep.errors))
        # 组合定位一致：line 3 与 symbol Real 同属一个实现单元，可定位块内修改
        m_ok = {"intent_id": "I", "implementation_location": "app/src/main/java/com/example/A.kt",
                "change_type": "adjusted",
                "code_refs": [{"path": "app/src/main/java/com/example/A.kt",
                               "line": 3, "symbol": "Real"}]}
        rep_ok, _ = self._check(base, m_ok)
        self.assertEqual(rep_ok.errors, [], rep_ok.errors)

    def test_shared_component_and_location_association(self):
        home = "app/src/main/res/layout/fragment_home.xml"
        shared = "app/src/main/java/com/example/shared/Card.kt"
        base = self._commit({
            home: "<HomeRoot><Card/></HomeRoot>\n",
            shared: '@Composable fun Card() { Text("v1") }\n',
        })
        self._write_current(shared, '@Composable fun Card() { Card { Text("v2") } }\n')
        m = {"intent_id": "I", "implementation_location": [home, shared],
             "change_type": "adjusted",
             "code_refs": [{"path": home, "anchor": "HomeRoot"},
                           {"path": shared, "symbol": "Card"}]}
        rep, _ = self._check(base, m)
        self.assertEqual(rep.errors, [], rep.errors)
        # 共享文件变化但未在 implementation_location 声明 -> 拒绝
        m_bad = copy.deepcopy(m)
        m_bad["implementation_location"] = home
        rep_bad, _ = self._check(base, m_bad)
        self.assertIn("native-contract-implementation-location-mismatch", rep_bad.codes())
        # 文档变化不能冒充实现
        doc = "README.md"
        base_doc = self._commit({doc: "old\n"})
        self._write_current(doc, "new\n")
        m_doc = {"intent_id": "I", "implementation_location": doc,
                 "change_type": "adjusted", "code_refs": [{"path": doc, "line": 1}]}
        rep_doc, _ = self._check(base_doc, m_doc)
        self.assertIn("native-contract-code-ref-not-implementation", rep_doc.codes())

    def test_f4_scoped_nonstructural_skin_new_duplicate_symbol_and_self_closing(self):
        # 只改声明单元样式/注释，而同文件其他位置结构变化 -> 不能算核心结构重建
        kt = "app/src/main/java/com/example/Styles.kt"
        base = self._commit({kt:
            'fun Style() { Text(color = Color.Red) }\n'
            'fun Other() { Text("A") }\n'})
        self._write_current(kt,
            'fun Style() { Text(color = Color.Blue) } // tuned\n'
            'fun Other() { Card { Text("B") } }\n')
        m = {"intent_id": "I", "implementation_location": kt, "change_type": "adjusted",
             "code_refs": [{"path": kt, "symbol": "Style"}]}
        rep, _ = self._check(base, m)
        self.assertIn("native-contract-skin-only-source-change", rep.codes(), rep.errors)

        # 基线不存在的新 colors.xml 皮肤资源不算结构实现
        self._git("reset", "--hard", base)
        base2 = base
        colors = "app/src/main/res/values/colors.xml"
        self._write_current(colors,
            '<resources><color name="primary">#222222</color></resources>\n')
        m_colors = {"intent_id": "I", "implementation_location": colors,
                    "change_type": "new",
                    "code_refs": [{"path": colors, "line": 1}]}
        rep_colors, _ = self._check(base2, m_colors)
        self.assertIn("native-contract-skin-only-source-change",
                      rep_colors.codes(), rep_colors.errors)

        # 同名符号重复：仅 symbol 定位歧义拒绝；line 消歧后可确认某一实现单元
        dup = "app/src/main/java/com/example/Dup.kt"
        base3 = self._commit({dup:
            'fun ReadingCard() {\n  Text("one")\n}\n'
            'fun ReadingCard() {\n  Text("two")\n}\n'})
        self._write_current(dup,
            'fun ReadingCard() {\n  Card { Text("one-v2") }\n}\n'
            'fun ReadingCard() {\n  Text("two")\n}\n')
        m_amb = {"intent_id": "I", "implementation_location": dup,
                 "change_type": "adjusted",
                 "code_refs": [{"path": dup, "symbol": "ReadingCard"}]}
        rep_amb, _ = self._check(base3, m_amb)
        self.assertIn("native-contract-code-ref-unresolved",
                      rep_amb.codes(), rep_amb.errors)
        m_line = {"intent_id": "I", "implementation_location": dup,
                  "change_type": "adjusted",
                  "code_refs": [{"path": dup, "line": 2, "symbol": "ReadingCard"}]}
        rep_line, facts_line = self._check(base3, m_line)
        self.assertEqual(rep_line.errors, [], rep_line.errors)
        self.assertTrue(facts_line["verified"], facts_line)

        # 自闭合 XML 节点定位只覆盖该节点行，不把后续其他节点变化误算进来
        xml = "app/src/main/res/layout/fragment_home.xml"
        base4 = self._commit({xml:
            "<HomeRoot>\n  <Badge/>\n</HomeRoot>\n<Other>old</Other>\n"})
        self._write_current(xml,
            "<HomeRoot>\n  <Badge/>\n</HomeRoot>\n<Other>new</Other>\n")
        m_badge = {"intent_id": "I", "implementation_location": xml,
                   "change_type": "adjusted",
                   "code_refs": [{"path": xml, "anchor": "Badge"}]}
        rep_badge, _ = self._check(base4, m_badge)
        self.assertIn("native-contract-change-not-observed-in-source",
                      rep_badge.codes(), rep_badge.errors)

        # 不同目录同名 basename 不能匹配声明位置
        one = "app/src/main/java/com/one/Screen.kt"
        two = "app/src/main/java/com/two/Screen.kt"
        base5 = self._commit({
            one: 'fun One() { Text("a") }\n',
            two: 'fun Two() { Text("a") }\n',
        })
        self._write_current(two, 'fun Two() { Card { Text("b") } }\n')
        for loc in (one, "Screen.kt"):
            m_bad = {"intent_id": "I", "implementation_location": loc,
                     "change_type": "adjusted",
                     "code_refs": [{"path": two, "symbol": "Two"}]}
            rep_bad, _ = self._check(base5, m_bad)
            self.assertIn("native-contract-implementation-location-mismatch",
                          rep_bad.codes(), (loc, rep_bad.errors))

    def test_git_baseline_unknown_timeout_fail_closed(self):
        # 三态：present / absent / unknown
        with mock.patch.object(ic, "_run_git", return_value=None):
            st, data, why = ic._git_lookup(Path("/x"), "c", "f")
            self.assertEqual(st, "unknown")
            self.assertIsNone(data)
        with mock.patch.object(ic, "_run_git", side_effect=[
                SimpleNamespace(returncode=0, stdout=b""),
        ]):
            self.assertEqual(ic._git_lookup(Path("/x"), "c", "f")[0], "absent")
        with mock.patch.object(ic, "_run_git", side_effect=[
                SimpleNamespace(returncode=0, stdout=b"100644 blob abc\tf\x00"),
                None,
        ]):
            self.assertEqual(ic._git_lookup(Path("/x"), "c", "f")[0], "unknown")
        # 跨核对：未知不得计为 changed/new，verified=false
        path = "app/src/main/res/layout/fragment_home.xml"
        base = self._commit({path: "<HomeRoot/>\n"})
        self._write_current(path, "<HomeRoot><New/></HomeRoot>\n")
        m = {"intent_id": "I", "implementation_location": path, "change_type": "adjusted",
             "code_refs": [{"path": path, "anchor": "HomeRoot"}]}
        with mock.patch.object(ic, "_git_lookup", return_value=("unknown", None, "git timeout")):
            rep, facts = self._check(base, m)
        self.assertIn("native-contract-baseline-read-failed", rep.codes())
        self.assertIn("native-contract-required-change-unverified", rep.codes())
        self.assertFalse(facts["verified"])
        self.assertEqual(facts["mappings"][0]["changed_refs"], [])
        self.assertEqual(facts["mappings"][0]["new_refs"], [])
        # 已有错误存在时 verified 也不为 true
        valid_base = self._commit({path: "<HomeRoot>\n  <Old/>\n</HomeRoot>\n"})
        self._write_current(path, "<HomeRoot>\n  <New/>\n</HomeRoot>\n")
        class Rep:
            def __init__(self):
                self.errors = [{"code": "prior-error", "where": "x", "message": "x"}]
                self.warnings = []
                self.checked = []
            def error(self, code, where, message):
                self.errors.append({"code": code, "where": where, "message": message})
            def warn(self, *a):
                pass
            def mark(self, *a):
                pass
            def codes(self):
                return [e["code"] for e in self.errors]
        rep0 = Rep()
        facts0 = ic.crosscheck_implementation(
            self.task,
            {"implementation": {"project_root": str(self.project),
                                "baseline_ref": valid_base}},
            [m], {"I": {"required_change": "structure"}}, ["I"], 6, rep0)
        self.assertFalse(facts0["verified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
