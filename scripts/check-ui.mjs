#!/usr/bin/env node
/**
 * check-ui.mjs — 页面级 UI 验收采集（无第三方依赖）
 *
 * 只做客观采集：触控尺寸、叶子文本字号、横向溢出、控制台错误、图片完整性、
 * 文字/背景计算对比度、外观指纹。不做视觉判断，也不替代 SG1 方向选择与 SG2 原型门。
 *
 * 用法：
 *   node scripts/check-ui.mjs --url file:///path/index.html --tap 48          # 正文档：默认 --font-min 14
 *   node scripts/check-ui.mjs --url file:///path/index.html --font-min 12     # 标签档复核（不得低于 12）
 *   node scripts/check-ui.mjs --url ... --font-ignore .device-status-bar      # 非产品文本单独排除并留痕
 *   node scripts/check-ui.mjs --url "file:///...?fs=13" --url "file:///...?fs=15" --tap 48
 *   node scripts/check-ui.mjs --url file:///path/index.html --shot /tmp/ref.png [--full]
 *   node scripts/check-ui.mjs --url file:///path/index.html \
 *     --click "#tab-profile" --expect "#profile-panel" --click "#tab-home" --expect "#home-panel"
 *   node scripts/check-ui.mjs --url "file:///...?fs=13" --reach "#primary-cta"  # 滚动可达 + 无遮挡
 *   node scripts/check-ui.mjs --url file:///path/index.html --structure        # 只报结构事实，不改退出码
 *   node scripts/check-ui.mjs --url file:///path/index.html --record /tmp/frames
 *   node scripts/check-ui.mjs --url file:///path/index.html --ledger-add 项目名 [--ledger-check 10]
 *   node scripts/check-ui.mjs --ledger 20            # 只查账本，不做页面检查
 *
 * `--click` 用真实指针事件（Input.dispatchMouseEvent）点元素中心。`--expect` 断言**点击造成了可观察的状态变化**：
 * 目标由不可见变可见，或文本 / aria 与 data-* 状态 / URL 发生变化；点击前后状态一致即失败
 * （目标本来就可见且什么都没变，只能证明"元素在"，不能证明"点击生效"）。确需只断言存在时显式加
 * `--allow-static-expect`，该选择会写进 JSON。未捕获异常与控制台 error 照常计入红灯。
 * `--reach` 对指定控件做可达性断言：滚动到 center 后必须完整进入视口，且中心点没被固定栏/弹层遮挡
 * （elementFromPoint 命中自身或子节点）。用于固定底栏遮住操作、最大字号下主操作落在首屏之外这类
 * 横向溢出查不到的缺陷；按目标选择器显式启用，不默认对所有元素跑去重。
 * `--record` 用 CDP screencast 落连续帧（jpg），供动效首/中/末帧评审；不依赖 Playwright。
 * `--structure` 输出可确定的结构事实（card-like 容器、全宽实心按钮、胶囊、重复动作文案、
 * 首屏图片面积占比、圆角/阴影档位、固定底栏、最大字号），用于定位网页模板化结构；
 * **只给事实，不判定设计好坏，也不改退出码**。
 *
 * 红灯（进 pass / 退出码 1，客观事实）：触控/字号/溢出/控制台错误/图片加载失败/正文对比度不足/
 * 交互断言失败/可达性失败。黄灯（只提示，不改退出码）：相对路径引图、对比度无法自动判定（渐变或图片背景）、
 * 外观与历史交付同族、连续帧为空。账本只记录本机设计产物指纹，不是记忆系统；写不进去只报黄灯。
 *
 * 退出码：0 全部通过；1 有阻塞项；2 环境/用法错误（含 --shot 截图失败）。
 * 依赖：本机 Chrome/Chromium（可用 --chrome 或 CHROME 指定）+ Node >= 22（原生 WebSocket）。
 */
import { spawn } from 'node:child_process';
import {
  mkdtempSync, rmSync, existsSync, readdirSync, mkdirSync, chmodSync,
  writeFileSync, appendFileSync, readFileSync,
} from 'node:fs';
import { tmpdir, homedir } from 'node:os';
import path from 'node:path';

const args = process.argv.slice(2);
const urls = [];
let tap = 48;
let tapWidth = null;
let fontMin = 14;
const fontIgnore = [];
let width = 460;
let height = 960;
let settle = 300;
let chromePath = process.env.CHROME || '';
let timeout = 30000;
let shotPath = '';
let fullPage = false;
let recordDir = '';
const interactions = [];
const reachSelectors = [];
let allowStaticExpect = false;
let ledgerAdd = '';
let ledgerQuery = false;
let ledgerCheck = false;
let ledgerWindow = 10;
let structureFlag = false;

for (let i = 0; i < args.length; i += 1) {
  const a = args[i];
  const next = () => {
    if (i + 1 >= args.length) fail(`缺少 ${a} 的值`);
    return args[++i];
  };
  if (a === '--url') urls.push(next());
  else if (a === '--tap') tap = Number(next());
  else if (a === '--tap-width') tapWidth = Number(next());
  else if (a === '--font-min') fontMin = Number(next());
  else if (a === '--font-ignore') fontIgnore.push(next());
  else if (a === '--width') width = Number(next());
  else if (a === '--height') height = Number(next());
  else if (a === '--settle') settle = Number(next());
  else if (a === '--timeout') timeout = Number(next());
  else if (a === '--chrome') chromePath = next();
  else if (a === '--shot') shotPath = path.resolve(next());
  else if (a === '--full') fullPage = true;
  else if (a === '--click') interactions.push({ click: next(), expect: null });
  else if (a === '--expect') {
    const last = interactions[interactions.length - 1];
    if (!last || last.expect !== null) fail('--expect 必须紧跟一个 --click（先点击，再断言结果可见）');
    last.expect = next();
  } else if (a === '--allow-static-expect') allowStaticExpect = true;
  else if (a === '--structure') structureFlag = true;
  else if (a === '--reach') reachSelectors.push(next());
  else if (a === '--record') recordDir = path.resolve(next());
  else if (a === '--ledger-add') ledgerAdd = next();
  else if (a === '--ledger') {
    ledgerQuery = true;
    if (/^\d+$/.test(args[i + 1] || '')) ledgerWindow = Number(args[++i]);
  } else if (a === '--ledger-check') {
    ledgerCheck = true;
    if (/^\d+$/.test(args[i + 1] || '')) ledgerWindow = Number(args[++i]);
  } else if (a === '--help' || a === '-h') usage(0);
  else fail(`未知参数：${a}`);
}

