#!/usr/bin/env python3
"""
design_lint.py — 只量事实的设计体检，外加「外观指纹」：候选撞没撞、和最近的项目撞没撞。

它不判断好不好看（品味归用户），只回答能核对的问题：
  红灯  图裂了、字小到读不了、对比度不够、控制台报错——交付前必须修
  黄灯  模板装饰：全大写小标签、「A · B · C」、尾巴箭头、只给一个词换色……顺手出现的小动作，改掉几乎没有代价
  提示  外观家族：暖纸衬线、深底单点缀、细线报纸、卡片套件。家族本身不是问题，好设计常常就在里面；
        只有三版落进同一家族、或和外观账本里最近的项目撞了，才需要换
  指纹  底色、主色板、字体、版式骨架——给 compare 和 ledger 用

用法：
  python3 scripts/design_lint.py check a.html [b.html …] [--min-body 14] [--viewport 1440x900] [--json]
  python3 scripts/design_lint.py compare cand-a.html cand-b.html --screen ".screen"   候选是不是换皮
  python3 scripts/design_lint.py ledger [--last 8]                           最近交付过的样子
  python3 scripts/design_lint.py ledger add final.html --project 名字 [--note "…"]
  python3 scripts/design_lint.py ledger check dir-1.html dir-2.html …        新方向和最近的项目撞没撞

外观账本存在 ~/.designwise/ledger.jsonl（DESIGNWISE_HOME 可改），只在本机，不随 skill 分发。
渲染与采集统一走 scripts/check-ui.mjs（Node >= 22 + 本机 Chrome/CDP，不依赖 Python Playwright）；色板/骨架计算用 Pillow。

移植自 huashu-design `scripts/design_lint.py`（MIT，上游作者 alchaincyf），适配为 DesignWise 单通道浏览器与统一账本。
"""

import argparse
import glob
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

# 2026 年 AI 生成页面的聚类特征。出处：Anthropic 官方 frontend-design skill（2026）
# https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md
CREAM = (0xF4, 0xF1, 0xEA)
CLAY = (0xD9, 0x77, 0x57)

HERE = Path(__file__).resolve().parent
CHECK_UI = HERE / "check-ui.mjs"



# ---------- 颜色 ----------

def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklab(rgb):
    r, g, b = (_lin(x) for x in rgb[:3])
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def dist(a, b):
    return math.dist(oklab(a), oklab(b))


def lch(rgb):
    L, a, b = oklab(rgb)
    return L, math.hypot(a, b), (math.degrees(math.atan2(b, a)) + 360) % 360


def hexs(rgb):
    return '#%02X%02X%02X' % tuple(int(x) for x in rgb[:3])


def bg_class(rgb):
    L, C, H = lch(rgb)
    if L > 0.9:
        if C < 0.003:
            return '浅·中性白'
        return '浅·暖纸' if 40 <= H <= 110 else '浅·有色'
    if L < 0.28:
        return '深·近黑' if C < 0.03 else '深·有色'
    if L < 0.42 and C > 0.025:   # 墨绿、藏蓝、酒红这类深底：比近黑亮一点、彩度不高，但一眼是深色有色
        return '深·有色'
    return '中明度·有色' if C > 0.04 else '中明度·灰'


def palette(png_bytes, n=6):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert('RGB')
    im.thumbnail((240, 240))
    q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    return [{'hex': hexs(pal[i * 3:i * 3 + 3]), 'rgb': pal[i * 3:i * 3 + 3], 'share': round(c / total, 3)} for c, i in counts]


def layout_vector(png_bytes, w=32, h=20):
    """版式骨架：去掉颜色、只留明暗结构，再标准化——换皮不换骨的两版会高度相关。"""
    from PIL import Image, ImageFilter
    im = Image.open(io.BytesIO(png_bytes)).convert('L').filter(ImageFilter.FIND_EDGES).resize((w, h), Image.BILINEAR)
    v = list(im.tobytes())
    mu = sum(v) / len(v)
    sd = math.sqrt(sum((x - mu) ** 2 for x in v) / len(v)) or 1
    return [round((x - mu) / sd, 3) for x in v]


def corr(a, b):
    return sum(x * y for x, y in zip(a, b)) / len(a)


