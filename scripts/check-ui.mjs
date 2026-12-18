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
 *   node scripts/check-ui.mjs --url file:///path/index.html --design-audit /tmp/audit.json --shot /tmp/a.png [--full]
 *   node scripts/check-ui.mjs --url file:///path/index.html --appstore-json /tmp/as.json --appstore-shots-dir /tmp/as-shots
 *   node scripts/check-ui.mjs --babel-compile /tmp/in.json --babel-out /tmp/out.json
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
 * 外观与历史交付同族、连续帧为空。外观账本由 design_lint.py ledger 统一维护（单一账本所有权），check-ui 只做采集。
 *
 * 退出码：0 全部通过；1 有阻塞项；2 环境/用法错误（含 --shot 截图失败）。
 * 依赖：本机 Chrome/Chromium（可用 --chrome 或 CHROME 指定）+ Node >= 22（原生 WebSocket）。
 */
import { spawn } from 'node:child_process';
import {
  mkdtempSync, rmSync, existsSync, readdirSync, mkdirSync,
  writeFileSync, readFileSync,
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
let structureFlag = false;
let designAuditPath = '';
let appstoreJson = '';
let appstoreShotsDir = '';
let deviceScale = 1;
let tileHeight = 0;
let tileMax = 12;
let babelCompileIn = '';
let babelOut = '';
let auditWait = 800;
let auditMinBody = null;
let auditMinLabel = null;
let screenSelector = '';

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
  else if (a === '--design-audit') designAuditPath = path.resolve(next());
  else if (a === '--appstore-json') appstoreJson = path.resolve(next());
  else if (a === '--appstore-shots-dir') appstoreShotsDir = path.resolve(next());
  else if (a === '--device-scale') deviceScale = Number(next());
  else if (a === '--tile-height') tileHeight = Number(next());
  else if (a === '--tile-max') tileMax = Number(next());
  else if (a === '--audit-wait') auditWait = Number(next());
  else if (a === '--audit-min-body') auditMinBody = Number(next());
  else if (a === '--audit-min-label') auditMinLabel = Number(next());
  else if (a === '--babel-compile') babelCompileIn = path.resolve(next());
  else if (a === '--babel-out') babelOut = path.resolve(next());
  else if (a === '--screen') screenSelector = next();
  else if (a === '--help' || a === '-h') usage(0);
  else fail(`未知参数：${a}`);
}

if (!urls.length && !babelCompileIn) usage(2);
if (!Number.isFinite(tap) || tap <= 0) fail('--tap 必须是正数');
if (tapWidth === null) tapWidth = tap;
if (!Number.isFinite(tapWidth) || tapWidth < 0) fail('--tap-width 必须是 >= 0 的数');
if (!Number.isFinite(fontMin) || fontMin < 12) {
  fail('--font-min 不得低于 12（低于 12 一律不合格）。设备状态栏/外框等非产品文本请用 '
    + '--font-ignore <选择器> 单独排除，不要下调全局阈值；正文档用默认 14，标签档才显式传 12');
}
if (shotPath && urls.length !== 1) fail('--shot 只支持单个 --url（多页请逐个调用）');
if (recordDir && urls.length !== 1) fail('--record 只支持单个 --url（多页请逐个调用）');
if (fullPage && !shotPath && !designAuditPath && !appstoreJson) fail('--full 只与 --shot/--design-audit/--appstore-json 一起使用');
if (designAuditPath && urls.length !== 1) fail('--design-audit 只支持单个 --url');
if ((appstoreJson || appstoreShotsDir) && urls.length !== 1) fail('--appstore-json/--appstore-shots-dir 只支持单个 --url');
if (appstoreJson && !appstoreShotsDir) fail('--appstore-json 需要同时给 --appstore-shots-dir');
if (appstoreShotsDir && !appstoreJson) fail('--appstore-shots-dir 需要同时给 --appstore-json');
if (!Number.isFinite(deviceScale) || deviceScale <= 0) fail('--device-scale 必须是正数');
if (!Number.isFinite(tileMax) || tileMax <= 0) fail('--tile-max 必须是正整数');
if (babelCompileIn && !babelOut) fail('--babel-compile 需要 --babel-out');
if (typeof WebSocket === 'undefined') fail('需要 Node >= 22（原生 WebSocket）');

