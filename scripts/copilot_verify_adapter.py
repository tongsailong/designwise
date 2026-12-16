#!/usr/bin/env python3
"""copilot_verify_adapter.py — Copilot 官方记录有效性的隔离适配器

DesignWise 不复制 Copilot 的模型身份、合法别名、授权备用或响应重放算法。
本模块把同一份原始记录字节通过 stdin 快照交给独立子进程，加载宿主已安装的
Copilot `scripts/sol_call.py`，调用其 `consult_result_validity(record)`，只消费
其正式返回结果与子进程实际加载的校验器身份：

- 有效主模型、合法别名回显、授权的 fallback 均以 Copilot 结论为准；
- 非法模型、未授权 fallback、被篡改的身份字段、无效响应/原始记录由 Copilot 拒绝；
- 不再使用结果缓存；记录/校验器内容在读取与调用期间变化时 fail closed；
- 适配器不可用、超时或返回非结构化结果时 fail closed，调用方不得视为通过。

宿主目录解析顺序：显式参数 → 环境变量 DESIGNWISE_COPILOT_DIR → ~/.zcode/skills/copilot。
本模块不修改 Copilot 源码、运行时或记录。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ENV_COPILOT_DIR = "DESIGNWISE_COPILOT_DIR"
DEFAULT_COPILOT_DIR = Path.home() / ".zcode" / "skills" / "copilot"
VERIFY_TIMEOUT_S = 30

_CHILD_CODE = r"""
import hashlib, json, os, sys, types

sol_path = sys.argv[1]

def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

try:
    with open(sol_path, "rb") as fh:
        sol_bytes = fh.read()
except Exception as exc:
    print(json.dumps({"adapter_error": "verifier-read-failed: %s" % type(exc).__name__}))
    raise SystemExit(0)
pre_sha = _sha_bytes(sol_bytes)
try:
    raw = sys.stdin.buffer.read()
    record = json.loads(raw.decode("utf-8"))
except Exception as exc:
    print(json.dumps({"adapter_error": "record-read-failed: %s" % type(exc).__name__,
                      "verifier_sha256": pre_sha}))
    raise SystemExit(0)
if not isinstance(record, dict):
    print(json.dumps({"adapter_error": "record-not-object", "verifier_sha256": pre_sha}))
    raise SystemExit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(sol_path)))
# 直接编译并执行已哈希的源码字节，避免 Python 源码加载器读取同时间戳 .pyc 缓存，
# 确保实际执行内容与所报告的 verifier_sha256 是同一份快照。
try:
    mod = types.ModuleType("designwise_copilot_sol_call")
    mod.__file__ = os.path.abspath(sol_path)
    code = compile(sol_bytes, sol_path, "exec")
    exec(code, mod.__dict__)
except Exception as exc:
    print(json.dumps({"adapter_error": "import-failed: %s" % type(exc).__name__,
                      "verifier_sha256": pre_sha}))
    raise SystemExit(0)
fn = getattr(mod, "consult_result_validity", None)
if not callable(fn):
    print(json.dumps({"adapter_error": "consult_result_validity-missing",
                      "verifier_sha256": pre_sha}))
    raise SystemExit(0)
try:
    result = fn(record)
except Exception as exc:
    print(json.dumps({"adapter_error": "call-failed: %s" % type(exc).__name__,
                      "verifier_sha256": pre_sha}))
    raise SystemExit(0)
try:
    with open(sol_path, "rb") as fh:
        post_bytes = fh.read()
except Exception as exc:
    print(json.dumps({"adapter_error": "verifier-rehash-failed: %s" % type(exc).__name__,
                      "verifier_sha256": pre_sha}))
    raise SystemExit(0)
post_sha = _sha_bytes(post_bytes)
if post_sha != pre_sha:
    print(json.dumps({"adapter_error": "verifier-changed-during-load",
                      "verifier_sha256": post_sha}))
    raise SystemExit(0)
if not isinstance(result, dict):
    print(json.dumps({"adapter_error": "non-dict-result", "verifier_sha256": post_sha}))
    raise SystemExit(0)
