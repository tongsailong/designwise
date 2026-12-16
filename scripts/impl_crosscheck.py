#!/usr/bin/env python3
"""impl_crosscheck.py — SG5/SG6 工程实现交叉核验（5.0 P0-4）。

只读核对 Native Contract 的 Intent-to-Code 映射事实：
- `implementation_location` 必须与真实工程现场中的 `code_refs[]` 文件对应；
- `line`/`symbol`/`anchor` 必须真的定位到当前文件中的非注释位置；symbol 取其声明块；
- 相对任务基线区分“确认不存在 / 确认存在且可读 / 读取未知”，未知绝不当作新增或修改；
- 修改必须发生在声明的代码位置（不是同文件别处、注释或内联样式）；
- `new` 支持确认新增的文件或已有文件中基线不存在的新实现单元；`reused` 要求基线位置存在且未变；
- 共享组件真实修改可支持未改的页面文件；要求结构/行为变化但只在皮肤资源/注释/内联样式上改动时拒绝；
- 缺少工程现场、基线或 Git 读取失败时 fail closed，`verified` 摘要与错误保持一致。

它不判断代码“写得对不对”或视觉体验是否好；这些仍由代码评审、真机与设计验收承担。
"""
from __future__ import annotations

import difflib
import re
import subprocess
from pathlib import Path
from typing import Any