function usage(code) {
  process.stderr.write(
    'Usage: node scripts/check-ui.mjs --url <url> [--url <url>...] [--tap 48] [--tap-width 48] '
    + '[--font-min 14] [--font-ignore <selector>]... [--width 460] [--height 960] '
    + '[--settle 300] [--chrome <path>]\n'
    + '       [--shot <png> [--full]] [--click <selector> [--expect <selector>]]... [--reach <selector>]... [--record <dir>]\n'
    + '       [--structure]（只输出卡片/按钮/胶囊/重复动作/首屏图片占比/固定栏等结构事实，不改退出码）\n'
    + '       [--allow-static-expect]（--expect 默认要求可观察状态变化）\n'
    + '       [--screen <selector>]（只量测该单屏元素；不传时多屏展示板会明确标记不可作单屏比较）\n'
    + '       [--design-audit <json>]（采集 design_lint 事实；可配 --shot/--full/--tile-height/--tile-max）\n'
    + '       [--appstore-json <json> --appstore-shots-dir <dir> --device-scale <n>]（App Store 宣传图采集）\n'
    + '       [--babel-compile <in.json> --babel-out <out.json>]（离线打包用的 JSX 预编译）\n',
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

const SCOPE_HELPER_JS = `
  const resolveScope = (sel) => {
    const visible = (el) => {
      if (!el || !el.getBoundingClientRect) return false;
      const r = el.getBoundingClientRect();
      if (!(r.width > 0 && r.height > 0)) return false;
      for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
        const cs = getComputedStyle(n);
        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
      }
      return true;
    };
    const transformed = (el) => {
      for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
        const cs = getComputedStyle(n);
        if (cs.transform && cs.transform !== 'none') return true;
        if (cs.zoom && Math.abs(parseFloat(cs.zoom) - 1) > 1e-6) return true;
      }
      return false;
    };
    const nearSame = (a, b) => {
      const ra = a.getBoundingClientRect();
      const rb = b.getBoundingClientRect();
      return Math.abs(ra.left - rb.left) <= 2 && Math.abs(ra.top - rb.top) <= 2
        && Math.abs(ra.width - rb.width) <= 2 && Math.abs(ra.height - rb.height) <= 2;
    };
    const all = Array.from(document.querySelectorAll('*'));
    const explicit = all.filter((el) => el.hasAttribute('data-screen')
      && !(el.closest && el.closest('[data-lint-skip]')) && visible(el));
    const heuristic = all.filter((el) => {
      if (el.hasAttribute('data-screen')) return false;
      if (el.closest && el.closest('[data-lint-skip]')) return false;
      if (!visible(el)) return false;
      const r = el.getBoundingClientRect();
      if (!(r.width >= 160 && r.height >= 280)) return false;
      const ratio = r.width > 0 ? r.height / r.width : 0;
      if (!(ratio >= 1.4 && ratio <= 2.6)) return false;
      const cs = getComputedStyle(el);
      return (parseFloat(cs.borderTopLeftRadius) || 0) >= 18;
    });
    let roots;
    if (explicit.length) {
      // 外层显式 data-screen 若包含其他独立显式子屏，它只是容器，不能算单屏根。
      const explicitLeaves = explicit.filter((el) => !explicit.some((other) => other !== el
        && el.contains && el.contains(other) && !nearSame(el, other)));
      // 混合标记：显式根旁的独立设备状节点也要计入；被显式根包含或是显式根的祖先则不算。
      const mixed = heuristic.filter((h) => !explicit.some((ex) => ex === h
        || (ex.contains && ex.contains(h)) || (h.contains && h.contains(ex)) || nearSame(ex, h)));
      roots = explicitLeaves.concat(mixed);
    } else {
      const kept = [];
      for (const el of heuristic) {
        // 无显式标记时保留外层设备框，丢弃被它包含的不同尺寸内屏；
        // 同尺寸祖先/后代只保留外层；无包含关系的同矩形兄弟是两个独立根。
        if (heuristic.some((other) => other !== el && other.contains
          && other.contains(el) && !nearSame(other, el))) continue;
        if (kept.some((u) => u !== el && u.contains && u.contains(el) && nearSame(u, el))) continue;
        kept.push(el);
      }
      roots = kept;
    }
    // 去掉被另一独立根包含但仍留下的冗余内层（防御性去重）。
    roots = roots.filter((el) => !roots.some((other) => other !== el
      && other.contains && other.contains(el) && !nearSame(other, el)));
    const makeMeta = (mode, selector, screenScoped, el, SR, vw, vh, reason) => ({
      mode,
      selector,
      screenScoped,
      multiScreen: roots.length > 1,
      screenCount: roots.length,
      comparableAsSingleScreen: !reason,
      reason: reason || null,
      viewport: vw + 'x' + vh,
      renderedRect: el ? { x: Math.round(SR.left + scrollX), y: Math.round(SR.top + scrollY), w: Math.round(SR.width), h: Math.round(SR.height) } : null,
    });
    if (sel) {
      let matches;
      try {
        matches = Array.from(document.querySelectorAll(sel));
      } catch {
        return { scopeError: '无效的 --screen 选择器：' + sel };
      }
      if (matches.length === 0) return { scopeError: '找不到 --screen 选择器：' + sel };
      if (matches.length > 1) return { scopeError: '--screen 选择器匹配 ' + matches.length + ' 个元素，必须唯一：' + sel };
      const el = matches[0];
      if (el === document.body || el === document.documentElement) {
        return { scopeError: '--screen 不能指向 body/html；请指定独立屏幕元素或不传 --screen' };
      }
      if (!visible(el)) return { scopeError: '--screen 目标不可见或尺寸为零：' + sel };
      if (!roots.length) {
        return { scopeError: '--screen 目标不是可识别的独立屏幕范围（需 data-screen 或设备状屏幕尺寸/圆角）：' + sel };
      }
      if (transformed(el)) return { scopeError: '--screen 目标存在 transform/zoom 缩放，无法与单屏像素同条件比较：' + sel };
      const r = el.getBoundingClientRect();
      if (el.offsetWidth > 0 && el.offsetHeight > 0
          && (Math.abs(r.width - el.offsetWidth) > 0.5 || Math.abs(r.height - el.offsetHeight) > 0.5)) {
        return { scopeError: '--screen 目标渲染尺寸与布局尺寸不一致（可能存在缩放）：' + sel };
      }
      if (roots.some((root) => el.contains && el.contains(root) && !nearSame(el, root))) {
        return { scopeError: '--screen 目标包含多个/其他独立屏幕，不是单屏范围：' + sel };
      }
      const matchedRoot = roots.find((root) => root === el
        || (((root.contains && root.contains(el)) || (el.contains && el.contains(root))) && nearSame(root, el)));
      if (!matchedRoot) {
        return { scopeError: '--screen 目标不是检测到的独立屏幕范围：' + sel };
      }
      if (transformed(matchedRoot)) {
        return { scopeError: '--screen 目标存在 transform/zoom 缩放，无法与单屏像素同条件比较：' + sel };
      }
      const otherRoots = roots.filter((root) => root !== matchedRoot
        && matchedRoot.contains && matchedRoot.contains(root) && !nearSame(matchedRoot, root));
      if (otherRoots.length) {
        return { scopeError: '--screen 目标包含多个/其他独立屏幕，不是单屏范围：' + sel };
      }
      const vw = Math.max(0, Math.round(r.width));
      const vh = Math.max(0, Math.round(r.height));
      const meta = makeMeta('screen', sel, true, el, r, vw, vh, null);
      meta.multiScreen = false;
      meta.screenCount = 1;
      meta.comparableAsSingleScreen = true;
      meta.reason = null;
      return { screenEl: el, SR: r, screenRoot: el, roots, vw, vh, meta };
    }
    const de = document.documentElement;
    const vw = de.clientWidth || window.innerWidth;
    const vh = window.innerHeight;
    let reason = null;
    if (roots.length > 1) {
      reason = '检测到 ' + roots.length + ' 个独立屏幕/设备样元素；未指定 --screen，文档范围不代表单屏';
    } else if (transformed(document.body || de)) {
      reason = '页面根存在 transform/zoom 缩放；文档范围不可作单屏同条件比较';
    }
    const meta = makeMeta('document', null, false, null, null, vw, vh, reason);
    return { screenEl: null, SR: null, screenRoot: document.body, roots, vw, vh, meta };
  };
`;

const EVALUATE = `(() => {
  __SCOPE_HELPER__
  const SCREEN_SEL = SCREEN_SELECTOR;
  const scopeRes = resolveScope(SCREEN_SEL);
  if (scopeRes.scopeError) return { scopeError: scopeRes.scopeError };
  const screenEl = scopeRes.screenEl;
  const SR = scopeRes.SR;
  const scopeRoot = scopeRes.screenRoot;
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
  for (const el of scopeRoot.querySelectorAll(selector)) {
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
  const walker = document.createTreeWalker(scopeRoot, NodeFilter.SHOW_TEXT);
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
  for (const el of scopeRoot.querySelectorAll('img')) {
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
  for (const el of (scopeRoot ? scopeRoot.querySelectorAll('[style*="url("]') : [])) {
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
  const walker2 = document.createTreeWalker(scopeRoot, NodeFilter.SHOW_TEXT);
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
    const viewTop = screenEl ? SR.top : 0;
    const viewBottom = screenEl ? SR.bottom : window.innerHeight;
    if (rect.top < viewBottom && rect.bottom > viewTop) firstViewTextNodes += 1;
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
  const vw = scopeRes.vw;
  const vh = scopeRes.vh;
  let sections = 0;
  let cards = 0;
  let columns = 1;
  const all = scopeRoot ? scopeRoot.querySelectorAll('*') : [];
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
  const scopeMeta = Object.assign({}, scopeRes.meta);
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
    const ox = screenEl ? SR.left : 0;
    const oy = screenEl ? SR.top : 0;
    const rectInFold = (r) => Math.max(0, Math.min(r.bottom, oy + vh) - Math.max(r.top, oy))
      * Math.max(0, Math.min(r.right, ox + vw) - Math.max(r.left, ox));
    for (const el of all) {
      if (!isVisible(el)) continue;
      if (el.closest('[data-lint-skip]')) continue;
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
          && r.height <= 160 && Math.abs(r.bottom - (oy + vh)) <= 12) {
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
      scope: scopeMeta,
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
    screen: screenEl ? SCREEN_SEL : null,
    scope: scopeMeta,
    ...(structure ? { structure } : {}),
    overflow: screenEl ? {
      document: screenEl.scrollWidth - screenEl.clientWidth,
      body: 0,
      clientWidth: screenEl.clientWidth,
      scrollWidth: screenEl.scrollWidth,
    } : {
      document: de.scrollWidth - de.clientWidth,
      body: b ? b.scrollWidth - b.clientWidth : 0,
      clientWidth: de.clientWidth,
      scrollWidth: de.scrollWidth,
    },
    counts: {
      interactive: scopeRoot.querySelectorAll(selector).length,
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
      expression: EVALUATE.replaceAll('__SCOPE_HELPER__', () => SCOPE_HELPER_JS)
        .replaceAll('SCREEN_SELECTOR', JSON.stringify(screenSelector || ''))
        .replaceAll('TAP_WIDTH', String(tapWidth))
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
    if (data.scopeError) throw new Error(data.scopeError);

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
        if (screenSelector) {
          const rect = await evalValue(cdp, `(() => {
            ${SCOPE_HELPER_JS}
            const scopeRes = resolveScope(${JSON.stringify(screenSelector)});
            if (scopeRes.scopeError) return { error: scopeRes.scopeError };
            const el = scopeRes.screenEl;
            el.scrollIntoView({block:'center', inline:'center'});
            const r = el.getBoundingClientRect();
            return { x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height };
          })()`);
          if (!rect || rect.error) throw new Error((rect && rect.error) || '找不到 --screen 截图目标');
          if (rect.width <= 0 || rect.height <= 0) throw new Error('找不到 --screen 截图目标');
          opts.clip = { x: rect.x, y: rect.y, width: Math.ceil(rect.width), height: Math.ceil(rect.height), scale: 1 };
          opts.captureBeyondViewport = true;
        } else if (fullPage) {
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
        shot = { path: shotPath, bytes: buf.length, full: fullPage && !screenSelector, screen: screenSelector || null };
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
      screen: data.screen || null,
      scope: data.scope || null,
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


// ---- 设计体检 / 打磨 / App Store 宣传图采集（统一 Chrome/CDP 通路）----
const DESIGN_COLLECT_JS = "\n() => {\n  __SCOPE_HELPER__\n  const SCREEN_SEL = window.__SCREEN_SEL || '';\n  const scopeRes = resolveScope(SCREEN_SEL);\n  if (scopeRes.scopeError) return { scopeError: scopeRes.scopeError };\n  const screenEl = scopeRes.screenEl;\n  const SR = scopeRes.SR;\n  const scopeRoot = scopeRes.screenRoot;\n  const scopeVW = scopeRes.vw;\n  const scopeVH = scopeRes.vh;\n  const cv = document.createElement('canvas'); cv.width = cv.height = 1;\n  const cx = cv.getContext('2d', { willReadFrequently: true });\n  const cache = {};\n  // 任何 CSS 颜色（含 oklch/color-mix）→ [r,g,b,a]，靠画一个像素读回来，不自己解析\n  const rgba = (s) => {\n    if (!s || s === 'transparent') return [0, 0, 0, 0];\n    if (cache[s]) return cache[s];\n    cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = s; cx.fillRect(0, 0, 1, 1);\n    const d = cx.getImageData(0, 0, 1, 1).data;\n    // alpha 只在「第四个分量」或「/ 后面」才有：rgb(187,187,187) 的最后一个数不是 alpha\n    let a = 1; const inner = (/\\(([^)]*)\\)/.exec(s) || [])[1] || '';\n    const parts = inner.split(/[\\s,/]+/).filter(Boolean);\n    const raw = inner.includes('/') ? parts[parts.length - 1] : (/^(rgba|hsla)\\(/.test(s) && parts.length === 4 ? parts[3] : null);\n    if (raw) a = raw.endsWith('%') ? parseFloat(raw) / 100 : parseFloat(raw);\n    return (cache[s] = [d[0], d[1], d[2], a]);\n  };\n  const lum = ([r, g, b]) => { const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };\n  const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };\n  const opaqueBg = (e) => {   // 返回 [r,g,b,1]、null（图/渐变/画布，算不了）或 undefined（透明，继续往下找）\n    if (/^(IMG|VIDEO|CANVAS|PICTURE|IFRAME)$/.test(e.tagName) || e instanceof SVGElement) return null;\n    const cs = getComputedStyle(e);\n    if (cs.backgroundImage && cs.backgroundImage !== 'none') return null;\n    const c = rgba(cs.backgroundColor); return c[3] > 0.9 ? c : undefined;\n  };\n  const bgOf = (el) => {\n    const own = opaqueBg(el); if (own !== undefined) return own;   // 按钮、标签自带的底色先算\n    const r = el.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;\n    if (!screenEl && x >= 0 && y >= 0 && x < innerWidth && y < innerHeight) {\n      for (const e of document.elementsFromPoint(x, y)) {\n        if (e === el || el.contains(e)) continue;\n        const b = opaqueBg(e); if (b !== undefined) return b;\n      }\n      return [255, 255, 255, 1];\n    }\n    for (let e = el.parentElement; e && e.nodeType === 1; e = e.parentElement) { const b = opaqueBg(e); if (b !== undefined) return b; }\n    return [255, 255, 255, 1];\n  };\n  const opacityOf = (el) => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };\n  // SVG 里的字按渲染后的大小算（viewBox 会放大缩小）\n  // SVG 里的字要乘上 viewBox 的缩放才是它画出来的大小；但外层 CSS transform（比如展示板上缩到 0.8 倍的手机）要扣掉，\n  // HTML 的字也不算这层，两边口径一致\n  const scaleOf = (el) => {\n    if (!(el instanceof SVGElement) || !el.getScreenCTM) return 1;\n    const m = el.getScreenCTM(); if (!m) return 1;\n    const root = el.ownerSVGElement ? (function r(n) { return n.ownerSVGElement ? r(n.ownerSVGElement) : n; })(el) : el;\n    const css = root.clientWidth ? root.getBoundingClientRect().width / root.clientWidth : 1;\n    return (Math.hypot(m.a, m.b) || 1) / (css || 1);\n  };\n  const CAPTION = 'figcaption, footer, small, caption, aside, sup, sub, [class*=caption], [class*=credit], [class*=footnote], [class*=meta]';\n  const visible = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);\n    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.05; };\n  const ownText = (el) => Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();\n  const fam = (s) => (s || '').split(',')[0].replace(/[\"']/g, '').trim();\n\n  const out = { small: [], lowContrast: [], eyebrows: [], dots: 0, emDashLabels: 0, arrows: 0, numbered: [],\n                accentWord: [], cardKit: 0, hairlines: 0, radiusZero: 0, radiusTotal: 0, monoSmall: 0,\n                broken: [], fonts: {}, display: null, body: null, headlineSerif: false, textColors: {}, bg: null,\n                bodySmall: [], relImgs: [], textTotal: 0, devices: [] };\n\n  const all = Array.from(screenEl ? screenEl.querySelectorAll('*') : (document.body ? document.body.querySelectorAll('*') : []));\n  const cardSig = {};\n  let displayEl = null, maxFs = 0;   // 标题字体 = 页面上字号最大的那段文字用的字体\n  for (const el of all) {\n    if (!visible(el)) continue;\n    if (el.closest('[data-lint-skip]')) continue;   // 设备外壳、微信胶囊和原生 tabBar 这类不归设计稿管的东西\n    const cs = getComputedStyle(el);\n    const t = ownText(el);\n    const fs = parseFloat(cs.fontSize) * scaleOf(el);\n    if (t.length > 1) {\n      out.textTotal += t.length;\n      if (fs > maxFs) { maxFs = fs; displayEl = el; }\n      const f = fam(cs.fontFamily); out.fonts[f] = (out.fonts[f] || 0) + t.length;\n      const col = rgba(cs.color); const key = col.slice(0, 3).join(',');\n      out.textColors[key] = (out.textColors[key] || 0) + t.length * fs;\n      if (fs < (window.__MIN_LABEL || 12)) out.small.push({ text: t.slice(0, 30), px: Math.round(fs) });\n      // 像正文的字：一段超过 28 字、又不是图注页脚，按正文下限算（不管它是 p、li 还是 div）\n      if (t.length >= 28 && !el.closest(CAPTION) && fs < (window.__MIN_BODY || 14)) out.bodySmall.push({ text: t.slice(0, 30), px: Math.round(fs) });\n      const bg = bgOf(el);\n      if (bg) { const a = col[3] * opacityOf(el);   // 半透明的字先和底色混合再算对比度\n        const fg = [0, 1, 2].map((i) => col[i] * a + bg[i] * (1 - a));\n        const c = contrast(fg, bg); const large = fs >= 24 || (fs >= 18.66 && parseInt(cs.fontWeight) >= 700);\n        if (c < (large ? 3 : 4.5)) out.lowContrast.push({ text: t.slice(0, 30), ratio: Math.round(c * 100) / 100, px: fs }); }\n      const latin = t.replace(/[^A-Za-z]/g, '');\n      const caps = cs.textTransform === 'uppercase' || (latin.length >= 3 && latin === latin.toUpperCase());\n      const ls = cs.letterSpacing === 'normal' ? 0 : parseFloat(cs.letterSpacing) / fs;\n      if (caps && latin.length >= 2 && ls >= 0.06 && fs <= 15) out.eyebrows.push(t.slice(0, 30));\n      if (/\\s·\\s/.test(t)) out.dots += (t.match(/\\s·\\s/g) || []).length;\n      if (/^[A-Z][A-Z\\s]{1,20}\\s—\\s\\S/.test(t)) out.emDashLabels++;\n      if (/→\\s*$/.test(t) && (el.closest('a,button') || cs.cursor === 'pointer')) out.arrows++;\n      if (/^0\\d([\\s./—-]|$)/.test(t) && t.length <= 6) out.numbered.push(t);\n      if (/mono/i.test(cs.fontFamily) && fs <= 14) out.monoSmall++;\n    }\n    // 卡片套件：同一圆角 + 同一阴影反复出现\n    const r = el.getBoundingClientRect();\n    // 手机机身不算：展示板上并排四台手机，是同一圆角同一阴影重复四次，但那是设备，不是卡片\n    const device = r.width >= 160 && r.height / r.width >= 1.7 && r.height / r.width <= 2.4 && parseFloat(cs.borderRadius) >= 24;\n    if (device && !out.devices.some((d) => d.el.contains(el))) out.devices.push({ el, x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height });\n    if (cs.boxShadow !== 'none' && parseFloat(cs.borderRadius) > 0 && !device) {\n      const sig = cs.borderRadius + '|' + cs.boxShadow; cardSig[sig] = (cardSig[sig] || 0) + 1;\n    }\n    if (r.width > 200 && ['Top', 'Bottom', 'Left', 'Right'].some((s) => cs['border' + s + 'Style'] !== 'none' && parseFloat(cs['border' + s + 'Width']) > 0 && parseFloat(cs['border' + s + 'Width']) <= 1)) out.hairlines++;\n    if (r.width > 120 && r.height > 60 && (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || cs.borderStyle !== 'none')) {\n      out.radiusTotal++; if (parseFloat(cs.borderRadius) === 0) out.radiusZero++;\n    }\n  }\n  out.cardKit = Math.max(0, ...Object.values(cardSig));\n  out.devices = out.devices.map(({ x, y, w, h }) => ({ x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) }));\n  out.scope = scopeRes.meta;\n\n  // 标题里只给一个词换色/斜体\n  for (const h of (scopeRoot || document).querySelectorAll('h1, h2')) {\n    if (!visible(h)) continue;\n    const hs = getComputedStyle(h); const total = h.textContent.trim().length;\n    for (const c of h.querySelectorAll('em, i, span, strong, b, mark')) {\n      const cs = getComputedStyle(c); const n = c.textContent.trim().length;\n      if (n > 0 && n <= total * 0.4 && (cs.color !== hs.color || cs.fontStyle !== hs.fontStyle || cs.fontFamily !== hs.fontFamily)) { out.accentWord.push(h.textContent.trim().slice(0, 40)); break; }\n    }\n  }\n  const h = displayEl;\n  if (h) { const cs = getComputedStyle(h); out.display = fam(cs.fontFamily);\n    // 只看第一个真正被用上的字体：「Inter, sans-serif」里的 sans-serif 不能被当成 serif\n    const first = cs.fontFamily.split(',').map((x) => x.replace(/[\"']/g, '').trim()).find((x) => document.fonts.check(`16px \"${x}\"`) || /^(serif|sans-serif|monospace)$/.test(x)) || out.display;\n    out.headlineSerif = !/sans/i.test(first) && /(^serif$|garamond|newsreader|serif|caslon|playfair|fraunces|cormorant|tiempos|lora|baskerville|didot|bodoni|georgia|times|songti|宋|明朝|mincho)/i.test(first); }\n  const p = Array.from((scopeRoot || document).querySelectorAll('p, li')).find((e) => visible(e) && e.textContent.trim().length > 20);\n  if (p) { const cs = getComputedStyle(p); out.body = fam(cs.fontFamily); out.bodyPx = parseFloat(cs.fontSize); }\n  for (const img of (scopeRoot || document).querySelectorAll('img')) {\n    const src = img.getAttribute('src') || '';\n    if (img.complete && img.naturalWidth === 0 && visible(img)) out.broken.push(src.slice(0, 80) || '(无 src)');\n    else if (src && !/^(data:|https?:|blob:)/.test(src)) out.relImgs.push(src.slice(0, 60));\n  }\n  const bgEl = screenEl || document.body; const ownBg = rgba(getComputedStyle(bgEl).backgroundColor)[3] > 0.5 ? rgba(getComputedStyle(bgEl).backgroundColor) : null; out.bg = ownBg || (screenEl ? [255, 255, 255, 1] : rgba(getComputedStyle(document.documentElement).backgroundColor));\n  // App Store 宣传图：页面的灰底只是预览用的边距，外观看的是那几张图。底色取第一张的，标题字体取第一张里最大的字\n  const panels = screenEl ? [...screenEl.querySelectorAll('.as-panel,.as-strip')] : [...document.querySelectorAll('.as-panel,.as-strip')];\n  if (panels.length) {\n    out.panels = Math.min(panels.length, 3);\n    const pb = rgba(getComputedStyle(panels[0]).backgroundColor); if (pb[3] > 0.5) out.bg = pb;\n    let top = null, px = 0;\n    for (const el of panels[0].querySelectorAll('*')) {\n      if (el.closest('[data-ui]') || ![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;\n      const f = parseFloat(getComputedStyle(el).fontSize); if (f > px) { px = f; top = el; }\n    }\n    if (top) { const cs = getComputedStyle(top); const first = fam(cs.fontFamily); out.display = first;\n      out.headlineSerif = !/sans/i.test(first) && /(^serif$|garamond|newsreader|serif|caslon|playfair|fraunces|cormorant|tiempos|lora|baskerville|didot|bodoni|georgia|times|songti|宋|明朝|mincho)/i.test(first); }\n  }\n  // App Store 宣传图：记录每张 panel 在页面中的绝对坐标，供截图裁切/拼图\n  out.panelRects = panels.map((p) => { const r = p.getBoundingClientRect(); return { x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }; });\n  return out;\n}\n";
const DESIGN_AUDIT_JS = `(() => {
  window.__SCREEN_SEL = __SCREEN_SEL__;
  window.__MIN_BODY = __MIN_BODY__;
  window.__MIN_LABEL = __MIN_LABEL__;
  return (__COLLECT__)();
})()`;

const TILE_FN_JS = "\n([top, h]) => {\n  const vis = (e) => {\n    const r = e.getBoundingClientRect();\n    if (r.width < 2 || r.height < 2) return null;\n    const y0 = r.top + window.scrollY, y1 = y0 + r.height;\n    if (y1 <= top || y0 >= top + h) return null;\n    const cs = getComputedStyle(e);\n    if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return null;\n    return r;\n  };\n  let graphics = 0, chars = 0, big = 0;\n  for (const e of document.querySelectorAll('img,svg,canvas,video,picture')) {\n    const r = vis(e); if (!r) continue;\n    if (e.closest('svg') && e.tagName.toLowerCase() !== 'svg') continue;\n    if (r.width * r.height >= 48 * 48) graphics++;          // 小于 48px 见方的算图标，不算图形\n  }\n  for (const e of document.querySelectorAll('body *')) {\n    const r = vis(e); if (!r) continue;\n    const cs = getComputedStyle(e);\n    // 背景里放的是真图（url）时和 <img> 同一个门槛；渐变之类的要够大才算图形\n    if (cs.backgroundImage && cs.backgroundImage !== 'none'\n        && r.width * r.height >= (cs.backgroundImage.includes('url(') ? 48 * 48 : 200 * 120)) graphics++;\n    for (const n of e.childNodes) if (n.nodeType === 3) {\n      const t = n.textContent.trim(); if (!t) continue;\n      chars += t.length;\n      if (parseFloat(cs.fontSize) >= 64) big = Math.max(big, parseFloat(cs.fontSize));\n    }\n  }\n  return { graphics, chars, big };\n}\n";
const APPSTORE_PROBE_JS = "() => {\n  const out = [];\n  document.querySelectorAll('.as-panel, .as-strip').forEach(sec => {\n    window.scrollTo(0, 0);\n    const sr = sec.getBoundingClientRect();\n    const n = sec.classList.contains('as-strip') ? Math.max(1, Math.round(parseFloat(getComputedStyle(sec).getPropertyValue('--n')) || 1)) : 1;\n    const pw = sr.width / n, items = [];\n    const walk = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);\n    let node;\n    while ((node = walk.nextNode())) {\n      const t = node.textContent.replace(/\\s+/g, ' ').trim();\n      if (!t) continue;\n      const el = node.parentElement, cs = getComputedStyle(el);\n      if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity < 0.05) continue;\n      const range = document.createRange(); range.selectNodeContents(node);\n      for (const r of range.getClientRects()) {\n        if (r.width < 2 || r.height < 2) continue;\n        items.push({t: t.slice(0, 18), size: parseFloat(cs.fontSize), ui: !!el.closest('[data-ui]'),\n                    x0: r.left - sr.left, x1: r.right - sr.left, y0: r.top - sr.top, y1: r.bottom - sr.top});\n      }\n    }\n    out.push({n, w: sr.width, h: sr.height, pw, items});\n  });\n  return out;\n}";
const BABEL_TRANSFORM_JS = `([code, presets]) => {
  try {
    if (typeof Babel === 'undefined') return {ok: false, err: 'Babel not loaded'};
    return {ok: true, code: Babel.transform(code, {presets, filename: 'page.jsx',
      generatorOpts: {jsescOption: {minimal: true}}}).code};
  } catch (e) { return {ok: false, err: String(e).slice(0, 300)}; }
}`;

async function launchTarget(chrome, vpWidth, vpHeight, scale) {
  const profile = mkdtempSync(path.join(tmpdir(), 'dw-cdp-'));
  const port = 9300 + Math.floor(Math.random() * 400);
  const proc = spawn(chrome, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    '--hide-scrollbars', `--user-data-dir=${profile}`, `--remote-debugging-port=${port}`,
    `--window-size=${vpWidth},${vpHeight}`, '--allow-file-access-from-files',
  ], { stdio: 'ignore' });
  const cleanup = () => {
    try { proc.kill('SIGTERM'); } catch { /* ignore */ }
    setTimeout(() => { try { proc.kill('SIGKILL'); } catch { /* ignore */ } }, 500);
    try { rmSync(profile, { recursive: true, force: true }); } catch { /* ignore */ }
  };
  const deadline = Date.now() + timeout;
  let ready = false;
  while (Date.now() < deadline) {
    try { await httpJson(port, '/json/version'); ready = true; break; } catch { await sleep(120); }
  }
  if (!ready) { cleanup(); throw new Error('Chrome 调试端口未就绪'); }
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
    width: vpWidth, height: vpHeight, deviceScaleFactor: scale, mobile: false,
  });
  let loaded = false;
  cdp.on('Page.loadEventFired', () => { loaded = true; });
  const close = async () => {
    await httpJson(port, `/json/close/${target.id}`).catch(() => {});
    cdp.close();
    cleanup();
  };
  return { cdp, loaded: () => loaded, port, target, consoleErrors, exceptions, close };
}