if (!urls.length && !ledgerQuery) usage(2);
if (!Number.isFinite(tap) || tap <= 0) fail('--tap 必须是正数');
if (tapWidth === null) tapWidth = tap;
if (!Number.isFinite(tapWidth) || tapWidth < 0) fail('--tap-width 必须是 >= 0 的数');
if (!Number.isFinite(fontMin) || fontMin < 12) {
  fail('--font-min 不得低于 12（低于 12 一律不合格）。设备状态栏/外框等非产品文本请用 '
    + '--font-ignore <选择器> 单独排除，不要下调全局阈值；正文档用默认 14，标签档才显式传 12');
}
if (shotPath && urls.length !== 1) fail('--shot 只支持单个 --url（多页请逐个调用）');
if (recordDir && urls.length !== 1) fail('--record 只支持单个 --url（多页请逐个调用）');
if (fullPage && !shotPath) fail('--full 只与 --shot 一起使用');
if (!Number.isFinite(ledgerWindow) || ledgerWindow <= 0) fail('账本窗口必须是正整数');
if (typeof WebSocket === 'undefined') fail('需要 Node >= 22（原生 WebSocket）');

function usage(code) {
  process.stderr.write(
    'Usage: node scripts/check-ui.mjs --url <url> [--url <url>...] [--tap 48] [--tap-width 48] '
    + '[--font-min 14] [--font-ignore <selector>]... [--width 460] [--height 960] '
    + '[--settle 300] [--chrome <path>]\n'
    + '       [--shot <png> [--full]] [--click <selector> [--expect <selector>]]... [--reach <selector>]... [--record <dir>]\n'
    + '       [--structure]（只输出卡片/按钮/胶囊/重复动作/首屏图片占比/固定栏等结构事实，不改退出码）\n'
    + '       [--allow-static-expect]（--expect 默认要求可观察状态变化）\n'
    + '       [--ledger-add <项目名>] [--ledger-check [N]] [--ledger [N]]\n',
  );
  process.exit(code);
}

function fail(message) {
  process.stderr.write(`check-ui: ${message}\n`);
  process.exit(2);
}

function findChrome() {
  if (chromePath) {
    if (!existsSync(chromePath)) fail(`找不到 Chrome：${chromePath}`);
    return chromePath;
  }
  const candidates = [
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/snap/bin/chromium',
  ];
  for (const p of candidates) if (existsSync(p)) return p;
  // Playwright 浏览器缓存：取版本号最大的 chrome
  const cache = path.join(homedir(), '.cache', 'ms-playwright');
  if (existsSync(cache)) {
    const dirs = readdirSync(cache)
      .filter((d) => d.startsWith('chromium-'))
      .sort((a, b) => Number(b.split('-')[1]) - Number(a.split('-')[1]));
    for (const d of dirs) {
      for (const rel of ['chrome-linux64/chrome', 'chrome-linux/chrome']) {
        const p = path.join(cache, d, rel);
        if (existsSync(p)) return p;
      }
    }
  }
  fail('找不到 Chrome/Chromium；用 --chrome 或 CHROME 指定');
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function evalValue(cdp, expression) {
  const res = await cdp.send('Runtime.evaluate', {
    expression,
    returnByValue: true,
    awaitPromise: false,
  });
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text || '页面求值失败');
  return res.result ? res.result.value : null;
}

const clickExpression = (selector) => `(() => {
  const el = document.querySelector(${JSON.stringify(selector)});
  if (!el) return { ok: false, error: '找不到点击目标' };
  el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0
      || r.width <= 0 || r.height <= 0) {
    return { ok: false, error: '点击目标不可见' };
  }
  return { ok: true, x: r.left + r.width / 2, y: r.top + r.height / 2 };
})()`;

// 点击前后各探一次：可见性、文本、aria/data 状态、URL——用于证明"点击生效"而不是"元素在"
const probeExpression = (selector) => `(() => {
  const el = document.querySelector(${JSON.stringify(selector)});
  if (!el) return { exists: false, visible: false, text: '', state: '', url: location.href };
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  const visible = cs.display !== 'none' && cs.visibility !== 'hidden'
    && Number(cs.opacity) !== 0 && r.width > 0 && r.height > 0;
  const attrs = ['aria-selected', 'aria-expanded', 'aria-pressed', 'aria-hidden', 'hidden', 'open',
                 'data-state', 'data-active', 'disabled'];
  const state = attrs.map((name) => name + '=' + (el.getAttribute ? el.getAttribute(name) : null))
    .concat(['propValue=' + (typeof el.value === 'string' ? el.value : '')]).join('|');
  const text = String(el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 500);
  return { exists: true, visible, text, state, url: location.href };
})()`;

// --reach：滚动到目标后，目标必须完整进入视口、且中心点没有被固定栏/弹层等遮挡。
// 用于固定底栏遮住操作、最大字号下关键控件落在首屏之外这类 check-ui 原先查不到的缺陷。
const reachExpression = (selector) => `(() => {
  const el = document.querySelector(${JSON.stringify(selector)});
  if (!el) return { exists: false, ok: false, error: '找不到可达性目标' };
  el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  const r = el.getBoundingClientRect();
  const vw = window.innerWidth, vh = window.innerHeight;
  const inViewport = r.width > 0 && r.height > 0
    && r.left >= -1 && r.top >= -1 && r.right <= vw + 1 && r.bottom <= vh + 1;
  if (!inViewport) {
    return { exists: true, ok: false, error: '滚动后目标仍未完整进入视口',
             rect: { left: r.left, top: r.top, right: r.right, bottom: r.bottom } };
  }
  const cs = getComputedStyle(el);
  if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) {
    return { exists: true, ok: false, error: '目标不可见' };
  }
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const hit = document.elementFromPoint(x, y);
  // 只接受「命中自己或自己的子节点」：命中祖先说明这一层根本没接到指针（如 pointer-events: none），
  // 用户点不到；命中旁支说明被遮挡。
  const covered = !(hit && (hit === el || el.contains(hit)));
  if (covered) {
    const name = hit ? (hit.id ? '#' + hit.id : (hit.className || hit.tagName)) : null;
    return { exists: true, ok: false, error: '目标中心被其他元素遮挡', covering: name };
  }
  return { exists: true, ok: true, change: 'reachable' };
})()`;

