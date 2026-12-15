#!/usr/bin/env python3
"""把一个设计 HTML 变成断网也能双击打开的单文件。

    python3 scripts/offline.py 设计稿.html              # 写到 设计稿.offline.html
    python3 scripts/offline.py 设计稿.html -o 交付.html
    python3 scripts/offline.py 设计稿.html --inline-local   # 连本地图片也嵌进去，只交一个文件

做四件事：
- React／ReactDOM 换成本 skill 自带的生产版（assets/vendor/），内联进页面；
- <script type="text/babel"> 用 Babel 预编译成普通 JS，去掉 3MB 的 Babel，打开不再现场编译；
- Google Fonts 只嵌这一页用得到的字形切片（页面上的字和源码里写到的字），不整套嵌；
- 其他外链脚本、样式、图片，加载得到就嵌进去。
最后断网重开一次，和原页比一遍截图，差得多就报出来。

适配说明：移植自 huashu-design `scripts/offline.py`（MIT，上游作者 alchaincyf）。
预编译与截图统一走 `scripts/check-ui.mjs`（Node >= 22 + 本机 Chrome/CDP）；不依赖 Python Playwright。
CDN 断连时 React 用本地副本；字体连不上保留外链并提示（会回落系统字）。
"""
import argparse
import base64
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK_UI = HERE / 'check-ui.mjs'
VENDOR = HERE.parent / 'assets' / 'vendor'
LIBS = {
    'react-dom': 'react-dom.production.min.js',
    'react': 'react.production.min.js',
    'babel': 'babel.min.js',
}
SCRIPT_SRC = re.compile(r'<script\b([^>]*)\bsrc=["\']([^"\']+)["\']([^>]*)>\s*</script>', re.I)
BABEL_TAG = re.compile(r'<script\b([^>]*)type=["\']text/babel["\']([^>]*)>(.*?)</script>', re.I | re.S)
LINK_CSS = re.compile(r'<link\b[^>]*\bhref=["\']([^"\']+)["\'][^>]*>', re.I)
UA = 'Mozilla/5.0 (DesignWise offline packer)'


def lib_of(url):
    u = url.lower()
    if not u.startswith('http'):
        return None
    for k in LIBS:
        if re.search(rf'[/@]{re.escape(k)}(?:[@/.-]|$)', u) or (k == 'babel' and 'babel' in u):
            return k
    return None


def js_safe(code):
    return code.replace('</script', '<\\/script')


def data_uri(body, ctype):
    return f'data:{ctype};base64,' + base64.b64encode(body).decode()