print(json.dumps({"result": result, "verifier_sha256": post_sha}, ensure_ascii=False))
"""


def resolve_copilot_dir(copilot_dir: str | os.PathLike[str] | None = None) -> Path:
    if copilot_dir:
        return Path(copilot_dir).expanduser()
    env = os.environ.get(ENV_COPILOT_DIR)
    if env and env.strip():
        return Path(env).expanduser()
    return DEFAULT_COPILOT_DIR


def resolve_sol_call(copilot_dir: str | os.PathLike[str] | None = None) -> Path:
    return resolve_copilot_dir(copilot_dir) / "scripts" / "sol_call.py"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_copilot_record_data(
    raw_bytes: bytes,
    *,
    record_path: str | os.PathLike[str] | None = None,
    copilot_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """用同一份记录字节快照调用 Copilot 正式 consult_result_validity。

    若提供 record_path，会在调用前后确认磁盘内容未变化；变化则 fail closed。
    """
    sol_path = resolve_sol_call(copilot_dir)
    rec_path = Path(record_path) if record_path is not None else None
    result: dict[str, Any] = {
        "available": False,
        "valid": False,
        "reasons": [],
        "problems": [],
        "authorized_fallback_success": False,
        "verifier": str(sol_path),
        "verifier_sha256": None,
        "record_sha256": _sha256_bytes(raw_bytes),
        "error": None,
    }
    if not sol_path.is_file():
        result["error"] = f"copilot verifier missing: {sol_path}"
        return result
    if not isinstance(raw_bytes, (bytes, bytearray)):
        result["error"] = "record snapshot must be bytes"
        return result
    raw = bytes(raw_bytes)
    if not raw:
        result["error"] = "record snapshot is empty"
        return result
    try:
        record_text = raw.decode("utf-8")
        json.loads(record_text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        result["error"] = f"record is not valid UTF-8 JSON: {type(exc).__name__}"
        return result
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _CHILD_CODE, str(sol_path)],
            input=raw,
            capture_output=True,
            timeout=VERIFY_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        result["error"] = f"copilot verifier invocation failed: {type(exc).__name__}"
        return result
    try:
        stdout_text = proc.stdout.decode("utf-8", errors="replace")
        stderr_text = proc.stderr.decode("utf-8", errors="replace")
    except Exception:
        stdout_text = stderr_text = ""
    if proc.returncode != 0:
        result["error"] = f"copilot verifier exited {proc.returncode}"
        return result
    lines = [line for line in stdout_text.splitlines() if line.strip()]
    if not lines:
        result["error"] = "copilot verifier produced no output"
        return result
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        result["error"] = "copilot verifier output is not JSON"
        return result
    if not isinstance(payload, dict):
        result["error"] = "copilot verifier output is not an object"
        return result
    if isinstance(payload.get("verifier_sha256"), str):
        result["verifier_sha256"] = payload.get("verifier_sha256")
    if payload.get("adapter_error"):
        result["error"] = f"copilot verifier error: {payload['adapter_error']}"
        return result
    outcome = payload.get("result")
    if not isinstance(outcome, dict):
        result["error"] = "copilot verifier result is not an object"
        return result
    valid = outcome.get("valid")
    if not isinstance(valid, bool):
        result["error"] = "copilot verifier result missing boolean valid"
        return result
    reasons = outcome.get("reasons")
    problems = outcome.get("problems")
    result.update({
        "available": True,
        "valid": valid,
        "reasons": [str(x) for x in reasons] if isinstance(reasons, list) else [],
        "problems": [str(x) for x in problems] if isinstance(problems, list) else [],
        "authorized_fallback_success": outcome.get("authorized_fallback_success") is True,
    })
    if not result["reasons"] and not result["problems"] and not valid:
        result["problems"] = ["copilot verifier returned invalid without reasons"]
    if rec_path is not None:
        try:
            after_bytes = rec_path.read_bytes()
        except OSError as exc:
            result.update({
                "available": False,
                "valid": False,
                "reasons": [],
                "problems": [],
                "authorized_fallback_success": False,
                "error": f"record re-read failed after verification: {type(exc).__name__}",
            })
            return result
        if after_bytes != raw:
            result.update({
                "available": False,
                "valid": False,
                "reasons": [],
                "problems": [],
                "authorized_fallback_success": False,
                "error": "record changed during official verification; result discarded",
            })
            return result
    return result


def verify_copilot_record(
    record_path: str | os.PathLike[str],
    *,
    copilot_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """读取一次原始记录字节，再用同一快照调用 Copilot 正式 consult_result_validity。"""
    rec_path = Path(record_path)
    sol_path = resolve_sol_call(copilot_dir)
    if not rec_path.is_file():
        return {
            "available": False,
            "valid": False,
            "reasons": [],
            "problems": [],
            "authorized_fallback_success": False,
            "verifier": str(sol_path),
            "verifier_sha256": None,
            "record_sha256": None,
            "error": f"record missing: {rec_path}",
        }
    try:
        raw = rec_path.read_bytes()
    except OSError as exc:
        return {
            "available": False,
            "valid": False,
            "reasons": [],
            "problems": [],
            "authorized_fallback_success": False,
            "verifier": str(sol_path),
            "verifier_sha256": None,
            "record_sha256": None,
            "error": f"record read failed: {exc}",
        }
    return verify_copilot_record_data(raw, record_path=rec_path, copilot_dir=copilot_dir)


def summarize_record_facts(record: dict[str, Any], verification: dict[str, Any]) -> dict[str, Any]:
    """提取需要原样保留并在报告中透明披露的调用事实（不重新判定）。"""
    fallback = record.get("fallback_used")
    if fallback is None:
        fallback = record.get("fallback")
    return {
        "requested_model": record.get("requested_model"),
        "actual_model": record.get("actual_model"),
        "model": record.get("model"),
        "model_resolved": record.get("model_resolved"),
        "fallback_used": fallback,
        "fallback_tier": record.get("fallback_tier"),
        "fallback_model": record.get("fallback_model"),
        "model_attempt_order": record.get("model_attempt_order"),
        "request_key": record.get("request_key"),
        "reply_sha256": record.get("reply_sha256"),
        "reply_source": record.get("reply_source"),
        "image_count": record.get("image_count"),
        "images_sha256": record.get("images_sha256"),
        "identity_valid": record.get("identity_valid"),
        "response_valid": record.get("response_valid"),
        "verification_available": verification.get("available"),
        "verification_valid": verification.get("valid"),
        "authorized_fallback_success": verification.get("authorized_fallback_success"),
        "verifier_sha256": verification.get("verifier_sha256"),
        "record_sha256": verification.get("record_sha256"),
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Verify a Copilot consult record via official sol_call")
    ap.add_argument("record")
    ap.add_argument("--copilot-dir")
    args = ap.parse_args()
    res = verify_copilot_record(args.record, copilot_dir=args.copilot_dir)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit(0 if res.get("available") and res.get("valid") else 1)
