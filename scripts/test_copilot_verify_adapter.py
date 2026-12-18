#!/usr/bin/env python3
"""Copilot 正式校验适配器集成测试（只读加载已安装 Copilot 的 sol_call.py）。

不访问网络、不发起模型调用、不修改 Copilot。测试用受控合成的官方格式记录
验证适配器确实消费 Copilot 的权威判定：接受正常主模型、合法别名回显与授权
fallback 1/2；拒绝未授权模型、未授权/乱序 fallback、伪造或被篡改记录。
这些是受控合成的兼容性测试，不声称在测试中实时触发了模型 fallback。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import copilot_verify_adapter as cva  # noqa: E402


def _copilot_dir() -> Path | None:
    candidate = cva.resolve_copilot_dir()
    if (candidate / "scripts" / "sol_call.py").is_file():
        return candidate
    return None


def _load_sol_call(copilot_dir: Path):
    sol_path = copilot_dir / "scripts" / "sol_call.py"
    sys.path.insert(0, str(sol_path.parent))
    try:
        spec = importlib.util.spec_from_file_location("dw_test_copilot_sol_call", sol_path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _copilot_version(copilot_dir: Path, mod) -> str:
    for name in ("SKILL.md",):
        p = copilot_dir / name
        if p.is_file():
            m = re.search(r"Copilot v(\d+\.\d+\.\d+)", p.read_text(encoding="utf-8"))
            if m:
                version = m.group(1)
                # 只使用与当前路由契约一致的版本；测试记录按最新契约构造。
                if mod._version_tuple(version) >= (12, 1, 0):
                    return version
    return "12.1.0"


def _make_record(mod, copilot_dir: Path, *, requested: str, actual: str,
                 fallback_used: bool = False, attempts: list | None = None,
                 reply_text: str | None = None, version: str | None = None) -> dict:
    if reply_text is None:
        reply = {
            "schema": "copilot-sol-consult/v2",
            "assessment": "受控合成测试结论",
            "root_cause": "受控合成测试根因",
            "challenges": [], "options": [], "recommendation": "受控合成测试建议",
            "solution": [], "discoveries": [], "risks": [], "evidence_gaps": [],
            "next_actions": ["受控合成下一步"], "user_decision": [],
        }
        reply_text = json.dumps(reply, ensure_ascii=False, indent=2)
    parsed = mod.parse_consult_output(
        reply_text, problem_type="general", needs_comparison=True, legacy_style=False
    )
    question = "受控合成问题"
    request_effort = mod.effort_for_model(requested)
    try:
        effort = mod.effort_for_model(actual)
    except Exception:
        effort = request_effort
    inputs = mod.request_input_facts(
        mode="CONSULT", materials_sha256="", candidate_sha256="",
        model=requested, images_sha256="", context="", question=question,
        criteria="", problem_type="", reasoning_effort=request_effort,
    )
    request_key = mod.request_key_from_inputs(inputs)
    reply_sha = hashlib.sha256(reply_text.encode("utf-8")).hexdigest()
    request_sha = "0" * 64
    attempts_in = attempts if attempts is not None else [
        {"model": requested, "model_resolved": actual, "ok": True}
    ]
    # 按当前 Copilot 记录契约（V13）从尝试序列派生路由字段与逐行事实，
    # 使受控合成记录保持合法；非法/篡改场景由测试在派生后定点改写。
    rows = []
    prev_reason = ""
    for idx, row in enumerate(attempts_in):
        model_name = row.get("model")
        ok_value = row.get("ok")
        row_out = {
            "attempt_index": idx + 1,
            "fallback_tier": idx,
            "model": model_name,
            "model_resolved": row.get("model_resolved", ""),
            "ok": ok_value,
            "reasoning_effort": (mod.effort_for_model(model_name)
                                 if model_name in mod.SUPPORTED_MODELS else ""),
            "fallback_reason": "",
        }
        if ok_value is True:
            row_out["fallback_reason"] = prev_reason
            if not row_out["model_resolved"]:
                row_out["model_resolved"] = actual
        elif ok_value is False:
            error_class = row.get("error_class") or "upstream_server_error"
            allow = error_class not in {
                "upstream_auth", "upstream_client_error",
                "upstream_credential_cooling",
            }
            reason = (f"allowed:{error_class}" if allow
                      else f"denied:{error_class}")
            row_out["error_class"] = error_class
            row_out["error"] = ""
            row_out["upstream_code"] = ""
            row_out["fallback_decision"] = {
                "allow": bool(allow), "reason": reason,
                "error_class": error_class, "error_code": "",
                "upstream_code": "", "http_status": None,
            }
            row_out["fallback_reason"] = prev_reason
            if idx < len(attempts_in) - 1 and allow:
                prev_reason = reason
        rows.append(row_out)
    success_indices = [i for i, row in enumerate(rows) if row.get("ok") is True]
    success_index = success_indices[0] if len(success_indices) == 1 else 0
    fallback_tier = success_index if fallback_used else 0
    fallback_model_value = (rows[success_index]["model"]
                            if fallback_used and success_indices else "")
    fallback_reason_value = (rows[success_index]["fallback_reason"]
                             if fallback_used and success_indices else "")
    configured_chain = (list(mod.FALLBACK_MODELS)
                        if requested == mod.DEFAULT_MODEL else [])
    runtime = mod.runtime_provenance(str(copilot_dir / "scripts" / "sol_call.py"))
    attempts = rows
    record = {
        "schema": "copilot-sol-consult/v2",
        "schema_version": 2,
        "copilot_version": version or _copilot_version(copilot_dir, mod),
        "mode": "CONSULT",
        "ok": True,
        "provider": "codex",
        "zero_tool": True,
        "requested_model": requested,
        "actual_model": actual,
        "model": requested,
        "model_resolved": actual,
        "model_key": actual,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason_value,
        "fallback_tier": fallback_tier,
        "fallback_model": fallback_model_value,
        "attempts_count": len(attempts),
        "model_attempt_order": [row.get("model") for row in attempts],
        "configured_fallback_models": configured_chain,
        "requested_effort": request_effort,
        "attempts": attempts,
        "identity_valid": True,
        "response_valid": True,
        "request_key": request_key,
        "request_inputs": inputs,
        "materials_sha256": "",
        "candidate_sha256": "",
        "images_sha256": "",
        "image_count": 0,
        "images": [],
        "question_text": question,
        "context_text": "",
        "problem_type": "general",
        "reply_text": reply_text,
        "reply_sha256": reply_sha,
        "reply_chars": len(reply_text),
        "reply_source": "upstream_text",
        "reasoning_effort": effort,
        "reasoning_mode": "standard",
        "reasoning_resolved": {"effort": effort, "mode": "standard"},
        "reasoning_evidence": {
            "level": "request+echo",
            "requested_effort": effort,
            "request_sha256": request_sha,
            "actual_effort_independently_verified": False,
            "upstream_echo": {"effort": effort, "mode": "standard"},
            "upstream_echo_matched": True,
        },
        "request_sha256": request_sha,
        "visual_review": {"satisfied": False, "image_count": 0},
        "image_delivery": {"payload_attached": {"verified": True}},
        "binding_problems": [],
        "candidate_drift": False,
        "needs_comparison": False,
        "runtime_source": runtime.get("runtime_source"),
        "runtime_script": runtime.get("runtime_script"),
        "runtime_script_sha256": runtime.get("runtime_script_sha256"),
        "runtime_modules_sha256": runtime.get("runtime_modules_sha256"),
        "runtime_manifest_schema": runtime.get("runtime_manifest_schema"),
        "runtime_modules": runtime.get("runtime_modules"),
        "runtime_module_origins_ok": runtime.get("runtime_module_origins_ok"),
        "runtime_modules_stable": True,
    }
    for key in mod.CONSULT_V5_TEXT_FIELDS:
        record[key] = parsed.get(key, "")
    for key in mod.CONSULT_V5_LIST_FIELDS:
        record[key] = parsed.get(key, [])
    return record


class CopilotVerifyAdapterIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.copilot_dir = _copilot_dir()
        if self.copilot_dir is None:
            self.skipTest("installed Copilot scripts/sol_call.py not found (read-only adapter integration skipped)")
        self.mod = _load_sol_call(self.copilot_dir)
        if self.mod is None or not callable(getattr(self.mod, "consult_result_validity", None)):
            self.skipTest("installed Copilot sol_call.py cannot be loaded for integration test")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.primary = self.mod.DEFAULT_MODEL
        self.canonical_echo = self.mod.allowed_response_models(self.primary)[-1]
        self.fallback_chain = tuple(self.mod.FALLBACK_MODELS)

    def tearDown(self):
        if hasattr(self, "tmp"):
            self.tmp.cleanup()

    def verify(self, record: dict, name: str = "record.json") -> dict:
        path = self.root / name
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        return cva.verify_copilot_record(path, copilot_dir=self.copilot_dir)

    def test_normal_primary_with_legal_alias_echo_is_valid(self):
        rec = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=self.canonical_echo, fallback_used=False,
        )
        res = self.verify(rec, "primary.json")
        self.assertTrue(res["available"], res)
        self.assertTrue(res["valid"], res)
        self.assertFalse(res["authorized_fallback_success"])

    def test_authorized_fallback_tier1_and_tier2_are_valid(self):
        tier1 = self.fallback_chain[0]
        echo1 = self.mod.allowed_response_models(tier1)[-1]
        rec1 = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=echo1, fallback_used=True,
            attempts=[
                {"model": self.primary, "model_resolved": "", "ok": False},
                {"model": tier1, "model_resolved": echo1, "ok": True},
            ],
        )
        res1 = self.verify(rec1, "fallback1.json")
        self.assertTrue(res1["available"], res1)
        self.assertTrue(res1["valid"], res1)
        self.assertTrue(res1["authorized_fallback_success"])

        tier2 = self.fallback_chain[1]
        echo2 = self.mod.allowed_response_models(tier2)[-1]
        rec2 = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=echo2, fallback_used=True,
            attempts=[
                {"model": self.primary, "model_resolved": "", "ok": False},
                {"model": tier1, "model_resolved": "", "ok": False},
                {"model": tier2, "model_resolved": echo2, "ok": True},
            ],
        )
        res2 = self.verify(rec2, "fallback2.json")
        self.assertTrue(res2["available"], res2)
        self.assertTrue(res2["valid"], res2)
        self.assertTrue(res2["authorized_fallback_success"])

    def test_illegal_model_rejected_even_with_identity_true(self):
        rec = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual="gpt-unlisted-9", fallback_used=False,
        )
        res = self.verify(rec, "illegal.json")
        self.assertTrue(res["available"], res)
        self.assertFalse(res["valid"], res)
        self.assertTrue(any("unauthorized" in p for p in res["problems"]) or res["reasons"])

    def test_unauthorized_fallback_and_wrong_sequence_rejected(self):
        tier2 = self.fallback_chain[1]
        echo2 = self.mod.allowed_response_models(tier2)[-1]
        # 跳过 tier1 直接由 tier2 接管：尝试序列不合法。
        rec_skip = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=echo2, fallback_used=True,
            attempts=[
                {"model": self.primary, "model_resolved": "", "ok": False},
                {"model": tier2, "model_resolved": echo2, "ok": True},
            ],
        )
        res = self.verify(rec_skip, "skip-tier.json")
        self.assertTrue(res["available"], res)
        self.assertFalse(res["valid"], res)
        self.assertFalse(res["authorized_fallback_success"])
        # 声称 fallback 但成功行仍为主模型尝试：冒充/未授权。
        rec_fake = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=self.canonical_echo, fallback_used=True,
            attempts=[{"model": self.primary, "model_resolved": self.canonical_echo, "ok": True}],
        )
        res2 = self.verify(rec_fake, "fake-fallback.json")
        self.assertTrue(res2["available"], res2)
        self.assertFalse(res2["valid"], res2)

    def test_forged_fields_or_tampered_reply_rejected(self):
        base = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=self.canonical_echo, fallback_used=False,
        )
        # 篡改回复但保留旧 reply_sha256 / 派生字段。
        tampered = json.loads(json.dumps(base))
        tampered["reply_text"] = tampered["reply_text"].replace("受控合成测试结论", "被篡改的结论")
        res = self.verify(tampered, "tampered.json")
        self.assertTrue(res["available"], res)
        self.assertFalse(res["valid"], res)
        # response_valid 被改成 false 的记录必须拒绝。
        bad_resp = json.loads(json.dumps(base))
        bad_resp["response_valid"] = False
        res2 = self.verify(bad_resp, "bad-response.json")
        self.assertFalse(res2["valid"], res2)
        # 可编辑的 identity_valid 布尔不能洗白非法模型：合法模型字段改为非法但保持 identity_valid=true。
        forged = json.loads(json.dumps(base))
        forged["actual_model"] = "gpt-unlisted-9"
        forged["identity_valid"] = True
        res3 = self.verify(forged, "forged-identity.json")
        self.assertTrue(res3["available"], res3)
        self.assertFalse(res3["valid"], res3)


    def test_verifier_identity_and_no_cache_on_same_mtime_content_change(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        croot = Path(tmp.name)
        (croot / "scripts").mkdir(parents=True)
        sol = croot / "scripts" / "sol_call.py"
        sol.write_text(
            "def consult_result_validity(record):\n"
            "    return {'valid': bool(record.get('accept_flag')), "
            "'reasons': [] if record.get('accept_flag') else ['rejected'], "
            "'problems': []}\n", encoding="utf-8")
        rec_path = croot / "r.json"
        rec_path.write_text(json.dumps({"accept_flag": True}), encoding="utf-8")
        first = cva.verify_copilot_record(rec_path, copilot_dir=croot)
        self.assertTrue(first["available"], first)
        self.assertTrue(first["valid"], first)
        old_sha = hashlib.sha256(sol.read_bytes()).hexdigest()
        self.assertEqual(first["verifier_sha256"], old_sha)
        self.assertEqual(first["record_sha256"],
                         hashlib.sha256(rec_path.read_bytes()).hexdigest())
        st = sol.stat()
        sol.write_text(
            "def consult_result_validity(record):\n"
            "    return {'valid': False, 'reasons': ['content-changed'], "
            "'problems': []}\n", encoding="utf-8")
        os.utime(sol, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertEqual(sol.stat().st_mtime_ns, st.st_mtime_ns)
        second = cva.verify_copilot_record(rec_path, copilot_dir=croot)
        self.assertTrue(second["available"], second)
        self.assertFalse(second["valid"], second)
        new_sha = hashlib.sha256(sol.read_bytes()).hexdigest()
        self.assertNotEqual(new_sha, old_sha)
        self.assertEqual(second["verifier_sha256"], new_sha)

    def test_stale_same_size_same_mtime_pyc_does_not_override_source(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        croot = Path(tmp.name)
        (croot / "scripts").mkdir(parents=True)
        sol = croot / "scripts" / "sol_call.py"
        # 两版源码长度完全相同，只有真假和原因标签不同。
        src_a = ("def consult_result_validity(record):\n"
                 "    return  {'valid': True, 'reasons': ['AAAA'], 'problems': []}\n")
        src_b = ("def consult_result_validity(record):\n"
                 "    return {'valid': False, 'reasons': ['BBBB'], 'problems': []}\n")
        self.assertEqual(len(src_a), len(src_b))
        sol.write_text(src_a, encoding="utf-8")
        # 预先形成包含 A 版本字节码的 __pycache__ 缓存。
        import py_compile
        pyc = Path(importlib.util.cache_from_source(str(sol)))
        py_compile.compile(str(sol), cfile=str(pyc), doraise=True)
        self.assertTrue(pyc.is_file())
        st = sol.stat()
        sol.write_text(src_b, encoding="utf-8")
        os.utime(sol, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertEqual(sol.stat().st_size, len(src_b.encode("utf-8")))
        self.assertEqual(sol.stat().st_mtime_ns, st.st_mtime_ns)
        rec_path = croot / "r.json"
        rec_path.write_text(json.dumps({"flag": True}), encoding="utf-8")
        res = cva.verify_copilot_record(rec_path, copilot_dir=croot)
        self.assertTrue(res["available"], res)
        self.assertFalse(res["valid"], res)
        self.assertEqual(res["reasons"], ["BBBB"])
        self.assertEqual(res["verifier_sha256"],
                         hashlib.sha256(src_b.encode("utf-8")).hexdigest())

    def test_record_change_during_official_verification_fails_closed(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        croot = Path(tmp.name)
        (croot / "scripts").mkdir(parents=True)
        (croot / "scripts" / "sol_call.py").write_text(
            "def consult_result_validity(record):\n"
            "    return {'valid': True, 'reasons': [], 'problems': []}\n",
            encoding="utf-8")
        rec_path = croot / "live.json"
        raw = json.dumps({"snapshot": "A"}, sort_keys=True).encode("utf-8")
        rec_path.write_bytes(raw)
        # 调用期间磁盘内容被替换：读取快照通过，但验证后重读发现变化，必须丢弃结果。
        rec_path.write_bytes(json.dumps({"snapshot": "B"}, sort_keys=True).encode("utf-8"))
        res = cva.verify_copilot_record_data(raw, record_path=rec_path, copilot_dir=croot)
        self.assertFalse(res["available"], res)
        self.assertFalse(res["valid"], res)
        self.assertIn("changed during", str(res.get("error")), res)

    def test_official_verifier_identity_recorded_in_integration(self):
        rec = _make_record(
            self.mod, self.copilot_dir,
            requested=self.primary, actual=self.canonical_echo, fallback_used=False,
        )
        path = self.root / "identity.json"
        raw = json.dumps(rec, ensure_ascii=False).encode("utf-8")
        path.write_bytes(raw)
        res = cva.verify_copilot_record(path, copilot_dir=self.copilot_dir)
        self.assertTrue(res["available"], res)
        self.assertTrue(res["valid"], res)
        sol = self.copilot_dir / "scripts" / "sol_call.py"
        self.assertEqual(res["verifier_sha256"],
                         hashlib.sha256(sol.read_bytes()).hexdigest())
        self.assertEqual(res["record_sha256"], hashlib.sha256(raw).hexdigest())
        facts = cva.summarize_record_facts(rec, res)
        self.assertEqual(facts["requested_model"], self.primary)
        self.assertEqual(facts["actual_model"], self.canonical_echo)
        self.assertFalse(facts["fallback_used"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