def palette_distance(p, q):
    """两套色板的平均最近距离（按面积加权，对称）。<0.06 基本是同一套色。"""
    def one(x, y):
        return sum(c['share'] * min(dist(c['rgb'], d['rgb']) for d in y) for c in x) / (sum(c['share'] for c in x) or 1)
    return round((one(p, q) + one(q, p)) / 2, 3)


# ---------- 采集 ----------

def expand(paths):
    """自己展开通配符：PowerShell 和加了引号的参数不会替你展开。"""
    out = []
    for p in paths:
        hits = sorted(glob.glob(p)) if any(c in p for c in '*?[') else [p]
        out += hits or [p]
    return out


def _audit_once(path, viewport, min_body, min_label, full=False, extra=(), screen=None):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("找不到 node（需要 Node >= 22 运行 scripts/check-ui.mjs）")
    if not CHECK_UI.is_file():
        raise RuntimeError(f"找不到 {CHECK_UI}")
    tmp = Path(tempfile.mkdtemp(prefix="dw-lint-"))
    audit = tmp / "audit.json"
    shot = tmp / "shot.png"
    cmd = [
        node, str(CHECK_UI), "--url", Path(path).resolve().as_uri(),
        "--width", str(viewport[0]), "--height", str(viewport[1]),
        "--font-min", str(int(max(12, min_body))),
        "--audit-min-body", str(min_body), "--audit-min-label", str(min_label),
        "--design-audit", str(audit), "--shot", str(shot),
        "--audit-wait", "800",
    ]
    if full:
        cmd.append("--full")
    if screen:
        cmd += ["--screen", screen]
    cmd += list(extra)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("check-ui 采集超时（60s）") from exc
    if proc.returncode != 0 or not audit.exists():
        detail = (proc.stderr.strip().splitlines() or ["未知错误"])[0]
        raise RuntimeError(f"check-ui 退出码 {proc.returncode}：{detail}")
    data = json.loads(audit.read_text(encoding="utf-8"))
    return data, shot


def _stitch_panels(full_shot, rects, out_path):
    from PIL import Image
    with Image.open(full_shot) as im:
        im = im.convert("RGB")
        crops = []
        for r in rects[:3]:
            box = (max(0, round(r["x"])), max(0, round(r["y"])),
                   min(im.width, round(r["x"] + r["w"])), min(im.height, round(r["y"] + r["h"])))
            if box[2] > box[0] and box[3] > box[1]:
                crops.append(im.crop(box))
        if not crops:
            crops = [im]
        h = min(c.height for c in crops)
        crops = [c.resize((max(1, round(c.width * h / c.height)), h)) for c in crops]
        board = Image.new("RGB", (sum(c.width for c in crops), h))
        x = 0
        for c in crops:
            board.paste(c, (x, 0))
            x += c.width
        board.save(out_path, "PNG")


def collect(paths, viewport=(1440, 900), min_body=14, min_label=12, screen=None):
    results = []
    for path in expand(paths):
        p = Path(path).resolve()
        try:
            data, shot = _audit_once(p, viewport, min_body, min_label, screen=screen)
            facts = data.get("facts") or {}
            top_scope = data.get("scope")
            nested_scope = facts.get("scope")
            if isinstance(top_scope, dict) and isinstance(nested_scope, dict) and top_scope != nested_scope:
                raise RuntimeError("采集结果 scope 来源冲突（顶层与 facts.scope 不一致）")
            facts["scope"] = top_scope or nested_scope or {
                "mode": "unknown",
                "screenScoped": False,
                "comparableAsSingleScreen": False,
                "reason": "采集结果缺少 scope 事实",
            }
            errors = list(data.get("errors") or [])
            scope = facts.get("scope") if isinstance(facts.get("scope"), dict) else {}
            # 单屏范围禁止使用全局 App Store 拼板裁切，避免外部页面内容混入单屏像素
            if not screen and scope.get("mode") == "document" and facts.get("panels") and facts.get("panelRects"):
                full_data, full_shot = _audit_once(p, viewport, min_body, min_label, full=True, screen=screen)
                stitched = Path(tempfile.mkdtemp(prefix="dw-lint-panels-")) / "panels.png"
                _stitch_panels(full_shot, facts["panelRects"], stitched)
                shot_bytes = stitched.read_bytes()
            else:
                shot_bytes = shot.read_bytes()
            facts["palette"] = palette(shot_bytes)
            if facts["palette"] and facts["palette"][0]["share"] > 0.97:
                errors.append("截图几乎只有一种颜色：页面可能还没渲染出来，色板比较不作数，先打开页面确认")
                facts["blank"] = True
            facts["layout"] = layout_vector(shot_bytes)
        except Exception as e:
            facts = {"fatal": str(e).split("\n")[0][:200]}
            errors = []
        facts["errors"] = errors
        facts["path"] = str(p)
        results.append(facts)
    return results