async function httpJson(port, pathname, method = 'GET') {
  const res = await fetch(`http://127.0.0.1:${port}${pathname}`, { method });
  if (!res.ok) throw new Error(`${method} ${pathname} -> ${res.status}`);
  const text = await res.text();
  return text ? JSON.parse(text) : {};
}

class Cdp {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.listeners = new Map();
  }

  async open() {
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || 'CDP error'));
        else resolve(msg.result);
        return;
      }
      if (msg.method && this.listeners.has(msg.method)) {
        for (const fn of this.listeners.get(msg.method)) fn(msg.params);
      }
    });
  }

  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  on(method, fn) {
    if (!this.listeners.has(method)) this.listeners.set(method, new Set());
    this.listeners.get(method).add(fn);
  }

  close() {
    try {
      this.ws.close();
    } catch {
      /* ignore */
    }
  }
}

const EVALUATE = `(() => {
  const isVisible = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const label = (el) => {
    const text = (el.innerText || el.getAttribute('aria-label') || el.value || '')
      .replace(/\\s+/g, ' ').trim();
    return text.slice(0, 40) || el.tagName.toLowerCase();
  };
  const selector = 'button, a, input, textarea, select, summary, [role="button"], [onclick]';
  const tapFailures = [];
  const seen = new Set();
  for (const el of document.querySelectorAll(selector)) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const inline = cs.display.startsWith('inline');
    const rec = {
      tag: el.tagName.toLowerCase(),
      label: label(el),
      width: Math.round(r.width),
      height: Math.round(r.height),
      display: cs.display,
    };
    const key = JSON.stringify(rec);
    if (seen.has(key)) continue;
    seen.add(key);
    // WCAG 2.5.8 例外：正文段内的行内链接不按块级触控目标判定
    const inlineTextLink = inline && el.tagName === 'A';
    const minW = inline ? 0 : TAP_WIDTH;
    if (!inlineTextLink && (r.height + 0.5 < TAP || r.width + 0.5 < minW)) tapFailures.push(rec);
  }
  const fontFailures = [];
  // 非产品文本（设备状态栏/外框等）用选择器单独排除，并回传命中项，避免「悄悄下调全局阈值」
  const ignoreSelectors = FONT_IGNORE;
  const fontIgnored = [];
  const ignoredRoots = [];
  for (const sel of ignoreSelectors) {
    let nodes = [];
    try {
      nodes = Array.from(document.querySelectorAll(sel));
    } catch {
      nodes = [];
    }
    for (const n of nodes) {
      ignoredRoots.push(n);
      fontIgnored.push({ selector: sel, tag: n.tagName.toLowerCase(), label: label(n) });
    }
  }
  const isIgnored = (el) => ignoredRoots.some((root) => root === el || root.contains(el));
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seenFont = new Set();
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const text = (node.nodeValue || '').trim();
    if (!text) continue;
    const el = node.parentElement;
    if (!el || !isVisible(el)) continue;
    if (isIgnored(el)) continue;
    const cs = getComputedStyle(el);
    const size = parseFloat(cs.fontSize);
    if (!Number.isFinite(size) || size + 0.01 >= FONT_MIN) continue;
    const rec = {
      tag: el.tagName.toLowerCase(),
      label: text.replace(/\\s+/g, ' ').slice(0, 40),
      fontSize: Math.round(size * 10) / 10,
    };
    const key = JSON.stringify(rec);
    if (seenFont.has(key)) continue;
    seenFont.add(key);
    fontFailures.push(rec);
  }
  // ---- 图片完整性 + 相对路径引图 ----
  const images = [];
  const relativeRefs = [];
  const isRelativeRef = (u) => !!u && !/^(data:|https?:|file:|blob:|about:|#)/i.test(u);
  for (const el of document.querySelectorAll('img')) {
    const src = el.currentSrc || el.src || '';
    const ir = el.getBoundingClientRect();
    const loaded = !!(el.complete && el.naturalWidth > 0);
    images.push({
      src: src.slice(0, 200),
      alt: (el.alt || '').slice(0, 80),
      loaded,
      lazy: (el.getAttribute('loading') || '').toLowerCase() === 'lazy',
      natural: (el.naturalWidth || 0) + 'x' + (el.naturalHeight || 0),
      rendered: Math.round(ir.width) + 'x' + Math.round(ir.height),
      visible: isVisible(el),
    });
    const raw = el.getAttribute('src') || '';
    if (isRelativeRef(raw)) relativeRefs.push(raw.slice(0, 160));
  }
  const styleUrl = /url\\((['"]?)([^'")]+)\\1\\)/g;
  for (const el of (document.body ? document.body.querySelectorAll('[style*="url("]') : [])) {
    const raw = el.getAttribute('style') || '';
    styleUrl.lastIndex = 0;
    let m;
    while ((m = styleUrl.exec(raw))) {
      const u = m[2].trim();
      if (isRelativeRef(u)) relativeRefs.push(u.slice(0, 160));
    }
  }

  // ---- CSS 颜色归一化 + WCAG 对比度 ----
  const cv = document.createElement('canvas');
  cv.width = 1;
  cv.height = 1;
  const cctx = cv.getContext('2d', { willReadFrequently: true });
  const colorCache = new Map();
  const parseCss = (css) => {
    if (!css) return null;
    if (colorCache.has(css)) return colorCache.get(css);
    cctx.clearRect(0, 0, 1, 1);
    cctx.fillStyle = '#010203';
    cctx.fillStyle = css;
    let out = null;
    const invalid = cctx.fillStyle === '#010203' && css.toLowerCase().indexOf('010203') < 0;
    if (!invalid) {
      cctx.fillRect(0, 0, 1, 1);
      const d = cctx.getImageData(0, 0, 1, 1).data;
      out = [d[0], d[1], d[2], Math.round((d[3] / 255) * 1000) / 1000];
    }
    colorCache.set(css, out);
    return out;
  };
  const hexOf = (c) => '#' + c.slice(0, 3)
    .map((v) => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
  const composite = (top, bottom) => {
    const a = top[3] + bottom[3] * (1 - top[3]);
    if (a <= 0) return [0, 0, 0, 0];
    const rgb = [0, 1, 2].map((i) => Math.round((top[i] * top[3] + bottom[i] * bottom[3] * (1 - top[3])) / a));
    return [rgb[0], rgb[1], rgb[2], Math.round(a * 1000) / 1000];
  };
  const WHITE = [255, 255, 255, 1];
  const flatten = (c) => (c[3] >= 1 ? [c[0], c[1], c[2]] : composite(c, WHITE).slice(0, 3));
  const luminance = (rgb) => {
    const lin = (v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
  };
  const contrastRatio = (fg, bg) => {
    const a = luminance(fg);
    const b = luminance(bg);
    const hi = Math.max(a, b);
    const lo = Math.min(a, b);
    return (hi + 0.05) / (lo + 0.05);
  };
  const resolveBg = (el) => {
    const layers = [];
    let node = el;
    while (node && node.nodeType === 1) {
      const cs = getComputedStyle(node);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') {
        return { unknown: '背景含渐变/图片', at: node.tagName.toLowerCase() };
      }
      const c = parseCss(cs.backgroundColor);
      if (c && c[3] > 0) {
        layers.push(c);
        if (c[3] >= 1) break;
      }
      node = node.parentElement;
    }
    if (!layers.length) return { color: [255, 255, 255] };
    let out = layers[0];
    for (let i = 1; i < layers.length; i += 1) out = composite(out, layers[i]);
    return { color: flatten(out) };
  };

  // ---- 文本对比度 + 字体 + 首屏信息密度 ----
  const contrastFailures = [];
  const contrastUnknown = [];
  const seenContrast = new Set();
  const famChars = new Map();
  let displayFamily = 'unknown';
  let displaySize = 0;
  let firstViewTextNodes = 0;
  const walker2 = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker2.nextNode()) {
    const node = walker2.currentNode;
    const text = (node.nodeValue || '').trim();
    if (!text) continue;
    const el = node.parentElement;
    if (!el || !isVisible(el)) continue;
    if (el.closest('svg')) continue;
    const cs = getComputedStyle(el);
    const size = parseFloat(cs.fontSize);
    if (!Number.isFinite(size) || size < 0.5) continue;
    const rect = el.getBoundingClientRect();
    if (rect.top < window.innerHeight && rect.bottom > 0) firstViewTextNodes += 1;
    const fam = (cs.fontFamily || '').split(',')[0].replace(/["']/g, '').trim() || 'unknown';
    famChars.set(fam, (famChars.get(fam) || 0) + text.replace(/\\s+/g, '').length);
    if (size > displaySize) {
      displaySize = size;
      displayFamily = fam;
    }
    const fg = parseCss(cs.color);
    if (!fg) continue;
    const bg = resolveBg(el);
    const shown = text.replace(/\\s+/g, ' ').slice(0, 40);
    if (bg.unknown) {
      const ukey = 'u|' + fam + '|' + shown;
      if (!seenContrast.has(ukey) && contrastUnknown.length < 20) {
        contrastUnknown.push({ tag: el.tagName.toLowerCase(), label: shown, reason: bg.unknown });
      }
      seenContrast.add(ukey);
      continue;
    }
    const fgRgb = fg[3] >= 1
      ? [fg[0], fg[1], fg[2]]
      : composite(fg, [bg.color[0], bg.color[1], bg.color[2], 1]).slice(0, 3);
    const weight = Number(cs.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 600);
    const required = large ? 3 : 4.5;
    const ratio = Math.round(contrastRatio(fgRgb, bg.color) * 100) / 100;
    if (ratio + 0.005 >= required) continue;
    const fkey = 'f|' + hexOf(fg) + '|' + hexOf(bg.color) + '|' + Math.round(size);
    if (seenContrast.has(fkey) || contrastFailures.length >= 50) continue;
    seenContrast.add(fkey);
    contrastFailures.push({
      tag: el.tagName.toLowerCase(),
      label: shown,
      fontSize: Math.round(size * 10) / 10,
      large,
      color: hexOf(fg),
      background: hexOf(bg.color),
      ratio,
      required,
    });
  }

  // ---- 外观指纹（只记录，不做审美判断）----
  const colorHits = new Map();
  const bump = (c) => {
    const key = hexOf(c);
    colorHits.set(key, (colorHits.get(key) || 0) + 1);
  };
  const vw = document.documentElement.clientWidth || window.innerWidth;
  const vh = window.innerHeight;
  let sections = 0;
  let cards = 0;
  let columns = 1;
  const all = document.body ? document.body.querySelectorAll('*') : [];
  for (let i = 0; i < all.length && i < 5000; i += 1) {
    const el = all[i];
    const tag = el.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'NOSCRIPT') continue;
    if (!isVisible(el)) continue;
    const cs = getComputedStyle(el);
    const bgc = parseCss(cs.backgroundColor);
    const rect = el.getBoundingClientRect();
    if (bgc && bgc[3] >= 0.5) bump(bgc);
    if (tag !== 'BODY' && tag !== 'HTML') {
      if (rect.height >= vh * 0.5 && rect.width >= vw * 0.5) sections += 1;
      const radius = parseFloat(cs.borderTopLeftRadius) || 0;
      const kids = el.children.length;
      if (radius >= 4 && bgc && bgc[3] >= 0.5 && kids >= 2 && kids <= 12
          && rect.width >= vw * 0.25 && rect.height >= 40 && rect.height <= vh * 0.9) cards += 1;
    }
    if (cs.display.indexOf('grid') === 0) {
      const tracks = (cs.gridTemplateColumns || '').trim();
      if (tracks && tracks !== 'none') {
        let depth = 0;
        let count = 0;
        let inTok = false;
        for (const ch of tracks) {
          if (ch === '(') depth += 1;
          else if (ch === ')') depth -= 1;
          else if (/\\s/.test(ch) && depth === 0) {
            if (inTok) {
              count += 1;
              inTok = false;
            }
            continue;
          }
          inTok = true;
        }
        if (inTok) count += 1;
        if (count > columns) columns = count;
      }
    }
  }
  const palette = Array.from(colorHits.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([color, count]) => ({ color, count }));
  let bodyFamily = 'unknown';
  let bodyCount = 0;
  for (const [fam, chars] of famChars) {
    if (chars > bodyCount) {
      bodyCount = chars;
      bodyFamily = fam;
    }
  }
  // ---- 结构事实（--structure；只报可确定属性，不判决设计好坏）----
  let structure = null;
  if (STRUCTURE) {
    const cardLike = [];
    const radiusCounts = new Map();
    const shadowCounts = new Map();
    const filledButtons = [];
    let pills = 0;
    const pillSamples = [];
    const actionLabels = new Map();
    const fixedBars = [];
    let foldImageArea = 0;
    let maxFontSize = 0;
    const rectInFold = (r) => Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0))
      * Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0));
    for (const el of all) {
      if (!isVisible(el)) continue;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      const radius = parseFloat(cs.borderTopLeftRadius) || 0;
      const bgc = parseCss(cs.backgroundColor);
      const hasBg = !!(bgc && bgc[3] >= 0.5);
      const tag = el.tagName.toLowerCase();
      const role = (el.getAttribute('role') || '').toLowerCase();
      const txt = label(el);
      if (radius > 0) {
        const key = Math.round(radius) + 'px';
        radiusCounts.set(key, (radiusCounts.get(key) || 0) + 1);
      }
      const shadow = (cs.boxShadow || '').trim();
      if (shadow && shadow !== 'none') {
        shadowCounts.set(shadow, (shadowCounts.get(shadow) || 0) + 1);
      }
      const interactive = tag === 'button' || tag === 'a' || role === 'button';
      if (interactive) {
        const key = txt.replace(/\\s+/g, '');
        actionLabels.set(key, (actionLabels.get(key) || 0) + 1);
        if ((tag === 'button' || role === 'button') && r.width >= vw * 0.8 && hasBg) {
          filledButtons.push({ label: txt, width: Math.round(r.width) });
        }
      }
      if (radius >= Math.max(12, r.height / 2 - 1) && r.height >= 20 && r.height <= 56
          && r.width > r.height) {
        pills += 1;
        if (pillSamples.length < 5) pillSamples.push(txt);
      }
      if (hasBg && radius >= 4 && el.children.length >= 2 && el.children.length <= 12
          && r.width >= vw * 0.25 && r.height >= 40 && r.height <= vh * 0.9
          && tag !== 'body' && tag !== 'html') {
        cardLike.push({
          label: txt.slice(0, 24), width: Math.round(r.width),
          height: Math.round(r.height), radius: Math.round(radius),
        });
      }
      if ((cs.position === 'fixed' || cs.position === 'sticky') && r.width >= vw * 0.6
          && r.height <= 160 && Math.abs(r.bottom - vh) <= 12) {
        fixedBars.push({ label: txt.slice(0, 24), top: Math.round(r.top), height: Math.round(r.height) });
      }
      if (tag === 'img' && el.complete && el.naturalWidth > 0) foldImageArea += rectInFold(r);
      const fs = parseFloat(cs.fontSize);
      if (Number.isFinite(fs) && fs > maxFontSize && (el.innerText || '').trim()) maxFontSize = fs;
    }
    const top = (m, n) => Array.from(m.entries()).sort((a, b) => b[1] - a[1])
      .slice(0, n).map(([value, count]) => ({ value, count }));
    structure = {
      cards: cardLike.length,
      cardSamples: cardLike.slice(0, 6),
      fullWidthFilledButtons: filledButtons.slice(0, 8),
      pills,
      pillSamples,
      duplicateActions: Array.from(actionLabels.entries())
        .filter(([text, count]) => count >= 2 && text.length >= 2 && text.length <= 12)
        .map(([text, count]) => ({ label: text, count }))
        .slice(0, 10),
      foldImageRatio: Math.round((foldImageArea / (vw * vh)) * 1000) / 1000,
      radii: top(radiusCounts, 8),
      shadows: top(shadowCounts, 6).map((s) => ({ value: s.value.slice(0, 60), count: s.count })),
      fixedBars,
      maxFontSize: Math.round(maxFontSize * 10) / 10,
      viewport: vw + 'x' + vh,
    };
  }
  const pageBg = document.body ? resolveBg(document.body) : { color: [255, 255, 255] };

  const de = document.documentElement;
  const b = document.body;
  // 只有可见且非 lazy 的图片才计入红灯；隐藏/懒加载图可能只是尚未进入视口
  const brokenImages = images.filter((i) => !i.loaded && i.visible && !i.lazy);
  const unloadedSkipped = images.filter((i) => !i.loaded && (!i.visible || i.lazy));
  const uniqueRel = Array.from(new Set(relativeRefs));
  const pageWarnings = [];
  if (uniqueRel.length) {
    pageWarnings.push({
      code: 'relative-asset',
      message: uniqueRel.length + ' 处相对路径引图/资源；交付为单个 HTML（或只看这份 html）时会 404，改用 data: URI 或确认整目录一起交付',
      refs: uniqueRel.slice(0, 5),
    });
  }
  if (unloadedSkipped.length) {
    pageWarnings.push({
      code: 'image-unloaded-nonblocking',
      message: unloadedSkipped.length + ' 张图片未加载，但属于隐藏或 loading="lazy" 项，未计入红灯；如交付前仍未加载，人工确认是否缺图',
      refs: unloadedSkipped.slice(0, 5).map((i) => i.src || i.alt || '(no src)'),
    });
  }
  if (contrastUnknown.length) {
    pageWarnings.push({
      code: 'contrast-unknown',
      message: contrastUnknown.length + ' 处文字压在渐变/图片背景上，对比度无法自动判定，需人工或 DevTools 复核',
    });
  }
  return {
    title: document.title,
    tapFailures,
    fontFailures,
    fontIgnored,
    images,
    brokenImages,
    contrastFailures,
    contrastUnknown,
    fingerprint: {
      bg: pageBg.unknown ? 'unknown' : hexOf(pageBg.color),
      palette,
      fonts: { display: displayFamily, body: bodyFamily },
      skeleton: { sections, cards, columns, firstViewTextNodes },
      viewport: vw + 'x' + vh,
    },
    warnings: pageWarnings,
    ...(structure ? { structure } : {}),
    overflow: {
      document: de.scrollWidth - de.clientWidth,
      body: b ? b.scrollWidth - b.clientWidth : 0,
      clientWidth: de.clientWidth,
      scrollWidth: de.scrollWidth,
    },
    counts: {
      interactive: document.querySelectorAll(selector).length,
    },
  };
})()`;

