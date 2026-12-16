#!/usr/bin/env python3
"""DesignWise 4.2 Native Design Contract 校验测试（4.1 引入了契约校验，4.2 增加 P1-7/8 可选策略与动态行为证据门）。

覆盖：十域契约、渐进建立、SG3-A/B 独立性、SG4 冻结与条件阻断、
SG5 Intent-to-Code / 偏差 / token-only 识别、SG6 七维并行状态轴、
原生证据能力矩阵、候选绑定与 coverage conclusion 阻断，以及 STILL
历史缺陷的回归夹具（未改动页面不得因 token/颜色替换被记为完成）。
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import native_contract as nc  # noqa: E402

BUILD = "apk:sha256:7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7"
STILL_HISTORY_DIR = os.environ.get("DESIGNWISE_STILL_HISTORY", "").strip()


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
                                "返回首页后重新进入仍保留周期"],
            "required_change": "structure_and_behavior",
            "forbidden_substitutions": ["不得用旧布局换色代替统计结构重建"],
            "evidence_requirements": [
                {"claim": "周期切换真实生效",
                 "required_types": ["runtime_observation", "screen_recording"]},
            ],
            "overrides": {},
            "na": {},
            "requires_motion_demo": True,
        },
    ]
    evidence_static = {
        "type": "device_screenshot", "path": "evidence/home.png", "state": "P01 default",
        "device": "MI 6 Android 9", "candidate": BUILD,
    }
    evidence_recording = {
        "type": "screen_recording", "path": "evidence/stats.mp4", "state": "P02 cycle switch",
        "device": "MI 6 Android 9", "candidate": BUILD,
    }
    evidence_obs = {
        "type": "runtime_observation", "path": "evidence/obs.json",
        "state": "P02 switch/back", "device": "MI 6 Android 9", "candidate": BUILD,
    }
    evidence_haptic = {
        "type": "haptic_observation", "path": "evidence/haptic.txt",
        "state": "P02 press", "device": "MI 6 Android 9", "candidate": BUILD,
    }
    return {
        "schema": "designwise-native-contract/v1",
        "contract_version": "1.0.0",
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
                 "change_type": "new",
                 "changed_scopes": ["layout", "component"],
                 "mechanism": "按设计重建首页结构与读数组件",
                 "preservation": "preserved"},
                {"intent_id": "I-STATS",
                 "implementation_location": "res/layout/fragment_stats.xml",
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
                 "evidence": [evidence_static, evidence_recording, evidence_obs,
                              evidence_haptic]},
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
        (ev / "home.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (ev / "stats.mp4").write_bytes(b"recording")
        (ev / "obs.json").write_text(json.dumps({"allPass": True}), encoding="utf-8")
        (ev / "haptic.txt").write_text("press -> light haptic observed", encoding="utf-8")
        (self.task / "handoff" / "baselines" / "motion").mkdir(parents=True)
        (self.task / "handoff" / "baselines" / "motion" / "stats-switch.md").write_text(
            "# P02 周期切换动效参考\n", encoding="utf-8")
        (self.task / "coverage.json").write_text(
            json.dumps({"schema": "designwise-coverage/v1", "conclusion": "partial",
                        "build": {"id": BUILD}, "items": [{"id": "P01"}, {"id": "P02"}]}),
            encoding="utf-8")
        self.contract = base_contract()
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

    def assertCode(self, rep, code):
        self.assertIn(code, rep.codes(), rep.errors)

    # --- base ---
    def test_01_valid_contract_passes_all_stages(self):
        for stage in (2, 3, 4, 5, 6):
            with self.subTest(stage=stage):
                rep = self.run_check(stage)
                self.assertEqual(rep.errors, [], rep.errors)

    def test_02_missing_contract_blocks_stage2_plus(self):
        rep = Report()
        nc.check_native_contract(ROOT, self.task, 2, rep)
        self.assertIn("native-contract-missing", rep.codes())
        rep0 = Report()
        nc.check_native_contract(ROOT, self.task, 1, rep0)
        self.assertEqual(rep0.errors, [])

    def test_03_schema_and_field_invalid(self):
        rep = self.run_check(2, lambda d: d.update({"schema": "wrong"}))
        self.assertCode(rep, "native-contract-schema")
        rep = self.run_check(2, lambda d: d.pop("direction_ref"))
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

    def test_05_stage2_progressive_allows_partial_domains_stage4_blocks(self):
        def remove_domains(d):
            d["shared_rules"].pop("haptic_spec")
            for intent in d["intents"]:
                intent["coverage_domains"] = [
                    x for x in intent["coverage_domains"] if x != "haptic_spec"]
        rep2 = self.run_check(2, remove_domains)
        self.assertNotIn("native-contract-domain-missing", rep2.codes())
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
        rep = self.run_check(2, lambda d: d["intents"][0].pop("requires_motion_demo"))
        self.assertCode(rep, "native-contract-intent-field")
        # true 时缺 baselines/motion 在 SG4 阻断
        import shutil
        shutil.rmtree(self.task / "handoff" / "baselines" / "motion")
        rep = self.run_check(4, lambda d: d["intents"][0].update({"requires_motion_demo": True}))
        self.assertCode(rep, "native-contract-motion-demo-missing")
        # 空文件不算物化演示基线
        mdir = self.task / "handoff" / "baselines" / "motion"
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / "empty.md").write_text("", encoding="utf-8")
        rep = self.run_check(4, lambda d: d["intents"][0].update({"requires_motion_demo": True}))
        self.assertCode(rep, "native-contract-motion-demo-missing")
        # 冲突：motion_spec N/A 但 requires_motion_demo true
        def conflict(d):
            d["intents"][0]["requires_motion_demo"] = True
            d["shared_rules"]["motion_spec"] = {
                "status": "not_applicable", "reason": "该页面无转场需求"}
        rep = self.run_check(4, conflict)
        self.assertCode(rep, "native-contract-motion-demo-conflict")

    # --- SG3 A/B ---
    def test_08_sg3_a_and_b_are_separate(self):
        rep = self.run_check(3, lambda d: d["reviews"].pop("sg3_b"))
        self.assertCode(rep, "native-contract-sg3-missing")
        # A pass 不能替代 B；SG4 必须 B pass
        def b_fail(d):
            d["reviews"]["sg3_b"]["status"] = "partial"
        rep = self.run_check(3, b_fail)
        self.assertNotIn("native-contract-sg3-b-not-pass", rep.codes())
        rep4 = self.run_check(4, b_fail)
        self.assertCode(rep4, "native-contract-sg3-b-not-pass")

    def test_09_sg4_freeze_required(self):
        rep = self.run_check(4, lambda d: d.update({"status": "reviewed"}))
        self.assertCode(rep, "native-contract-freeze-required")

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
            (self.task / "evidence" / "obs.json").write_text(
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
        def dynamic(d):
            intent = d["intents"][1]
            intent["evidence_requirements"] = [
                {"claim": "周期切换真实生效", "required_types": ["runtime_observation"]},
            ]
            rec = d["acceptance"]["records"][1]
            rec["dimensions"] = ["Visual Craft"]
            # 截图证明视觉帧，运行观察证明交互行为，触觉观察满足触觉覆盖域；不依赖录屏也能满足动态证据门
            rec["evidence"] = [ev for ev in rec["evidence"]
                               if ev["type"] in ("device_screenshot", "runtime_observation",
                                                 "haptic_observation")]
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