def fingerprint(f):
    """一句人话描述这版的样子，加上能比较的数值。"""
    bg = f['bg'] if f['bg'] and f['bg'][3] > 0.5 else f['palette'][0]['rgb']
    accents = [c for c in f['palette'] if lch(c['rgb'])[1] > 0.06 and c['share'] > 0.004][:2]
    serif = '衬线标题' if f['headlineSerif'] else '无衬线标题'
    desc = f'{bg_class(bg)}底 {hexs(bg)}，{serif}（{f["display"] or "?"}），正文 {f["body"] or "?"}'
    if accents:
        desc += '，主色 ' + '/'.join(c['hex'] for c in accents)
    return {'bg': hexs(bg), 'bg_class': bg_class(bg), 'display': f['display'], 'body': f['body'],
            'serif': f['headlineSerif'], 'palette': f['palette'], 'layout': f['layout'], 'desc': desc}


def judge(f):
    red, yellow = [], []
    if f.get('fatal'):
        return [f'打不开：{f["fatal"]}'], []
    if not f['textTotal']:
        yellow.append('页面上没有可检测的文字（全是图/画布？）——以下结论只基于截图色板')
    if f['broken']:
        red.append(f'图裂了 {len(f["broken"])} 张：{f["broken"][:3]}')
    if f['errors']:
        red.append(f'控制台报错 {len(f["errors"])} 条：{f["errors"][:2]}')
    if f['bodySmall']:
        red.append(f'正文字号低于下限 {len(f["bodySmall"])} 处，如 {f["bodySmall"][:2]}')
    if len(f['small']) >= 3:
        red.append(f'低于标签下限的文字 {len(f["small"])} 处，如 {[(s["text"], s["px"]) for s in f["small"][:3]]}')
    if f['relImgs']:
        yellow.append(f'相对路径图片 {len(f["relImgs"])} 张（{f["relImgs"][:2]}）：要双击打开的单文件交付，挪个目录就全裂，改成 base64 内嵌')
    if f['lowContrast']:
        red.append(f'对比度不够 {len(f["lowContrast"])} 处，如 {f["lowContrast"][:3]}')

    chrome = []
    if len(f['eyebrows']) >= 3:
        chrome.append(f'全大写拉字距小标签 {len(f["eyebrows"])} 个（{f["eyebrows"][:3]}）')
    if f['dots'] >= 2:
        chrome.append(f'「A · B · C」中点连接 {f["dots"]} 处')
    if f['emDashLabels']:
        chrome.append(f'「WORD — 片段」标签 {f["emDashLabels"]} 处')
    if f['arrows'] >= 2:
        chrome.append(f'链接/按钮尾巴加「→」{f["arrows"]} 处')
    if f['monoSmall'] >= 4:
        chrome.append(f'等宽小字标签 {f["monoSmall"]} 处')
    if chrome:
        yellow.append('模板装饰：' + '；'.join(chrome))
    if f['accentWord']:
        yellow.append(f'标题里只给一个词换色/斜体 {len(f["accentWord"])} 处（{f["accentWord"][:2]}）')
    if len(f['numbered']) >= 3:
        yellow.append(f'01/02/03 编号 {len(f["numbered"])} 个——内容真是序列吗？')
    row = device_row(f.get('devices') or [])
    if row:
        yellow.append(f'展示板：{row} 台一样大的手机排成一排——像一张表格，不像海报。换主次（主屏放大、其余错落）、'
                      '流程串联或局部特写，见 references/app-prototype.md「展示板」，起步可用 assets/showboard.jsx；各候选的构图也要有机制差异')
    if f['display'] and f['display'].lower() in ('inter', 'roboto', 'arial', 'helvetica', 'system-ui', '-apple-system'):
        yellow.append(f'标题字体是 {f["display"]}（UI 小字体当 display）')
    return red, yellow