async function waitPageReady(cdp, targetState, extraMs) {
  const deadline = Date.now() + Math.min(timeout, 20000);
  while (!targetState.loaded() && Date.now() < deadline) await sleep(50);
  // 等 React/Babel 首屏渲染出内容，避免空白页被量成事实
  const renderDeadline = Date.now() + 5000;
  while (Date.now() < renderDeadline) {
    try {
      const n = await evalValue(cdp, 'document.body ? document.body.innerText.trim().length : 0');
      if (n > 0) break;
    } catch { /* ignore */ }
    await sleep(150);
  }
  try { await evalValue(cdp, 'document.fonts && document.fonts.ready.then(() => true)'); } catch { /* ignore */ }
  await sleep(Math.max(0, extraMs));
}

async function captureShot(cdp, file, full, fallbackW, fallbackH) {
  const opts = { format: 'png' };
  if (full) {
    const metrics = await cdp.send('Page.getLayoutMetrics');
    const size = metrics.cssContentSize || metrics.contentSize || {};
    opts.clip = {
      x: 0, y: 0,
      width: Math.ceil(size.width || fallbackW),
      height: Math.ceil(size.height || fallbackH),
      scale: 1,
    };
    opts.captureBeyondViewport = true;
  }
  const grabbed = await cdp.send('Page.captureScreenshot', opts);
  mkdirSync(path.dirname(file), { recursive: true });
  const buf = Buffer.from(grabbed.data, 'base64');
  writeFileSync(file, buf);
  return { path: file, bytes: buf.length, full: Boolean(full) };
}

