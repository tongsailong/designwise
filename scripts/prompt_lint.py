#!/usr/bin/env python3
"""prompt_lint.py — App 方向提示词的机械自检（advisory，不判好坏）

只查「能不能被检查」这一层：
  1. 五件套是否在场：产品与用户、结构骨架、第一眼主角、主动作、信息优先级；
  2. 视觉语言是否落到具体值（颜色/字号/材质/间距），而不是只有形容词；
  3. 边界是否声明（比例尺寸、图内文字、禁止出现的内容）；
  4. 形容词是否悬空（同一行没有任何可测锚点）；
  5. 是否出现互相打架的密度要求（高密度 + 大留白）；
  6. 图标提示词是否写成了场景插画（对象过多）。

**它不判断方向对不对、不判断审美**。缺项只说明"这条要求模型没法照做"，
补不补、怎么补由 ZCode 按 `references/image-generation.md` 决定。

用法：
    python3 scripts/prompt_lint.py --prompt prompts/B-home-v1.md
    python3 scripts/prompt_lint.py --prompt a.md --prompt b.md --json
    python3 scripts/prompt_lint.py --prompt a.md --strict

退出码：0 = 正常输出（含缺项，advisory）；1 = `--strict` 且有缺项/错误级告警；
        2 = 用法或环境错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = "designwise-prompt-lint/v1"

# 五件套 + 视觉语言 + 边界。keyword 任一命中即算在场。
SECTIONS = [
    ("product", "产品与用户", ("产品", "用户", "场景", "人群")),
    ("structure", "结构骨架", ("结构", "骨架", "布局", "版式", "区块", "分栏", "几栏")),
    ("focal", "第一眼主角", ("第一眼", "主角", "视觉锚点", "首屏", "首看")),
    ("action", "主动作", ("主动作", "主按钮", "主行动", "CTA", "唯一个按钮", "开始读", "打卡")),
    ("hierarchy", "信息优先级", ("层级", "优先级", "信息顺序", "阅读顺序")),
    ("visual", "视觉语言", ("色", "字体", "字号", "字重", "材质", "圆角", "间距", "网格", "光")),
]

BOUNDARY_KEYWORDS = ("比例", "尺寸", "1024", "1536", "9:16", "3:4", "图内文字", "不可迁移", "示意")
FORBIDDEN_KEYWORDS = ("不得", "禁止", "不出现", "不要出现", "禁止出现", "不许")

# 形容词只有在同一行找不到锚点时才算悬空。
VAGUE_TERMS = ("高级感", "高级", "现代感", "简约", "科技感", "大气", "精致", "有质感", "氛围感", "极简")
ANCHOR_RE = re.compile(r"(#[0-9a-fA-F]{3,8}|\d+\s*(?:px|dp|sp|pt|%|ms|s|:)\b)")

DENSITY_HIGH = ("高密度", "信息密集", "信息量大", "密集")
WHITESPACE_HIGH = ("大留白", "大量留白", "大面积空白", "大量空白")

ICON_OBJECTS = ("台灯", "书", "杯子", "咖啡", "窗", "月亮", "城市", "沙发", "植物", "猫", "狗", "街道", "建筑")

# 图标不是插画：五件套里的结构/主角/主动作/层级不适用于图标，改用图标专属四件。
ICON_SECTIONS = [
    ("product", "产品与用户", ("产品", "用户", "人群")),
    ("motif", "单一母题", ("母题", "剪影", "轮廓")),
    ("palette", "配色约束", ("色", "#")),
    ("canvas", "画布与安全区", ("画布", "安全区", "正方形", "1024", "108")),
]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def shingles(lines):
    for idx, line in enumerate(lines, start=1):
        yield idx, line


def lint(text: str) -> dict:
    lines = text.splitlines()
    is_icon = "图标" in text or re.search(r"\bicon\b", text, re.IGNORECASE) is not None
    sections = ICON_SECTIONS if is_icon else SECTIONS
    present = []
    missing = []
    for key, label, words in sections:
        hit_lines = [idx for idx, line in shingles(lines) if any(w in line for w in words)]
        row = {"key": key, "label": label, "present": bool(hit_lines), "lines": hit_lines}
        if hit_lines:
            present.append(row)
        else:
            missing.append(row)

    warnings = []

    if not any(w in text for w in BOUNDARY_KEYWORDS):
        warnings.append({
            "code": "boundary-missing",
            "line": None,
            "message": "未声明比例尺寸/图内文字/不可迁移边界；概念图容易被当成规格",
        })
    if not any(w in text for w in FORBIDDEN_KEYWORDS):
        warnings.append({
            "code": "forbidden-missing",
            "line": None,
            "message": "未写「不得出现」的内容；编造数据与伪控件没有防线",
        })

    for idx, line in shingles(lines):
        if not any(term in line for term in VAGUE_TERMS):
            continue
        if ANCHOR_RE.search(line):
            continue
        hits = [term for term in VAGUE_TERMS if term in line]
        warnings.append({
            "code": "vague-adjective",
            "line": idx,
            "message": f"形容词悬空：{'、'.join(hits)}；同一行没有颜色/字号/间距等可测锚点",
        })

    for idx, line in shingles(lines):
        if any(w in line for w in DENSITY_HIGH) and any(w in line for w in WHITESPACE_HIGH):
            warnings.append({
                "code": "conflicting-density",
                "line": idx,
                "message": "同一行同时要求高密度与大留白；模型会二选一或折中",
            })
            break

    if is_icon:
        has_motif = any(w in text for w in ("母题", "剪影", "轮廓"))
        objects = [name for name in ICON_OBJECTS if name in text]
        if not has_motif or len(objects) >= 3:
            warnings.append({
                "code": "icon-not-illustration",
                "line": None,
                "message": "图标提示词缺少单一母题/剪影约束（或写了多个场景对象）：按 references/app-icon.md 写，不要写产品场景",
            })
        if len(objects) >= 3:
            warnings.append({
                "code": "icon-scene-like",
                "line": None,
                "message": f"图标提示词出现 {len(objects)} 个场景对象（{'、'.join(objects)}）；这是插画清单，不是识别符号",
            })

    return {
        "schema": SCHEMA,
        "advisory": True,
        "chars": len(text),
        "sha256": sha256_text(text),
        "sections": present,
        "missing": missing,
        "warnings": warnings,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="App 方向提示词机械自检（advisory）")
    ap.add_argument("--prompt", action="append", required=True, help="提示词文件，可重复")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--out", help="把 JSON 写到文件")
    ap.add_argument("--strict", action="store_true", help="有缺项时退出码 1（供契约测试使用）")
    args = ap.parse_args(argv)

    reports = []
    for raw in args.prompt:
        path = Path(raw)
        if not path.is_file():
            print(f"错误：提示词不存在：{path}", file=sys.stderr)
            return 2
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"错误：无法读取 {path}：{exc}", file=sys.stderr)
            return 2
        report = lint(text)
        report["prompt"] = str(path)
        reports.append(report)

    payload = reports[0] if len(reports) == 1 else {"schema": SCHEMA, "reports": reports}
    if args.out:
        Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.json or args.out:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for report in reports:
            print(f"== {report['prompt']}（{report['chars']} 字）")
            print(f"   在场：{', '.join(r['label'] for r in report['sections']) or '无'}")
            print(f"   缺项：{', '.join(r['label'] for r in report['missing']) or '无'}")
            for warn in report["warnings"]:
                where = f" 第 {warn['line']} 行" if warn["line"] else ""
                print(f"   [{warn['code']}]{where} {warn['message']}")
            print("   提示：本检查只判可执行性，不判方向与审美。")

    if args.strict and any(report["missing"] for report in reports):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