def device_row(devs):
    """四台以上一样大、顶边齐平的手机：返回台数，否则 0。"""
    if len(devs) < 4:
        return 0
    ws = sorted(d['w'] for d in devs)
    med = ws[len(ws) // 2]
    same = [d for d in devs if abs(d['w'] - med) <= med * 0.04]
    rows = {}
    for d in same:
        k = next((y for y in rows if abs(y - d['y']) <= 24), d['y'])
        rows.setdefault(k, []).append(d)
    best = max((len(v) for v in rows.values()), default=0)
    return best if best >= 4 and best >= len(devs) * 0.6 else 0


def families(f):
    """这一版落在哪个常见外观家族里。只是描述，不是毛病：用来比三版、比账本。"""
    if f.get('fatal') or not f.get('palette'):
        return []
    out = []
    bg = f['bg'] if f['bg'] and f['bg'][3] > 0.5 else f['palette'][0]['rgb']
    cream = bg_class(bg) == '浅·暖纸'   # 必须是暖色相：浅冷灰（如 #DFEBE5）数值上也离奶油色很近，但不是这一类
    clay = any(dist(c['rgb'], CLAY) < 0.07 for c in f['palette']) or \
        any(dist([int(x) for x in k.split(',')], CLAY) < 0.07 for k in f['textColors'])
    if cream and (clay or f['headlineSerif']):
        parts = ['暖奶油底'] + (['赤陶/陶土色点缀'] if clay else []) + (['衬线大标题'] if f['headlineSerif'] else [])
        out.append('暖纸衬线·' + '＋'.join(parts) + '（也是 Claude 自己的配色）')
    L, C, _ = lch(bg)
    vivid = [c for c in f['palette'] if lch(c['rgb'])[1] > 0.15]
    if L < 0.2 and len(vivid) == 1:
        out.append(f'深底单点缀·近黑底＋单一亮色点缀（{vivid[0]["hex"]}）')
    if f['hairlines'] >= 8 and f['radiusTotal'] and f['radiusZero'] / f['radiusTotal'] > 0.9:
        out.append(f'细线报纸·1px 细线 {f["hairlines"]} 处、零圆角')
    if f['cardKit'] >= 4:
        out.append(f'卡片套件·同一圆角＋同一阴影重复 {f["cardKit"]} 次')
    return out


# ---------- 外观账本 ----------

def _image_facts(path):
    from PIL import Image
    p = Path(path)
    raw = p.read_bytes()
    bg_pal = palette(raw)
    bg = bg_pal[0]["rgb"] if bg_pal else [255, 255, 255]
    return {
        "path": str(p.resolve()), "kind": "image", "errors": [],
        "bg": [*bg, 1], "palette": bg_pal, "layout": layout_vector(raw),
        "display": "(image)", "body": "", "headlineSerif": False,
        "scope": {
            "mode": "image", "selector": None, "screenScoped": True,
            "multiScreen": False, "screenCount": 1,
            "comparableAsSingleScreen": True, "reason": None,
        },
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def collect_any(paths, viewport=(1440, 900), min_body=14, min_label=12, screen=None):
    out = []
    for path in expand(paths):
        suffix = Path(path).suffix.lower()
        if suffix in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            try:
                out.append(_image_facts(path))
            except Exception as e:
                out.append({"fatal": str(e), "path": str(Path(path).resolve())})
        else:
            out += collect([path], viewport, min_body, min_label, screen=screen)
    return out


def ledger_file():
    return Path(os.environ.get('DESIGNWISE_HOME') or Path.home() / '.designwise') / 'ledger.jsonl'


def ledger_read(last=None):
    f = ledger_file()
    rows = [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()] if f.exists() else []
    return rows[-last:] if last else rows


def ledger_summary(rows):
    if not rows:
        return f'外观账本是空的（{ledger_file()}）。交付后用 ledger add 记一笔，下次才能主动避开。'
    lines = [f'最近 {len(rows)} 个交付的样子（新项目主动避开反复出现的那几样）：']
    for r in rows:
        lines.append(f'  {r["date"]} {r["project"]}：{r["desc"]}' + (f'　// {r["note"]}' if r.get('note') else ''))
    n = len(rows)
    tally = {}
    for r in rows:
        for k in (r['bg_class'] + '底', '衬线标题' if r.get('serif') else '无衬线标题', '字体 ' + (r.get('display') or '?')):
            tally[k] = tally.get(k, 0) + 1
    rep = [f'{k} {v}/{n}' for k, v in sorted(tally.items(), key=lambda x: -x[1]) if v >= max(2, n * 0.5)]
    if rep:
        lines.append('反复出现：' + '、'.join(rep) + '——这次至少有一个方向别再落在这里')
    return '\n'.join(lines)


def accents_differ(p, q):
    """整体色板接近，常常只是因为两版都被大面积浅底（或 App 展示板＋黑机身）占满。
    这时再看有彩度的那几块：一边有成片彩色、另一边没有，或两边的彩色本身差得远，就不是同一套色。"""
    def acc(x):
        return [c for c in x if lch(c['rgb'])[1] > 0.04 and c['share'] >= 0.02]
    ap, aq = acc(p), acc(q)
    sp, sq = sum(c['share'] for c in ap), sum(c['share'] for c in aq)
    if bool(ap) != bool(aq):
        return max(sp, sq) >= 0.08
    return bool(ap) and palette_distance(ap, aq) >= 0.08


def similar(a, b, brand=False, ignore_layout=False):
    """返回两版撞在哪里（空表示没撞）。brand=颜色字体受品牌约束，只比骨架；ignore_layout 仅为兼容旧 CLI 保留，不再跳过骨架比较：忽略布局不能证明方向结构不同。"""
    hits = []
    if a.get('blank') or b.get('blank'):
        return ['有一版截图是空白，没法比（先确认页面能渲染出来）'], 1.0, 0.0
    pd = palette_distance(a['palette'], b['palette'])
    lc = corr(a['layout'], b['layout'])
    if pd < 0.06 and not brand and not accents_differ(a['palette'], b['palette']):
        hits.append(f'色板几乎相同（距离 {pd}）')
    if lc > 0.55:
        hits.append(f'版式骨架高度相似（相关 {lc:.2f}）')
    def hue(fp):
        h = fp.get('bg') or ''
        return lch(tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)))[2] if len(h) == 7 else None
    ha, hb = hue(a), hue(b)
    # 「有色」是个大类：红底和黄底都在里面。有色底要色相也接近（40° 内）才算同一种底
    far_hue = '有色' in (a['bg_class'] or '') and ha is not None and hb is not None and min(abs(ha - hb), 360 - abs(ha - hb)) > 40
    if not brand and not far_hue and a['bg_class'] == b['bg_class'] and a['serif'] == b['serif'] and (a['display'] or '').lower() == (b['display'] or '').lower():
        hits.append(f'同一底色类＋同一标题字体（{a["bg_class"]}、{a["display"]}）')
    return hits, pd, lc