async function auditUrl(chrome, url) {
  const inst = await launchTarget(chrome, width, height, deviceScale);
  try {
    await inst.cdp.send('Page.navigate', { url });
    await waitPageReady(inst.cdp, inst, auditWait);
    const expr = DESIGN_AUDIT_JS
      .replaceAll('__COLLECT__', () => DESIGN_COLLECT_JS)
      .replaceAll('__SCOPE_HELPER__', () => SCOPE_HELPER_JS)
      .replaceAll('__SCREEN_SEL__', JSON.stringify(screenSelector || ''))
      .replaceAll('__MIN_BODY__', String(auditMinBody ?? fontMin))
      .replaceAll('__MIN_LABEL__', String(auditMinLabel ?? Math.min(fontMin, 12)));
    const res = await inst.cdp.send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: false });
    if (res.exceptionDetails) throw new Error(JSON.stringify(res.exceptionDetails).slice(0, 500));
    const facts = res.result.value || {};
    if (facts.scopeError) throw new Error(facts.scopeError);
    let shot = null;
    if (shotPath && screenSelector) {
      const rect = await evalValue(inst.cdp, `(() => {
        ${SCOPE_HELPER_JS}
        const scopeRes = resolveScope(${JSON.stringify(screenSelector)});
        if (scopeRes.scopeError) return { error: scopeRes.scopeError };
        const el = scopeRes.screenEl;
        el.scrollIntoView({block:'center', inline:'center'});
        const r = el.getBoundingClientRect();
        return { x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height };
      })()`);
      if (!rect || rect.error) throw new Error((rect && rect.error) || '找不到 --screen 截图目标');
      if (rect.width <= 0 || rect.height <= 0) throw new Error('找不到 --screen 截图目标');
      const grabbed = await inst.cdp.send('Page.captureScreenshot', { format: 'png', clip: { x: rect.x, y: rect.y, width: Math.ceil(rect.width), height: Math.ceil(rect.height), scale: 1 }, captureBeyondViewport: true });
      mkdirSync(path.dirname(shotPath), { recursive: true });
      const buf = Buffer.from(grabbed.data, 'base64');
      writeFileSync(shotPath, buf);
      shot = { path: shotPath, bytes: buf.length, full: false, screen: screenSelector };
    } else if (shotPath) shot = await captureShot(inst.cdp, shotPath, fullPage, width, height);
    let tiles = null;
    if (tileHeight > 0) {
      const metrics = await inst.cdp.send('Page.getLayoutMetrics');
      const size = metrics.cssContentSize || metrics.contentSize || {};
      const total = Math.ceil(size.height || height);
      const count = Math.min(tileMax, Math.max(1, Math.ceil(total / tileHeight)));
      tiles = [];
      for (let i = 0; i < count; i += 1) {
        const top = i * tileHeight;
        const t = await evalValue(inst.cdp, `(${TILE_FN_JS})(${JSON.stringify([top, tileHeight])})`);
        tiles.push({ ...(t || {}), top, height: Math.min(tileHeight, total - top) });
      }
      facts.documentHeight = total;
    }
    const payload = {
      ok: true,
      url,
      title: facts.title || '',
      viewport: `${width}x${height}`,
      scale: deviceScale,
      screen: screenSelector || null,
      scope: facts.scope || null,
      facts,
      errors: [...inst.consoleErrors, ...inst.exceptions],
      shot,
      tiles,
    };
    mkdirSync(path.dirname(designAuditPath), { recursive: true });
    writeFileSync(designAuditPath, JSON.stringify(payload, null, 2));
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
    return 0;
  } finally {
    await inst.close();
  }
}