async function checkUrl(chrome, url) {
  const profile = mkdtempSync(path.join(tmpdir(), 'dw-check-ui-'));
  const port = 9300 + Math.floor(Math.random() * 500);
  const proc = spawn(chrome, [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-scrollbars',
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    `--window-size=${width},${height}`,
    'about:blank',
  ], { stdio: 'ignore' });

  const cleanup = () => {
    try {
      proc.kill('SIGKILL');
    } catch {
      /* ignore */
    }
    try {
      rmSync(profile, { recursive: true, force: true });
    } catch {
      /* ignore */
    }
  };

  try {
    const deadline = Date.now() + timeout;
    let ready = false;
    while (Date.now() < deadline) {
      try {
        await httpJson(port, '/json/version');
        ready = true;
        break;
      } catch {
        await sleep(120);
      }
    }
    if (!ready) throw new Error('Chrome 调试端口未就绪');

    const target = await httpJson(port, '/json/new?about:blank', 'PUT');
    const cdp = new Cdp(target.webSocketDebuggerUrl);
    await cdp.open();

    const consoleErrors = [];
    const exceptions = [];
    cdp.on('Runtime.consoleAPICalled', (p) => {
      if (p.type === 'error') {
        consoleErrors.push((p.args || []).map((a) => a.value || a.description || '').join(' ').slice(0, 300));
      }
    });
    cdp.on('Runtime.exceptionThrown', (p) => {
      exceptions.push((p.exceptionDetails && p.exceptionDetails.text) || 'uncaught exception');
    });

    await cdp.send('Runtime.enable');
    await cdp.send('Page.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: false,
    });
    let loaded = false;
    cdp.on('Page.loadEventFired', () => {
      loaded = true;
    });

    let record = null;
    if (recordDir) {
      mkdirSync(recordDir, { recursive: true });
      record = { dir: recordDir, frames: [], capped: false };
      cdp.on('Page.screencastFrame', (p) => {
        if (Array.isArray(record.frames) && record.frames.length < 240) {
          const stamp = Math.round(((p.metadata && p.metadata.timestamp) || Date.now() / 1000) * 1000);
          const file = path.join(
            recordDir,
            `frame-${String(record.frames.length + 1).padStart(4, '0')}-${stamp}.jpg`,
          );
          try {
            writeFileSync(file, Buffer.from(p.data, 'base64'));
            record.frames.push(file);
          } catch (err) {
            record.error = String(err && err.message ? err.message : err);
          }
        } else {
          record.capped = true;
        }
        cdp.send('Page.screencastFrameAck', { sessionId: p.sessionId }).catch(() => {});
      });
      await cdp.send('Page.startScreencast', {
        format: 'jpeg',
        quality: 75,
        maxWidth: width,
        maxHeight: height,
        everyNthFrame: 1,
      });
    }

    const nav = await cdp.send('Page.navigate', { url });
    const loadError = (nav && nav.errorText) || '';
    const loadDeadline = Date.now() + timeout;
    while (!loaded && Date.now() < loadDeadline) await sleep(50);
    const loadTimedOut = !loaded;
    if (!loadError) await sleep(settle);

    const params = {
      expression: EVALUATE.replaceAll('TAP_WIDTH', String(tapWidth))
        .replaceAll('TAP', String(tap))
        .replaceAll('FONT_MIN', String(fontMin))
        .replaceAll('FONT_IGNORE', JSON.stringify(fontIgnore))
        .replaceAll('STRUCTURE', structureFlag ? 'true' : 'false'),
      returnByValue: true,
      awaitPromise: false,
    };
    const result = await cdp.send('Runtime.evaluate', params);
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text || '页面求值失败');
    const data = result.result.value || {};

    // ---- 交互断言：真实指针事件 + 状态可见性；异常/控制台 error 同属红灯 ----
    let interactionReport = null;
    if (interactions.length) {
      interactionReport = [];
      for (const step of interactions) {
        const rec = { click: step.click, expect: step.expect, ok: false };
        const errorsBefore = exceptions.length + consoleErrors.length;
        try {
          const box = await evalValue(cdp, clickExpression(step.click));
          if (!box || !box.ok) {
            rec.error = (box && box.error) || '点击目标不可用';
          } else {
            const before = step.expect
              ? await evalValue(cdp, probeExpression(step.expect)) : null;
            const at = { x: box.x, y: box.y };
            await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', ...at });
            await cdp.send('Input.dispatchMouseEvent', {
              type: 'mousePressed', ...at, button: 'left', clickCount: 1,
            });
            await cdp.send('Input.dispatchMouseEvent', {
              type: 'mouseReleased', ...at, button: 'left', clickCount: 1,
            });
            await sleep(Math.max(settle, 350));
            rec.ok = true;
            if (step.expect) {
              const after = await evalValue(cdp, probeExpression(step.expect));
              if (!after || !after.exists) {
                rec.ok = false;
                rec.error = '断言目标不存在';
              } else if (!after.visible) {
                rec.ok = false;
                rec.error = '断言目标不可见';
              } else if (!before || !before.visible) {
                rec.change = 'appeared';
              } else if (before.text !== after.text) {
                rec.change = 'text';
              } else if (before.state !== after.state) {
                rec.change = 'state';
              } else if (before.url !== after.url) {
                rec.change = 'url';
              } else if (allowStaticExpect) {
                rec.change = 'static';
              } else {
                rec.ok = false;
                rec.error = '断言目标点击前已可见且状态未变化（只能证明元素存在）。'
                  + '请改为断言会被点击改变的状态（出现/文本/aria 或 data-state/URL），'
                  + '确需只断言存在时显式加 --allow-static-expect';
              }
            }
          }
        } catch (err) {
          rec.error = String(err && err.message ? err.message : err);
        }
        rec.newErrors = exceptions.length + consoleErrors.length - errorsBefore;
        if (rec.newErrors > 0) rec.ok = false;
        interactionReport.push(rec);
      }
    }

    // ---- 可达性断言：滚动到目标后必须完整入视口且未被遮挡（--reach，默认不启用）----
    let reachReport = null;
    if (reachSelectors.length) {
      reachReport = [];
      for (const sel of reachSelectors) {
        let rec;
        try {
          const r = await evalValue(cdp, reachExpression(sel));
          rec = { selector: sel, ...(r || { ok: false, error: '求值失败' }) };
        } catch (err) {
          rec = { selector: sel, exists: false, ok: false,
                  error: String(err && err.message ? err.message : err) };
        }
        reachReport.push(rec);
      }
    }

    if (record) {
      await sleep(300);
      await cdp.send('Page.stopScreencast').catch(() => {});
      record.count = record.frames.length;
      record.samples = record.frames.length
        ? [record.frames[0], record.frames[Math.floor(record.frames.length / 2)], record.frames[record.frames.length - 1]]
        : [];
      record.frames = undefined;
      if (!record.count) {
        data.warnings = data.warnings || [];
        data.warnings.push({
          code: 'record-empty',
          message: '连续帧为空：录制期间页面没有可见变化；动效证据需重新录制或改用首/中/末帧',
        });
      }
    }

    let shot = null;
    if (shotPath) {
      try {
        const opts = { format: 'png' };
        if (fullPage) {
          const metrics = await cdp.send('Page.getLayoutMetrics');
          const size = metrics.cssContentSize || metrics.contentSize || {};
          opts.clip = {
            x: 0,
            y: 0,
            width: Math.ceil(size.width || width),
            height: Math.ceil(size.height || height),
            scale: 1,
          };
          opts.captureBeyondViewport = true;
        }
        const grabbed = await cdp.send('Page.captureScreenshot', opts);
        mkdirSync(path.dirname(shotPath), { recursive: true });
        const buf = Buffer.from(grabbed.data, 'base64');
        writeFileSync(shotPath, buf);
        shot = { path: shotPath, bytes: buf.length, full: fullPage };
      } catch (err) {
        shot = { path: shotPath, error: String(err && err.message ? err.message : err) };
      }
    }

    await httpJson(port, `/json/close/${target.id}`).catch(() => {});
    cdp.close();

    const overflowFail = (data.overflow?.document > 1) || (data.overflow?.body > 1);
    const brokenImages = data.brokenImages || [];
    const contrastFailures = data.contrastFailures || [];
    const images = data.images || [];
    const contrastUnknown = data.contrastUnknown || [];
    const pass = !data.tapFailures?.length && !data.fontFailures?.length
      && !overflowFail && !consoleErrors.length && !exceptions.length
      && !loadError && !loadTimedOut
      && !brokenImages.length && !contrastFailures.length
      && (!interactionReport || interactionReport.every((s) => s.ok))
      && (!reachReport || reachReport.every((s) => s.ok));

    return {
      url,
      title: data.title || '',
      pass,
      loadError,
      loadTimedOut,
      tap: { min: tap, minWidth: tapWidth, failures: data.tapFailures || [] },
      font: {
        min: fontMin,
        failures: data.fontFailures || [],
        ignored: data.fontIgnored || [],
      },
      images: {
        total: images.length,
        broken: brokenImages.length,
        loaded: images.length - brokenImages.length,
        failures: brokenImages,
        anyRelativeRef: (data.warnings || []).some((w) => w.code === 'relative-asset'),
      },
      contrast: {
        rule: '正文 >=4.5:1；大字（>=24px，或 >=18.66px 且加粗）>=3:1',
        failures: contrastFailures,
        unknown: contrastUnknown,
      },
      fingerprint: data.fingerprint || null,
      ...(data.structure ? { structure: data.structure } : {}),
      warnings: data.warnings || [],
      shot,
      record: record
        ? { dir: record.dir, count: record.count, samples: record.samples, capped: record.capped, error: record.error }
        : null,
      interactions: interactionReport,
      reach: reachReport,
      overflow: { ...data.overflow, fail: overflowFail },
      consoleErrors,
      exceptions,
    };
  } finally {
    cleanup();
  }
}