# ---------- 命令 ----------

def _scope_comparable(f, screen=None):
    """只有明确、完整且与本次 --screen 一致的单屏范围才可比较；缺失/矛盾一律不可比较。"""
    scope = f.get("scope")
    if not isinstance(scope, dict) or not scope:
        return False, "缺少 scope 事实"
    mode = scope.get("mode")
    if mode not in ("screen", "document", "image"):
        return False, f"未知 scope.mode={mode!r}"
    if scope.get("comparableAsSingleScreen") is not True:
        return False, scope.get("reason") or "comparableAsSingleScreen 不为 true"
    if scope.get("multiScreen") is not False:
        return False, scope.get("reason") or "scope.multiScreen 必须明确为 false"
    reason = scope.get("reason")
    if reason not in (None, ""):
        return False, f"scope 声明可比较但仍有失败原因：{reason}"
    if "screenCount" not in scope or isinstance(scope.get("screenCount"), bool):
        return False, "scope 缺少 screenCount"
    try:
        count = int(scope.get("screenCount"))
    except (TypeError, ValueError):
        return False, f"scope.screenCount={scope.get('screenCount')!r} 不是整数"
    if mode == "screen":
        if scope.get("screenScoped") is not True:
            return False, "scope.mode=screen 但 screenScoped 不为 true"
        selector = scope.get("selector")
        if not isinstance(selector, str) or not selector.strip():
            return False, "scope.mode=screen 缺少 selector"
        if screen is not None and selector != screen:
            return False, f"scope.selector={selector!r} 与 --screen {screen!r} 不一致"
        if count != 1:
            return False, f"scope.screenCount={scope.get('screenCount')!r} 不是 1"
        return True, ""
    if mode == "document":
        if scope.get("screenScoped") is not False:
            return False, "scope.mode=document 但 screenScoped 不为 false"
        if screen is not None:
            return False, "传入 --screen 但采集结果是 document 范围"
        if count not in (0, 1):
            return False, f"文档范围 screenCount={scope.get('screenCount')!r}，不是可单屏比较的文档"
        return True, ""
    if screen is not None:
        return False, "传入 --screen 但对象是单张图片，非单屏选择器范围"
    if scope.get("screenScoped") is not True or count != 1:
        return False, "image 范围声明矛盾"
    return True, ""


