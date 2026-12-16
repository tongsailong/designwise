#!/usr/bin/env python3
"""DesignWise 4.2 Native Design Contract (`designwise-native-contract/v1`) 校验（4.1 引入）。

只做机器可判定的结构、引用、阶段冻结、实现映射、偏差与验收证据绑定检查；
不判断设计好坏、不把结构通过当成原生体验通过，也不替代 SG3-B/SG6 的语义评审。

阶段规则：
- SG2/SG3：`handoff/native-contract.json` 建立并可渐进完善；SG3 起必须分别记录
  sg3_a（视觉/产品）与 sg3_b（原生体验/平台可行性）的评审结论，互不替代。
- SG4：契约必须冻结；十类覆盖域完整；核心 Intent 有可观察通过条件与证据要求；
  无理由 N/A、缺失核心内容或未通过 SG3-B 时阻止交接。
- SG5：核心 Intent 必须有 Intent-to-Code 映射与偏差记录；只声明改动 token/
  颜色/圆角/字体不能满足要求结构或行为变化的 Intent。
- SG6：每条 Intent 有验收记录，五类状态轴分开，义务结果可为 PASS/FAIL/
  NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A；真机已验证但结果 FAIL 合法；所有证据
  绑定最终候选、设备/场景与真实文件；HTML 证据不能充作原生验收证据。
"""
from __future__ import annotations

import json
from pathlib import Path

CONTRACT_SCHEMA = "designwise-native-contract/v1"
CONTRACT_REL = "handoff/native-contract.json"

REQUIRED_DOMAINS = (
    "page_component_mapping",
    "state_matrix",
    "interaction_behavior",
    "navigation_back",
    "motion_spec",
    "haptic_spec",
    "typography_a11y",
    "platform_adaptation",
    "custom_component_intent",
    "acceptance_evidence",
)

CONTRACT_STATUS = ("draft", "reviewed", "frozen")
PLATFORMS = ("android", "ios", "multi")
REVIEW_STATUS = ("pass", "fail", "partial", "blocked", "not_run")
DIMENSIONS = (
    "Visual Craft",
    "Native Feel",
    "Interaction Craft",
    "Motion Craft",
    "Component Craft",
    "Accessibility",
    "Device Adaptation",
)
RESULT_VALUES = ("PASS", "FAIL", "NOT_VERIFIED", "NOT_TESTED", "BLOCKED", "N/A")
SPEC_AXIS = ("defined", "missing", "not_applicable")
HTML_AXIS = ("verified", "not_verified", "not_applicable")
IMPL_AXIS = ("done", "partial", "not_started", "not_applicable")
DEVICE_AXIS = ("verified", "not_verified", "not_tested", "not_applicable")
INTENT_TYPES = ("page", "flow", "component_family", "transition", "adaptation",
                "custom_component", "state")
REQUIRED_CHANGES = ("structure", "behavior", "structure_and_behavior", "visual", "none")
CHANGE_TYPES = ("new", "reused", "adjusted")
CHANGED_SCOPES = (
    "layout", "component", "interaction", "motion", "haptic", "copy",
    "token", "color", "radius", "font", "platform_adaptation",
)
VISUAL_ONLY_SCOPES = {"token", "color", "radius", "font"}
PRESERVATIONS = ("preserved", "adapted_with_deviation", "not_preserved")
DISPOSITIONS = ("allowed_variation", "contract_revision", "defect")

# 验收证据只接受能来自原生候选/设备的类型；HTML 渲染、静态源码分析不能
# 直接证明原生体验通过。
ACCEPTANCE_EVIDENCE_TYPES = (
    "device_screenshot",
    "screen_recording",
    "motion_keyframes",
    "runtime_observation",
    "haptic_observation",
)
REJECTED_EVIDENCE_TYPES = ("html_render", "html_screenshot", "static_analysis")
DYNAMIC_NATIVE_EVIDENCE_TYPES = set(ACCEPTANCE_EVIDENCE_TYPES) - {"device_screenshot"}
MOTION_TIMING_MODES = ("platform_default", "custom")
HAPTIC_POLICY_KINDS = ("confirmation", "selection", "completion", "error", "quiet")

PLACEHOLDER = {
    "", "-", "—", "todo", "tbd", "待定", "待补", "待补充", "稍后补充",
    "待完成", "待确认", "暂定", "未定", "未填写", "n/a", "na", "none", "null",
}
NA_STATUSES = {"not_applicable", "not-applicable", "na", "n/a"}
NON_REASON = {
    "", "-", "—", "n/a", "na", "na.", "none", "null", "not applicable",
    "not_applicable", "不适用", "无", "暂无", "不需要",
}


def _s(v) -> str:
    return v.strip() if isinstance(v, str) else ""


def _placeholder(v) -> bool:
    return _s(v).lower() in PLACEHOLDER


def _text_ok(v) -> bool:
    """非空且不是占位词。"""
    return isinstance(v, str) and not _placeholder(v)


def _reason_ok(v) -> bool:
    """N/A / NOT_VERIFIED 等理由不能为空，也不能用同义反复的『不适用』。"""
    if isinstance(v, dict):
        v = v.get("reason")
    return isinstance(v, str) and v.strip().lower() not in NON_REASON


def _is_na_obj(v) -> bool:
    return isinstance(v, dict) and str(v.get("status", "")).strip().lower() in NA_STATUSES


def _na_obj_ok(v) -> tuple[bool, str]:
    if not _is_na_obj(v):
        return False, "not a not_applicable object"
    if not _reason_ok(v.get("reason")):
        return False, "not_applicable 必须写非空且具体的原因（不能只写『不适用/无/N/A』）"
    return True, ""


def _has_substance(v, depth: int = 0) -> bool:
    """判断规则/字段是否有真实内容；N/A 规则对象另行校验 reason。"""
    if depth > 6:
        return bool(v)
    if isinstance(v, str):
        return _text_ok(v)
    if isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, list):
        return bool(v) and all(_has_substance(x, depth + 1) for x in v)
    if isinstance(v, dict):
        if not v:
            return False
        if _is_na_obj(v):
            return _na_obj_ok(v)[0]
        return any(_has_substance(x, depth + 1) for x in v.values())
    return False


def _list_of_texts(v) -> bool:
    return isinstance(v, list) and bool(v) and all(_text_ok(x) for x in v)


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (OSError, json.JSONDecodeError) as exc:
        return None, str(exc)


def _resolve_evidence(task: Path, raw: str) -> Path | None:
    """任务目录内证据路径；拒绝目录穿越与绝对路径逃逸。"""
    if not isinstance(raw, str) or not raw.strip():
        return None
    p = Path(raw.strip())
    base = task.resolve()
    target = p if p.is_absolute() else base / p
    try:
        target = target.resolve()
    except OSError:
        return None
    if target != base and base not in target.parents:
        return None
    return target