// ---- 外观账本（本机私有设计产物指纹；只提示，不阻断）----
const ledgerHome = process.env.DESIGNWISE_HOME || path.join(homedir(), '.designwise');
const ledgerPath = path.join(ledgerHome, 'ledger.jsonl');

// 账本只存"能认出这是哪次交付"的最小信息：查询串与锚点常含 token / 签名 / 会话参数，一律丢弃；
// `user:pass@` 是 basic auth 凭据，账本认交付不需要它，同样剥掉（只剥 scheme 之后到第一个 / 之前那段）。
function ledgerSafeUrl(raw) {
  const text = String(raw || '');
  if (!text) return '';
  const cut = text.split(/[?#]/)[0];
  const bare = cut.replace(/^([a-zA-Z][a-zA-Z0-9+.-]*:\/\/)[^/@]*@/, '$1');
  return bare.length > 300 ? `${bare.slice(0, 300)}…` : bare;
}

function readLedger(limit) {
  if (!existsSync(ledgerPath)) return [];
  const rows = [];
  for (const line of readFileSync(ledgerPath, 'utf8').split('\n')) {
    if (!line.trim()) continue;
    try {
      rows.push(JSON.parse(line));
    } catch {
      /* 跳过坏行，不因此失败 */
    }
  }
  return rows.slice(-limit).reverse();
}

function appendLedger(entry) {
  const dir = path.dirname(ledgerPath);
  const dirExisted = existsSync(dir);
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  // 目录/文件都按私有收口：账本属于本机设计记录，不是共享数据。
  // 只收紧本次新建的目录；用户通过 DESIGNWISE_HOME 指定的既有目录不改权限。
  if (!dirExisted) {
    try { chmodSync(dir, 0o700); } catch { /* 非 POSIX 或无权限时保持原样 */ }
  }
  appendFileSync(ledgerPath, `${JSON.stringify(entry)}\n`, { mode: 0o600 });
  try { chmodSync(ledgerPath, 0o600); } catch { /* 同上 */ }
}

function familyHits(mine, theirs) {
  const hits = [];
  if (!mine || !theirs) return hits;
  if (mine.bg && mine.bg === theirs.bg && mine.bg !== 'unknown') hits.push(`同底色 ${mine.bg}`);
  const mineTop = (mine.palette || []).slice(0, 3).map((p) => p.color);
  const theirColors = (theirs.palette || []).map((p) => p.color);
  const overlap = mineTop.filter((c) => theirColors.includes(c));
  if (overlap.length >= 2) hits.push(`主色板重合 ${overlap.length} 色（${overlap.join(' ')}）`);
  const a = mine.skeleton || {};
  const b = theirs.skeleton || {};
  if (a.columns === b.columns && a.sections === b.sections && a.columns) {
    hits.push(`骨架同为 ${a.sections} 段 × ${a.columns} 列`);
  }
  return hits;
}

const chrome = urls.length ? findChrome() : '';
const reports = [];
for (const url of urls) {
  try {
    reports.push(await checkUrl(chrome, url));
  } catch (err) {
    reports.push({ url, pass: false, error: String(err && err.message ? err.message : err) });
  }
}

let ledger = null;
const ledgerNotes = [];
if (ledgerQuery || ledgerCheck || ledgerAdd) {
  const recent = readLedger(ledgerWindow);
  ledger = {
    path: ledgerPath,
    window: ledgerWindow,
    entries: recent.length,
    recent: recent.map((e) => ({
      ts: e.ts,
      project: e.project || '',
      title: e.title || '',
      url: ledgerSafeUrl(e.url),
      bg: e.fingerprint ? e.fingerprint.bg : undefined,
      skeleton: e.fingerprint ? e.fingerprint.skeleton : undefined,
    })),
  };

  if (ledgerCheck && reports.length) {
    const matches = [];
    for (const report of reports) {
      if (!report.fingerprint) continue;
      for (const prev of recent) {
        const hits = familyHits(report.fingerprint, prev.fingerprint);
        if (hits.length >= 2) {
          matches.push({
            url: report.url,
            with: prev.project || prev.title || prev.url || '(未命名)',
            ts: prev.ts,
            hits,
          });
        }
      }
      const own = matches.filter((m) => m.url === report.url);
      if (own.length) {
        report.warnings = report.warnings || [];
        report.warnings.push({
          code: 'ledger-family',
          message: `与最近 ${ledgerWindow} 个交付里的 ${own.length} 个外观同族（只提示，不阻断）：`
            + own.slice(0, 2).map((m) => `${m.with} → ${m.hits.join('、')}`).join(' | '),
        });
        ledgerNotes.push(`黄灯：${report.url} 与历史交付外观同族（${own.length} 个），确认这是有意的延续还是无意识重复`);
      }
    }
    ledger.matches = matches;
  }

  if (ledgerAdd && reports.length) {
    const added = [];
    for (const report of reports) {
      if (!report.fingerprint) continue;
      const entry = {
        ts: new Date().toISOString(),
        project: String(ledgerAdd).slice(0, 80),
        url: ledgerSafeUrl(report.url),
        title: String(report.title || '').slice(0, 80),
        fingerprint: report.fingerprint,
      };
      try {
        appendLedger(entry);
        added.push({ url: entry.url, ts: entry.ts });
      } catch (err) {
        ledger.error = String(err && err.message ? err.message : err);
      }
    }
    ledger.added = added;
  }
}

const shotFailed = reports.some((r) => r.shot && r.shot.error);

const payload = {
  unit: 'css-px',
  note: 'CSS px only; this does not prove Android dp compliance (use wm density + uiautomator bounds on device).',
  tap,
  tapWidth,
  fontMin,
  viewport: `${width}x${height}`,
  checks: {
    blocker: ['tap', 'font', 'overflow', 'consoleErrors', 'exceptions', 'images.broken', 'contrast.failures', 'interactions', 'reach'],
    warning: ['images.anyRelativeRef', 'contrast.unknown', 'warnings'],
    note: '红灯阻断交付；绿灯/黄灯不改变退出码。对比度只算纯色背景，渐变/图片背景记 unknown 交人工。',
  },
  allPass: urls.length ? reports.every((r) => r.pass) : null,
  reports,
};
if (ledger) payload.ledger = ledger;
if (!urls.length) payload.mode = 'ledger';

process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
process.stderr.write('check-ui: 结果为 CSS px 采集，不等同于 Android dp 合规；原生界面需按 dp/真机复核。\n');

for (const note of ledgerNotes) process.stderr.write(`check-ui: ${note}\n`);
if (ledger && ledger.error) process.stderr.write(`check-ui: 账本写入失败（不影响页面检查结论）：${ledger.error}\n`);
if (shotFailed) {
  for (const r of reports) {
    if (r.shot && r.shot.error) process.stderr.write(`check-ui: 截图失败 ${r.shot.path}：${r.shot.error}\n`);
  }
}

if (ledger && ledger.added && ledger.added.length) {
  process.stderr.write(`check-ui: 已写入账本 ${ledger.added.length} 条 → ${ledgerPath}\n`);
}

const blockers = [];
for (const r of reports) {
  if (r.error) blockers.push(`${r.url}：${r.error}`);
  if (r.shot && r.shot.error) blockers.push(`${r.url}：截图失败`);
  if (r.pass) continue;
  if (r.loadError) blockers.push(`${r.url}：加载失败`);
  if (r.images && r.images.broken) blockers.push(`${r.url}：${r.images.broken} 张图片加载失败`);
  if (r.contrast && r.contrast.failures.length) blockers.push(`${r.url}：${r.contrast.failures.length} 处对比度不足`);
  if (r.interactions) {
    const failed = r.interactions.filter((s) => !s.ok);
    for (const step of failed.slice(0, 3)) {
      blockers.push(`${r.url}：点击 ${step.click} 失败${step.error ? `（${step.error}）` : ''}`);
    }
  }
  if (r.reach) {
    const failed = r.reach.filter((s) => !s.ok);
    for (const step of failed.slice(0, 3)) {
      blockers.push(`${r.url}：${step.selector} 不可达${step.error ? `（${step.error}）` : ''}`);
    }
  }
}
if (blockers.length) {
  process.stderr.write(`check-ui: 存在不达标项（${blockers.slice(0, 6).join('；')}）\n`);
  process.stderr.write('check-ui: 明细见 JSON 的 tap/font/overflow/consoleErrors/images/contrast/interactions\n');
}

if (shotFailed) process.exit(2);
if (!payload.allPass && urls.length) process.exit(1);
