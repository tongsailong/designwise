#!/usr/bin/env python3
"""cognition_record.py 的合成记录单测（不调用模型、不访问网络）。

只验证记录结构、sha256/路径绑定、官方 consult 身份/fallback 拒绝、Prompt 链、
生成与诊断绑定、以及迭代前后链；真实主模型调用由代表性任务单独留证。
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cognition_record as cr  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CognitionRecordTests(unittest.TestCase):
    def write(self, path: Path, data) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            path.write_bytes(data)
        elif isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def consult(self, name: str, **overrides):
        data = {
            "schema": "copilot-sol-consult/v2",
            "mode": "CONSULT",
            "ok": True,
            "identity_valid": True,
            "requested_model": "gpt-6.3-astra",
            "actual_model": "gpt-6.3-astra",
            "fallback_used": False,
            "request_key": "key-" + name,
            "reply_sha256": "a" * 64,
            "reply_text": "真实咨询回复占位（单测合成）",
            "visual_review": {"satisfied": True},
            "image_delivery": {"payload_attached": {"verified": True}},
            "images": [],
            "image_count": 0,
        }
        data.update(overrides)
        self.write(self.task / "cognition-records" / (name + ".json"), data)
        return "cognition-records/" + name + ".json"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.task = Path(self.tmp.name)
        self._old_copilot_dir = os.environ.get("DESIGNWISE_COPILOT_DIR")
        self.copilot_dir = self.task / "_stub_copilot"
        self.write(
            self.copilot_dir / "scripts" / "sol_call.py",
            "def consult_result_validity(record):\n"
            "    if not isinstance(record, dict):\n"
            "        return {'valid': False, 'reasons': ['not-object'], 'problems': ['not-object']}\n"
            "    problems = record.get('_stub_problems')\n"
            "    if record.get('response_valid') is False:\n"
            "        problems = list(problems or []) + ['response-invalid']\n"
            "    if record.get('identity_valid') is False:\n"
            "        problems = list(problems or []) + ['identity-invalid']\n"
            "    if problems:\n"
            "        return {'valid': False, 'reasons': ['stub official reject'],\n"
            "                'problems': list(problems), 'authorized_fallback_success': False}\n"
            "    return {'valid': True, 'reasons': [], 'problems': [],\n"
            "            'authorized_fallback_success': bool(record.get('fallback_used'))}\n",
        )
        os.environ["DESIGNWISE_COPILOT_DIR"] = str(self.copilot_dir)
        self.write(self.task / "assets/prompts/initial.md", "初始 prompt")
        self.write(self.task / "assets/prompts/gpt.md", "GPT 优化后 prompt")
        self.write(self.task / "assets/prompts/final.md", "最终 prompt")
        self.img1 = self.task / "assets/images/v1.png"
        self.img2 = self.task / "assets/images/v2.png"
        self.write(self.img1, b"fake-png-v1")
        self.write(self.img2, b"fake-png-v2")
        self.sha1, self.sha2 = sha(self.img1), sha(self.img2)
        self.c_req = self.consult("req")
        self.c_fb = self.consult("feedback")
        self.c_dir = self.consult("direction")
        self.c_prompt = self.consult("prompt")
        self.c_diag1 = self.consult(
            "diag1", images=[{"name": "v1.png", "sha256": self.sha1}], image_count=1
        )
        self.c_diag2 = self.consult(
            "diag2", images=[{"name": "v2.png", "sha256": self.sha2}], image_count=1
        )
        self.write(
            self.task / "assets/images/v1.meta.json",
            {
                "schema": "designwise-image-meta/v1",
                "status": "ok",
                "request_id": "req-1",
                "requested_at": "2026-12-15T10:00:00+08:00",
                "generated_at": "2026-12-15T10:01:00+08:00",
                "completed_at": "2026-12-15T10:01:01+08:00",
                "request": {
                    "model": "gpt-image-2.6-sunburst",
                    "prompt_file": "assets/prompts/final.md",
                    "prompt_sha256": sha(self.task / "assets/prompts/final.md"),
                },
                "assets": [{"file": "assets/images/v1.png", "sha256": self.sha1}],
            },
        )
        self.write(
            self.task / "assets/images/v2.meta.json",
            {
                "schema": "designwise-image-meta/v1",
                "status": "ok",
                "request_id": "req-2",
                "requested_at": "2026-12-15T10:10:00+08:00",
                "generated_at": "2026-12-15T10:11:00+08:00",
                "completed_at": "2026-12-15T10:11:01+08:00",
                "request": {
                    "model": "gpt-image-2.6-sunburst",
                    "prompt_file": "assets/prompts/final.md",
                    "prompt_sha256": sha(self.task / "assets/prompts/final.md"),
                },
                "assets": [{"file": "assets/images/v2.png", "sha256": self.sha2}],
            },
        )
        self.write(
            self.task / "asset-manifest.json",
            {
                "version": 1,
                "task": "demo",
                "assets": [
                    {"id": "hero", "file": "assets/images/v2.png", "sha256": self.sha2,
                     "consumers": ["prototype/index.html"], "status": "final"},
                    {"id": "hero", "version": "v1", "file": "assets/images/v1.png",
                     "sha256": self.sha1, "consumers": ["prototype/index.html"], "status": "final"},
                ],
            },
        )
        self.record = {
            "schema": "designwise-design-cognition/v1",
            "task": "demo",
            "asset_manifest": "asset-manifest.json",
            "requirement": {
                "status": "done",
                "consult_record": self.c_req,
                "cognition": {
                    "problem_and_purpose": "帮助用户完成晨间服药确认",
                    "target_user_scenarios": ["上班前服药"],
                    "pain_points_needs": ["怕漏服"],
                    "desired_visual_feel": ["清爽可信"],
                    "confirmed_facts": ["每日一次"],
                    "gpt_inferences": ["需要醒目确认"],
                    "assumptions_to_verify": ["是否需要家人提醒"],
                    "constraints": ["Accessibility 字体"],
                    "user_decisions": [],
                    "design_space": ["首页布局"],
                    "design_opportunities": ["一次点击确认"],
                    "success_criteria": ["首屏可确认"],
                },
                "site_evidence": {
                    "sources": ["design-brief.md:1"],
                    "confirms": ["产品无登录"],
                    "overturns": ["原以为需要账户体系"],
                    "feedback_summary": "现场无账户，改为本机记录",
                    "feedback_consult": self.c_fb,
                },
            },
            "direction": {
                "status": "done",
                "consult_record": self.c_dir,
                "summary": "采用单一主任务卡片结构",
                "dispositions": [
                    {"decision": "ADOPTED", "advice": "首屏只保留确认按钮",
                     "change": "direction-approved.md §决策", "rationale": "符合主任务"}
                ],
            },
            "prompts": [
                {
                    "id": "p1",
                    "status": "done",
                    "initial_prompt": "assets/prompts/initial.md",
                    "initial_prompt_sha256": sha(self.task / "assets/prompts/initial.md"),
                    "gpt_prompt": "assets/prompts/gpt.md",
                    "gpt_prompt_sha256": sha(self.task / "assets/prompts/gpt.md"),
                    "final_prompt": "assets/prompts/final.md",
                    "final_prompt_sha256": sha(self.task / "assets/prompts/final.md"),
                    "consult_record": self.c_prompt,
                    "dispositions": [
                        {"decision": "ADOPTED", "advice": "压实主体",
                         "rationale": "真实容器只有 360dp"}
                    ],
                }
            ],
            "generations": [
                {
                    "id": "g1", "asset_id": "hero", "version": "v1", "prompt_id": "p1",
                    "image": "assets/images/v1.png", "sha256": self.sha1,
                    "meta": "assets/images/v1.meta.json", "request_id": "req-1",
                    "action": "generate", "consumers": ["prototype/index.html"],
                    "diagnosis": {
                        "status": "done", "issue_type": "composition",
                        "consult_record": self.c_diag1,
                        "images": [{"path": "assets/images/v1.png", "sha256": self.sha1,
                                    "note": "原型内目标位置 1.0"}],
                        "dispositions": [
                            {"decision": "MODIFIED", "advice": "提高按钮对比",
                             "rationale": "按 token 微调"}
                        ],
                        "findings": [
                            {"defect": "主动作对比不足", "evidence": "按钮与底色接近",
                             "impact": "首屏任务不明显", "priority": "P1",
                             "action": "提高对比并重出"}
                        ],
                        "visual_understanding_check": {
                            "features": ["顶部有单一确认按钮"],
                            "verified": True,
                            "method": "ZCode 对照原图核对按钮位置与文案",
                        },
                    },
                },
                {
                    "id": "g2", "asset_id": "hero", "version": "v2", "prompt_id": "p1",
                    "image": "assets/images/v2.png", "sha256": self.sha2,
                    "meta": "assets/images/v2.meta.json", "request_id": "req-2",
                    "action": "regenerate", "parent": "g1",
                    "consumers": ["prototype/index.html"],
                    "diagnosis": {
                        "status": "done", "issue_type": "none",
                        "consult_record": self.c_diag2,
                        "images": [{"path": "assets/images/v2.png", "sha256": self.sha2,
                                    "note": "原型内目标位置 1.0（修复后）"}],
                        "dispositions": [
                            {"decision": "ADOPTED", "advice": "复验通过",
                             "rationale": "缺陷已消除"}
                        ],
                        "findings": [
                            {"defect": "无明显缺陷", "evidence": "主动作可辨",
                             "impact": "满足目标", "priority": "P2",
                             "action": "保留"}
                        ],
                        "visual_understanding_check": {
                            "features": ["顶部单一确认按钮对比提高"],
                            "verified": True,
                            "method": "ZCode 对照 v2 原图核对",
                        },
                    },
                },
            ],
            "iterations": [
                {
                    "issue_type": "composition", "action": "regenerate",
                    "rationale": "主动作对比不足，重生成",
                    "from_generation": "g1", "to_generation": "g2",
                    "before_sha256": self.sha1, "after_sha256": self.sha2,
                }
            ],
        }

    def tearDown(self):
        if self._old_copilot_dir is None:
            os.environ.pop("DESIGNWISE_COPILOT_DIR", None)
        else:
            os.environ["DESIGNWISE_COPILOT_DIR"] = self._old_copilot_dir
        self.tmp.cleanup()

    def validate(self, record=None):
        return cr.validate(self.task, record or self.record)[0]

    def test_valid_record_passes(self):
        self.assertEqual(self.validate(), [])

    def test_legal_alias_and_authorized_fallback_are_consumed(self):
        alias = self.consult(
            "alias", requested_model="gpt-6.3-astra-medium",
            actual_model="gpt-6.3-astra", fallback_used=False,
        )
        rec = copy.deepcopy(self.record)
        rec["requirement"]["consult_record"] = alias
        self.assertEqual(self.validate(rec), [])
        fallback = self.consult(
            "authorized-fb", requested_model="gpt-6.3-astra-medium",
            actual_model="gpt-6.3-astra", fallback_used=True, fallback_tier=1,
        )
        rec = copy.deepcopy(self.record)
        rec["requirement"]["consult_record"] = fallback
        self.assertEqual(self.validate(rec), [])
        data = json.loads((self.task / fallback).read_text(encoding="utf-8"))
        self.assertTrue(data["fallback_used"])
        self.assertEqual(data["actual_model"], "gpt-6.3-astra")
        # 生产校验返回透明披露：不隐藏实际模型/授权 fallback/记录与校验器身份。
        errs, summary = cr.validate(self.task, rec)
        self.assertEqual(errs, [])
        req_disc = next(d for d in summary["consult_disclosures"]
                        if d["label"] == "requirement")
        self.assertEqual(req_disc["requested_model"], "gpt-6.3-astra-medium")
        self.assertEqual(req_disc["actual_model"], "gpt-6.3-astra")
        self.assertTrue(req_disc["fallback_used"])
        self.assertEqual(req_disc["fallback_tier"], 1)
        self.assertTrue(req_disc["authorized_fallback_success"])
        self.assertEqual(req_disc["request_key"], "key-authorized-fb")
        self.assertTrue(req_disc["verifier_sha256"])
        self.assertTrue(req_disc["record_sha256"])
        # 官方无效身份/无效响应在正式消费路径被拒绝，披露保持 verification_valid=false。
        for name, over in (
            ("bad-identity", {"identity_valid": False}),
            ("bad-response", {"response_valid": False}),
        ):
            rel = self.consult(name, requested_model="gpt-6.3-astra-medium",
                               actual_model="gpt-6.3-astra", **over)
            rec2 = copy.deepcopy(self.record)
            rec2["requirement"]["consult_record"] = rel
            errs2, summary2 = cr.validate(self.task, rec2)
            self.assertTrue(any("copilot official validation failed" in e for e in errs2), errs2)
            disc = next(d for d in summary2["consult_disclosures"]
                        if d["label"] == "requirement")
            self.assertFalse(disc["verification_valid"], disc)

    def test_official_invalid_result_rejected_even_with_editable_flags(self):
        forged = self.consult(
            "forged", identity_valid=True, response_valid=True,
            _stub_problems=["model-identity-unauthorized:gpt-evil"],
        )
        rec = copy.deepcopy(self.record)
        rec["requirement"]["consult_record"] = forged
        errs = self.validate(rec)
        self.assertTrue(any("copilot official validation failed" in e for e in errs))
        self.assertTrue(any("model-identity-unauthorized" in e for e in errs))

    def test_unavailable_copilot_verifier_fails_closed(self):
        os.environ["DESIGNWISE_COPILOT_DIR"] = str(self.task / "_missing_copilot")
        try:
            errs = self.validate()
        finally:
            os.environ["DESIGNWISE_COPILOT_DIR"] = str(self.copilot_dir)
        self.assertTrue(any("copilot official verification unavailable" in e for e in errs))

    def test_prompt_chain_and_final_binding(self):
        rec = copy.deepcopy(self.record)
        rec["prompts"][0]["final_prompt_sha256"] = "0" * 64
        self.assertTrue(any("sha256 mismatch" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["prompts"][0]["final_prompt"] = "assets/prompts/initial.md"
        rec["prompts"][0]["final_prompt_sha256"] = sha(self.task / "assets/prompts/initial.md")
        self.assertTrue(any("final_prompt equals initial_prompt" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["prompts"][0]["dispositions"] = [{"decision": "BOGUS", "advice": "x", "rationale": "y"}]
        self.assertTrue(any("decision must be one of" in e for e in self.validate(rec)))

    def test_generation_image_and_meta_binding(self):
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["sha256"] = "f" * 64
        self.assertTrue(any("sha256 mismatch" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["request_id"] = "wrong"
        self.assertTrue(any("request_id does not match meta" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["consumers"] = []
        self.assertTrue(any("consumers" in e for e in self.validate(rec)))

    def test_diagnosis_requires_real_image_and_visual_admission(self):
        bad = self.consult("novisual", visual_review={"satisfied": False})
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["diagnosis"]["consult_record"] = bad
        self.assertTrue(any("visual_review.satisfied" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["diagnosis"]["images"][0]["sha256"] = "1" * 64
        self.assertTrue(any("sha256 mismatch" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][0]["diagnosis"]["visual_understanding_check"]["verified"] = False
        self.assertTrue(any("visual_understanding_check.verified" in e for e in self.validate(rec)))

    def test_iteration_parent_and_relation(self):
        rec = copy.deepcopy(self.record)
        rec["iterations"][0]["to_generation"] = "g1"
        self.assertTrue(any("from and to must differ" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][1]["parent"] = None
        self.assertTrue(any("to_generation.parent" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["iterations"][0]["action"] = "unknown"
        self.assertTrue(any("iterations[0]: action" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["generations"][1]["action"] = "generate"
        self.assertTrue(any("cannot be generate" in e for e in self.validate(rec)))

    def test_page_recheck_same_generation_and_screenshots(self):
        self.write(self.task / "prototype/screenshots/home-v1.png", b"fake-shot-v1")
        self.write(self.task / "prototype/screenshots/home-v2.png", b"fake-shot-v2")
        shot1 = sha(self.task / "prototype/screenshots/home-v1.png")
        shot2 = sha(self.task / "prototype/screenshots/home-v2.png")
        rec = copy.deepcopy(self.record)
        rec["iterations"].append(
            {
                "issue_type": "usage_effect",
                "action": "page_recheck",
                "rationale": "页面使用效果修正后同一生成图重渲染复验",
                "from_generation": "g1",
                "to_generation": "g1",
                "before_screenshot": {
                    "path": "prototype/screenshots/home-v1.png", "sha256": shot1
                },
                "after_screenshot": {
                    "path": "prototype/screenshots/home-v2.png", "sha256": shot2
                },
            }
        )
        self.assertEqual(self.validate(rec), [])

        bad = copy.deepcopy(rec)
        bad["iterations"][-1]["after_screenshot"]["sha256"] = shot1
        bad["iterations"][-1]["after_screenshot"]["path"] = "prototype/screenshots/home-v1.png"
        self.assertTrue(any("before and after screenshots are identical" in e for e in self.validate(bad)))

        bad = copy.deepcopy(rec)
        bad["iterations"][-1]["from_generation"] = "g1"
        bad["iterations"][-1]["to_generation"] = "g2"
        self.assertTrue(any("page_recheck must keep the same" in e for e in self.validate(bad)))

        bad = copy.deepcopy(rec)
        bad["iterations"][-1]["after_screenshot"]["path"] = "prototype/screenshots/missing.png"
        self.assertTrue(any("file missing" in e for e in self.validate(bad)))

    def test_diagnosis_history_requires_real_images_and_visual_admission(self):
        rec = copy.deepcopy(self.record)
        rec["generations"][1]["diagnosis_history"] = [
            copy.deepcopy(self.record["generations"][0]["diagnosis"])
        ]
        self.assertEqual(self.validate(rec), [])
        bad = copy.deepcopy(rec)
        bad["generations"][1]["diagnosis_history"][0]["consult_record"] = self.consult(
            "novisual-history", visual_review={"satisfied": False}
        )
        self.assertTrue(any("visual_review.satisfied" in e for e in self.validate(bad)))
        bad = copy.deepcopy(rec)
        bad["generations"][1]["diagnosis_history"][0]["images"][0]["sha256"] = "2" * 64
        self.assertTrue(any("sha256 mismatch" in e for e in self.validate(bad)))

    def test_native_diagnosis_without_generation_passes(self):
        rec = copy.deepcopy(self.record)
        rec["prompts"] = []
        rec["generations"] = []
        rec["iterations"] = []
        del rec["asset_manifest"]
        rec["native_diagnoses"] = [
            {
                "id": "native-1",
                "status": "done",
                "issue_type": "usage_effect",
                "consult_record": self.c_diag1,
                "images": [
                    {"path": "assets/images/v1.png", "sha256": self.sha1,
                     "note": "原生代表页正常态真机截图"}
                ],
                "dispositions": [
                    {"decision": "ADOPTED", "advice": "收紧目标与读数层级",
                     "rationale": "原生代表页首屏任务更清楚"}
                ],
                "findings": [
                    {"defect": "目标与主读数分离", "evidence": "图 1 目标在环外",
                     "impact": "首眼要跨区域拼装", "priority": "P0",
                     "action": "目标紧贴读数并同组"}
                ],
                "visual_understanding_check": {
                    "features": ["主读数位于首屏中心"],
                    "verified": True,
                    "method": "ZCode 对照真机原图逐项核实",
                },
            }
        ]
        self.assertEqual(self.validate(rec), [])
        bad = copy.deepcopy(rec)
        bad["native_diagnoses"] = []
        self.assertTrue(any("native_diagnoses entry required" in e for e in self.validate(bad)))
        bad = copy.deepcopy(rec)
        bad["native_diagnoses"][0]["images"][0]["sha256"] = "3" * 64
        self.assertTrue(any("sha256 mismatch" in e for e in self.validate(bad)))

    def test_skipped_and_unavailable_need_reason(self):
        rec = copy.deepcopy(self.record)
        rec["requirement"] = {"status": "skipped"}
        self.assertTrue(any("requires a non-empty reason" in e for e in self.validate(rec)))
        rec = copy.deepcopy(self.record)
        rec["requirement"] = {"status": "unavailable", "reason": "Copilot 入口不可用"}
        self.assertEqual(self.validate(rec), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