def cmd_check(a):
    res = collect(a.files, a.viewport, a.min_body, a.min_label, screen=getattr(a, 'screen', None))
    worst = 0
    out = []
    for f in res:
        red, yellow = judge(f)
        fp = fingerprint(f) if not f.get('fatal') else {'desc': '（打不开）'}
        worst = max(worst, 1 if red else 0)
        out.append({'path': f['path'], 'red': red, 'yellow': yellow, 'families': families(f), 'look': fp['desc'], 'scope': f.get('scope')})
        if not a.json:
            print(f'\n■ {f["path"]}\n  样子：{fp["desc"]}')
            for r in red:
                print(f'  🔴 {r}')
            for y in yellow:
                print(f'  🟡 {y}')
            for i in families(f):
                print(f'  ℹ️  外观家族 {i}')
            if not red and not yellow:
                print('  ✓ 没有红灯，也没有模板装饰')
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif any(o['yellow'] for o in out):
        print('\n🟡 模板装饰是顺手的小动作：brief 要这样就照做，否则删掉那个结构（比如整行小标签），换个符号躲过检测不算改。'
              '\nℹ️  外观家族不用改，它只在 compare / ledger check 里有意义。')
    return worst


def cmd_compare(a):
    res = collect(a.files, a.viewport, a.min_body, a.min_label, screen=getattr(a, 'screen', None))
    failed = [f for f in res if f.get('fatal')]
    if failed:
        for f in failed:
            print(f'打不开，无法完成比较：{f["path"]}：{f["fatal"]}')
        return 2
    screen = getattr(a, 'screen', None)
    incomparable = []
    for f in res:
        ok, reason = _scope_comparable(f, screen)
        if not ok:
            incomparable.append((f, reason))
    if incomparable:
        for f, reason in incomparable:
            print(f'不可作单屏比较：{f["path"]}（{reason}；请用 --screen <selector> 指定唯一独立单屏，或对每屏独立渲染）')
        return 2
    if getattr(a, 'ignore_layout', False):
        print('注意：--ignore-layout 已弃用；骨架比较不会被跳过（方向机制差异不能靠忽略布局来证明）。')
    fps = [fingerprint(f) for f in res]
    names = [Path(f['path']).name for f in res]
    print('方向外观（单屏范围）：')
    for n, fp in zip(names, fps):
        print(f'  {n}：{fp["desc"]}')
    bad = 0
    for i in range(len(fps)):
        for j in range(i + 1, len(fps)):
            hits, pd, lc = similar(fps[i], fps[j], a.brand, False)
            print(f'  {names[i]} ↔ {names[j]}：色板距离 {pd}，骨架相关 {lc:.2f}' + (f' → 对比信号：{"；".join(hits)}' if hits else ''))
            bad += bool(hits)
    if len(fps) >= 2 and len({fp['bg_class'] for fp in fps}) == 1 and not a.brand:
        print(f'  🟡 各版底色是同一类（{fps[0]["bg_class"]}）——小心只是同一种气质的变体')
        bad += 1
    fams = [{x.split('·')[0] for x in families(f)} for f in res]
    shared = set.intersection(*fams) if len(fams) >= 2 else set()
    if shared and not a.brand:
        print(f'  🟡 各版落在同一个外观家族（{"、".join(sorted(shared))}）——留一版在里面没关系，多版都在就是一种气质的变体')
        bad += 1
    if not bad:
        print('  ℹ️ 对比信号未触发（只说明色板/骨架事实，不代表任务关系/信息架构/交互机制真的不同；仍按方向卡与同条件证据判断）')
    else:
        print('  ⚠️ 对比信号触发：核对是否换皮；颜色受品牌/深色约束时看骨架，骨架也不足以证明方向机制不同——回方向卡核对任务关系/信息架构/交互机制（不是换颜色）')
    return 1 if bad else 0


