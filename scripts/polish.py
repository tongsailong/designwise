#!/usr/bin/env python3
"""
polish.py — 看图打磨用的眼睛：把页面切成一屏一屏的原尺寸截图，顺手量几件能核对的事。

整页长截图缩到一张图里，字和间距都看不清，问题也就看不出来。这个脚本按视口高度逐屏截，
让你像用户滚动时那样一屏一屏看；同时数每一屏有多少图形、多少字、多少空白，
并在项目里记一笔打磨记录。它只量事实，不判断好不好看。

用法：
  python3 scripts/polish.py shot page.html [--viewport 1440x900] [--mobile] [--max 12]
      逐屏截图，存到 <page 同目录>/polish/<文件名>/round-N/，N 自动递增；
      --mobile 加截 390x844；打印每一屏的事实，并在 polish-log.md 里追加这一轮的空白记录
  python3 scripts/polish.py log <目录>
      查这个目录的 polish-log.md：每个页面打磨了几轮、有没有截了图却没写下看到什么的轮次

适配说明：移植自 huashu-design `scripts/polish.py`（MIT，上游作者 alchaincyf）。
渲染采集统一走 `scripts/check-ui.mjs`（Node >= 22 + 本机 Chrome/CDP，不依赖 Python Playwright）；
空白检测与切片用 Pillow。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
CHECK_UI = HERE / "check-ui.mjs"

# 一屏里底色占到这个比例以上，而且没有图形，才提示「接近空屏」：安静留白的设计常有 80% 以上的底色，不该被误报
BLANK_RATIO = 0.93

TILE_JS = r"""
([top, h]) => {
  const vis = (e) => {
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return null;
    const y0 = r.top + window.scrollY, y1 = y0 + r.height;
    if (y1 <= top || y0 >= top + h) return null;
    const cs = getComputedStyle(e);
    if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return null;
    return r;
  };
  let graphics = 0, chars = 0, big = 0;
  for (const e of document.querySelectorAll('img,svg,canvas,video,picture')) {
    const r = vis(e); if (!r) continue;
    if (e.closest('svg') && e.tagName.toLowerCase() !== 'svg') continue;
    if (r.width * r.height >= 48 * 48) graphics++;          // 小于 48px 见方的算图标，不算图形
  }
  for (const e of document.querySelectorAll('body *')) {
    const r = vis(e); if (!r) continue;
    const cs = getComputedStyle(e);
    // 背景里放的是真图（url）时和 <img> 同一个门槛；渐变之类的要够大才算图形
    if (cs.backgroundImage && cs.backgroundImage !== 'none'
        && r.width * r.height >= (cs.backgroundImage.includes('url(') ? 48 * 48 : 200 * 120)) graphics++;
    for (const n of e.childNodes) if (n.nodeType === 3) {
      const t = n.textContent.trim(); if (!t) continue;
      chars += t.length;
      if (parseFloat(cs.fontSize) >= 64) big = Math.max(big, parseFloat(cs.fontSize));
    }
  }
  return { graphics, chars, big };
}
"""

def need_pillow():
    try:
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        print("没装 Pillow，这一步跳过。安装：pip install pillow")
        print("跳过时改用手头的截图办法逐屏截（每屏一张，不要整页缩成一张），照 references/polish-loop.md 的问题自己看。")
        return False


def blank_ratio(img):
    """最多的那个颜色占画面的比例（先缩小并量化，抹掉抗锯齿的噪声）。"""
    small = img.convert("RGB").resize((96, 60))
    q = small.quantize(colors=24)
    counts = sorted(q.getcolors(), reverse=True)
    return counts[0][0] / (96 * 60)


def next_round(base):
    n = 1
    while (base / f"round-{n}").exists():
        n += 1
    return n


def _polish_fields(block):
    """按字段标题切分 V6 打磨记录正文；字段正文只属于该字段，不吞并后续标题。"""
    fields = {"问题": "", "改动": "", "同条件复看": ""}
    current = None
    for raw in block.splitlines():
        line = raw.strip()
        m = re.match(r"^(问题|改动|同条件复看)(?:[（(][^）)]*[）)])?\s*[：:]\s*(.*)$", line)
        if m:
            current = m.group(1)
            rest = m.group(2).strip()
            if rest:
                fields[current] += rest + "\n"
            continue
        if current is not None:
            if re.match(r"^#{1,6}\s", line):
                current = None
                continue
            fields[current] += raw + "\n"
    return fields


def unfilled_rounds(log, page_name):
    """打磨记录里，这个页面哪一轮没写问题或改动（兼容 V5「最伤的三处」与 V6「问题/改动」）。"""
    if not log.exists():
        return []
    out = []
    for block in re.split(r"^## ", log.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        m = re.match(re.escape(page_name) + r" · 第 (\d+) 轮", block)
        if not m:
            continue
        if "最伤的三处" in block:
            seg = block.split("最伤的三处", 1)[-1].split("这一轮改了什么", 1)[0]
            filled = any(re.sub(r"^\d+\.\s*", "", ln).strip() for ln in seg.split("\n") if re.match(r"^\d+\.", ln))
        else:
            fields = _polish_fields(block)
            filled = bool(fields["问题"].strip()) and bool(fields["改动"].strip())
        if not filled:
            out.append(int(m.group(1)))
    return out


def cmd_log(a):
    """收工前查一遍：目录里每个页面的每一轮都写了看到什么吗。"""
    log = Path(a.dir).resolve() / "polish-log.md"
    if not log.exists():
        print(f"✗ {log} 不存在：还没有跑过打磨环（polish.py shot <页面.html>）。")
        return 1
    text = log.read_text(encoding="utf-8")
    pages = sorted(set(re.findall(r"^## (.+?) · 第 \d+ 轮", text, re.MULTILINE)))
    bad = 0
    for pg in pages:
        rounds = len(re.findall(r"^## " + re.escape(pg) + r" · 第 \d+ 轮", text, re.MULTILINE))
        empty = unfilled_rounds(log, pg)
        bad += bool(empty)
        print(f"  {'✗' if empty else '✓'} {pg}：{rounds} 轮" + (f"，第 {'、'.join(map(str, empty))} 轮没写问题/改动" if empty else ""))
    if bad:
        print("\n有空着的轮次：打开那一轮的截图逐张看，把问题、改动和同条件复看结论补上。")
    return 1 if bad else 0


def cmd_shot(a):
    if not need_pillow():
        return 0
    from PIL import Image

    page_path = Path(a.file).resolve()
    if not page_path.exists():
        print(f"找不到文件：{page_path}")
        return 2
    node = shutil.which("node")
    if not node:
        print("找不到 node：逐屏截图依赖 scripts/check-ui.mjs（Node >= 22）")
        return 2
    base = page_path.parent / "polish" / page_path.stem
    rnd = next_round(base)
    out = base / f"round-{rnd}"

    if a.screen:
        tmp = Path(tempfile.mkdtemp(prefix="dw-polish-"))
        audit = tmp / "audit.json"
        shot_png = tmp / "screen.png"
        cmd = [
            node, str(CHECK_UI), "--url", page_path.as_uri(),
            "--width", str(a.viewport[0]), "--height", str(a.viewport[1]),
            "--design-audit", str(audit), "--shot", str(shot_png),
            "--screen", a.screen, "--audit-wait", str(a.wait),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            print("单屏截图超时（90s）")
            return 2
        if proc.returncode != 0 or not audit.exists() or not shot_png.exists():
            detail = (proc.stderr.strip().splitlines() or ["未知错误"])[0]
            print(f"check-ui 失败（退出码 {proc.returncode}）：{detail}")
            return 2
        data = json.loads(audit.read_text(encoding="utf-8"))
        errors = list(data.get("errors") or [])
        scope = data.get("scope") if isinstance(data.get("scope"), dict) else {}
        scope_reason = ""
        count = scope.get("screenCount")
        if (scope.get("mode") != "screen" or scope.get("screenScoped") is not True
                or scope.get("selector") != a.screen
                or scope.get("comparableAsSingleScreen") is not True
                or scope.get("multiScreen") is not False
                or isinstance(count, bool) or not isinstance(count, int) or count != 1
                or scope.get("reason") not in (None, "")
                or data.get("screen") != a.screen):
            scope_reason = scope.get("reason") or f"scope 与 --screen {a.screen} 不一致或不是有效单屏范围"
        if scope_reason:
            print(f"无效单屏范围：{scope_reason}；不写截图与打磨记录。")
            return 2
        try:
            img = Image.open(shot_png)
            img.load()
        except Exception as exc:
            print(f"无效单屏截图：无法解码：{exc}；不写截图与打磨记录。")
            return 2
        rect = scope.get("renderedRect")
        if not isinstance(rect, dict):
            print("无效单屏范围：缺少 renderedRect；不写截图与打磨记录。")
            return 2
        try:
            rw, rh = int(rect.get("w")), int(rect.get("h"))
        except (TypeError, ValueError):
            rw = rh = -1
        if rw <= 0 or rh <= 0 or img.size != (rw, rh):
            print(f"无效单屏截图：实际像素 {img.size} 与 scope.renderedRect {(rw, rh)} 不一致；不写截图与打磨记录。")
            return 2
        if scope.get("viewport") != f"{rw}x{rh}":
            print(f"无效单屏范围：viewport={scope.get('viewport')!r} 与渲染尺寸 {rw}x{rh} 不一致；不写截图与打磨记录。")
            return 2
        out.mkdir(parents=True, exist_ok=True)
        img.save(out / "screen-01.png")
        br = blank_ratio(img)
        lines = [f"单屏 {a.screen} @ {a.viewport[0]}x{a.viewport[1]}：范围={scope.get('mode')} 实际视口={scope.get('viewport')} 可单屏比较={scope.get('comparableAsSingleScreen')}",
                 f"  screen-01.png  底色占 {br:.0%}" + ("  ← 接近空屏" if br >= BLANK_RATIO else "")]
        print(f"第 {rnd} 轮截图：{out}")
        print("\n".join(lines))
        if errors:
            print(f"控制台报错 {len(errors)} 条，先修：")
            for e in errors[:5]:
                print("  " + e[:160])
        log = page_path.parent / "polish-log.md"
        head = "" if log.exists() else "# 打磨记录\n\n每一轮：看原尺寸单屏截图，记录问题 → 改动 → 同条件复看 → 保留或撤销。\n"
        with log.open("a", encoding="utf-8") as f:
            f.write(f"{head}\n## {page_path.name} · 第 {rnd} 轮 · {date.today().isoformat()}\n\n"
                    f"截图：`polish/{page_path.stem}/round-{rnd}/screen-01.png`（--screen {a.screen}）\n\n"
                    + "\n".join("    " + x for x in lines) + "\n\n"
                    "问题（最伤的一处或多处；致命项全列，写到具体屏/元素/状态）：\n\n"
                    "改动（改前→改后；未改保留依据）：\n\n"
                    "同条件复看（同数据/同设备/同状态；保留或撤销）：\n\n")
        print(f"已在 {log} 追加这一轮的记录，把问题、改动与复看结论填上。")
        return 0

    views = [("桌面", a.viewport)]
    if a.mobile:
        views.append(("手机", (390, 844)))

    lines, errors = [], []
    for label, (w, h) in views:
        tmp = Path(tempfile.mkdtemp(prefix="dw-polish-"))
        audit = tmp / "audit.json"
        full_png = tmp / "full.png"
        cmd = [
            node, str(CHECK_UI), "--url", page_path.as_uri(),
            "--width", str(w), "--height", str(h),
            "--design-audit", str(audit), "--shot", str(full_png), "--full",
            "--tile-height", str(h), "--tile-max", str(a.max),
            "--audit-wait", str(a.wait),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            print(f"{label}：逐屏截图超时（90s）")
            return 2
        if proc.returncode != 0 or not audit.exists() or not full_png.exists():
            detail = (proc.stderr.strip().splitlines() or ["未知错误"])[0]
            print(f"{label}：check-ui 失败（退出码 {proc.returncode}）：{detail}")
            return 2
        data = json.loads(audit.read_text(encoding="utf-8"))
        errors += list(data.get("errors") or [])
        total = int((data.get("facts") or {}).get("documentHeight") or h)
        tiles = data.get("tiles") or []
        full = Image.open(full_png)
        # 纵向比例按整页 CSS 高度对齐：内容宽于视口时 full.width 是内容宽而非视口宽，
        # 用 full.width / w 会把纵向坐标放大，裁出全透明/黑屏切片。
        scale = full.height / total if total else full.width / w
        n = max(1, min(a.max, -(-total // h)))
        thin_run = 0
        out.mkdir(parents=True, exist_ok=True)
        lines.append(f"{label} {w}x{h}：全页 {total}px，共 {-(-total // h)} 屏"
                     + (f"（只截前 {n} 屏）" if n < -(-total // h) else ""))
        for i in range(n):
            top = i * h
            box = (0, int(top * scale), full.width, int(min(total, top + h) * scale))
            tile = full.crop(box)
            name = f"{label}-{i + 1:02d}.png"
            tile.save(out / name)
            facts = tiles[i] if i < len(tiles) else {"graphics": 0, "chars": 0, "big": 0}
            br = blank_ratio(tile)
            notes = []
            if br >= BLANK_RATIO and facts["graphics"] == 0:
                notes.append("接近空屏")
            if facts["graphics"] == 0 and not facts["big"]:
                thin_run += 1
                if thin_run >= 2:
                    notes.append(f"连续 {thin_run} 屏只有文字和框，没有图形也没有大字")
            else:
                thin_run = 0
            lines.append(f"  {name}  图形 {facts['graphics']}  文字 {facts['chars']} 字  底色占 {br:.0%}"
                         + (f"  最大字号 {facts['big']:.0f}px" if facts["big"] else "")
                         + ("  ← " + "；".join(notes) if notes else ""))

    print(f"第 {rnd} 轮截图：{out}")
    print("\n".join(lines))
    if errors:
        print(f"控制台报错 {len(errors)} 条，先修：")
        for e in errors[:5]:
            print("  " + e[:160])
    if any("连续" in x for x in lines):
        print("\n有连续几屏只有文字和框：这几屏还没被设计。照 references/steady-track.md 第 3 节写逐屏稿，"
              "给每一屏换一种形式（产品界面＋标注、数据即图像、前后对比、可以玩的演示……），再重做这几屏。")
    print("\n现在逐张打开上面的截图看原图（不要只看这份数字），照 references/polish-loop.md 写下问题与改动，同条件复看后再决定保留或撤销。")

    log = page_path.parent / "polish-log.md"
    unfilled = unfilled_rounds(log, page_path.name)
    if unfilled:
        print(f"\n⚠ {page_path.name} 第 {'、'.join(map(str, unfilled))} 轮的问题/改动还是空的。截了图没写下看到什么，等于没看："
              "先回去打开那一轮的截图，把问题和改动补上。")
    head = "" if log.exists() else "# 打磨记录\n\n每一轮：看原尺寸截图，记录问题 → 改动 → 同条件复看 → 保留或撤销。\n"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"{head}\n## {page_path.name} · 第 {rnd} 轮 · {date.today().isoformat()}\n\n"
                f"截图：`polish/{page_path.stem}/round-{rnd}/`\n\n" + "\n".join("    " + x for x in lines) + "\n\n"
                "问题（最伤的一处或多处；致命项全列，写到具体屏/元素/状态）：\n\n"
                "改动（改前→改后；未改保留依据）：\n\n"
                "同条件复看（同数据/同设备/同状态；保留或撤销）：\n\n")
    print(f"已在 {log} 追加这一轮的记录，把问题、改动与复看结论填上。")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shot")
    s.add_argument("file")
    s.add_argument("--viewport", default="1440x900", type=lambda v: tuple(int(x) for x in v.lower().split("x")))
    s.add_argument("--mobile", action="store_true", help="加截 390x844")
    s.add_argument("--max", type=int, default=12, help="每个视口最多截几屏")
    s.add_argument("--wait", type=int, default=1200, help="载入后等多少毫秒再截（等字体和入场动画）")
    s.add_argument("--screen", help="只截该 CSS 选择器对应的单屏（展示板/多屏必须指定，避免整页切片冒充单屏）")
    g = sub.add_parser("log")
    g.add_argument("dir", help="polish-log.md 所在的目录")
    a = ap.parse_args(argv)
    return {"shot": cmd_shot, "log": cmd_log}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