NON_IMPLEMENTATION_SUFFIXES = (
    ".md", ".txt", ".rst", ".adoc", ".pdf", ".doc", ".docx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp",
    ".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav",
    ".log", ".csv",
)
SKIN_ONLY_BASENAMES = {
    "colors.xml", "themes.xml", "dimens.xml", "styles.xml", "fonts.xml", "strings.xml",
    "tokens.json", "design-tokens.json", "tokens.css", "colors.json", "theme.css",
    "tokens.scss", "theme.scss",
}
IMPLEMENTATION_STATUSES = ("implemented", "partial", "not_implemented", "unverifiable")
STYLE_ATTR_RE = re.compile(
    r"\s(?:style|android:(?:textColor|textColorHint|background|backgroundTint|tint|"
    r"fontFamily|textSize|textStyle|elevation)|app:(?:cornerRadius|cardBackgroundColor|"
    r"cardElevation|strokeColor|tint)|cornerRadius|fontSize|fontFamily|fontWeight|"
    r"lineHeight|letterSpacing|color|radius|background)=\"[^\"]*\""
)
STYLE_PARAM_RE = re.compile(
    r"\b(?:color|tint|background|fontSize|fontFamily|fontWeight|lineHeight|"
    r"letterSpacing|cornerRadius|radius|elevation)\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^,)\n]+)"
)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _text_ok(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _run_git(root: Path, args: list[str], *, binary: bool = False):
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            timeout=20,
            check=False,
            text=not binary,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def _git_toplevel(root: Path) -> Path | None:
    proc = _run_git(root, ["rev-parse", "--show-toplevel"])
    if proc is None or proc.returncode != 0:
        return None
    out = str(proc.stdout or "").strip()
    return Path(out).resolve() if out else None


def _git_base_commit(root: Path, base_ref: str) -> str | None:
    proc = _run_git(root, ["rev-parse", "--verify", f"{base_ref}^{{commit}}"])
    if proc is None or proc.returncode != 0:
        return None
    out = str(proc.stdout or "").strip()
    return out or None


def _git_lookup(
    git_root: Path, commit: str, repo_rel: str
) -> tuple[str, bytes | None, str | None]:
    """返回 (state, bytes, reason)，state ∈ present/absent/unknown。

    只有基线树查询成功且确无该路径才算 absent；超时/OSError/命令失败都是 unknown。
    """
    tree = _run_git(git_root, ["ls-tree", "-z", commit, "--", repo_rel], binary=True)
    if tree is None:
        return "unknown", None, "git ls-tree unavailable or timed out"
    if tree.returncode != 0:
        return "unknown", None, "git ls-tree returned non-zero"
    out = tree.stdout
    if isinstance(out, str):
        out = out.encode("utf-8")
    if not out or not out.strip(b"\x00\r\n\t "):
        return "absent", None, None
    show = _run_git(git_root, ["show", f"{commit}:{repo_rel}"], binary=True)
    if show is None:
        return "unknown", None, "git show unavailable or timed out"
    if show.returncode != 0:
        return "unknown", None, "git show returned non-zero"
    stdout = show.stdout
    if isinstance(stdout, str):
        stdout = stdout.encode("utf-8")
    return "present", bytes(stdout), None


def _skin_only_path(rel_path: str) -> bool:
    p = Path(rel_path)
    name = p.name.lower()
    if name in SKIN_ONLY_BASENAMES:
        return True
    parts = [part.lower() for part in p.parts]
    if any(part == "values" or part.startswith("values-") for part in parts):
        return True
    if any(part in ("color", "colors") for part in parts[:-1]):
        return True
    if any(tok in name for tok in ("token", "palette", "theme")) and p.suffix.lower() in (
            ".xml", ".json", ".css", ".scss", ".kt", ".swift", ".ts", ".js"):
        return True
    return False


def _resolve_under(root: Path, raw: str) -> tuple[Path | None, str | None]:
    p = Path(raw.strip())
    base = root.resolve()
    target = p if p.is_absolute() else base / p
    try:
        target = target.resolve()
    except OSError:
        return None, "path cannot be resolved"
    if target != base and base not in target.parents:
        return None, "path escapes project_root"
    return target, None


def _ref_text(ref: Any) -> tuple[dict[str, Any] | None, str]:
    if isinstance(ref, str):
        return {"path": ref.strip()}, ""
    if not isinstance(ref, dict):
        return None, "code_ref 必须是对象或路径字符串"
    return ref, ""


def _strip_line_comment(line: str) -> str:
    quote = None
    esc = False
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            i += 1
            continue
        if line.startswith("//", i):
            return line[:i]
        i += 1
    if line.lstrip().startswith("#"):
        return ""
    return line


def _mask_comment_lines(lines: list[str]) -> list[str]:
    """屏蔽跨行块注释/XML 注释并去掉行注释，保留行号用于定位。"""
    out: list[str] = []
    block: str | None = None
    for line in lines:
        res: list[str] = []
        i = 0
        while i < len(line):
            if block == "/*":
                if line.startswith("*/", i):
                    block = None
                    res.extend("  ")
                    i += 2
                else:
                    res.append(" ")
                    i += 1
            elif block == "<!--":
                if line.startswith("-->", i):
                    block = None
                    res.extend("   ")
                    i += 3
                else:
                    res.append(" ")
                    i += 1
            elif line.startswith("/*", i):
                block = "/*"
                res.extend("  ")
                i += 2
            elif line.startswith("<!--", i):
                block = "<!--"
                res.extend("    ")
                i += 4
            else:
                res.append(line[i])
                i += 1
        out.append(_strip_line_comment("".join(res)))
    return out


def _strip_comments(line: str) -> str:
    out = re.sub(r"/\*.*?\*/", " ", line)
    out = re.sub(r"//.*$", " ", out)
    out = re.sub(r"<!--.*?-->", " ", out)
    return _strip_line_comment(out)


def _strip_style_attrs(line: str) -> str:
    prev = None
    out = line
    while prev != out:
        prev = out
        out = STYLE_ATTR_RE.sub(" ", out)
    out = STYLE_PARAM_RE.sub(" ", out)
    out = re.sub(r"\sstyle=\"[^\"]*\"", " ", out)
    return re.sub(r"\s+", " ", out).strip()


def _semantic_text(text: str) -> str:
    lines = _mask_comment_lines(text.splitlines())
    semantic = []
    for line in lines:
        s = _strip_style_attrs(line)
        s = re.sub(r"\s+", " ", s).strip()
        if s:
            semantic.append(s)
    return "\n".join(semantic)


def _symbol_block_spans(masked: list[str], start_idx: int) -> set[int]:
    spans: set[int] = set()
    started = False
    depth = 0
    limit = min(len(masked), start_idx + 400)
    for j in range(start_idx, limit):
        code = masked[j]
        for ch in code:
            if ch == "{":
                depth += 1
                started = True
            elif ch == "}":
                depth -= 1
        if started or j == start_idx:
            spans.add(j + 1)
        if started and depth <= 0:
            break
        if not started and j > start_idx + 2:
            break
    return spans if started else {start_idx + 1}


def _anchor_block_spans(masked: list[str], original: list[str], start_idx: int) -> set[int]:
    line = masked[start_idx]
    m = re.search(r"<\s*([A-Za-z_][\w.:-]*)", line)
    if m:
        name = re.escape(m.group(1))
        open_re = re.compile(r"<(?!/)\s*" + name + r"(?=[\s/>])")
        self_close_re = re.compile(r"<(?!/)\s*" + name + r"(?=[^>]*/>)")
        close_re = re.compile(r"</\s*" + name + r"\s*>")
        spans: set[int] = set()
        depth = 0
        opened = False
        limit = min(len(masked), start_idx + 400)
        for j in range(start_idx, limit):
            code = masked[j]
            raw_opens = len(open_re.findall(code))
            self_closes = len(self_close_re.findall(code))
            opens = max(0, raw_opens - self_closes)
            closes = len(close_re.findall(code))
            depth += opens - closes
            spans.add(j + 1)
            if raw_opens > 0:
                opened = True
            if opened and depth <= 0:
                break
        return spans if spans else {start_idx + 1}
    if "{" in line:
        return _symbol_block_spans(masked, start_idx)
    return {start_idx + 1}


def _line_spans_for_locator(
    lines: list[str], obj: dict[str, Any], *, allow_missing: bool = False
) -> tuple[set[int], list[str], bool]:
    """解析单个 ref 的定位；返回 (行号集合, 错误, 是否有定位字段)。

    多个定位字段必须相互覆盖同一实现单元，最终定位取并集；基线定位缺失/不一致
    时返回空集合交由调用方按新实现单元处理。
    """
    errors: list[str] = []
    has_locator = False
    # 每个定位字段给出一个或多个候选实现单元跨度；组合字段必须相交于同一实现单元。
    field_alts: list[list[set[int]]] = []
    masked = _mask_comment_lines(lines)

    if "line" in obj and obj.get("line") is not None:
        has_locator = True
        line_no = obj.get("line")
        end_line = obj.get("end_line", obj.get("line_end", line_no))
        if isinstance(line_no, bool) or not isinstance(line_no, int) or line_no <= 0:
            errors.append("line 必须是正整数")
        elif (isinstance(end_line, bool) or not isinstance(end_line, int)
              or end_line < line_no):
            errors.append("end_line 必须是不小于 line 的整数")
        elif line_no > len(lines):
            if not allow_missing:
                errors.append(f"line={line_no} 超过文件行数 {len(lines)}")
            else:
                field_alts.append([set()])
        else:
            if end_line > len(lines):
                if not allow_missing:
                    errors.append(f"end_line={end_line} 超过文件行数 {len(lines)}")
            top = min(end_line, len(lines))
            candidate = set(range(line_no, top + 1))
            if not allow_missing and not any(masked[i - 1].strip() for i in candidate):
                errors.append(f"line={line_no}..{end_line} 只包含注释或空行，未定位真实代码")
            field_alts.append([candidate])

    for key, word_re in (
        ("symbol", r"(?<![\w$]){}(?![\w$])"),
        ("anchor", r"(?<![\w.-]){}(?![\w.-])"),
    ):
        raw = obj.get(key)
        if raw is None:
            continue
        has_locator = True
        if not _text_ok(raw):
            errors.append(f"{key} 必须是非空字符串")
            continue
        pat = re.compile(word_re.format(re.escape(raw.strip())))
        hits = [i for i, line in enumerate(masked) if pat.search(line)]
        if key == "anchor" and hits:
            opener = re.compile(
                r"<(?!/)\s*" + re.escape(raw.strip()) + r"(?=[\s/>])")
            opener_hits = [i for i in hits if opener.search(masked[i])]
            if opener_hits:
                hits = opener_hits
        if not hits:
            if not allow_missing:
                errors.append(f"{key}={raw!r} 未在非注释源码位置找到")
            else:
                field_alts.append([set()])
            continue
        alts: list[set[int]] = []
        for idx in hits:
            span = (_symbol_block_spans(masked, idx) if key == "symbol"
                    else _anchor_block_spans(masked, lines, idx))
            if span and span not in alts:
                alts.append(span)
        field_alts.append(alts)

    if not has_locator:
        return set(), errors, False
    if any(not alts or any(not s for s in alts) for alts in field_alts):
        return set(), errors, True
    combos: list[list[set[int]]] = [[]]
    for alts in field_alts:
        new_combos: list[list[set[int]]] = []
        for combo in combos:
            prev_union: set[int] = set()
            for s in combo:
                prev_union |= s
            for alt in alts:
                if not combo or (prev_union & alt):
                    new_combos.append(combo + [alt])
        combos = new_combos
    if not combos:
        if not allow_missing:
            errors.append("line/symbol/anchor 组合定位指向不同代码位置，无法确认为同一实现单元")
        return set(), errors, True
    merged_options: list[set[int]] = []
    for combo in combos:
        merged: set[int] = set()
        for s in combo:
            merged |= s
        if merged not in merged_options:
            merged_options.append(merged)
    if len(merged_options) > 1:
        if not allow_missing:
            errors.append(
                "line/symbol/anchor 定位命中多个不同实现单元，无法唯一确认；"
                "请用 line 或更精确定位区分同名符号/锚点"
            )
        return set(), errors, True
    return merged_options[0], errors, True

def _diff_changed_lines(
    old_text: str, new_text: str
) -> tuple[set[int], set[int]]:
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    old_changed: set[int] = set()
    new_changed: set[int] = set()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old_changed.update(range(i1 + 1, i2 + 1))
        new_changed.update(range(j1 + 1, j2 + 1))
        if tag == "delete":
            pos = min(j1 + 1, max(1, len(new_lines))) if new_lines else 1
            new_changed.add(pos)
        if tag == "insert":
            pos = min(i1 + 1, max(1, len(old_lines))) if old_lines else 1
            old_changed.add(pos)
    return old_changed, new_changed


def _change_is_nonstructural(rel_path: str, old_text: str, new_text: str) -> bool:
    if _skin_only_path(rel_path):
        return True
    if old_text == new_text:
        return True
    return _semantic_text(old_text) == _semantic_text(new_text)


def _span_semantic_text(text: str, spans: set[int]) -> str:
    lines = text.splitlines()
    masked = _mask_comment_lines(lines)
    out: list[str] = []
    for idx in sorted(spans):
        if 1 <= idx <= len(masked):
            line = _strip_style_attrs(masked[idx - 1])
            s = re.sub(r"\s+", " ", line).strip()
            if s:
                out.append(s)
    return "\n".join(out)


def _scoped_change_is_nonstructural(
    rel_path: str, old_text: str, new_text: str,
    old_spans: set[int], new_spans: set[int],
) -> bool:
    """只比较声明实现单元内的语义变化，避免同文件别处的结构改动被误算进来。"""
    if _skin_only_path(rel_path):
        return True
    if old_text == new_text:
        return True
    if old_spans and new_spans:
        return (_span_semantic_text(old_text, old_spans)
                == _span_semantic_text(new_text, new_spans))
    return _semantic_text(old_text) == _semantic_text(new_text)


def _looks_pathlike(token: str) -> bool:
    return "/" in token or "\\" in token or bool(Path(token).suffix)


def _location_tokens(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        return [str(x).strip() for x in value if isinstance(x, str) and str(x).strip()]
    return []


def crosscheck_implementation(
    task: Path,
    contract: dict[str, Any],
    mappings: list[dict[str, Any]],
    intent_map: dict[str, dict[str, Any]],
    core_ids: list[str],
    stage: int,
    rep,
    *,
    impl_root: str | None = None,
    impl_base_ref: str | None = None,
) -> dict[str, Any]:
    """核验 v2 工程映射事实。返回摘要（不落盘、不改变验收状态）。"""
    impl = contract.get("implementation") if isinstance(contract.get("implementation"), dict) else {}
    errors_start = len(rep.errors)
    facts: dict[str, Any] = {
        "project_root": None,
        "baseline_ref": None,
        "baseline_commit": None,
        "mappings": [],
        "verified": False,
    }

    def err(code: str, msg: str) -> None:
        rep.error(code, "handoff/native-contract.json", msg)

    def warn(code: str, msg: str) -> None:
        rep.warn(code, "handoff/native-contract.json", msg)

    raw_root = _text(impl_root) or _text(impl.get("project_root"))
    project_root: Path | None = None
    if not raw_root:
        err("native-contract-engineering-site-missing",
            "implementation 必须提供 project_root（或 CLI --impl-root）指向真实工程源码；"
            "只有实现位置声明、没有工程现场不能证明 Intent-to-Code 落地")
    else:
        if _text(impl_root):
            candidate = Path(raw_root).expanduser()
            project_root = candidate.resolve() if candidate.is_absolute() else (Path.cwd() / candidate).resolve()
        else:
            p = Path(raw_root).expanduser()
            project_root = p.resolve() if p.is_absolute() else (task / p).resolve()
        if not project_root.is_dir():
            err("native-contract-engineering-site-missing",
                f"工程现场目录不存在：{raw_root!r}（解析为 {project_root}）")
            project_root = None
    facts["project_root"] = str(project_root) if project_root else None

    raw_base = _text(impl_base_ref) or _text(impl.get("baseline_ref"))
    git_root: Path | None = None
    base_commit: str | None = None
    if not raw_base:
        err("native-contract-engineering-baseline-missing",
            "implementation 必须提供 baseline_ref（或 CLI --impl-base-ref）作为任务工程基线 commit/ref；"
            "缺少基线无法区分真实新增/修改/复用")
    elif project_root is not None:
        git_root = _git_toplevel(project_root)
        if git_root is None:
            err("native-contract-engineering-baseline-missing",
                f"工程现场不是可读 Git 仓库，无法核对基线 {raw_base!r}：{project_root}")
        else:
            base_commit = _git_base_commit(project_root, raw_base)
            if base_commit is None:
                err("native-contract-engineering-baseline-missing",
                    f"工程基线 {raw_base!r} 在 {git_root} 中无法解析为 commit")
    facts["baseline_ref"] = raw_base or None
    facts["baseline_commit"] = base_commit

    git_read_ok = True
    has_baseline = bool(project_root and git_root and base_commit)
    intent_changed: dict[str, list[dict[str, Any]]] = {}

    for idx, mp in enumerate(mappings):
        if not isinstance(mp, dict):
            continue
        iid = _text(mp.get("intent_id"))
        mtag = f"implementation.mappings[{idx}]({iid or '?'})"
        change_type = mp.get("change_type")
        refs = mp.get("code_refs")
        status = mp.get("implementation_status", "implemented")
        if status not in IMPLEMENTATION_STATUSES:
            err("native-contract-implementation-status-invalid",
                f"{mtag} implementation_status={status!r}，必须是 {'/'.join(IMPLEMENTATION_STATUSES)}")
            status = "unverifiable"
        elif status != "implemented":
            if stage >= 6:
                err("native-contract-implementation-status-unmet",
                    f"{mtag} implementation_status={status}；未实现/不可验证的实现映射不能支撑最终 PASS")
            else:
                warn("native-contract-implementation-status-unmet",
                     f"{mtag} implementation_status={status}；后续验收必须保持诚实未通过，不得记为完成")
        if not isinstance(refs, list) or not refs:
            err("native-contract-code-refs-missing",
                f"{mtag} 必须提供非空 code_refs（实际源码/资源路径与 line/symbol/anchor 定位）；"
                "仅写 implementation_location 文本声明不足以证明落地")
            refs = []
        ref_results: list[dict[str, Any]] = []
        ref_paths: list[str] = []
        for ridx, raw_ref in enumerate(refs):
            rtag = f"{mtag}.code_refs[{ridx}]"
            obj, why = _ref_text(raw_ref)
            if obj is None:
                err("native-contract-code-ref-invalid", f"{rtag}: {why}")
                continue
            raw_path = _text(obj.get("path"))
            if not raw_path:
                err("native-contract-code-ref-invalid", f"{rtag} 缺少 path")
                continue
            if raw_path.lower().endswith(NON_IMPLEMENTATION_SUFFIXES):
                err("native-contract-code-ref-not-implementation",
                    f"{rtag} path={raw_path!r} 是文档/媒体文件，不是实现源码或资源；"
                    "Documentation/截图变化不能证明核心结构或行为实现")
                continue
            ref_paths.append(raw_path)
            if project_root is None:
                continue
            target, resolve_why = _resolve_under(project_root, raw_path)
            if target is None:
                err("native-contract-code-ref-invalid",
                    f"{rtag} path={raw_path!r} 越出 project_root：{resolve_why}")
                continue
            rel_to_project = str(target.relative_to(project_root.resolve())).replace("\\", "/")
            if not target.is_file():
                err("native-contract-code-ref-missing",
                    f"{rtag} 指向的真实源码/资源文件不存在：{raw_path!r}")
                continue
            try:
                content = target.read_bytes()
            except OSError as exc:
                err("native-contract-code-ref-missing", f"{rtag} 无法读取 {raw_path!r}：{exc}")
                continue
            if not content:
                err("native-contract-code-ref-empty", f"{rtag} 源码/资源文件为空：{raw_path!r}")
                continue
            text_content = content.decode("utf-8", errors="ignore")
            cur_lines = text_content.splitlines()
            spans, loc_errors, has_locator = _line_spans_for_locator(cur_lines, obj)
            if not has_locator:
                err("native-contract-code-ref-unlocatable",
                    f"{rtag} 需要至少一个 line/symbol/anchor 定位实际代码位置（{rel_to_project}）")
            for why_loc in loc_errors:
                code = "native-contract-code-ref-invalid" if (
                    "必须是" in why_loc or "必须是非空" in why_loc
                ) else "native-contract-code-ref-unresolved"
                err(code, f"{rtag} {why_loc}（{rel_to_project}）")
            rec: dict[str, Any] = {
                "path": rel_to_project,
                "raw_path": raw_path,
                "line": obj.get("line"),
                "location_resolved": bool(has_locator and not loc_errors and spans),
                "locator_spans": sorted(spans),
                "baseline_state": "not_checked",
                "baseline_present": None,
                "file_changed": None,
                "location_changed": None,
                "unit_new": None,
                "nonstructural": None,
            }
            if has_baseline:
                try:
                    repo_rel = str(target.relative_to(git_root)).replace("\\", "/")
                except ValueError:
                    err("native-contract-code-ref-invalid",
                        f"{rtag} 路径不在 Git 仓库内：{raw_path!r}")
                    repo_rel = ""
                if repo_rel:
                    state, base_bytes, why_git = _git_lookup(git_root, base_commit, repo_rel)
                    rec["baseline_state"] = state
                    if state == "unknown":
                        git_read_ok = False
                        err("native-contract-baseline-read-failed",
                            f"{rtag} 无法确认基线 {raw_base!r} 中 {repo_rel} 的状态：{why_git}；"
                            "读取失败不当作新增或修改")
                    elif state == "absent":
                        rec["baseline_present"] = False
                        rec["file_changed"] = True
                        rec["location_changed"] = True
                        rec["unit_new"] = True
                        rec["nonstructural"] = _skin_only_path(rel_to_project)
                    else:
                        rec["baseline_present"] = True
                        base_text = (base_bytes or b"").decode("utf-8", errors="ignore")
                        rec["file_changed"] = base_bytes != content
                        base_lines = base_text.splitlines()
                        base_spans, base_loc_errors, base_has_loc = _line_spans_for_locator(
                            base_lines, obj, allow_missing=True
                        )
                        old_changed, new_changed = _diff_changed_lines(base_text, text_content)
                        if base_has_loc and base_spans and not base_loc_errors:
                            rec["unit_new"] = False
                            rec["location_changed"] = bool(
                                (spans and spans & new_changed)
                                or (base_spans and base_spans & old_changed)
                            )
                        elif base_has_loc and not base_spans and not base_loc_errors:
                            rec["unit_new"] = True
                            rec["location_changed"] = bool(spans and spans & new_changed)
                        else:
                            rec["unit_new"] = False
                            rec["location_changed"] = bool(
                                spans and spans & new_changed
                            ) if rec["file_changed"] else False
                        if not rec["location_changed"]:
                            rec["nonstructural"] = True
                        elif rec["unit_new"] is True or not (base_spans and spans):
                            rec["nonstructural"] = _change_is_nonstructural(
                                rel_to_project, base_text, text_content)
                        else:
                            rec["nonstructural"] = _scoped_change_is_nonstructural(
                                rel_to_project, base_text, text_content,
                                base_spans, spans)
            ref_results.append(rec)

        loc_tokens = [t for t in _location_tokens(mp.get("implementation_location"))
                      if _looks_pathlike(t)]
        if ref_paths:
            if not loc_tokens:
                err("native-contract-implementation-location-mismatch",
                    f"{mtag} implementation_location={mp.get('implementation_location')!r} "
                    "不包含可核对的实际源码/资源路径；声明文本必须与 code_refs 的实际路径对应")
            else:
                def _loc_matches(token: str, raw_path: str) -> bool:
                    a = token.replace("\\", "/").lstrip("./").lower()
                    b = raw_path.replace("\\", "/").lstrip("./").lower()
                    # 裸 basename 不能跨目录匹配（a/Screen.kt 不等于 b/Screen.kt）；
                    # 合法后缀匹配要求声明路径至少带一级目录上下文。
                    return b == a or ("/" in a and b.endswith("/" + a))
                unmatched = [t for t in loc_tokens
                             if not any(_loc_matches(t, p) for p in ref_paths)]
                if unmatched:
                    err("native-contract-implementation-location-mismatch",
                        f"{mtag} implementation_location={mp.get('implementation_location')!r} "
                        f"与 code_refs 路径 {ref_paths} 不对应：{unmatched}；"
                        "声明的实现位置必须指向实际源码/资源")
                changed_unmatched = [
                    rec["path"] for rec in ref_results
                    if rec.get("location_changed") is True
                    and not any(_loc_matches(t, rec["path"]) for t in loc_tokens)
                ]
                if changed_unmatched:
                    err("native-contract-implementation-location-mismatch",
                        f"{mtag} 实际发生变化的实现引用未在 implementation_location 中声明："
                        + "、".join(changed_unmatched) +
                        "；共享/辅助实现变化必须显式列入实现位置，不能只凭同目录其他文件变化")

        mapping_changed: list[str] = []
        mapping_unchanged: list[str] = []
        mapping_new: list[str] = []
        mapping_unknown: list[str] = []
        mapping_nonstructural: list[str] = []
        mapping_unit_new: list[str] = []
        mapping_loc_unverified: list[str] = []
        for rec in ref_results:
            state = rec["baseline_state"]
            if state == "unknown":
                mapping_unknown.append(rec["path"])
                continue
            if state == "not_checked":
                mapping_loc_unverified.append(rec["path"])
                continue
            if rec["baseline_present"] is False:
                mapping_new.append(rec["path"])
            if rec["location_changed"]:
                mapping_changed.append(rec["path"])
                if rec["nonstructural"]:
                    mapping_nonstructural.append(rec["path"])
                if rec["unit_new"] and rec["baseline_present"]:
                    mapping_unit_new.append(rec["path"])
            else:
                mapping_unchanged.append(rec["path"])

        if has_baseline and ref_results and not mapping_unknown and not mapping_loc_unverified:
            resolved_refs = [r for r in ref_results
                             if r["location_resolved"] and r["baseline_state"] in ("present", "absent")]
            if change_type == "new":
                wrong_existing = [
                    r["path"] for r in resolved_refs
                    if r["baseline_present"] is True and not r["unit_new"]
                ]
                if wrong_existing:
                    err("native-contract-change-type-mismatch",
                        f"{mtag} change_type=new，但这些文件在基线 {raw_base!r} 已存在且声明位置"
                        "也已在基线中：" + "、".join(wrong_existing) +
                        "；应使用 adjusted/reused（已有文件中基线不存在的新实现单元才可记 new）")
                elif not mapping_changed and not mapping_new:
                    err("native-contract-change-not-observed-in-source",
                        f"{mtag} change_type=new，但源码与基线未观察到新增")
            elif change_type == "adjusted":
                if any(r["baseline_present"] is False for r in resolved_refs) and not any(
                        r["baseline_present"] is True for r in resolved_refs):
                    err("native-contract-change-type-mismatch",
                        f"{mtag} change_type=adjusted，但文件在基线中不存在，应声明 new："
                        + "、".join(mapping_new))
                elif not mapping_changed:
                    err("native-contract-change-not-observed-in-source",
                        f"{mtag} change_type=adjusted，但声明代码位置相对基线 {raw_base!r} 未变化；"
                        "同文件其他位置/注释/内联样式变化不能证明该位置的修改")
            elif change_type == "reused":
                if any(r["baseline_present"] is False for r in resolved_refs):
                    err("native-contract-change-type-mismatch",
                        f"{mtag} change_type=reused，但文件在基线中不存在，无法证明复用")
                elif any(r["unit_new"] for r in resolved_refs):
                    err("native-contract-change-type-mismatch",
                        f"{mtag} change_type=reused，但声明位置在基线中不存在（新实现单元）："
                        + "、".join(mapping_unit_new))
                elif any(r["location_changed"] for r in resolved_refs):
                    err("native-contract-change-type-mismatch",
                        f"{mtag} change_type=reused，但声明位置的源码相对基线已变化："
                        + "、".join(mapping_changed) + "；真实修改应声明 adjusted/new")
        elif has_baseline and ref_results and mapping_loc_unverified and change_type in (
                "new", "adjusted", "reused"):
            err("native-contract-baseline-read-failed",
                f"{mtag} 无法完成相对基线 {raw_base!r} 的变更核验（文件或定位未验证）："
                + "、".join(mapping_loc_unverified))

        facts["mappings"].append({
            "intent_id": iid,
            "change_type": change_type,
            "implementation_status": status,
            "changed_refs": mapping_changed,
            "unchanged_refs": mapping_unchanged,
            "new_refs": mapping_new,
            "unknown_refs": mapping_unknown,
            "nonstructural_refs": mapping_nonstructural,
            "unit_new_refs": mapping_unit_new,
            "refs": ref_results,
        })
        for rec in ref_results:
            if rec["baseline_state"] in ("unknown", "not_checked"):
                intent_changed.setdefault(iid, []).append({
                    "path": rec["path"], "location_changed": None,
                    "nonstructural": None, "unknown": True,
                    "baseline_state": rec["baseline_state"],
                })
            else:
                intent_changed.setdefault(iid, []).append({
                    "path": rec["path"],
                    "location_changed": rec["location_changed"],
                    "nonstructural": rec["nonstructural"],
                    "unknown": False,
                    "baseline_state": rec["baseline_state"],
                })

    if has_baseline:
        for cid in core_ids:
            intent = intent_map.get(cid) if isinstance(intent_map.get(cid), dict) else {}
            required = intent.get("required_change")
            entries = intent_changed.get(cid, [])
            changed_paths = list(dict.fromkeys(
                e["path"] for e in entries if e.get("location_changed") is True
            ))
            nonstructural_paths = list(dict.fromkeys(
                e["path"] for e in entries if e.get("location_changed") is True
                and e.get("nonstructural") is True
            ))
            unknown_paths = list(dict.fromkeys(
                e["path"] for e in entries if e.get("unknown")
            ))
            if required in ("structure", "behavior", "structure_and_behavior"):
                if unknown_paths:
                    err("native-contract-required-change-unverified",
                        f"核心 Intent {cid} 要求 {required}，但这些实现位置的基线状态未知/未验证："
                        + "、".join(unknown_paths) +
                        "；未知不能当作修改，也不能据此清空核心义务")
                if entries and not changed_paths:
                    err("native-contract-required-change-not-observed",
                        f"核心 Intent {cid} 要求 {required}，但所有映射的源码位置相对基线 {raw_base!r} 均未变化；"
                        "复用旧实现须如实说明为何已满足，不能把未改动的源码记为结构/行为重建")
                elif changed_paths and len(nonstructural_paths) == len(changed_paths):
                    err("native-contract-skin-only-source-change",
                        f"核心 Intent {cid} 要求 {required}，但相对基线实际只改动了皮肤/资源、"
                        "注释或内联样式类非结构内容：" + "、".join(changed_paths) +
                        "；只改 token/颜色/圆角/字体/注释不能把页面结构、布局层级或行为重建记为完成")

    facts["verified"] = bool(
        has_baseline and git_read_ok and not rep.errors
    )
    return facts
