#!/usr/bin/env python3
"""
capabilities.py — 看用户手里实际有什么，决定素材走哪一档（见 references/materials.md）。

只读：查 skill 目录、环境变量里有没有 key（只看有无，不打印值）、几个命令在不在、
DesignWise 图片网关是否可达（零成本 health）、本机 Chrome/Node 是否能跑 check-ui。
探测不到不代表没有（宿主自带生图工具时以工具清单为准）。

用法：python3 scripts/capabilities.py [--json] [--no-health]

适配说明：移植自 huashu-design `scripts/capabilities.py`（MIT，上游作者 alchaincyf），
按 DesignWise 单图片来源（zcode_image.py）与单浏览器通道（check-ui.mjs）改造。
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ZCODE_IMAGE = HERE / "zcode_image.py"
SKILL_DIRS = ['~/.zcode/skills', '~/.claude/skills', '~/.agents/skills', '~/.codex/skills',
              '~/.cursor/skills', '.claude/skills', '.agents/skills']
IMAGE_KEYS = ['OPENAI_API_KEY', 'GEMINI_API_KEY', 'ARK_API_KEY']
CHROME_CANDIDATES = ('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable',
                     '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium')

RUNTIMES = {
    'zcode': ('ZCode', False),
    'codex': ('Codex', True),
    'buddy': ('WorkBuddy / CodeBuddy', True),
    'doubao': ('豆包', True),
    'dsh': ('DeepSeek harness', False),
    'claude': ('Claude Code', False),
}


def installed_skills():
    found = {}
    for d in SKILL_DIRS:
        p = Path(d).expanduser()
        if p.is_dir():
            for s in p.iterdir():
                if (s / 'SKILL.md').exists():
                    found.setdefault(s.name, str(s))
    return found


def classify(comm, args=''):
    name = Path(comm.strip()).name.lower()
    if name in ('node', 'bun', 'deno'):
        script = next((t for t in args.split()[1:] if not t.startswith('-')), '')
        name = Path(script).name.lower()
    low = comm.lower()
    if '/doubaowork.app/' in low or '/doubao.app/' in low:
        return 'doubao'
    if name == 'dsh' or '@deepseek-ai/dsh' in args.lower():
        return 'dsh'
    if 'codebuddy' in name or 'workbuddy' in name or '/workbuddy.app/' in low or '/codebuddy' in low:
        return 'buddy'
    if name.startswith('codex'):
        return 'codex'
    if name.startswith('claude'):
        return 'claude'
    if 'zcode' in name or '/zcode/' in low:
        return 'zcode'
    return None


def from_ancestors():
    def default_ps(pid):
        out = []
        for col in ('ppid=', 'comm=', 'args='):
            r = subprocess.run(['ps', '-o', col, '-p', str(pid)], capture_output=True, text=True, timeout=5)
            out.append(r.stdout.strip())
        return out
    pid = os.getppid()
    try:
        for _ in range(16):
            if pid <= 1:
                break
            ppid, comm, args = default_ps(pid)
            if not comm:
                break
            kind = classify(comm, args)
            if kind:
                return kind
            pid = int(ppid)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def from_env(env=None):
    env = os.environ if env is None else env
    if env.get('CODEX_SANDBOX'):
        return ['codex']
    found = []
    if any(k in env for k in ('CODEX_THREAD_ID', 'CODEX_SESSION_ID', 'CODEX_TOOL_CALL_ID')):
        found.append('codex')
    if any(k.startswith(('CODEBUDDY', 'WORKBUDDY')) for k in env):
        found.append('buddy')
    if env.get('CLAUDECODE') or env.get('CLAUDE_CODE_ENTRYPOINT'):
        found.append('claude')
    if env.get('ZCODE_SESSION_ID') or env.get('ZCODE_CLI'):
        found.append('zcode')
    return found


def runtime_hint():
    kind = from_ancestors()
    if kind:
        return RUNTIMES[kind] + ('父进程',)
    found = from_env()
    if len(found) == 1:
        return RUNTIMES[found[0]] + ('环境变量',)
    if len(found) > 1:
        names = '、'.join(RUNTIMES[k][0] for k in found)
        return f'分不出（环境变量里同时有 {names} 的标记）', None, '环境变量'
    return None, None, None


def zcode_health():
    if not ZCODE_IMAGE.is_file():
        return False, '找不到 scripts/zcode_image.py'
    try:
        p = subprocess.run([sys.executable, str(ZCODE_IMAGE), '--health'],
                           capture_output=True, text=True, timeout=20)
    except Exception as e:
        return False, f'health 探测失败：{type(e).__name__}'
    return p.returncode == 0, (p.stdout.strip().splitlines() or ['health 无输出'])[0]


def detect(probe_image=True):
    skills = installed_skills()
    keys = [k for k in IMAGE_KEYS if os.environ.get(k)]
    tools = {t: bool(shutil.which(t)) for t in ('node', 'ffmpeg', 'python3')}
    chrome = next((p for p in CHROME_CANDIDATES if os.path.isfile(p)), None)
    tools['chrome'] = bool(chrome)
    tools['check-ui'] = bool(tools['node'] and chrome and (HERE / 'check-ui.mjs').is_file())
    if probe_image:
        image_ok, image_note = zcode_health()
    else:
        image_ok, image_note = ZCODE_IMAGE.is_file(), '未探测（--no-health）'
    route = []
    if image_ok:
        route.append('DesignWise 真实图片网关：python3 "$HD/scripts/zcode_image.py" --prompt "…" --out 项目/assets/img/x.png '
                     '--profile explore|final [--ref 参考图] --meta-out … --prompt-out …')
    route.append('开放许可真图：python3 "$HD/scripts/fetch_images.py" --query "英文关键词" --out 项目/assets/img --count 2 --width 1600')
    if not image_ok:
        route.append('图片网关不可用时停下来告诉用户缺什么；不用 emoji、手画 SVG、灰色占位块冒充图片')
    runtime, native, basis = runtime_hint()
    tier = ['T0'] + (['T1'] if image_ok or native else [])
    return {
        'tier': '＋'.join(tier), 'runtime': runtime, 'runtime_basis': basis, 'native_image': native,
        'image_gateway': image_ok, 'image_gateway_note': image_note,
        'image_route': route, 'image_keys': keys, 'skills': sorted(skills), 'tools': tools,
    }


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    r = detect(probe_image='--no-health' not in sys.argv)
    if '--json' in sys.argv:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print(f'素材档位：{r["tier"]}（T0 人人都有；T1 能生成真实图片；见 references/materials.md）')
    print('所在环境：' + (f'{r["runtime"]}（依据：{r["runtime_basis"]}）' if r['runtime'] else '没认出来'))
    print('图片网关：' + ('✓ ' if r['image_gateway'] else '✗ ') + r['image_gateway_note'])
    print('界面里要用图时，按这个顺序找来源（前一个不行再用后一个）：')
    for k, line in enumerate(r['image_route'], 1):
        print(f'  {k}. {line}')
    print('工具：' + '  '.join(f'{k} {"✓" if v else "✗"}' for k, v in r['tools'].items()))
    if not r['tools']['check-ui']:
        print('提示：check-ui.mjs 需要 Node >= 22 与本机 Chrome/Chromium；缺了截图/体检/打磨走不通')
    if r['image_keys'] and not r['image_gateway']:
        print(f'  环境里有 {"、".join(r["image_keys"])}，但 DesignWise 图片统一走 scripts/zcode_image.py 网关配置')
    return 0


if __name__ == '__main__':
    sys.exit(main())