async function appstoreUrl(chrome, url) {
  const inst = await launchTarget(chrome, width, height, deviceScale);
  try {
    await inst.cdp.send('Page.navigate', { url });
    await waitPageReady(inst.cdp, inst, 400);
    const report = await evalValue(inst.cdp, `(${APPSTORE_PROBE_JS})()`);
    mkdirSync(appstoreShotsDir, { recursive: true });
    const sections = [];
    for (let i = 0; i < (report || []).length; i += 1) {
      const rect = await evalValue(inst.cdp, `(() => {
        const sec = document.querySelectorAll('.as-panel, .as-strip')[${i}];
        if (!sec) return null;
        window.scrollTo(0, 0);
        const r = sec.getBoundingClientRect();
        return {x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height};
      })()`);
      if (!rect || rect.w <= 0 || rect.h <= 0) continue;
      const grabbed = await inst.cdp.send('Page.captureScreenshot', {
        format: 'png',
        clip: { x: rect.x, y: rect.y, width: rect.w, height: rect.h, scale: 1 },
        captureBeyondViewport: true,
      });
      const file = path.join(appstoreShotsDir, `panel-${i + 1}.png`);
      const buf = Buffer.from(grabbed.data, 'base64');
      writeFileSync(file, buf);
      sections.push({ index: i, file, rect, bytes: buf.length });
    }
    const payload = {
      ok: true, url, viewport: `${width}x${height}`, scale: deviceScale,
      report, sections, errors: [...inst.consoleErrors, ...inst.exceptions],
    };
    mkdirSync(path.dirname(appstoreJson), { recursive: true });
    writeFileSync(appstoreJson, JSON.stringify(payload, null, 2));
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
    return 0;
  } finally {
    await inst.close();
  }
}

