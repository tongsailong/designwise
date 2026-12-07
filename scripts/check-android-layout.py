#!/usr/bin/env python3
"""check-android-layout.py — Android 布局 XML 的高风险结构事实采集（advisory）

为什么要有它：`design-handoff.md` 能规定「固定高度 + 大字体要留退路」，但实现端仍会在
XML 里写死 48dp 文本行、把 RecyclerView 塞进 ScrollView、或用 px 写字号。这些问题在
HTML 阶段看不出来，到了真机才以裁切/卡顿/不可达暴露。本脚本只做**静态事实采集**，
不判断设计好坏，也不替代真机渲染。

检查项（都会误报，必须结合代码意图判断）：
  fixed-height-text   TextView/Button 等文本控件写死 dp 高度 → 大字体裁切风险
  non-sp-text-size    textSize 不是 sp → 系统字号不生效
  nested-scroll       同轴 ScrollView 内嵌 RecyclerView/ListView 等 → 测量/滚动冲突
  nested-weight       LinearLayout 内权重嵌套 ≥2 层 → 二次测量成本
  scroll-match-height ScrollView 直接子项 match_parent 高度 → 常见测量异常

图像 contentDescription 未纳入：大量图片的描述由代码运行时设置，静态缺失误报过高。

用法：
    python3 scripts/check-android-layout.py app/src/main/res/layout
    python3 scripts/check-android-layout.py --json app/src/main/res/layout
    python3 scripts/check-android-layout.py --strict app/src/main/res/layout   # 有发现即退出 1

退出码：默认 0（advisory）；--strict 时有发现为 1；无发现恒 0。
"""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID = "{http://schemas.android.com/apk/res/android}"
FIXED_DP = re.compile(r"^\d+(\.\d+)?dp$")
TEXT_TAGS = {
    "TextView", "Button", "EditText", "CheckBox", "RadioButton", "Switch",
    "androidx.appcompat.widget.AppCompatTextView",
    "androidx.appcompat.widget.AppCompatButton",
    "androidx.appcompat.widget.AppCompatEditText",
    "com.google.android.material.textfield.TextInputEditText",
}
IMAGE_TAGS = {
    "ImageView", "ImageButton",
    "androidx.appcompat.widget.AppCompatImageView",
    "androidx.appcompat.widget.AppCompatImageButton",
}
SCROLL_TAGS = {
    "ScrollView", "HorizontalScrollView", "NestedScrollView",
    "androidx.core.widget.NestedScrollView",
}
INNER_SCROLL_TAGS = {
    "RecyclerView", "androidx.recyclerview.widget.RecyclerView",
    "ListView", "GridView", "ViewPager", "ViewPager2",
    "androidx.viewpager.widget.ViewPager",
    "androidx.viewpager2.widget.ViewPager2",
}


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def attr(elem, name):
    return elem.get(ANDROID + name)


def identify(elem):
    eid = attr(elem, "id") or ""
    if eid.startswith("@+id/"):
        eid = eid[5:]
    text = attr(elem, "text") or ""
    if text.startswith("@string/"):
        text = text[8:]
    bits = [local_name(elem.tag)]
    if eid:
        bits.append("#" + eid)
    elif text:
        bits.append("text=" + text[:24])
    return " ".join(bits)


def is_vertical_scroll(elem):
    tag = local_name(elem.tag)
    if tag == "HorizontalScrollView":
        return False
    if tag in ("ScrollView", "NestedScrollView"):
        return True
    return True  # RecyclerView 等按默认竖向处理


def is_same_axis_scroll(inner):
    tag = local_name(inner.tag)
    orientation = attr(inner, "orientation")
    if tag in ("HorizontalScrollView",):
        return False
    if orientation in ("horizontal",):
        return False
    return True


def scan_file(path):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [{
            "code": "parse-error",
            "file": str(path),
            "element": "-",
            "message": "XML 解析失败：%s" % exc,
        }]
    findings = []

    def add(code, elem, message):
        findings.append({
            "code": code,
            "file": str(path),
            "element": identify(elem),
            "message": message,
        })

    def walk(elem, scroll_ancestor=None, weight_depth=0):
        tag = local_name(elem.tag)
        height = attr(elem, "layout_height") or ""
        text_size = attr(elem, "textSize") or ""

        if tag in TEXT_TAGS and FIXED_DP.match(height):
            dp = float(height[:-2])
            if 2 < dp < 56:  # <=2dp 多为分隔线；>=56dp 已接近两行高度
                add("fixed-height-text", elem,
                    "文本控件高度写死为 %s；大字体档可能裁切，改用 wrap_content + minHeight" % height)

        if text_size:
            unit = re.sub(r"^[0-9.]+", "", text_size)
            if unit and unit != "sp":
                add("non-sp-text-size", elem,
                    "textSize=%s 不是 sp；系统字号缩放不会生效" % text_size)

        if scroll_ancestor is not None and tag in INNER_SCROLL_TAGS:
            if is_vertical_scroll(scroll_ancestor) and is_same_axis_scroll(elem):
                add("nested-scroll", elem,
                    "同轴滚动嵌套（%s 内嵌 %s）；确认是否有意，否则改单一 RecyclerView"
                    % (local_name(scroll_ancestor.tag), tag))

        next_scroll = elem if tag in SCROLL_TAGS else scroll_ancestor
        next_weight = weight_depth + (1 if attr(elem, "layout_weight") is not None else 0)
        if tag == "LinearLayout" and next_weight >= 2:
            add("nested-weight", elem,
                "LinearLayout 内权重嵌套 ≥2 层；二次测量成本高，优先扁平化或 ConstraintLayout")
            next_weight = 0  # 只报最内层一次，避免每层重复

        for child in list(elem):
            walk(child, next_scroll, next_weight)

    # ElementTree 没有 parent 指针，scroll-match-height 用父级遍历单独判断
    def walk_children(parent, scroll_ancestor=None, weight_depth=0):
        tag = local_name(parent.tag)
        next_scroll = parent if tag in SCROLL_TAGS else scroll_ancestor
        for child in list(parent):
            if tag in SCROLL_TAGS and (attr(child, "layout_height") or "") == "match_parent":
                add("scroll-match-height", child,
                    "滚动容器内子项 match_parent 高度；常见测量/滚动异常，通常应 wrap_content")
            walk_children(child, next_scroll, weight_depth)

    walk(root)
    walk_children(root)
    return findings


def iter_xml(targets):
    for target in targets:
        p = Path(target)
        if p.is_dir():
            for f in sorted(p.rglob("*.xml")):
                if any(part in {"build", ".gradle", ".git"} for part in f.parts):
                    continue
                yield f
        elif p.suffix.lower() == ".xml" and p.is_file():
            yield p


def main():
    ap = argparse.ArgumentParser(
        description="Android 布局 XML 高风险结构事实采集（advisory，不判断设计好坏）")
    ap.add_argument("paths", nargs="+", help="layout XML 文件或目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="有发现时退出 1（默认只提示）")
    args = ap.parse_args()

    findings = []
    for f in iter_xml(args.paths):
        findings.extend(scan_file(f))

    counts = {}
    for item in findings:
        counts[item["code"]] = counts.get(item["code"], 0) + 1

    if args.json:
        print(json.dumps({
            "schema": "designwise-android-layout/v1",
            "files": len(list(iter_xml(args.paths))),
            "counts": counts,
            "findings": findings,
        }, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print("%s: %s [%s] %s" % (item["file"], item["element"], item["code"], item["message"]))
        print("共 %d 项发现（advisory：固定高度/嵌套滚动可能是有意约束，需结合代码意图判断）"
              % len(findings))

    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