def fetch_url(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        ctype = (r.headers.get('Content-Type') or '').split(';')[0].strip() or 'application/octet-stream'
    return body, ctype


def check_ui(args, timeout=90):
    node = shutil.which('node')
    if not node:
        raise RuntimeError('找不到 node（需要 Node >= 22 运行 scripts/check-ui.mjs）')
    proc = subprocess.run([node, str(CHECK_UI)] + args, capture_output=True, text=True, timeout=timeout)
    if proc.returncode not in (0, 1):
        detail = (proc.stderr.strip().splitlines() or ['未知错误'])[0]
        raise RuntimeError(f'check-ui 退出码 {proc.returncode}：{detail}')
    return proc


def compile_babel(code, presets):
    tmp = Path(tempfile.mkdtemp(prefix='dw-offline-babel-'))
    inp, outp = tmp / 'in.json', tmp / 'out.json'
    inp.write_text(__import__('json').dumps({'code': code, 'presets': presets}), encoding='utf-8')
    check_ui(['--babel-compile', str(inp), '--babel-out', str(outp)], timeout=60)
    res = __import__('json').loads(outp.read_text(encoding='utf-8'))
    if not res.get('ok'):
        raise RuntimeError(f'JSX 编译失败：{res.get("err")}')
    return res['code']


def screenshot(file, out_png, wait=800):
    tmp = Path(tempfile.mkdtemp(prefix='dw-offline-shot-'))
    audit = tmp / 'audit.json'
    check_ui([
        '--url', Path(file).resolve().as_uri(), '--width', '1440', '--height', '900',
        '--design-audit', str(audit), '--shot', str(out_png), '--audit-wait', str(wait),
    ])
    data = __import__('json').loads(audit.read_text(encoding='utf-8'))
    return list(data.get('errors') or []), bool((data.get('facts') or {}).get('textTotal'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html')
    ap.add_argument('-o', '--out')
    ap.add_argument('--inline-local', action='store_true', help='本地图片也转成 data URI 嵌进去')
    a = ap.parse_args()
    for k in ('ALL_PROXY', 'all_proxy', 'HTTP_PROXY', 'http_proxy', 'HTTPS_PROXY', 'https_proxy'):
        os.environ.pop(k, None)
    try:
        from PIL import Image, ImageChops, ImageStat
    except ImportError:
        Image = None

    src = Path(a.html).resolve()
    if not src.exists():
        sys.exit(f'找不到文件：{src}')
    out = Path(a.out).resolve() if a.out else src.with_name(src.stem + '.offline.html')
    html = src.read_text(encoding='utf-8')
    got = {}
    warns = []

    # 1. 预编译 text/babel
    blocks = list(BABEL_TAG.finditer(html))
    compiled = []
    try:
        for m in blocks:
            attrs = m.group(1) + m.group(2)
            code = m.group(3)
            s = re.search(r'\bsrc=["\']([^"\']+)["\']', attrs)
            if s:
                p = (src.parent / s.group(1)).resolve()
                code = p.read_text(encoding='utf-8') if p.exists() else ''
            presets = re.search(r'data-presets=["\']([^"\']+)["\']', attrs)
            presets = [x.strip() for x in presets.group(1).split(',')] if presets else ['react']
            compiled.append(compile_babel(code, presets))
    except Exception as e:
        sys.exit(str(e))

    # 2. 抓外链资源（脚本、样式、字体）
    urls = set()
    for m in SCRIPT_SRC.finditer(html):
        u = m.group(2)
        if u.startswith('http') and not lib_of(u):
            urls.add(u)
    for m in LINK_CSS.finditer(html):
        tag, u = m.group(0), m.group(1)
        if u.startswith('http') and re.search(r'rel=["\']?stylesheet', tag, re.I):
            urls.add(u)
    for m in re.finditer(r'(<img\b[^>]*\bsrc=["\'])([^"\']+)', html, flags=re.I):
        u = m.group(2)
        if u.startswith('http'):
            urls.add(u)
    for u in list(urls):
        try:
            got[u] = fetch_url(u)
        except Exception as e:
            warns.append(f'外链没取到，保留原链接：{u[:90]}（{str(e).splitlines()[0][:60]}）')

    # Google Fonts 子集：只嵌页面用到的字
    subset_css = []
    gfams = {}
    for u, (body, ctype) in got.items():
        if 'fonts.googleapis.com' in u:
            for fam in re.findall(r'font-family:\s*["\']?([^;"\']+)', body.decode('utf-8', 'replace')):
                gfams.setdefault(fam.strip(), True)
    if gfams:
        chars = sorted({c for c in (html + ''.join(compiled)) if ord(c) > 32})
        combos = sorted({(fam, wt, st) for fam in gfams for wt, st in (('400', 'normal'), ('700', 'normal'), ('400', 'italic'))})
        ok_subset = True
        for fam, wt, st in combos:
            for i in range(0, len(chars), 400):
                chunk = chars[i:i + 400]
                axis = f'ital,wght@{1 if st == "italic" else 0},{wt}'
                url = f'https://fonts.googleapis.com/css2?family={urllib.parse.quote(fam).replace("%20", "+")}:{axis}&text={urllib.parse.quote("".join(chunk), safe="")}'
                try:
                    css_bytes, _ = fetch_url(url)
                    css = css_bytes.decode('utf-8', 'replace')
                    murl = re.search(r'url\(([^)]+)\)', css)
                    if not murl:
                        continue
                    body, _ = fetch_url(murl.group(1).strip('\'"'))
                    rng = ','.join(f'U+{ord(c):X}' for c in chunk)
                    subset_css.append(
                        f"@font-face{{font-family:'{fam}';font-style:{st};font-weight:{wt};font-display:swap;"
                        f"src:url({data_uri(body, 'font/woff2')}) format('woff2');unicode-range:{rng};}}"
                    )
                except Exception:
                    ok_subset = False
                    break
            if not ok_subset:
                break
        if not ok_subset:
            subset_css = []
            warns.append('字体子集没拿到，改嵌整片（文件会大一些）')

    # 3. 改写 HTML
    lib_used = set()

    def script_sub(m):
        url = m.group(2)
        k = lib_of(url)
        if k == 'babel' and blocks:
            return ''
        if k:
            lib_used.add(k)
            return f'<script>{js_safe((VENDOR / LIBS[k]).read_text(encoding="utf-8"))}</script>'
        if url.startswith('http') and url in got:
            return f'<script>{js_safe(got[url][0].decode("utf-8", "replace"))}</script>'
        if url.startswith('http') and url not in got:
            warns.append(f'外链脚本没取到，保留原链接：{url[:90]}')
        return m.group(0)

    html2 = SCRIPT_SRC.sub(script_sub, html)
    it = iter(compiled)
    html2 = BABEL_TAG.sub(lambda m: f'<script>{js_safe(next(it))}</script>', html2)

    def link_sub(m):
        tag, url = m.group(0), m.group(1)
        if re.search(r'rel=["\']?(preconnect|dns-prefetch)', tag, re.I):
            return ''
        if not url.startswith('http') or not re.search(r'rel=["\']?stylesheet', tag, re.I):
            return tag
        if url not in got:
            warns.append(f'样式没取到，保留外链（断网时回落系统字）：{url[:90]}')
            return tag
        if 'fonts.googleapis.com' in url and subset_css:
            if getattr(link_sub, 'gf', False):
                return ''
            link_sub.gf = True
            return f'<style>{chr(10).join(subset_css)}</style>'
        css = got[url][0].decode('utf-8', 'replace')
        if 'fonts.googleapis.com' in url:
            warns.append('字体 CSS 保留外链（未能安全内联所有字形切片）')
            return tag
        css = re.sub(r'url\(([^)]+)\)', lambda u: f'url({data_uri(*got[u.group(1).strip(chr(39) + chr(34))])})'
                     if u.group(1).strip('\'"') in got else u.group(0), css)
        return f'<style>{css}</style>'

    html2 = LINK_CSS.sub(link_sub, html2)

    def img_sub(m):
        u = m.group(2)
        if u.startswith('http') and u in got:
            return f'{m.group(1)}{data_uri(*got[u])}{m.group(3)}'
        if a.inline_local and not u.startswith(('http', 'data:')):
            p = (src.parent / u).resolve()
            if p.exists():
                ext = p.suffix.lower().lstrip('.')
                ctype = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'svg': 'image/svg+xml'}.get(ext, f'image/{ext}')
                return f'{m.group(1)}{data_uri(p.read_bytes(), ctype)}{m.group(3)}'
        return m.group(0)

    html2 = re.sub(r'(<img\b[^>]*\bsrc=["\'])([^"\']+)(["\'])', img_sub, html2, flags=re.I)
    out.write_text(html2, encoding='utf-8')

    # 4. 断网重开，比一遍
    tmp = Path(tempfile.mkdtemp(prefix='dw-offline-cmp-'))
    shot_a, shot_b = tmp / 'orig.png', tmp / 'offline.png'
    errs_a, _ = screenshot(src, shot_a, 500)
    errs_b, ok = screenshot(out, shot_b, 500)
    diff = None
    if Image is not None and shot_a.exists() and shot_b.exists():
        try:
            ia = Image.open(shot_a).convert('RGB')
            ib = Image.open(shot_b).convert('RGB')
            diff = sum(ImageStat.Stat(ImageChops.difference(ia, ib)).mean) / 3 / 255
        except Exception:
            pass

    kb = out.stat().st_size / 1024
    print(f'离线版 → {out}  （{kb:,.0f} KB，原文件 {src.stat().st_size / 1024:,.0f} KB）')
    if blocks:
        print(f'  JSX 预编译 {len(blocks)} 段，去掉了 Babel')
    if lib_used:
        print(f'  内联：{"、".join(sorted(lib_used))}（本 skill 自带的 18.3.1 生产版）')
    for w in dict.fromkeys(warns):
        print('  ! ' + w)
    for e in errs_b[:3]:
        print('  ✗ 离线打开报错：' + e)
    if not ok:
        print('  ✗ 离线打开后没渲染出内容')
    if diff is not None:
        flag = '✓' if diff < 0.01 else ('!' if diff < 0.04 else '✗')
        print(f'  {flag} 首屏和原页的像素差 {diff:.1%}' + ('' if diff < 0.01 else '，打开两份对比看哪里不一样'))
    if errs_a:
        print(f'  （原页加载时就有 {len(errs_a)} 条报错，例：{errs_a[0]}）')
    return 1 if (errs_b or not ok or (diff is not None and diff >= 0.04)) else 0


if __name__ == '__main__':
    sys.exit(main())
