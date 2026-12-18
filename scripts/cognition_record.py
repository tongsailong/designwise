#!/usr/bin/env python3
"""cognition_record.py — 校验 DesignWise 的 GPT 设计认知与 Prompt/版本追溯记录

它是 `references/gpt-cognition-loop.md` 的只读校验器，不调用模型、不合并 Copilot 的审计账本：
- 模型身份、fallback、原始回复与图片传输事实，以 Copilot 官方 `copilot-sol-consult/v2` 记录为准；
- `design-cognition.json` 只索引设计认知、Prompt 版本链、ZCode 处置、生图与图片版本之间的绑定；
- 校验路径存在、sha256 一致、官方 consult 记录引用有效、Prompt/生成/诊断/迭代前后链闭合。

用法：
    python3 scripts/cognition_record.py verify --task-dir design-demos/<task>
    python3 scripts/cognition_record.py verify --task-dir design-demos/<task> --record design-cognition.json --json

退出码：0 = 记录闭合；1 = 校验错误；2 = 用法/文件读取错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import copilot_verify_adapter as copilot_verify

SCHEMA = "designwise-design-cognition/v1"
CONSULT_SCHEMA = "copilot-sol-consult/v2"
META_SCHEMA = "designwise-image-meta/v1"
DECISIONS = ("ADOPTED", "MODIFIED", "REJECTED")
ISSUE_TYPES = ("direction", "composition", "subject", "style", "local_defect", "usage_effect")
ITERATION_ACTIONS = ("direction_rethink", "prompt_revise", "regenerate", "local_edit", "page_recheck")
GENERATION_ACTIONS = ("generate", "regenerate", "local_edit")
STATUSES = ("done", "skipped", "unavailable")
COGNITION_KEYS = (
    "problem_and_purpose",
    "target_user_scenarios",
    "pain_points_needs",
    "desired_visual_feel",
    "confirmed_facts",
    "gpt_inferences",
    "assumptions_to_verify",
    "constraints",
    "user_decisions",
    "design_space",
    "design_opportunities",
    "success_criteria",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path, label: str, errors: list[str]) -> dict[str, Any] | None:
    if not path.is_file():
        errors.append(f"{label}: file missing: {path}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{label}: cannot read JSON: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label}: JSON top level must be an object")
        return None
    return data


def resolve_path(task_dir: Path, value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else (task_dir / p)


def check_file_sha(
    task_dir: Path, rel: str, expected: str | None, label: str, errors: list[str]
) -> Path | None:
    if not isinstance(rel, str) or not rel.strip():
        errors.append(f"{label}: path missing")
        return None
    path = resolve_path(task_dir, rel)
    if not path.is_file():
        errors.append(f"{label}: file missing: {rel}")
        return None
    actual = sha256_file(path)
    if expected and actual != str(expected).lower():
        errors.append(
            f"{label}: sha256 mismatch ({str(expected)[:12]}… actual {actual[:12]}…)"
        )
    return path


def has_value(value: Any) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return bool(value)
    if isinstance(value, dict):
        return bool(value)
    return value is not None


def check_string_list(value: Any, label: str, errors: list[str], allow_empty: bool = False) -> None:
    if not isinstance(value, list):
        errors.append(f"{label}: must be a list")
        return
    if not value and not allow_empty:
        errors.append(f"{label}: must not be empty")
    for i, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{label}[{i}]: must be a non-empty string")


def check_consult(
    task_dir: Path, rec_rel: str, label: str, errors: list[str],
    disclosures: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """读取 Copilot 官方记录，并交给 Copilot 正式校验接口判断有效性。

    权威边界：模型身份/合法别名/授权 fallback/响应有效性由 Copilot 官方
    `consult_result_validity` 判定，本函数不复制算法也不信任可编辑的单个布尔字段；
    DesignWise 只校验记录可消费品（schema/mode/reply_text）与官方有效性。
    """
    if not isinstance(rec_rel, str) or not rec_rel.strip():
        errors.append(f"{label}: consult_record missing")
        return None
    path = resolve_path(task_dir, rec_rel)
    if not path.is_file():
        errors.append(f"{label}.consult_record: file missing: {path}")
        return None
    try:
        raw = path.read_bytes()
    except OSError as exc:
        errors.append(f"{label}.consult_record: cannot read record: {exc}")
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{label}.consult_record: cannot read JSON: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label}.consult_record: JSON top level must be an object")
        return None
    if data.get("schema") != CONSULT_SCHEMA:
        errors.append(f"{label}: consult schema is {data.get('schema')!r}, expected {CONSULT_SCHEMA}")
    if data.get("mode") != "CONSULT":
        errors.append(f"{label}: consult mode must be CONSULT, got {data.get('mode')!r}")
    if not isinstance(data.get("reply_text"), str) or not data["reply_text"].strip():
        errors.append(f"{label}: consult record has no reply_text")
    # 解析与官方校验消费同一份原始记录字节；磁盘内容变化由适配器 fail closed。
    verification = copilot_verify.verify_copilot_record_data(raw, record_path=path)
    data["_designwise_copilot_verification"] = verification
    facts = copilot_verify.summarize_record_facts(data, verification)
    data["_designwise_record_facts"] = facts
    if disclosures is not None:
        disclosures.append({"label": label, **facts})
    if not verification.get("available"):
        errors.append(
            f"{label}: copilot official verification unavailable "
            f"({verification.get('error') or 'unknown error'})"
        )
    elif not verification.get("valid"):
        detail = "; ".join(
            list(verification.get("reasons") or []) + list(verification.get("problems") or [])
        ) or "consult_result_validity=false"
        errors.append(f"{label}: copilot official validation failed: {detail}")
    return data


def check_dispositions(items: Any, label: str, errors: list[str]) -> list[dict[str, Any]]:
    if not isinstance(items, list) or not items:
        errors.append(f"{label}: dispositions must be a non-empty list")
        return []
    out = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"{label}.dispositions[{i}]: must be an object")
            continue
        decision = item.get("decision")
        if decision not in DECISIONS:
            errors.append(
                f"{label}.dispositions[{i}]: decision must be one of {DECISIONS}, got {decision!r}"
            )
        if not has_value(item.get("advice")) and not has_value(item.get("change")):
            errors.append(f"{label}.dispositions[{i}]: advice/change must be non-empty")
        if not has_value(item.get("rationale")):
            errors.append(f"{label}.dispositions[{i}]: rationale must be non-empty")
        out.append(item)
    return out


def check_status_block(block: Any, label: str, errors: list[str]) -> str | None:
    if not isinstance(block, dict):
        errors.append(f"{label}: must be an object")
        return None
    status = block.get("status", "done")
    if status not in STATUSES:
        errors.append(f"{label}: status must be one of {STATUSES}, got {status!r}")
    if status in ("skipped", "unavailable") and not has_value(block.get("reason")):
        errors.append(f"{label}: status={status} requires a non-empty reason")
    return status


def check_requirement(task_dir: Path, rec: dict[str, Any], errors: list[str],
                      disclosures: list[dict[str, Any]] | None = None) -> None:
    req = rec.get("requirement")
    if not isinstance(req, dict):
        errors.append("requirement: missing object")
        return
    status = check_status_block(req, "requirement", errors)
    if status == "done":
        check_consult(task_dir, req.get("consult_record", ""), "requirement", errors,
                      disclosures)
        cog = req.get("cognition")
        if not isinstance(cog, dict):
            errors.append("requirement.cognition: missing object")
        else:
            for key in COGNITION_KEYS:
                if key not in cog:
                    errors.append(f"requirement.cognition: missing {key}")
                    continue
                value = cog[key]
                if key == "problem_and_purpose":
                    if not isinstance(value, str) or not value.strip():
                        errors.append("requirement.cognition.problem_and_purpose: must be non-empty string")
                elif key == "confirmed_facts":
                    check_string_list(value, "requirement.cognition.confirmed_facts", errors, allow_empty=True)
                elif key == "user_decisions":
                    check_string_list(value, "requirement.cognition.user_decisions", errors, allow_empty=True)
                else:
                    check_string_list(value, f"requirement.cognition.{key}", errors, allow_empty=True)
        site = req.get("site_evidence")
        if not isinstance(site, dict):
            errors.append("requirement.site_evidence: missing object (ZCode 现场核实)")
        else:
            check_string_list(site.get("sources"), "requirement.site_evidence.sources", errors)
            for key in ("confirms", "overturns"):
                if key in site:
                    check_string_list(site[key], f"requirement.site_evidence.{key}", errors, allow_empty=True)
            if not has_value(site.get("feedback_summary")):
                errors.append("requirement.site_evidence.feedback_summary: must be non-empty")
            if site.get("overturns") and not site.get("feedback_consult"):
                errors.append(
                    "requirement.site_evidence: overturns present but feedback_consult is missing"
                )
            if site.get("feedback_consult"):
                check_consult(
                    task_dir, site["feedback_consult"], "requirement.site_evidence.feedback",
                    errors, disclosures
                )
    elif status in ("skipped", "unavailable"):
        pass


def check_direction(task_dir: Path, rec: dict[str, Any], errors: list[str],
                    disclosures: list[dict[str, Any]] | None = None) -> None:
    direction = rec.get("direction")
    if not isinstance(direction, dict):
        errors.append("direction: missing object")
        return
    status = check_status_block(direction, "direction", errors)
    if status == "done":
        check_consult(task_dir, direction.get("consult_record", ""), "direction", errors,
                      disclosures)
        if not has_value(direction.get("summary")):
            errors.append("direction.summary: must be non-empty")
        check_dispositions(direction.get("dispositions"), "direction", errors)
    elif status in ("skipped", "unavailable"):
        pass


def check_prompt(
    task_dir: Path, prompt: dict[str, Any], label: str, errors: list[str],
    disclosures: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    if not isinstance(prompt, dict):
        errors.append(f"{label}: must be an object")
        return None
    if not has_value(prompt.get("id")):
        errors.append(f"{label}: id missing")
        return None
    status = check_status_block(prompt, label, errors)
    result: dict[str, Any] = {
        "id": prompt["id"],
        "status": status,
        "final_prompt": None,
        "final_sha": None,
    }
    if status != "done":
        return result
    initial = check_file_sha(
        task_dir, prompt.get("initial_prompt", ""),
        prompt.get("initial_prompt_sha256"), f"{label}.initial_prompt", errors,
    )
    gpt = check_file_sha(
        task_dir, prompt.get("gpt_prompt", ""),
        prompt.get("gpt_prompt_sha256"), f"{label}.gpt_prompt", errors,
    )
    final = check_file_sha(
        task_dir, prompt.get("final_prompt", ""),
        prompt.get("final_prompt_sha256"), f"{label}.final_prompt", errors,
    )
    check_consult(task_dir, prompt.get("consult_record", ""), label, errors, disclosures)
    dispositions = check_dispositions(prompt.get("dispositions"), label, errors)
    if initial and final:
        same = sha256_file(initial) == sha256_file(final)
        if same and any(d.get("decision") != "REJECTED" for d in dispositions):
            errors.append(
                f"{label}: final_prompt equals initial_prompt while dispositions include ADOPTED/MODIFIED"
            )
    if final:
        result["final_prompt"] = final
        result["final_sha"] = sha256_file(final)
    return result


def check_generation(
    task_dir: Path,
    gen: dict[str, Any],
    prompts: dict[str, dict[str, Any]],
    manifest_rel: str | None,
    label: str,
    errors: list[str],
    disclosures: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    if not isinstance(gen, dict):
        errors.append(f"{label}: must be an object")
        return None
    for key in ("id", "asset_id", "version", "prompt_id", "image", "meta", "sha256", "request_id"):
        if not has_value(gen.get(key)):
            errors.append(f"{label}: missing {key}")
    if not has_value(gen.get("id")) or not has_value(gen.get("asset_id")):
        return None
    action = gen.get("action", "generate")
    if action not in GENERATION_ACTIONS:
        errors.append(f"{label}: action must be one of {GENERATION_ACTIONS}, got {action!r}")
    image_path = check_file_sha(
        task_dir, gen.get("image", ""), gen.get("sha256"), f"{label}.image", errors
    )
    meta_path = resolve_path(task_dir, str(gen.get("meta", "")))
    meta = load_json(meta_path, f"{label}.meta", errors)
    meta_info: dict[str, Any] = {}
    if meta is not None:
        if meta.get("schema") != META_SCHEMA:
            errors.append(
                f"{label}: meta schema is {meta.get('schema')!r}, expected {META_SCHEMA}"
            )
        if meta.get("status") != "ok":
            errors.append(f"{label}: meta status must be ok, got {meta.get('status')!r}")
        if gen.get("request_id") and meta.get("request_id") != gen.get("request_id"):
            errors.append(f"{label}: request_id does not match meta")
        for key in ("generated_at", "requested_at", "completed_at"):
            if not has_value(meta.get(key)):
                errors.append(f"{label}: meta missing {key}")
        req = meta.get("request")
        if not isinstance(req, dict):
            errors.append(f"{label}: meta.request missing")
        else:
            if not has_value(req.get("model")):
                errors.append(f"{label}: meta.request.model missing")
            meta_prompt_sha = req.get("prompt_sha256")
            if not has_value(req.get("prompt_file")) or not has_value(meta_prompt_sha):
                errors.append(f"{label}: meta.request.prompt_file/prompt_sha256 missing")
            else:
                mp = resolve_path(task_dir, str(req["prompt_file"]))
                if not mp.is_file():
                    errors.append(f"{label}: meta.request.prompt_file missing: {req['prompt_file']}")
                elif sha256_file(mp) != str(meta_prompt_sha).lower():
                    errors.append(f"{label}: meta.request.prompt_sha256 mismatch")
            prompt_ref = prompts.get(str(gen.get("prompt_id")))
            if prompt_ref and prompt_ref.get("status") == "done":
                if prompt_ref.get("final_prompt") and has_value(req.get("prompt_file")):
                    mp = resolve_path(task_dir, str(req["prompt_file"]))
                    if mp.is_file() and mp.resolve() != prompt_ref["final_prompt"].resolve():
                        errors.append(
                            f"{label}: generation prompt_file is not the prompt final_prompt"
                        )
                if prompt_ref.get("final_sha") and has_value(meta_prompt_sha):
                    if str(meta_prompt_sha).lower() != prompt_ref["final_sha"]:
                        errors.append(
                            f"{label}: generation prompt_sha256 is not final_prompt sha256"
                        )
            meta_info["prompt_file"] = req.get("prompt_file")
            meta_info["prompt_sha256"] = meta_prompt_sha
            meta_info["model"] = req.get("model")
        assets = meta.get("assets")
        matched_asset = False
        if not isinstance(assets, list) or not assets:
            errors.append(f"{label}: meta.assets must be a non-empty list")
        else:
            for i, asset in enumerate(assets):
                if not isinstance(asset, dict):
                    continue
                if asset.get("sha256") and str(asset["sha256"]).lower() == str(gen.get("sha256", "")).lower():
                    matched_asset = True
                af = asset.get("file")
                if af:
                    ap = resolve_path(task_dir, str(af))
                    if not ap.is_file():
                        # 生成脚本可能只以相对 meta 或 cwd 记录；这里只接受 task-dir 可定位的路径。
                        errors.append(f"{label}: meta.assets[{i}].file missing relative task-dir: {af}")
            if not matched_asset:
                errors.append(f"{label}: meta.assets does not bind image sha256")
    # consumers / manifest
    consumers = gen.get("consumers")
    if consumers is not None:
        check_string_list(consumers, f"{label}.consumers", errors)
    if manifest_rel:
        manifest_path = resolve_path(task_dir, manifest_rel)
        manifest = load_json(manifest_path, f"{label}.asset_manifest", errors)
        if manifest:
            candidates = [
                asset for asset in (manifest.get("assets") or [])
                if isinstance(asset, dict) and asset.get("id") == gen.get("asset_id")
            ]
            found = None
            version = gen.get("version")
            for asset in candidates:
                if version and str(asset.get("version", "")) == str(version):
                    found = asset
                    break
            if found is None:
                for asset in candidates:
                    if str(asset.get("sha256", "")).lower() == str(gen.get("sha256", "")).lower():
                        found = asset
                        break
            if found is None and candidates:
                found = candidates[0]
            if not found:
                errors.append(f"{label}: asset_id {gen.get('asset_id')!r} not in asset manifest")
            else:
                if found.get("file") != gen.get("image"):
                    # 允许路径写法不同但指向同一真实文件
                    fp = resolve_path(task_dir, str(found.get("file", "")))
                    if not fp.is_file() or (image_path and fp.resolve() != image_path.resolve()):
                        errors.append(f"{label}: manifest asset file does not match generation image")
                if str(found.get("sha256", "")).lower() != str(gen.get("sha256", "")).lower():
                    errors.append(f"{label}: manifest asset sha256 does not match generation sha256")
                m_consumers = found.get("consumers")
                if not isinstance(m_consumers, list) or not m_consumers:
                    errors.append(f"{label}: manifest asset has no consumers (使用位置)")
                elif consumers:
                    missing = [c for c in consumers if c not in m_consumers]
                    if missing:
                        errors.append(f"{label}: consumers not in manifest: {missing}")
    else:
        if not isinstance(consumers, list) or not consumers:
            errors.append(f"{label}: consumers required when asset_manifest is absent")
    meta_info.update({
        "id": gen.get("id"),
        "image": image_path,
        "image_sha": str(gen.get("sha256", "")).lower(),
        "meta": meta,
    })
    return meta_info


def check_diagnosis_entry(
    task_dir: Path,
    diag: Any,
    label: str,
    errors: list[str],
    disclosures: list[dict[str, Any]] | None = None,
) -> None:
    if not isinstance(diag, dict):
        errors.append(f"{label}: must be an object")
        return
    status = check_status_block(diag, label, errors)
    if status != "done":
        return
    if diag.get("issue_type") not in ISSUE_TYPES and diag.get("issue_type") not in (None, "none"):
        errors.append(
            f"{label}.issue_type must be one of {ISSUE_TYPES}, got {diag.get('issue_type')!r}"
        )
    record = check_consult(task_dir, diag.get("consult_record", ""), label, errors, disclosures)
    images = diag.get("images")
    if not isinstance(images, list) or not images:
        errors.append(f"{label}.images: must be non-empty (真实像素)")
        images = []
    ledger_shas = []
    for i, img in enumerate(images):
        if not isinstance(img, dict):
            errors.append(f"{label}.images[{i}]: must be an object")
            continue
        check_file_sha(
            task_dir, img.get("path", ""), img.get("sha256"),
            f"{label}.images[{i}]", errors,
        )
        if not has_value(img.get("note")):
            errors.append(f"{label}.images[{i}]: note (场景说明) required")
        if has_value(img.get("sha256")):
            ledger_shas.append(str(img["sha256"]).lower())
    if record:
        if not isinstance(record.get("visual_review"), dict) or record["visual_review"].get("satisfied") is not True:
            errors.append(f"{label}: visual_review.satisfied is not true")
        delivery = (record.get("image_delivery") or {}).get("payload_attached") or {}
        if delivery.get("verified") is not True:
            errors.append(f"{label}: image_delivery.payload_attached.verified is not true")
        record_images = record.get("images")
        if not isinstance(record_images, list) or not record_images:
            errors.append(f"{label}: consult record images missing")
        else:
            record_shas = {
                str(img.get("sha256", "")).lower() for img in record_images if isinstance(img, dict)
            }
            for i, sha in enumerate(ledger_shas):
                if sha not in record_shas:
                    errors.append(
                        f"{label}.images[{i}]: sha256 not present in consult record images"
                    )
            if record.get("image_count") != len(record_images):
                errors.append(f"{label}: consult image_count mismatch")
    check_dispositions(diag.get("dispositions"), label, errors)
    findings = diag.get("findings")
    if not isinstance(findings, list) or not findings:
        errors.append(f"{label}.findings: must be non-empty")
    else:
        for i, finding in enumerate(findings):
            if not isinstance(finding, dict):
                errors.append(f"{label}.findings[{i}]: must be an object")
                continue
            for key in ("defect", "evidence", "impact", "action"):
                if not has_value(finding.get(key)):
                    errors.append(f"{label}.findings[{i}]: missing {key}")
            if finding.get("priority") not in ("P0", "P1", "P2"):
                errors.append(
                    f"{label}.findings[{i}]: priority must be P0/P1/P2, got {finding.get('priority')!r}"
                )
    vuc = diag.get("visual_understanding_check")
    if not isinstance(vuc, dict):
        errors.append(f"{label}.visual_understanding_check: missing object")
    else:
        features = vuc.get("features")
        if not isinstance(features, list) or not features:
            errors.append(f"{label}.visual_understanding_check.features: non-empty list required")
        if vuc.get("verified") is not True:
            errors.append(f"{label}.visual_understanding_check.verified: must be true")
        if not has_value(vuc.get("method")):
            errors.append(f"{label}.visual_understanding_check.method: non-empty required")


def check_diagnosis(
    task_dir: Path,
    gen: dict[str, Any],
    label: str,
    errors: list[str],
    disclosures: list[dict[str, Any]] | None = None,
) -> None:
    diag = gen.get("diagnosis")
    if not isinstance(diag, dict):
        errors.append(f"{label}.diagnosis: missing object (done/skipped/unavailable)")
    else:
        check_diagnosis_entry(task_dir, diag, f"{label}.diagnosis", errors, disclosures)
    # 同一生成图可先有早先诊断、后做修订/页面复验；diagnosis 保留最新诊断，早先诊断进 history。
    history = gen.get("diagnosis_history")
    if history is not None:
        if not isinstance(history, list):
            errors.append(f"{label}.diagnosis_history: must be a list")
        else:
            for i, item in enumerate(history):
                check_diagnosis_entry(
                    task_dir, item, f"{label}.diagnosis_history[{i}]", errors, disclosures
                )


def check_iterations(
    task_dir: Path,
    rec: dict[str, Any],
    generations: dict[str, dict[str, Any]],
    errors: list[str],
) -> None:
    iterations = rec.get("iterations")
    if iterations is None:
        iterations = []
    if not isinstance(iterations, list):
        errors.append("iterations: must be a list")
        return
    for i, it in enumerate(iterations):
        label = f"iterations[{i}]"
        if not isinstance(it, dict):
            errors.append(f"{label}: must be an object")
            continue
        if it.get("issue_type") not in ISSUE_TYPES:
            errors.append(
                f"{label}: issue_type must be one of {ISSUE_TYPES}, got {it.get('issue_type')!r}"
            )
        action = it.get("action")
        if action not in ITERATION_ACTIONS:
            errors.append(
                f"{label}: action must be one of {ITERATION_ACTIONS}, got {action!r}"
            )
        if not has_value(it.get("rationale")):
            errors.append(f"{label}: rationale must be non-empty")
        src = generations.get(str(it.get("from_generation")))
        dst = generations.get(str(it.get("to_generation")))
        if not src:
            errors.append(f"{label}: from_generation not found")
        if not dst:
            errors.append(f"{label}: to_generation not found")
        if action == "page_recheck":
            if src and dst and it.get("from_generation") != it.get("to_generation"):
                errors.append(f"{label}: page_recheck must keep the same from/to generation")
            before = it.get("before_screenshot")
            after = it.get("after_screenshot")
            before_sha = after_sha = None
            for key, obj in (("before_screenshot", before), ("after_screenshot", after)):
                if not isinstance(obj, dict):
                    errors.append(f"{label}.{key}: must be an object with path/sha256")
                    continue
                check_file_sha(
                    task_dir, obj.get("path", ""), obj.get("sha256"),
                    f"{label}.{key}", errors,
                )
                if not has_value(obj.get("sha256")):
                    errors.append(f"{label}.{key}: sha256 required")
                elif key == "before_screenshot":
                    before_sha = str(obj["sha256"]).lower()
                else:
                    after_sha = str(obj["sha256"]).lower()
            if before_sha and after_sha and before_sha == after_sha:
                errors.append(f"{label}: before and after screenshots are identical")
            if src and has_value(it.get("before_sha256")):
                if str(it["before_sha256"]).lower() != (before_sha or ""):
                    errors.append(f"{label}: before_sha256 must match before_screenshot sha256")
            if dst and has_value(it.get("after_sha256")):
                if str(it["after_sha256"]).lower() != (after_sha or ""):
                    errors.append(f"{label}: after_sha256 must match after_screenshot sha256")
            continue
        if src and dst:
            if it.get("from_generation") == it.get("to_generation"):
                errors.append(f"{label}: from and to must differ")
            if str(it.get("before_sha256", src.get("sha256"))).lower() != str(src.get("sha256", "")).lower():
                errors.append(f"{label}: before_sha256 does not match from_generation")
            if str(it.get("after_sha256", dst.get("sha256"))).lower() != str(dst.get("sha256", "")).lower():
                errors.append(f"{label}: after_sha256 does not match to_generation")
            if str(src.get("sha256", "")).lower() == str(dst.get("sha256", "")).lower():
                errors.append(f"{label}: before and after images are identical")
            if dst.get("parent") != src.get("id"):
                errors.append(f"{label}: to_generation.parent must be from_generation.id")
            if dst.get("action") == "generate":
                errors.append(f"{label}: to_generation action cannot be generate")


def validate(task_dir: Path, record: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    if record.get("schema") != SCHEMA:
        errors.append(f"schema: {record.get('schema')!r}, expected {SCHEMA}")
    if not has_value(record.get("task")):
        errors.append("task: non-empty required")
    disclosures: list[dict[str, Any]] = []
    check_requirement(task_dir, record, errors, disclosures)
    check_direction(task_dir, record, errors, disclosures)
    prompts_list = record.get("prompts")
    prompts: dict[str, dict[str, Any]] = {}
    if not isinstance(prompts_list, list):
        errors.append("prompts: must be a list")
        prompts_list = []
    for i, prompt in enumerate(prompts_list):
        result = check_prompt(task_dir, prompt, f"prompts[{i}]", errors, disclosures)
        if result and result.get("id"):
            if result["id"] in prompts:
                errors.append(f"prompts: duplicate id {result['id']!r}")
            prompts[str(result["id"])] = result
    manifest_rel = record.get("asset_manifest")
    if manifest_rel is not None and not has_value(manifest_rel):
        errors.append("asset_manifest: path must be non-empty when provided")
    generations_list = record.get("generations")
    native_list = record.get("native_diagnoses", [])
    generations: dict[str, dict[str, Any]] = {}
    if not isinstance(generations_list, list):
        errors.append("generations: must be a list")
        generations_list = []
    if not isinstance(native_list, list):
        errors.append("native_diagnoses: must be a list")
        native_list = []
    if not generations_list and not native_list:
        errors.append(
            "generations: at least one real generation or native_diagnoses entry required"
        )
    for i, gen in enumerate(generations_list):
        label = f"generations[{i}]"
        check_generation(task_dir, gen, prompts, manifest_rel, label, errors, disclosures)
        if isinstance(gen, dict):
            gid = gen.get("id")
            if has_value(gid):
                if gid in generations:
                    errors.append(f"generations: duplicate id {gid!r}")
                generations[str(gid)] = gen
            if has_value(gen.get("prompt_id")) and str(gen["prompt_id"]) not in prompts:
                errors.append(f"{label}: prompt_id {gen['prompt_id']!r} not in prompts")
            if gen.get("prompt_id") in prompts:
                p = prompts[str(gen["prompt_id"])]
                if p.get("status") == "done" and not p.get("final_prompt"):
                    errors.append(f"{label}: referenced prompt {gen['prompt_id']!r} has no valid final_prompt")
            check_diagnosis(task_dir, gen, label, errors, disclosures)
            parent = gen.get("parent")
            if parent is not None:
                if parent not in generations:
                    errors.append(f"{label}: parent {parent!r} not found (must be an earlier generation)")
                if gen.get("action") == "generate":
                    errors.append(f"{label}: generate action cannot have parent")
            if gen.get("action") in ("regenerate", "local_edit") and not parent:
                errors.append(f"{label}: action={gen.get('action')} requires parent")
    native_ids: set[str] = set()
    for i, diag in enumerate(native_list):
        label = f"native_diagnoses[{i}]"
        if not isinstance(diag, dict):
            errors.append(f"{label}: must be an object")
            continue
        did = diag.get("id")
        if not has_value(did):
            errors.append(f"{label}: id missing")
        elif str(did) in native_ids:
            errors.append(f"native_diagnoses: duplicate id {did!r}")
        else:
            native_ids.add(str(did))
        check_diagnosis_entry(task_dir, diag, label, errors, disclosures)
    check_iterations(task_dir, record, generations, errors)
    summary = {
        "schema": SCHEMA,
        "task_dir": str(task_dir),
        "task": record.get("task"),
        "requirement_status": (record.get("requirement") or {}).get("status", "done"),
        "direction_status": (record.get("direction") or {}).get("status", "done"),
        "prompts": len(prompts),
        "generations": len(generations_list),
        "native_diagnoses": len(native_list),
        "diagnoses": sum(
            (1 if isinstance(g, dict) and (g.get("diagnosis") or {}).get("status") == "done" else 0)
            + (
                sum(
                    1 for h in (g.get("diagnosis_history") or [])
                    if isinstance(h, dict) and h.get("status", "done") == "done"
                )
                if isinstance(g, dict) and isinstance(g.get("diagnosis_history"), list)
                else 0
            )
            for g in generations_list
        ),
        "iterations": len(record.get("iterations") or []),
        "consult_disclosures": disclosures,
        "errors": errors,
    }
    return errors, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 DesignWise 设计认知与 Prompt/版本追溯记录")
    sub = parser.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify", help="校验 design-cognition.json 与引用文件")
    v.add_argument("--task-dir", required=True, help="任务工作根目录（design-demos/<task>）")
    v.add_argument("--record", default="design-cognition.json", help="相对任务目录的记录路径")
    v.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)
    task_dir = Path(args.task_dir).resolve()
    if not task_dir.is_dir():
        print(f"ERROR: task-dir not found: {task_dir}", file=sys.stderr)
        return 2
    record_path = Path(args.record)
    if not record_path.is_absolute():
        record_path = task_dir / record_path
    read_errors: list[str] = []
    record = load_json(record_path, "record", read_errors)
    if record is None:
        if args.json:
            print(json.dumps({"ok": False, "errors": read_errors}, ensure_ascii=False, indent=2))
        else:
            for err in read_errors:
                print(f"ERROR: {err}", file=sys.stderr)
        return 2
    errors, summary = validate(task_dir, record)
    ok = not errors
    if args.json:
        out = {"ok": ok, **summary}
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        if ok:
            print(
                "OK: design cognition record verified "
                f"(prompts={summary['prompts']}, generations={summary['generations']}, "
                f"diagnoses={summary['diagnoses']}, iterations={summary['iterations']})"
            )
        else:
            print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