def _effective_rule(intent: dict, domain: str, shared_rules: dict):
    """返回 (状态, 值)：status ∈ ('covered','not_applicable','missing','invalid')。"""
    ov = intent.get("overrides") if isinstance(intent.get("overrides"), dict) else {}
    na = intent.get("na") if isinstance(intent.get("na"), dict) else {}
    if domain in ov:
        val = ov[domain]
        if _is_na_obj(val):
            return ("not_applicable", val.get("reason")) if _na_obj_ok(val)[0] else ("invalid", val)
        return ("covered", val) if _has_substance(val) else ("invalid", val)
    if domain in na:
        val = na[domain]
        return ("not_applicable", val) if _reason_ok(val) else ("invalid", val)
    if domain in shared_rules:
        val = shared_rules[domain]
        if _is_na_obj(val):
            return ("not_applicable", val.get("reason")) if _na_obj_ok(val)[0] else ("invalid", val)
        return ("covered", val) if _has_substance(val) else ("invalid", val)
    return ("missing", None)


def _intent_effective_domains(intent: dict, shared_rules: dict) -> dict[str, str]:
    out = {}
    domains = intent.get("coverage_domains")
    if not isinstance(domains, list):
        return out
    for d in domains:
        if d in REQUIRED_DOMAINS:
            status, _ = _effective_rule(intent, d, shared_rules)
            out[d] = status
    return out


def _evidence_name(raw: str) -> str:
    if raw in ("not_applicable", "n/a", "N/A"):
        return "not_applicable"
    return raw


def _validate_motion_policies(val, err_, prefix: str) -> None:
    """4.2 P1-7：仅当显式提供 motion_spec.policies[] 时校验字段/冲突。"""
    if not isinstance(val, dict) or "policies" not in val:
        return
    policies = val.get("policies")
    if not isinstance(policies, list) or not policies:
        err_("native-contract-motion-policy-invalid",
             f"{prefix}.policies 必须是非空数组；不逐动作建档时应省略 policies，保留普通规则")
        return
    seen: set[str] = set()
    required = ("purpose", "trigger", "from_state", "to_state", "interrupt",
                "lifecycle", "reduced_motion", "platform_default_applicability",
                "verification")
    for i, p in enumerate(policies):
        tag = f"{prefix}.policies[{i}]"
        if not isinstance(p, dict):
            err_("native-contract-motion-policy-invalid", f"{tag} 必须是对象")
            continue
        pid = _s(p.get("id"))
        if not _text_ok(pid):
            err_("native-contract-motion-policy-field", f"{tag} 缺少非空 id")
        elif pid in seen:
            err_("native-contract-motion-policy-duplicate", f"{tag} id 重复：{pid}")
        else:
            seen.add(pid)
        for field in required:
            if not _reason_ok(p.get(field)):
                err_("native-contract-motion-policy-field",
                     f"{tag}({pid or '?'}) 缺少非空有效的 {field}")
        timing = p.get("timing")
        if not isinstance(timing, dict):
            err_("native-contract-motion-policy-field",
                 f"{tag}({pid or '?'}) timing 必须是对象（mode=platform_default/custom）")
            continue
        mode = timing.get("mode")
        if mode not in MOTION_TIMING_MODES:
            err_("native-contract-motion-policy-field",
                 f"{tag}({pid or '?'}) timing.mode={mode!r}，只能是 "
                 f"{'/'.join(MOTION_TIMING_MODES)}")
        elif mode == "custom":
            if not _text_ok(timing.get("duration")) or not _text_ok(timing.get("easing")):
                err_("native-contract-motion-policy-field",
                     f"{tag}({pid or '?'}) 自定义时序必须给 duration 与 easing")
        elif mode == "platform_default":
            if not _reason_ok(timing.get("reason")):
                err_("native-contract-motion-policy-field",
                     f"{tag}({pid or '?'}) 平台默认时序必须写具体 reason（为何适用）")


def _validate_haptic_policies(val, err_, prefix: str) -> None:
    """4.2 P1-7：仅当显式提供 haptic_spec.policies[] 时校验字段/语义。"""
    if not isinstance(val, dict) or "policies" not in val:
        return
    policies = val.get("policies")
    if not isinstance(policies, list) or not policies:
        err_("native-contract-haptic-policy-invalid",
             f"{prefix}.policies 必须是非空数组；不逐动作建档时应省略 policies")
        return
    seen: set[str] = set()
    for i, p in enumerate(policies):
        tag = f"{prefix}.policies[{i}]"
        if not isinstance(p, dict):
            err_("native-contract-haptic-policy-invalid", f"{tag} 必须是对象")
            continue
        pid = _s(p.get("id"))
        if not _text_ok(pid):
            err_("native-contract-haptic-policy-field", f"{tag} 缺少非空 id")
        elif pid in seen:
            err_("native-contract-haptic-policy-duplicate", f"{tag} id 重复：{pid}")
        else:
            seen.add(pid)
        if not _text_ok(p.get("trigger")):
            err_("native-contract-haptic-policy-field",
                 f"{tag}({pid or '?'}) 缺少 trigger（触发动作/场景）")
        kind = p.get("kind")
        if kind not in HAPTIC_POLICY_KINDS:
            err_("native-contract-haptic-policy-field",
                 f"{tag}({pid or '?'}) kind={kind!r}，只能是 "
                 f"{'/'.join(HAPTIC_POLICY_KINDS)}")
        if p.get("respects_system_setting") is not True:
            err_("native-contract-haptic-policy-field",
                 f"{tag}({pid or '?'}) 必须显式 respects_system_setting: true（尊重系统触感/振动设置）")
        if not _reason_ok(p.get("no_hardware_behavior")):
            err_("native-contract-haptic-policy-field",
                 f"{tag}({pid or '?'}) 缺少 no_hardware_behavior（无触觉硬件/API 不可用时的行为）")
        if not _reason_ok(p.get("verification")):
            err_("native-contract-haptic-policy-field",
                 f"{tag}({pid or '?'}) 缺少 verification（触觉观察/验证方式）")


