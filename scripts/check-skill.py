#!/usr/bin/env python3
"""check-skill.py — 本 skill 的自检脚本（结构 + 引用完整性 + 版本元数据）

为什么要有它：本 skill 不是单文件——`references/` `assets/` `scripts/` `demos/`
四个子目录里有上百处被文档引用的配方、脚本与素材，缺一个就有一条路径走不通。
README「装上就能用」一节已经警告过：只同步 SKILL.md 的旧版 skills CLI 会装出
一个残缺的 skill。这个脚本把「装完是不是完整的」变成一条命令可判定的事实，
改完文档/挪完文件后跑一次，避免把悬空引用交付出去。

用法：
    python3 scripts/check-skill.py            # 结构与引用检查
    python3 scripts/check-skill.py --strict   # 额外检查孤儿文件（未被任何文档引用）
    python3 scripts/check-skill.py --root /path/to/skill   # 指定 skill 根目录

退出码：0 = 通过（无 error）；1 = 有 error（缺文件 / 悬空引用）。
warning 不影响退出码（如 demos 下按 .gitignore 由 Releases 分发的大视频）。

表格列数检查的目标是**本仓库书写约定**（行内代码跨度内的竖线不算分隔符，见
`split_table_row`），不是 GFM 渲染一致性保证；需要 GitHub 等渲染器也一致时，
仍按 GFM 转义单元格里的竖线。
"""

import argparse
import os
import re
import subprocess
import sys

# ── 结构清单：这些文件/目录必须存在，否则 skill 装不完整 ────────────────────
REQUIRED_FILES = [
    "SKILL.md",
    "README.md",
    "README.en.md",
    "LICENSE",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    "package.json",
    "test-prompts.json",
    # 单流程的关键载体：缺了任一条，0–6 阶段就断链
    "references/app-visual-workflow.md",
    "references/image-generation.md",
    "references/image-assets.md",
    "references/design-handoff.md",
    "references/routing-table.md",
    "references/workflow.md",
    "references/product-value.md",
    # DesignWise 3.0 新增：页面-状态地图、方向策略、打磨环、判据与验证
    "references/state-map.md",
    "references/directions.md",
    "references/materials.md",
    "references/app-paradigms.md",
    "references/appstore.md",
    "references/evolution.md",
    "references/steady-track.md",
    "references/experience.md",
    "references/polish-loop.md",
    "references/critique-guide.md",
    "references/verification.md",
    "references/app-prototype.md",
    # 原生质感 / 动效 / 视觉深度 / 完整体验 / 屏幕原型与配重
    "references/native-platform.md",
    "references/native-craft.md",
    "references/native-composition.md",
    "references/motion-design.md",
    "references/visual-depth.md",
    "references/experience-states.md",
    # 产品视觉身份与跨产品差异化（多产品场景 / 对外素材）
    "references/visual-identity.md",
    "references/cross-product-differentiation.md",
    # GPT 全流程设计认知闭环（需求入口 → 现场修正 → 方向/Prompt 共创 → 像素诊断 → 迭代）
    "references/gpt-cognition-loop.md",
]

REQUIRED_DIRS = ["references", "assets", "scripts", "demos"]

# 被 SKILL.md / references 反复引用的关键资产与脚本——缺了会静默降级成坏经验
REQUIRED_ASSETS = [
    "assets/ios_frame.jsx",
    "assets/android_frame.jsx",
    "assets/design_canvas.jsx",
    "assets/showboard.jsx",
    "assets/style-specimens/sheet-app.jpg",
    "assets/style-specimens/sheet-east.jpg",
    "assets/style-specimens/sheet-paradigm.jpg",
    "assets/appstore/template.html",
    "assets/vendor/babel.min.js",
    "assets/vendor/react.production.min.js",
    "assets/vendor/react-dom.production.min.js",
    "assets/personal-asset-index.example.json",
]

REQUIRED_SCRIPTS = [
    "scripts/zcode_image.py",
    "scripts/check-ui.mjs",
    "scripts/check-contrast.py",
    "scripts/check-motion.py",
    "scripts/check-deliverables.py",
    "scripts/design_lint.py",
    "scripts/polish.py",
    "scripts/learn.py",
    "scripts/capabilities.py",
    "scripts/offline.py",
    "scripts/appstore_render.py",
    "scripts/appstore_shots.py",
    "scripts/fetch_images.py",
    "scripts/ref_card.py",
    "scripts/ref_board.py",
    "scripts/extract_grid.py",
    "scripts/contact_sheet.py",
    "scripts/chroma_key.py",
    "scripts/asset_manifest.py",
    "scripts/cognition_record.py",
    "scripts/native_contract.py",
    "scripts/evidence_facts.py",
    "scripts/impl_crosscheck.py",
    "scripts/copilot_verify_adapter.py",
    "scripts/check-visual-identity.py",
    "scripts/check-skill.py",
    "scripts/sync_runtime.py",
]