async function babelCompile(chrome) {
  const input = JSON.parse(readFileSync(babelCompileIn, 'utf8'));
  const code = input.code || '';
  const presets = input.presets || ['react'];
  const inst = await launchTarget(chrome, 400, 300, 1);
  try {
    const babelJs = readFileSync(path.join(skillRootDir(), 'assets', 'vendor', 'babel.min.js'), 'utf8');
    await inst.cdp.send('Page.addScriptToEvaluateOnNewDocument', { source: babelJs });
    await inst.cdp.send('Page.navigate', { url: 'about:blank' });
    await sleep(600);
    const res = await evalValue(inst.cdp, `(${BABEL_TRANSFORM_JS})(${JSON.stringify([code, presets])})`);
    writeFileSync(babelOut, JSON.stringify(res, null, 2));
    process.stdout.write(`${JSON.stringify(res)}\n`);
    return res && res.ok ? 0 : 1;
  } finally {
    await inst.close();
  }
}

const skillRootDir = () => path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');

// 主流程分流：审计 / App Store / Babel 编译模式不跑普通 UI 验收
if (babelCompileIn) {
  const ch = findChrome();
  const rc = await babelCompile(ch);
  process.exit(rc);
}
if (designAuditPath || appstoreJson) {
  const ch = findChrome();
  try {
    const rc = designAuditPath ? await auditUrl(ch, urls[0]) : await appstoreUrl(ch, urls[0]);
    process.exit(rc);
  } catch (err) {
    process.stderr.write(`check-ui: ${String(err && err.message ? err.message : err)}\n`);
    process.exit(2);
  }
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

process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
process.stderr.write('check-ui: 结果为 CSS px 采集，不等同于 Android dp 合规；原生界面需按 dp/真机复核。\n');

if (shotFailed) {
  for (const r of reports) {
    if (r.shot && r.shot.error) process.stderr.write(`check-ui: 截图失败 ${r.shot.path}：${r.shot.error}\n`);
  }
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