def check_native_contract(root: Path, task: Path, stage: int, rep) -> None:
    """校验 Native Design Contract 并把结构问题写入 rep（error）或 warning。

    rep 只需提供 error/warn/mark 方法（check-deliverables.Report 兼容）。
    """
    if stage < 2:
        return
    path = task / CONTRACT_REL
    rep.mark(CONTRACT_REL)
    if not path.is_file():
        rep.error(
            "native-contract-missing", str(path),
            "阶段 2 起必须建立 handoff/native-contract.json（designwise-native-contract/v1）；"
            "它是 SG2–SG6 同一份渐进式原生设计契约，缺失时不得进入交接或声明原生设计完成",
        )
        return
    data, err = _read_json(path)
    if err:
        rep.error("native-contract-invalid", str(path), f"JSON 无法解析：{err}")
        return
    if not isinstance(data, dict):
        rep.error("native-contract-invalid", str(path), "顶层必须是对象")
        return

    where = str(path)
    schema = data.get("schema")
    if schema != CONTRACT_SCHEMA:
        rep.error("native-contract-schema", where,
                  f"schema 必须是 {CONTRACT_SCHEMA}，当前为 {schema!r}")

    def err_(code: str, msg: str) -> None:
        rep.error(code, where, msg)

    if not _text_ok(data.get("contract_version")):
        err_("native-contract-field-missing", "缺少非空 contract_version（如 1.0.0 / v1）")
    status = data.get("status")
    if status not in CONTRACT_STATUS:
        err_("native-contract-status", f"status={status!r}，只能是 {'/'.join(CONTRACT_STATUS)}")
    if stage >= 4 and status != "frozen":
        err_("native-contract-freeze-required",
             f"阶段 4 起 Native Design Contract 必须冻结（status=frozen），当前 {status!r}；"
             "SG4 交接必须使用冻结版本")
    if data.get("platform") not in PLATFORMS:
        err_("native-contract-field-missing",
             f"platform={data.get('platform')!r}，只能是 {'/'.join(PLATFORMS)}")
    if not _text_ok(data.get("direction_ref")):
        err_("native-contract-field-missing", "缺少 direction_ref（方向批准/合法豁免依据）")
    if not _list_of_texts(data.get("scope")):
        err_("native-contract-field-missing", "scope 必须是非空页面/状态 id 数组（P*/S*/X*）")
    metadata = data.get("metadata")
    if not isinstance(metadata, dict) or not _list_of_texts(metadata.get("device_baseline")):
        err_("native-contract-field-missing",
             "metadata.device_baseline 必须是非空数组（目标设备/屏幕/系统基线）")
    if not isinstance(metadata, dict) or not _list_of_texts(metadata.get("target_versions")):
        err_("native-contract-field-missing",
             "metadata.target_versions 必须是非空数组（目标平台/最低版本）")
    if not isinstance(data.get("references"), dict):
        err_("native-contract-field-missing", "references 必须是对象（文档/基线/资产引用）")

    # ---- 共享规则 / 十类覆盖域 ----
    shared = data.get("shared_rules")
    if not isinstance(shared, dict):
        err_("native-contract-field-missing", "shared_rules 必须是对象")
        shared = {}
    else:
        for key, val in shared.items():
            if _is_na_obj(val):
                ok, why = _na_obj_ok(val)
                if not ok:
                    err_("native-contract-na-reason-missing", f"shared_rules.{key}: {why}")
            elif not _has_substance(val):
                err_("native-contract-placeholder", f"shared_rules.{key} 为空或仅为占位词")
        _validate_motion_policies(shared.get("motion_spec"), err_, "shared_rules.motion_spec")
        _validate_haptic_policies(shared.get("haptic_spec"), err_, "shared_rules.haptic_spec")

    intents = data.get("intents")
    if not isinstance(intents, list) or not intents:
        err_("native-contract-field-missing", "intents 必须是非空数组（设计义务）")
        intents = []

    top_scope = data.get("scope") if isinstance(data.get("scope"), list) else []
    top_scope_set = {str(x).strip() for x in top_scope if str(x).strip()}
    intent_ids: list[str] = []
    intent_map: dict[str, dict] = {}
    represented = {d for d in REQUIRED_DOMAINS if d in shared}
    core_ids: list[str] = []

    coverage_path = task / "coverage.json"
    coverage_data = None
    coverage_build_id = ""
    coverage_ids: set[str] = set()
    if coverage_path.is_file():
        cov, _ = _read_json(coverage_path)
        if isinstance(cov, dict):
            coverage_data = cov
            build = cov.get("build")
            if isinstance(build, dict) and _text_ok(build.get("id")):
                coverage_build_id = _s(build.get("id"))
            items = cov.get("items")
            if isinstance(items, list):
                coverage_ids = {str(it.get("id")).strip() for it in items
                                if isinstance(it, dict) and _text_ok(it.get("id"))}

    for idx, intent in enumerate(intents):
        tag = f"intents[{idx}]"
        if not isinstance(intent, dict):
            err_("native-contract-intent-field", f"{tag} 必须是对象")
            continue
        iid = _s(intent.get("id"))
        if not _text_ok(iid):
            err_("native-contract-intent-field", f"{tag} 缺少非空 id")
        elif iid in intent_ids:
            err_("native-contract-intent-duplicate", f"intent id 重复：{iid}")
        else:
            intent_ids.append(iid)
            intent_map[iid] = intent
        it_tag = f"{tag}({iid or '?'})"
        ov_raw = intent.get("overrides")
        if isinstance(ov_raw, dict):
            _validate_motion_policies(ov_raw.get("motion_spec"), err_,
                                      f"{it_tag}.overrides.motion_spec")
            _validate_haptic_policies(ov_raw.get("haptic_spec"), err_,
                                      f"{it_tag}.overrides.haptic_spec")
        if not isinstance(intent.get("core"), bool):
            err_("native-contract-intent-field", f"{it_tag} 必须显式写 core: true/false")
        elif intent.get("core"):
            if iid:
                core_ids.append(iid)
        scopes = intent.get("scope")
        if not _list_of_texts(scopes):
            err_("native-contract-intent-field", f"{it_tag} 缺少非空 scope 数组")
        else:
            for s in scopes:
                if top_scope_set and s not in top_scope_set:
                    err_("native-contract-scope-unknown",
                         f"{it_tag} 的 scope={s!r} 不在顶层 scope 中")
        if intent.get("type") not in INTENT_TYPES:
            err_("native-contract-intent-field",
                 f"{it_tag} type={intent.get('type')!r}，只能是 {'/'.join(INTENT_TYPES)}")
        domains = intent.get("coverage_domains")
        if not isinstance(domains, list) or not domains:
            err_("native-contract-intent-field", f"{it_tag} 缺少非空 coverage_domains")
            domains = []
        else:
            bad = [str(d) for d in domains if d not in REQUIRED_DOMAINS]
            if bad:
                err_("native-contract-intent-field",
                     f"{it_tag} coverage_domains 含未知域：{', '.join(bad)}")
            for d in domains:
                if d not in REQUIRED_DOMAINS:
                    continue
                if d in shared:
                    represented.add(d)
                elif isinstance(intent.get("overrides"), dict) and d in intent["overrides"]:
                    represented.add(d)
                elif isinstance(intent.get("na"), dict) and d in intent["na"]:
                    represented.add(d)
                else:
                    err_("native-contract-domain-missing",
                         f"{it_tag} 声明覆盖域 {d}，但 shared_rules/overrides/na 都没有给出规则；"
                         "每个声明域必须有可解决的内容或具体 N/A 理由")
        if not _text_ok(intent.get("task")):
            err_("native-contract-intent-field", f"{it_tag} 缺少 task（设计意图/用户任务）")
        if not _list_of_texts(intent.get("invariants")):
            err_("native-contract-intent-field", f"{it_tag} 缺少非空 invariants 数组")
        if not _list_of_texts(intent.get("observable_pass")):
            err_("native-contract-intent-field",
                 f"{it_tag} 缺少非空 observable_pass 数组（可观察通过条件）")
        if intent.get("required_change") not in REQUIRED_CHANGES:
            err_("native-contract-intent-field",
                 f"{it_tag} required_change={intent.get('required_change')!r}，"
                 f"只能是 {'/'.join(REQUIRED_CHANGES)}")
        reqs = intent.get("evidence_requirements")
        if not isinstance(reqs, list) or not reqs:
            err_("native-contract-intent-field",
                 f"{it_tag} 缺少非空 evidence_requirements（声明与证据类型对应）")
        else:
            for j, req in enumerate(reqs):
                if not isinstance(req, dict):
                    err_("native-contract-intent-field",
                         f"{it_tag} evidence_requirements[{j}] 必须是对象")
                    continue
                if not _text_ok(req.get("claim")):
                    err_("native-contract-intent-field",
                         f"{it_tag} evidence_requirements[{j}] 缺少 claim")
                types = req.get("required_types")
                if not _list_of_texts(types):
                    err_("native-contract-intent-field",
                         f"{it_tag} evidence_requirements[{j}] 缺少非空 required_types")
                else:
                    bad = [t for t in types if t not in ACCEPTANCE_EVIDENCE_TYPES]
                    if any(t in REJECTED_EVIDENCE_TYPES for t in types):
                        err_("native-contract-html-not-native-evidence",
                             f"{it_tag} evidence_requirements[{j}] 不得把 HTML/静态分析列为"
                             "原生验收必需证据；HTML 不能证明原生体验")
                    elif bad:
                        err_("native-contract-field-missing",
                             f"{it_tag} evidence_requirements[{j}] 含未知证据类型：{', '.join(bad)}")
        refs = intent.get("rule_refs")
        if refs is not None:
            if not isinstance(refs, list):
                err_("native-contract-ref-invalid", f"{it_tag} rule_refs 必须是数组")
            else:
                for ref in refs:
                    if not isinstance(ref, str) or not ref.strip():
                        err_("native-contract-ref-invalid", f"{it_tag} rule_refs 含空引用")
                        continue
                    ref = ref.strip()
                    if ref.startswith("shared_rules."):
                        key = ref[len("shared_rules."):]
                        if key not in shared:
                            err_("native-contract-ref-invalid",
                                 f"{it_tag} rule_refs 指向不存在的 shared_rules.{key}")
                    elif ref.startswith("intent:"):
                        target = ref[len("intent:"):]
                        if target not in intent_map and target not in intent_ids:
                            # 引用可能指向后定义的 intent；延后一轮检查会漏掉，这里先查原文 ids
                            all_ids = {str(x.get("id")).strip() for x in intents
                                       if isinstance(x, dict)}
                            if target not in all_ids:
                                err_("native-contract-ref-invalid",
                                     f"{it_tag} rule_refs 指向不存在的 intent:{target}")
                    else:
                        err_("native-contract-ref-invalid",
                             f"{it_tag} rule_refs 引用格式应为 shared_rules.<key> 或 intent:<id>：{ref!r}")
        overrides = intent.get("overrides")
        if overrides is not None:
            if not isinstance(overrides, dict):
                err_("native-contract-intent-field", f"{it_tag} overrides 必须是对象")
            else:
                for d, val in overrides.items():
                    if d not in REQUIRED_DOMAINS:
                        err_("native-contract-intent-field",
                             f"{it_tag} overrides 含未知域：{d!r}")
                    if _is_na_obj(val):
                        ok, why = _na_obj_ok(val)
                        if not ok:
                            err_("native-contract-na-reason-missing",
                                 f"{it_tag} overrides.{d}: {why}")
                    elif not _has_substance(val):
                        err_("native-contract-placeholder",
                             f"{it_tag} overrides.{d} 为空或仅为占位词")
        na_map = intent.get("na")
        if na_map is not None:
            if not isinstance(na_map, dict):
                err_("native-contract-intent-field", f"{it_tag} na 必须是对象")
            else:
                for d, reason in na_map.items():
                    if d not in REQUIRED_DOMAINS:
                        err_("native-contract-intent-field",
                             f"{it_tag} na 含未知域：{d!r}")
                    elif not _reason_ok(reason):
                        err_("native-contract-na-reason-missing",
                             f"{it_tag} na.{d} 必须写非空且具体的 N/A 理由")
        if not isinstance(intent.get("requires_motion_demo"), bool):
            err_("native-contract-intent-field",
                 f"{it_tag} 必须显式写 requires_motion_demo: true/false"
                 "（是否需要在 SG4 提供参考动效演示；平台默认无需演示也须显式写 false）")
        if intent.get("requires_motion_demo") is True:
            eff = _effective_rule(intent, "motion_spec", shared)
            if eff[0] == "not_applicable":
                err_("native-contract-motion-demo-conflict",
                     f"{it_tag} requires_motion_demo=true，但 motion_spec 为 N/A；"
                     "需要参考演示时不能同时声明不适用")
        # component mapping / custom intent 必须有禁止替代/自定义意图说明
        eff = _intent_effective_domains(intent, shared)
        needs_forbidden = any(
            d in eff and eff[d] == "covered"
            for d in ("page_component_mapping", "custom_component_intent")
        )
        if needs_forbidden:
            fs = intent.get("forbidden_substitutions")
            if not _list_of_texts(fs):
                err_("native-contract-intent-field",
                     f"{it_tag} 覆盖组件映射/自定义组件意图，必须有非空 forbidden_substitutions"
                     "（列出禁止的廉价替代或明确无替代的边界）")

    if not core_ids:
        err_("native-contract-field-missing", "至少需要一个 core: true 的核心设计义务 Intent")

    # 跨 intent 引用后向兼容：上面使用 all_ids 已覆盖；这里补 scope 与 coverage 集合核对。
    if coverage_ids and top_scope_set:
        unknown = sorted(s for s in top_scope_set if s not in coverage_ids)
        if unknown and not (
            len(coverage_ids) == 0
        ):
            # scope 可包含流程/范围标签；只对形似 P/S/X 的 id 严格要求存在于 coverage。
            missing_ids = [s for s in unknown if s[:1] in ("P", "S", "X")]
            if missing_ids:
                err_("native-contract-scope-unknown",
                     "顶层 scope 含 coverage.json 未登记的 id：" + "、".join(missing_ids))

    missing_domains = [d for d in REQUIRED_DOMAINS if d not in represented]
    if stage >= 4 and missing_domains:
        err_("native-contract-domain-missing",
             "十类契约覆盖域缺少：" + "、".join(missing_domains)
             + "；SG2/SG3 可渐进补齐，但 SG4 冻结前必须写齐 shared_rules，"
               "或由 Intent 的 overrides/na 明确覆盖")

    # ---- SG3 双维评审 ----
    reviews = data.get("reviews")
    if stage >= 3:
        if not isinstance(reviews, dict):
            err_("native-contract-sg3-missing",
                 "阶段 3 起必须记录 reviews.sg3_a 与 reviews.sg3_b（视觉/产品与原生体验"
                 "两维评审结论，互不替代）")
        else:
            for key, label in (("sg3_a", "SG3-A 视觉/产品设计评审"),
                               ("sg3_b", "SG3-B 原生体验与平台可行性评审")):
                rv = reviews.get(key)
                if not isinstance(rv, dict):
                    err_("native-contract-sg3-missing",
                         f"缺少 reviews.{key}（{label}）；HTML 通过不能替代该结论")
                    continue
                if rv.get("status") not in REVIEW_STATUS:
                    err_("native-contract-sg3-missing",
                         f"reviews.{key}.status={rv.get('status')!r}，"
                         f"只能是 {'/'.join(REVIEW_STATUS)}")
                if not _has_substance(rv.get("evidence")):
                    err_("native-contract-sg3-missing",
                         f"reviews.{key} 缺少 evidence（评审依据/记录）")
                if stage >= 4 and rv.get("status") != "pass":
                    err_(f"native-contract-{key.replace('_', '-')}-not-pass",
                         f"阶段 4 冻结交接前 {label} 必须为 pass，当前 {rv.get('status')!r}")

    # ---- SG4 动效参考演示（条件性阻断，替代旧 warning-only） ----
    if stage >= 4:
        need_demo = any(
            isinstance(it, dict) and it.get("requires_motion_demo") is True
            for it in intents
        )
        if need_demo:
            mdir = task / "handoff" / "baselines" / "motion"
            files = [p for p in mdir.iterdir()
                     if p.is_file() and p.stat().st_size > 0] if mdir.is_dir() else []
            if not files:
                err_("native-contract-motion-demo-missing",
                     "契约声明 requires_motion_demo=true，但 handoff/baselines/motion/ "
                     "缺失或为空；平台默认动效若无需演示，应在契约中明确规则并去掉该开关")

    # ---- SG5 实现映射 / 偏差 ----
    deviations_by_id: dict[str, dict] = {}
    if stage >= 5:
        impl = data.get("implementation")
        if not isinstance(impl, dict):
            err_("native-contract-implementation-missing",
                 "阶段 5 起必须提供 implementation（Intent-to-Code 映射与偏差记录）")
            impl = {}
        cand = _s(impl.get("candidate"))
        if stage >= 6:
            if not _text_ok(cand):
                err_("native-contract-field-missing",
                     "阶段 6 起 implementation.candidate 必须填写最终候选身份（与 coverage build.id 一致）")
            elif coverage_build_id and cand != coverage_build_id:
                err_("native-contract-evidence-candidate-mismatch",
                     f"implementation.candidate={cand!r} 与 coverage.build.id="
                     f"{coverage_build_id!r} 不一致；候选变化后旧映射/证据不能沿用")
        elif cand and coverage_build_id and cand != coverage_build_id:
            err_("native-contract-evidence-candidate-mismatch",
                 f"implementation.candidate={cand!r} 与 coverage.build.id="
                 f"{coverage_build_id!r} 不一致")

        devs = impl.get("deviations", [])
        if devs is None:
            devs = []
        if not isinstance(devs, list):
            err_("native-contract-deviation-invalid", "implementation.deviations 必须是数组")
            devs = []
        for j, dv in enumerate(devs):
            dtag = f"implementation.deviations[{j}]"
            if not isinstance(dv, dict):
                err_("native-contract-deviation-invalid", f"{dtag} 必须是对象")
                continue
            did = _s(dv.get("id"))
            if not _text_ok(did):
                err_("native-contract-deviation-invalid", f"{dtag} 缺少非空 id")
            elif did in deviations_by_id:
                err_("native-contract-deviation-invalid", f"偏差 id 重复：{did}")
            else:
                deviations_by_id[did] = dv
            iid = _s(dv.get("intent_id"))
            if iid and iid not in intent_map:
                err_("native-contract-ref-invalid", f"{dtag} 引用未知 intent_id={iid!r}")
            if not _text_ok(dv.get("description")) or not _text_ok(dv.get("reason")):
                err_("native-contract-deviation-invalid",
                     f"{dtag} 必须有 description 与 reason（偏差内容及原因）")
            disp = dv.get("disposition")
            if disp not in DISPOSITIONS:
                err_("native-contract-deviation-invalid",
                     f"{dtag} disposition={disp!r}，只能是 {'/'.join(DISPOSITIONS)}")
            elif disp == "allowed_variation":
                if not _text_ok(dv.get("justification")):
                    err_("native-contract-deviation-invalid",
                         f"{dtag} allowed_variation 必须写 justification（平台/设计理由）")
            elif disp == "contract_revision":
                if not _text_ok(dv.get("approved_basis")):
                    err_("native-contract-deviation-invalid",
                         f"{dtag} contract_revision 必须写 approved_basis（批准依据）")
            elif disp == "defect":
                st = dv.get("status", "open")
                if st not in ("open", "resolved", "accepted"):
                    err_("native-contract-deviation-invalid",
                         f"{dtag} defect status 只能是 open/resolved/accepted")
                elif stage >= 6 and st == "open":
                    err_("native-contract-open-deviation",
                         f"{dtag} 在阶段 6 仍为 open 缺陷；未解决缺陷不能作为达成")
                elif st == "resolved" and not _text_ok(dv.get("resolution")):
                    err_("native-contract-deviation-invalid",
                         f"{dtag} resolved 必须写 resolution（修复与复验依据）")
        mappings = impl.get("mappings")
        if not isinstance(mappings, list) or not mappings:
            err_("native-contract-implementation-missing",
                 "implementation.mappings 必须是非空数组（每个核心 Intent 的实现映射）")
            mappings = []
        mapped_by: dict[str, list[dict]] = {}
        for j, mp in enumerate(mappings):
            mtag = f"implementation.mappings[{j}]"
            if not isinstance(mp, dict):
                err_("native-contract-mapping-field", f"{mtag} 必须是对象")
                continue
            iid = _s(mp.get("intent_id"))
            if iid not in intent_map:
                err_("native-contract-mapping-field",
                     f"{mtag} intent_id={iid!r} 不在 intents 中")
                continue
            mapped_by.setdefault(iid, []).append(mp)
            loc = mp.get("implementation_location")
            loc_ok = _text_ok(loc) or _list_of_texts(loc)
            if not loc_ok:
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) 缺少非空 implementation_location（代码/资源定位）")
            if mp.get("change_type") not in CHANGE_TYPES:
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) change_type={mp.get('change_type')!r}，"
                     f"只能是 {'/'.join(CHANGE_TYPES)}")
            if mp.get("change_type") == "reused":
                reuse_basis = mp.get("reuse_justification")
                if not _text_ok(reuse_basis):
                    err_("native-contract-reuse-justification-missing",
                         f"{mtag}({iid}) reuse 旧结构必须写 reuse_justification"
                         "（产品/可读性/平台惯例理由及为何仍满足 Intent）；"
                         "最小改动或旧代码可复用本身不是设计理由")
            changed = mp.get("changed_scopes")
            if not _list_of_texts(changed):
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) 缺少非空 changed_scopes 数组")
                changed = []
            else:
                bad = [c for c in changed if c not in CHANGED_SCOPES]
                if bad:
                    err_("native-contract-mapping-field",
                         f"{mtag}({iid}) changed_scopes 含未知取值：{', '.join(bad)}")
            if not _text_ok(mp.get("mechanism")):
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) 缺少 mechanism（如何满足设计意图的实现机制）")
            preservation = mp.get("preservation")
            if preservation not in PRESERVATIONS:
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) preservation={preservation!r}，"
                     f"只能是 {'/'.join(PRESERVATIONS)}")
            elif preservation == "not_preserved":
                err_("native-contract-intent-not-preserved",
                     f"{mtag}({iid}) 声明设计意图未被保留（not_preserved）；"
                     "不能把未保留意图标成实现完成")
            elif preservation == "adapted_with_deviation":
                d_ids = mp.get("deviation_ids")
                if not _list_of_texts(d_ids):
                    err_("native-contract-mapping-field",
                         f"{mtag}({iid}) adapted_with_deviation 必须列出 deviation_ids")
                else:
                    for did in d_ids:
                        dv = deviations_by_id.get(did)
                        if not dv:
                            err_("native-contract-ref-invalid",
                                 f"{mtag}({iid}) 引用未知偏差 {did!r}")
                        elif _s(dv.get("intent_id")) and _s(dv.get("intent_id")) != iid:
                            err_("native-contract-ref-invalid",
                                 f"{mtag}({iid}) 引用偏差 {did!r} 属于另一 Intent")
            d_ids = mp.get("deviation_ids")
            if d_ids is not None and not _list_of_texts(d_ids):
                err_("native-contract-mapping-field",
                     f"{mtag}({iid}) deviation_ids 若是数组必须非空且为字符串")
        for cid in core_ids:
            if cid not in mapped_by:
                err_("native-contract-mapping-missing",
                     f"核心 Intent {cid} 缺少 implementation 映射；"
                     "构建成功、token 替换、全局换圆角都不能替代 Intent-to-Code 映射")
                continue
            required = intent_map[cid].get("required_change")
            changed_union = set()
            for mp in mapped_by[cid]:
                ch = mp.get("changed_scopes")
                if isinstance(ch, list):
                    changed_union.update(x for x in ch if isinstance(x, str))
            if required in ("structure", "behavior", "structure_and_behavior"):
                if changed_union and changed_union <= VISUAL_ONLY_SCOPES:
                    err_("native-contract-token-only-change",
                         f"核心 Intent {cid} 要求 {required}，但实现映射只声明改动 "
                         f"{sorted(changed_union)}（token/颜色/圆角/字体）；"
                         "只换视觉 token 不能满足结构/行为义务，必须依据页面结构与设计义务判断完成；"
                         "旧结构复用须提供保留理由与满足意图的机制/证据")
            structural_scopes = {"layout", "component"}
            behavioral_scopes = {"interaction", "motion", "haptic", "platform_adaptation",
                                 "component"}
            if required in ("structure", "structure_and_behavior") and not (
                changed_union & structural_scopes
            ):
                err_("native-contract-required-change-scope-missing",
                     f"核心 Intent {cid} 要求结构变化，但 changed_scopes={sorted(changed_union)} "
                     "不含 layout/component；不能把局部视觉改动记为结构重建完成")
            if required in ("behavior", "structure_and_behavior") and not (
                changed_union & behavioral_scopes
            ):
                err_("native-contract-required-change-scope-missing",
                     f"核心 Intent {cid} 要求行为变化，但 changed_scopes={sorted(changed_union)} "
                     "不含 interaction/motion/haptic/platform_adaptation/component；"
                     "不能把静态外观改动记为交互行为完成")

    # ---- SG6 验收 ----
    if stage >= 6:
        acc = data.get("acceptance")
        if not isinstance(acc, dict):
            err_("native-contract-acceptance-missing",
                 "阶段 6 起必须提供 acceptance.records（按 Intent 绑定最终候选证据的验收记录）")
            acc = {}
        records = acc.get("records")
        if not isinstance(records, list) or not records:
            err_("native-contract-acceptance-missing",
                 "acceptance.records 必须是非空数组（每条义务即使未测也要记录状态与缺口）")
            records = []
        if not coverage_build_id:
            err_("native-contract-field-missing",
                 "阶段 6 验收必须有 coverage.json build.id 作为最终候选身份")
        records_by_intent: dict[str, list[dict]] = {}
        seen_rec = set()
        dimension_seen = set()
        for i, rec in enumerate(records):
            rtag = f"acceptance.records[{i}]"
            if not isinstance(rec, dict):
                err_("native-contract-acceptance-field", f"{rtag} 必须是对象")
                continue
            rid = _s(rec.get("id"))
            if not _text_ok(rid):
                err_("native-contract-acceptance-field", f"{rtag} 缺少非空 id")
            elif rid in seen_rec:
                err_("native-contract-acceptance-field", f"验收记录 id 重复：{rid}")
            else:
                seen_rec.add(rid)
            iid = _s(rec.get("intent_id"))
            if iid not in intent_map:
                err_("native-contract-acceptance-field",
                     f"{rtag} intent_id={iid!r} 不在 intents 中")
                continue
            records_by_intent.setdefault(iid, []).append(rec)
            dims = rec.get("dimensions")
            if not _list_of_texts(dims):
                err_("native-contract-acceptance-field",
                     f"{rtag}({iid}) dimensions 必须是非空数组（七维验收视角）")
                dims = []
            else:
                bad = [d for d in dims if d not in DIMENSIONS]
                if bad:
                    err_("native-contract-acceptance-field",
                         f"{rtag}({iid}) 含未知维度：{', '.join(bad)}")
                dimension_seen.update(d for d in dims if d in DIMENSIONS)
            axes = {
                "design_spec_defined": SPEC_AXIS,
                "html_prototype_verified": HTML_AXIS,
                "native_implementation_completed": IMPL_AXIS,
                "device_verified": DEVICE_AXIS,
            }
            for field, allowed in axes.items():
                if rec.get(field) not in allowed:
                    err_("native-contract-acceptance-field",
                         f"{rtag}({iid}) {field}={rec.get(field)!r}，"
                         f"只能是 {'/'.join(allowed)}")
            result = rec.get("result")
            if result not in RESULT_VALUES:
                err_("native-contract-acceptance-field",
                     f"{rtag}({iid}) result={result!r}，只能是 {'/'.join(RESULT_VALUES)}")
            no_pass = result in ("FAIL", "NOT_VERIFIED", "NOT_TESTED", "BLOCKED", "N/A")
            if no_pass and not _reason_ok(rec.get("reason")):
                err_("native-contract-acceptance-field",
                     f"{rtag}({iid}) result={result} 必须写非空 reason（原因/缺口/修复方向）")
            evs = rec.get("evidence", [])
            if evs is None:
                evs = []
            if not isinstance(evs, list):
                err_("native-contract-evidence-invalid", f"{rtag}({iid}) evidence 必须是数组")
                evs = []
            ev_types: set[str] = set()
            for j, ev in enumerate(evs):
                etag = f"{rtag}({iid}).evidence[{j}]"
                if not isinstance(ev, dict):
                    err_("native-contract-evidence-invalid", f"{etag} 必须是对象")
                    continue
                etype = ev.get("type")
                if etype in REJECTED_EVIDENCE_TYPES:
                    err_("native-contract-html-not-native-evidence",
                         f"{etag} type={etype!r} 不能作为原生验收证据；"
                         "HTML 截图/静态源码分析不证明原生运行体验")
                elif etype not in ACCEPTANCE_EVIDENCE_TYPES:
                    err_("native-contract-evidence-invalid",
                         f"{etag} type={etype!r}，只能是 "
                         f"{'/'.join(ACCEPTANCE_EVIDENCE_TYPES)}")
                else:
                    ev_types.add(etype)
                if not _text_ok(ev.get("state")):
                    err_("native-contract-evidence-invalid",
                         f"{etag} 缺少 state（状态/场景/字体档）")
                if not _text_ok(ev.get("device")):
                    err_("native-contract-evidence-invalid",
                         f"{etag} 缺少 device（设备/系统/渲染环境）")
                ecand = _s(ev.get("candidate"))
                if not _text_ok(ecand):
                    err_("native-contract-evidence-invalid",
                         f"{etag} 缺少 candidate（必须绑定最终候选）")
                elif coverage_build_id and ecand != coverage_build_id:
                    err_("native-contract-evidence-candidate-mismatch",
                         f"{etag} candidate={ecand!r} 与 coverage.build.id="
                         f"{coverage_build_id!r} 不一致；旧候选证据不能支持当前候选")
                target = _resolve_evidence(task, ev.get("path"))
                if target is None or not target.is_file() or target.stat().st_size == 0:
                    err_("native-contract-evidence-missing",
                         f"{etag} path 不存在、为空或越出任务目录：{ev.get('path')!r}")
                elif etype == "runtime_observation":
                    try:
                        rd = json.loads(target.read_text(encoding="utf-8"))
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                        err_("native-contract-runtime-evidence-invalid",
                             f"{etag} runtime_observation 必须是可解析的真实运行记录 JSON")
                    else:
                        overall = rd.get("allPass") if isinstance(rd, dict) else None
                        if overall is None and isinstance(rd, dict):
                            overall = rd.get("pass")
                        if overall is not True and not (isinstance(rd, dict) and rd.get("ok") is True):
                            err_("native-contract-runtime-evidence-invalid",
                                 f"{etag} runtime_observation 没有 allPass/pass/ok=true")
            # 结果与状态轴一致性
            if result == "PASS":
                if rec.get("design_spec_defined") != "defined":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) PASS 需要 design_spec_defined=defined")
                if rec.get("native_implementation_completed") != "done":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) PASS 需要 native_implementation_completed=done")
                if rec.get("device_verified") != "verified":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) PASS 需要 device_verified=verified（真机真实证据）")
                if not evs:
                    err_("native-contract-evidence-missing",
                         f"{rtag}({iid}) PASS 必须有绑定最终候选的原生验收证据")
            elif result == "FAIL":
                if rec.get("device_verified") != "verified":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) FAIL 必须来自真机已验证（device_verified=verified）；"
                         "未测只能记 NOT_TESTED/NOT_VERIFIED")
                if not evs:
                    err_("native-contract-evidence-missing",
                         f"{rtag}({iid}) FAIL 也必须保留真机失败证据")
            elif result == "NOT_VERIFIED":
                if rec.get("device_verified") == "verified":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) device_verified=verified 时结果不能是 NOT_VERIFIED；"
                         "真机观察成立应记 PASS，观察不成立记 FAIL")
            elif result == "NOT_TESTED":
                if rec.get("device_verified") == "verified":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) device_verified=verified 时不能记 NOT_TESTED")
                if rec.get("device_verified") not in ("not_tested", "not_verified"):
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) NOT_TESTED 需要 device_verified=not_tested/not_verified")
            elif result == "BLOCKED":
                if rec.get("device_verified") == "verified":
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) device_verified=verified 时不能记 BLOCKED")
            elif result == "N/A":
                if not (
                    rec.get("design_spec_defined") == "not_applicable"
                    and rec.get("html_prototype_verified") == "not_applicable"
                    and rec.get("native_implementation_completed") == "not_applicable"
                    and rec.get("device_verified") == "not_applicable"
                ):
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) N/A 需要适用性轴均为 not_applicable 并写原因")
                if evs:
                    err_("native-contract-result-inconsistent",
                         f"{rtag}({iid}) N/A 不应附带真机验收证据")
            elif result == "PASS":
                pass
            if result == "PASS":
                intent = intent_map[iid]
                # 4.2 P1-8：行为类 Intent 不能仅靠静态截图宣称 PASS
                if intent.get("required_change") in ("behavior", "structure_and_behavior") and not (
                    ev_types & DYNAMIC_NATIVE_EVIDENCE_TYPES
                ):
                    err_("native-contract-required-evidence-missing",
                         f"{rtag}({iid}) required_change={intent.get('required_change')} "
                         "的 PASS 需要至少一种动态原生证据（screen_recording / "
                         "motion_keyframes / runtime_observation / haptic_observation）；"
                         "静态截图只能证明单帧视觉，不能证明交互行为")
                # Intent 声明的证据要求
                reqs = intent.get("evidence_requirements")
                if isinstance(reqs, list):
                    for req in reqs:
                        if not isinstance(req, dict):
                            continue
                        need = req.get("required_types")
                        if not isinstance(need, list):
                            continue
                        missing = [t for t in need if t not in ev_types]
                        if missing:
                            err_("native-contract-required-evidence-missing",
                                 f"{rtag}({iid}) 缺少证据类型 {', '.join(missing)} "
                                 f"（声明：{req.get('claim')!r}）")
                # 七维隐含的证据能力要求（截图不能证明动态/触感/系统行为）
                dim_set = set(dims)
                if "Motion Craft" in dim_set and not (
                    ev_types & {"screen_recording", "motion_keyframes"}
                ):
                    err_("native-contract-required-evidence-missing",
                         f"{rtag}({iid}) 声明 Motion Craft PASS，但缺 "
                         "screen_recording/motion_keyframes；静态截图不能证明转场/展开/滚动")
                if dim_set & {"Interaction Craft", "Native Feel"} and not (
                    ev_types & {"runtime_observation", "screen_recording", "motion_keyframes"}
                ):
                    err_("native-contract-required-evidence-missing",
                         f"{rtag}({iid}) 声明 Interaction Craft/Native Feel PASS，"
                         "但缺 runtime_observation/screen_recording/motion_keyframes；"
                         "静态截图不能证明按压/手势/导航返回/系统行为")
                if dim_set & {"Visual Craft", "Component Craft", "Accessibility",
                              "Device Adaptation"} and not (
                    ev_types & {"device_screenshot", "screen_recording", "motion_keyframes"}
                ):
                    err_("native-contract-required-evidence-missing",
                         f"{rtag}({iid}) 声明 Visual/Component/Accessibility/Device 维度 PASS，"
                         "但缺 device_screenshot/screen_recording/motion_keyframes；"
                         "运行日志不能替代原生视觉与适配证据")
                # 覆盖域隐含的证据能力要求
                eff = _intent_effective_domains(intent, shared)
                for d, stt in eff.items():
                    if stt != "covered":
                        continue
                    if d == "motion_spec" and not (ev_types & {"screen_recording", "motion_keyframes"}):
                        err_("native-contract-required-evidence-missing",
                             f"{rtag}({iid}) 覆盖 motion_spec 并声明 PASS，"
                             "但缺 screen_recording/motion_keyframes；静态截图不能证明动效")
                    if d == "haptic_spec" and "haptic_observation" not in ev_types:
                        err_("native-contract-required-evidence-missing",
                             f"{rtag}({iid}) 覆盖 haptic_spec 并声明 PASS，"
                             "但缺 haptic_observation；录屏/截图不能证明触感")
                    if d in ("interaction_behavior", "navigation_back") and not (
                        ev_types & {"runtime_observation", "screen_recording", "motion_keyframes"}
                    ):
                        err_("native-contract-required-evidence-missing",
                             f"{rtag}({iid}) 覆盖 {d} 并声明 PASS，"
                             "但缺 runtime_observation/screen_recording/motion_keyframes；"
                             "静态截图不能替代动态交互验证")
                    if d in ("page_component_mapping", "state_matrix", "typography_a11y",
                             "platform_adaptation", "custom_component_intent") and not (
                        ev_types & {"device_screenshot", "screen_recording", "motion_keyframes"}
                    ):
                        err_("native-contract-required-evidence-missing",
                             f"{rtag}({iid}) 覆盖 {d} 并声明 PASS，"
                             "但缺 device_screenshot/screen_recording/motion_keyframes")

        # 每条 Intent 必须有验收记录（未测也要写 NOT_TESTED）
        for iid in intent_ids:
            if iid not in records_by_intent:
                err_("native-contract-acceptance-missing",
                     f"Intent {iid} 缺少 acceptance 记录；未验收须明确记 NOT_TESTED/NOT_VERIFIED，"
                     "不能从冻结义务集合中消失")

        # 七维：被记录或不适用（带理由）覆盖
        dim_na = acc.get("dimension_na", {})
        if dim_na is None:
            dim_na = {}
        if not isinstance(dim_na, dict):
            err_("native-contract-acceptance-field",
                 "acceptance.dimension_na 必须是对象（维度 -> 具体 N/A 理由）")
            dim_na = {}
        else:
            for d, reason in dim_na.items():
                if d not in DIMENSIONS:
                    err_("native-contract-acceptance-field",
                         f"dimension_na 含未知维度：{d!r}")
                if not _reason_ok(reason):
                    err_("native-contract-na-reason-missing",
                         f"dimension_na.{d} 必须写非空且具体的 N/A 理由")
                if d in dimension_seen:
                    err_("native-contract-dimension-conflict",
                         f"维度 {d} 同时出现在验收记录与 dimension_na；二者冲突")
        missing_dims = [d for d in DIMENSIONS if d not in dimension_seen and d not in dim_na]
        if missing_dims:
            err_("native-contract-dimension-missing",
                 "七维验收未覆盖且未声明 N/A 理由：" + "、".join(missing_dims))

        # 顶层 coverage conclusion=pass 不得与任何核心义务非 PASS 并存
        if coverage_data is not None and coverage_data.get("conclusion") == "pass":
            for cid in core_ids:
                recs = records_by_intent.get(cid, [])
                if not recs:
                    err_("native-contract-conclusion-unsupported",
                         f"coverage.conclusion=pass，但核心 Intent {cid} 没有验收记录")
                for rec in recs:
                    if rec.get("result") != "PASS":
                        err_("native-contract-conclusion-unsupported",
                             f"coverage.conclusion=pass，但核心 Intent {cid} 的验收结果为 "
                             f"{rec.get('result')!r}；核心义务 FAIL/未验证时整体不得 PASS")
                        break

    # 保留 future 字段的提示：warning 不影响 exit（如存在）
    # 这里目前不生成 warning，所有校验项都是结构/阻断事实。
