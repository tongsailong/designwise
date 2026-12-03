#!/usr/bin/env python3
"""benchmark_packet.py — 生成匿名 A/B 评审包（盲评，不看版本）

评审最容易被"这是改后版"污染。本脚本把两张图按内容哈希决定左右，产出：
  - packet.md        给评审者：两张匿名图、任务说明、问题清单（不含版本信息）
  - left.png/right.png
  - contact-sheet.png 并排对照
  - mapping.json     隐藏映射（含标签与 sha256），评审结束前不要打开

**不做的事**：不生成评分表、不设权重、不下结论。问题清单沿用
`references/critique-guide.md` 的六维与 `references/visual-diagnosis.md` §5 的盲评问题，
不新建第二套评分体系。

用法：
    python3 scripts/benchmark_packet.py \
        --a baseline/B-home.png --b after/B-home.png \
        --label-a v0 --label-b v1 --brief briefs/benchmark.md \
        --out-dir review/B-home

退出码：0 = 正常输出；2 = 用法或环境错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

SCHEMA = "designwise-benchmark-packet/v1"

QUESTIONS = [
    ("G1 有用", "这一屏替用户完成的任务是什么？两张图分别完成得怎样？"),
    ("G2 好懂", "第一眼先看到什么？主行动是否唯一且明确？信息层级能否复述？"),
    ("G3 舒服", "间距、字号、对比、颜色角色哪里让你停顿或吃力？"),
    ("G4 有意义", "哪张更像这个产品，而不是任意一个同类产品？依据是哪一处形式？"),
    ("结构", "去掉配色后，两张图的骨架是否不同？不同在哪一处（几栏、锚点、信息顺序）？"),
    ("转译", "图里的文字/数字/控件在大字号与小屏下会先坏在哪？"),
    ("缺陷", "各写一条最该修的缺陷：症状 → 根因 → 最小修法。"),
    ("取舍", "如果只能保留一张，保留哪张？说一条你愿意放弃的优点。"),
]

INSTRUCTIONS = """# 匿名 A/B 设计评审

你面前是同一任务、同一模型参数下的两张候选图。**不要猜两张图分别来自哪一版**，
也不要把"更新"当成"更好"。按下面的顺序看：

1. 先只看 3 秒，写下第一眼看到的东西；
2. 再回答八问，每题对两张图分别作答；
3. 最后给一条最该修的缺陷与保留意见。

只描述你在像素上看见的事实与因果关系，不写"高级/大气/有质感"这类无法复核的判断。
"""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def die(msg: str) -> None:
    print(f"错误：{msg}", file=sys.stderr)
    raise SystemExit(2)


def side_by_side(left: Path, right: Path, target: Path, gap: int = 32) -> None:
    with Image.open(left) as a, Image.open(right) as b:
        a = a.convert("RGB")
        b = b.convert("RGB")
        height = max(a.height, b.height)
        aw = round(a.width * height / a.height)
        bw = round(b.width * height / b.height)
        canvas = Image.new("RGB", (aw + gap + bw, height), (255, 255, 255))
        canvas.paste(a.resize((aw, height), Image.LANCZOS), (0, 0))
        canvas.paste(b.resize((bw, height), Image.LANCZOS), (aw + gap, 0))
        canvas.save(target)


def build(a: Path, b: Path, label_a: str, label_b: str, brief: str, out_dir: Path) -> dict:
    for path in (a, b):
        if not path.is_file():
            die(f"图片不存在：{path}")
        try:
            with Image.open(path) as probe:
                probe.verify()
        except Exception as exc:
            die(f"无法解码 {path}：{exc}")

    digest_a, digest_b = sha256_file(a), sha256_file(b)
    if digest_a == digest_b:
        die("两张图内容相同（sha256 一致），无法做 A/B")

    # 顺序由内容哈希决定：同一对图每次得到同样的左右，且与版本先后无关。
    order_key = hashlib.sha256((digest_a + digest_b).encode("ascii")).hexdigest()
    if int(order_key[0], 16) % 2 == 0:
        left, right = (a, label_a), (b, label_b)
    else:
        left, right = (b, label_b), (a, label_a)

    left_out = out_dir / "left.png"
    right_out = out_dir / "right.png"
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(left[0]) as im:
        im.save(left_out)
    with Image.open(right[0]) as im:
        im.save(right_out)
    sheet = out_dir / "contact-sheet.png"
    side_by_side(left_out, right_out, sheet)

    mapping = {
        "schema": SCHEMA,
        "seed": order_key,
        "left": {"label": left[1], "source": str(left[0]), "sha256": sha256_file(left[0])},
        "right": {"label": right[1], "source": str(right[0]), "sha256": sha256_file(right[0])},
        "note": "评审结束前不要打开本文件；它只用于事后把结论映射回版本。",
    }
    (out_dir / "mapping.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [INSTRUCTIONS, ""]
    if brief:
        lines += ["## 任务与产品背景", "", brief.strip(), ""]
    lines += [
        "## 图 1", "", "![图 1](left.png)", "",
        "## 图 2", "", "![图 2](right.png)", "",
        "## 并排对照", "", "![并排](contact-sheet.png)", "",
        "## 问题清单", "",
    ]
    for idx, (title, question) in enumerate(QUESTIONS, start=1):
        lines += [f"{idx}. **{title}**：{question}", ""]
    lines += [
        "## 注意", "",
        "- 本包不含版本信息；`mapping.json` 在评审结论写下之后再打开。",
        "- 不要求给分；要求给事实、因果与可执行的最小修法。",
    ]
    (out_dir / "packet.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return mapping


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="生成匿名 A/B 评审包")
    ap.add_argument("--a", required=True, help="图 A 路径")
    ap.add_argument("--b", required=True, help="图 B 路径")
    ap.add_argument("--label-a", default="A", help="图 A 的隐藏标签（写进 mapping.json）")
    ap.add_argument("--label-b", default="B", help="图 B 的隐藏标签（写进 mapping.json）")
    ap.add_argument("--brief", help="任务背景 Markdown 文件")
    ap.add_argument("--out-dir", required=True, help="评审包输出目录")
    args = ap.parse_args(argv)

    if Image is None:
        die("未安装 Pillow（python3 -m pip install pillow）；无法生成评审包")

    brief = ""
    if args.brief:
        brief_path = Path(args.brief)
        if not brief_path.is_file():
            die(f"背景文件不存在：{brief_path}")
        brief = brief_path.read_text(encoding="utf-8")

    mapping = build(Path(args.a), Path(args.b), args.label_a, args.label_b, brief,
                    Path(args.out_dir))
    print(json.dumps({
        "schema": SCHEMA,
        "out_dir": str(args.out_dir),
        "packet": str(Path(args.out_dir) / "packet.md"),
        "mapping": str(Path(args.out_dir) / "mapping.json"),
        "seed": mapping["seed"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