def cmd_ledger(a):
    if a.action == 'add':
        if not a.files or not a.project:
            print('用法：design_lint.py ledger add final.html --project 名字 [--note "…"]', file=sys.stderr)
            return 2
        f = collect_any(a.files[:1], a.viewport, a.min_body, a.min_label)[0]
        if f.get('fatal'):
            print(f'打不开，没记账：{f["fatal"]}', file=sys.stderr)
            return 2
        fp = fingerprint(f)
        p = Path(a.files[0]).resolve().parent
        if p.name == 'design-demos':
            p = p.parent
        row = {'date': date.today().isoformat(), 'project': a.project, 'project_dir': str(p), 'file': f['path'],
               'kind': f.get('kind', 'html'), 'sha256': f.get('sha256') or hashlib.sha256(Path(f['path']).read_bytes()).hexdigest(),
               'note': a.note or '', **{k: fp[k] for k in ('desc', 'bg', 'bg_class', 'display', 'body', 'serif', 'palette', 'layout')}}
        ledger_file().parent.mkdir(parents=True, exist_ok=True)
        with ledger_file().open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')
        print(f'已记账 → {ledger_file()}\n  {a.project}：{fp["desc"]}')
        return 0
    rows = ledger_read(a.last)
    if a.action == 'check':
        if not rows:
            print(ledger_summary(rows))
            return 0
        collected = collect_any(a.files, a.viewport, a.min_body, a.min_label)
        failed = [f for f in collected if f.get('fatal')]
        if failed:
            for f in failed:
                print(f'打不开，无法完成查账：{f["path"]}：{f["fatal"]}')
            return 2
        res = collected
        if not res:
            print('没有可比较的文件', file=sys.stderr)
            return 2
        bad = 0
        for f in res:
            fp = fingerprint(f)
            clash = [(r, similar(fp, r)[0]) for r in rows]
            clash = [(r, h) for r, h in clash if h]
            print(f'■ {Path(f["path"]).name}：{fp["desc"]}')
            for r, h in clash:
                print(f'  🟡 和 {r["date"]} {r["project"]} 撞了：{"；".join(h)}')
            bad += bool(clash)
        if bad == len(res):
            print('→ 所有方向都和最近的项目撞了：至少让一个方向彻底离开最近反复出现的样子')
        return 0
    print(ledger_summary(rows))
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):   # Windows 控制台默认不是 UTF-8，别让一个 emoji 把体检打崩
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    p = argparse.ArgumentParser(description='只量事实的设计体检 + 外观指纹')
    sub = p.add_subparsers(dest='cmd', required=True)

    def common(sp):
        sp.add_argument('--viewport', default='1440x900', type=lambda s: tuple(int(x) for x in s.lower().split('x')))
        sp.add_argument('--min-body', type=float, default=14, help='正文最小字号；deck 24；手机上看的 1080 宽长图 36')
        sp.add_argument('--min-label', type=float, default=12, help='标签注释最小字号；deck 16；手机上看的 1080 宽长图 28')
        sp.add_argument('--brand', action='store_true', help='compare：颜色字体受品牌约束，只比骨架')
        sp.add_argument('--ignore-layout', action='store_true', help='已弃用（兼容旧命令）：骨架始终参与比较，忽略布局不能证明方向机制不同')
        sp.add_argument('--screen', help='只检查/比较该 CSS 选择器对应的单屏元素（展示板必须指定）')
        sp.add_argument('--json', action='store_true')
    c = sub.add_parser('check')
    c.add_argument('files', nargs='+')
    common(c)
    c = sub.add_parser('compare')
    c.add_argument('files', nargs='+')
    common(c)
    c = sub.add_parser('ledger')
    c.add_argument('action', nargs='?', choices=['list', 'add', 'check'], default='list')
    c.add_argument('files', nargs='*')
    c.add_argument('--project')
    c.add_argument('--note')
    c.add_argument('--last', type=int, default=8)
    common(c)
    a = p.parse_args(argv)
    return {'check': cmd_check, 'compare': cmd_compare, 'ledger': cmd_ledger}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