# ── 引用扫描 ──────────────────────────────────────────────────────────────
# 只扫描面向 agent / 用户的文档；脚本内部的互相引用是另一回事，不在此范围。
SCAN_DOCS = [
    "SKILL.md",
    "README.md",
    "README.en.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
]
SCAN_GLOB_DIRS = ["references"]  # 该目录下所有 *.md 一并扫描

SUBDIRS = ("references", "assets", "scripts", "demos")
PATH_RE = re.compile(
    r"(?<![\w./-])(" + "|".join(SUBDIRS) + r")/[A-Za-z0-9_][A-Za-z0-9_./-]*\.[A-Za-z0-9]{2,5}"
)


def is_placeholder(path: str) -> bool:
    """排除占位符与示意路径，如 `references/xxx.md`、`scripts/xxx.sh`。"""
    low = path.lower()
    return "xxx" in low or "your-" in low or "example" in low


def find_docs(root: str):
    docs = []
    for rel in SCAN_DOCS:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            docs.append(p)
    for d in SCAN_GLOB_DIRS:
        full = os.path.join(root, d)
        if os.path.isdir(full):
            for name in sorted(os.listdir(full)):
                if name.endswith(".md"):
                    docs.append(os.path.join(full, name))
    return docs


def git_ignored(root: str, rel: str):
    """返回 True/False；不在 git 仓库或没有 git 时返回 None（未知）。"""
    try:
        r = subprocess.run(
            ["git", "-C", root, "check-ignore", "-q", "--", rel],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # 0=ignored, 1=not ignored；其余（128=不是 git 仓库等）无法判定。
        if r.returncode not in (0, 1):
            return None
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return None


VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def check_frontmatter(fm: str):
    """校验 SKILL.md frontmatter 的必需字段与正式版本格式（x.y.z）。"""
    errors = []
    for key in ("name:", "description:", "version:"):
        if key not in fm:
            errors.append(f"SKILL.md frontmatter 缺少 {key} 字段")
    m = re.search(r"^version:\s*(.*)$", fm, re.M)
    if m:
        version = m.group(1).strip().strip("\"'")
        if not VERSION_RE.fullmatch(version):
            errors.append(
                f"SKILL.md frontmatter version 需为 x.y.z 三段式（当前：{version or '空'}）")
    return errors


def check_structure(root: str):
    errors, warnings = [], []

    for rel in REQUIRED_FILES + REQUIRED_ASSETS + REQUIRED_SCRIPTS:
        if not os.path.isfile(os.path.join(root, rel)):
            errors.append(f"缺少必需文件：{rel}")

    for rel in REQUIRED_DIRS:
        if not os.path.isdir(os.path.join(root, rel)):
            errors.append(f"缺少必需目录：{rel}/")

    # SKILL.md frontmatter：name + description 是 agent 触发 skill 的依据，version 是正式版本权威
    skill_md = os.path.join(root, "SKILL.md")
    if os.path.isfile(skill_md):
        with open(skill_md, encoding="utf-8") as f:
            text = f.read()
        if not text.startswith("---\n"):
            errors.append("SKILL.md 缺少 YAML frontmatter（首行应为 ---）")
        else:
            end = text.find("\n---", 4)
            if end == -1:
                errors.append("SKILL.md frontmatter 未闭合（缺少收尾的 ---）")
            else:
                fm = text[4:end]
                errors.extend(check_frontmatter(fm))
                size = len(text.encode("utf-8"))
                if size > 100_000:
                    errors.append(
                        f"SKILL.md 超过 ZCode 100,000 字节读取上限（当前 {size} 字节）")
                elif size > 98_000:
                    warnings.append(
                        f"SKILL.md 已接近 100,000 字节上限（当前 {size} 字节），新增内容请移到 references/")
                m = re.search(r"^description:\s*(.*)$", fm, re.M)
                if m and len(m.group(1)) > 1024:
                    errors.append(
                        f"SKILL.md description 超过 1024 字符（当前 {len(m.group(1))}）")

    return errors, warnings


def check_references(root: str):
    errors, warnings = [], []
    referenced = set()

    for doc in find_docs(root):
        rel_doc = os.path.relpath(doc, root).replace(os.sep, "/")
        try:
            with open(doc, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{rel_doc} → 无法读取：{exc}")
            continue
        for match in PATH_RE.finditer(text):
            ref = match.group(0).rstrip(".,;:)）」。、")
            if is_placeholder(ref):
                continue
            referenced.add(ref)
            if os.path.exists(os.path.join(root, ref)):
                continue
            ignored = git_ignored(root, ref)
            if ignored is True:
                warnings.append(f"{rel_doc} → {ref}（仓库内不存在，按 .gitignore 由 Releases 分发，属预期）")
            elif ignored is None:
                warnings.append(f"{rel_doc} → {ref}（不存在；无法判定是否 gitignore，请人工确认）")
            else:
                errors.append(f"{rel_doc} → 引用了不存在的文件：{ref}")

    return errors, warnings, referenced


def split_table_row(line: str):
    """按未转义的 `|` 切分表格行；行内代码里的竖线与 `\\|` 不算分隔符。

    支持的 Markdown 方言限于本仓库写法：单/多反引号代码跨度（由同长度反引号闭合）、
    `\\|` 转义。HTML 注释里的竖线、嵌套列表内的表格、非 GFM 扩展表格不在扫描范围内——
    本检查的目标是拦住「编辑时少一列」这类静默丢格，不宣称覆盖全部渲染器语义。
    """
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, buf, ticks, i = [], [], 0, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            n = 1
            while i + n < len(s) and s[i + n] == "`":
                n += 1
            if ticks == 0:
                ticks = n          # 进入 n 个反引号开启的代码跨度
            elif ticks == n:
                ticks = 0          # 只有同长度反引号才闭合；`` 不会被 ` 关闭
            buf.append("`" * n)
            i += n
            continue
        if ch == "|" and ticks == 0:
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def _is_delimiter(cells) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{1,}:?", c) for c in cells)


def check_tables(root: str):
    """Markdown 表格列数一致：表头、分隔行、数据行必须同列数。

    只查表格结构，不判断内容；代码块内的 `|` 行不算表格。断行/少一列会让
    表格在渲染时静默丢格，三道门原先都发现不了。围栏按「同字符、长度不短于开启」闭合，
    因此 ```` 包住 ``` 的嵌套围栏不会被提前关闭。
    """
    errors = []
    for doc in find_docs(root):
        rel_doc = os.path.relpath(doc, root).replace(os.sep, "/")
        try:
            with open(doc, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        fence = None          # (字符, 长度)；None 表示不在围栏内
        i = 0
        while i < len(lines):
            line = lines[i].lstrip()
            if line.startswith("```") or line.startswith("~~~"):
                ch = line[0]
                n = len(line) - len(line.lstrip(ch))
                rest = line[n:]
                if fence is None:
                    fence = (ch, n)
                elif ch == fence[0] and n >= fence[1] and not rest.strip():
                    fence = None   # 闭合围栏不能带语言名/内容后缀
                i += 1
                continue
            if fence is not None or not line.startswith("|"):
                i += 1
                continue
            start = i
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i])
                i += 1
            if len(block) < 2:
                continue
            header = split_table_row(block[0])
            separator = split_table_row(block[1])
            if not _is_delimiter(separator):
                continue
            if len(separator) != len(header):
                errors.append(
                    f"{rel_doc}:{start + 2} → 表头 {len(header)} 列、分隔行 {len(separator)} 列")
            for offset, row in enumerate(block[2:], start=3):
                cells = split_table_row(row)
                if len(cells) != len(header):
                    errors.append(
                        f"{rel_doc}:{start + offset} → 表格列数不一致"
                        f"（表头 {len(header)} 列，本行 {len(cells)} 列）")
    return errors


def check_orphans(root: str, referenced: set):
    """--strict：references/*.md 里没有被任何扫描文档引用到的文件。"""
    warnings = []
    ref_dir = os.path.join(root, "references")
    if os.path.isdir(ref_dir):
        for name in sorted(os.listdir(ref_dir)):
            if not name.endswith(".md"):
                continue
            rel = f"references/{name}"
            if rel not in referenced:
                warnings.append(f"{rel} 未被任何文档引用（可能是孤岛文档）")
    return warnings


def main():
    ap = argparse.ArgumentParser(description="designwise 自检：结构与引用完整性")
    ap.add_argument("--root", default=None, help="skill 根目录（默认：本脚本所在目录的上一级）")
    ap.add_argument("--strict", action="store_true", help="额外检查孤儿文档")
    args = ap.parse_args()

    root = args.root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root = os.path.abspath(root)

    print(f"自检根目录：{root}\n")

    struct_errors, struct_warnings = check_structure(root)
    ref_errors, ref_warnings, referenced = check_references(root)
    table_errors = check_tables(root)
    errors = struct_errors + ref_errors + table_errors

    warnings = list(struct_warnings) + list(ref_warnings)
    if args.strict:
        warnings += check_orphans(root, referenced)

    print(f"扫描文档：{len(find_docs(root))} 个 · 检出被引用路径：{len(referenced)} 个\n")

    if errors:
        print(f"❌ 错误（{len(errors)}）")
        for e in errors:
            print(f"  - {e}")
    else:
        print("✅ 结构完整、无悬空引用")

    if warnings:
        print(f"\n⚠️  提示（{len(warnings)}）")
        for w in warnings:
            print(f"  - {w}")

    print()
    if errors:
        print(f"结论：未通过（{len(errors)} 个错误需修复）")
        return 1
    print("结论：通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
