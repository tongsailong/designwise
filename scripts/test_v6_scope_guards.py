#!/usr/bin/env python3
"""DesignWise V6 单屏范围、比较与打磨记录回归（F1/F2/F8）。

浏览器用例依赖 Node >= 22 + 本机 Chrome/Chromium + Pillow；缺失时跳过并说明原因，
不伪造通过。所有夹具与打磨记录写入临时目录。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
CHECK_UI = HERE / "check-ui.mjs"
DESIGN_LINT = HERE / "design_lint.py"
POLISH = HERE / "polish.py"

NODE = shutil.which("node")


def find_chrome():
    env = os.environ.get("CHROME")
    if env and os.path.isfile(env):
        return env
    for p in (
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/snap/bin/chromium",
    ):
        if os.path.isfile(p):
            return p
    return None


CHROME = find_chrome()

try:
    from PIL import Image  # noqa: F401
    PIL_OK = True
except Exception:
    PIL_OK = False

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082"
)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TWO_SCREEN_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:900px;background:#123;font-size:16px;color:#111}
.screen{display:inline-block;vertical-align:top;width:200px;height:360px;padding:12px;margin:10px}
#a{background:#f0f0f0}
#b{background:#0a141e;color:#fff}
.as-panel{width:120px;height:120px;background:#e11;color:#fff;font-size:40px}
</style></head><body><div id="board">
<div id="a" class="screen" data-screen="a"><h1 style="font-size:24px;margin:0">屏幕A</h1>
<button style="height:48px;width:100px">A1</button><p>页面 A 正文</p></div>
<div id="b" class="screen" data-screen="b"><h1 style="font-size:24px;margin:0">屏幕B</h1>
<div class="as-panel">OUTSIDE</div></div>
</div></body></html>"""

BOARD_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:900px;background:#123;font-size:16px;color:#111}
.screen{display:inline-block;vertical-align:top;width:200px;height:360px;padding:12px;margin:10px}
#a{background:#f0f0f0}
#b{background:#0a141e;color:#fff}
.as-panel{width:120px;height:120px;background:#e11;color:#fff;font-size:40px}
.hidden{display:none}
</style></head><body><div id="board">
<div id="a" class="screen" data-screen="a"><h1 style="font-size:24px;margin:0">屏幕A</h1>
<button style="height:48px;width:100px">A1</button><p>页面 A 正文</p></div>
<div id="b" class="screen" data-screen="b"><h1 style="font-size:24px;margin:0">屏幕B</h1>
<div class="as-panel">OUTSIDE</div></div>
<div id="hidden" class="screen hidden" data-screen="h">隐藏</div>
<div id="zero" data-screen="z" style="width:0;height:0"></div>
<div id="scaledwrap" style="transform:scale(0.8);transform-origin:0 0">
<div id="scaled" class="screen" data-screen="s"><h1 style="font-size:24px">缩放</h1></div>
</div>
</div></body></html>"""

SINGLE_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:360px;min-height:660px;background:#f7f7f7;color:#111;font-size:16px}
button{height:48px;width:120px;font-size:16px}
</style></head><body><h1 style="font-size:28px">今日</h1><p>单页正文内容。</p>
<button>继续</button></body></html>"""

SAME_SKELETON_A = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:360px;min-height:660px;background:#f4efe6;color:#222;font-family:serif;font-size:16px}
.h{height:80px;background:#ddd;margin:12px}.m{height:260px;background:#bbb;margin:12px}
.b{height:48px;background:#333;color:#fff;margin:12px;border-radius:8px}
</style></head><body><div class="h"><h1 style="font-size:32px;margin:0">今日步数</h1></div>
<div class="m"><p style="font-size:16px">正文内容展示</p></div><button class="b">开始</button></body></html>"""

SAME_SKELETON_B = SAME_SKELETON_A.replace("#f4efe6", "#e6f0f4").replace(
    "#ddd", "#cde").replace("#bbb", "#abc").replace("#333", "#345")

NO_ROOT_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:420px;height:260px;background:#f2f2f2;color:#111;font-size:16px}
button{height:48px;width:120px;font-size:16px;margin:20px}
</style></head><body><h1 style="font-size:24px;margin:20px 0 0 20px">普通页面</h1>
<button>继续</button></body></html>"""

NESTED_EXPLICIT_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:600px;background:#123;color:#111;font-size:16px}
#outer{display:inline-block;width:260px;height:400px;padding:16px;background:#e8e8e8}
#inner{width:180px;height:300px;padding:10px;background:#f7f7f7}
button{height:48px;width:110px;font-size:16px}
</style></head><body><div id="outer" data-screen="outer">
<h1 style="font-size:20px;margin:0">外层容器</h1>
<div id="inner" data-screen="inner"><h1 style="font-size:20px;margin:0">内屏</h1>
<button>继续</button><p>内屏正文</p></div></div></body></html>"""

MIXED_MARKED_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:900px;background:#123;color:#111;font-size:16px}
#ex{display:inline-block;vertical-align:top;width:220px;height:380px;padding:10px;background:#f0f0f0}
#heur{display:inline-block;vertical-align:top;width:200px;height:340px;margin-left:20px;padding:10px;
background:#e8e8e8;border-radius:24px}
button{height:48px;width:100px;font-size:16px}
</style></head><body><div id="ex" data-screen="ex"><h1 style="font-size:22px;margin:0">显式</h1>
<button>继续</button></div><div id="heur"><h1 style="font-size:22px;margin:0">启发式</h1>
<button>继续</button></div></body></html>"""

SCALED_SELF_HTML = """<!doctype html><html><head><meta charset='utf-8'><style>
body{margin:0;width:900px;background:#123;color:#111;font-size:16px}
#self{width:200px;height:360px;padding:10px;background:#f0f0f0;transform:scale(0.8);transform-origin:0 0}
button{height:48px;width:100px;font-size:16px}
</style></head><body><div id="self" data-screen="self"><h1 style="font-size:22px;margin:0">缩放屏</h1>
<button>继续</button></div></body></html>"""


@unittest.skipUnless(NODE and CHROME and PIL_OK,
                     "需要 Node >= 22、Chrome/Chromium 与 Pillow 才能做真实渲染/范围回归")
class ScopeGuardBrowserTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="dw-v6-scope-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, body):
        path = os.path.join(self.tmp, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        return "file://" + path

    def env(self):
        env = dict(os.environ)
        env["DESIGNWISE_HOME"] = os.path.join(self.tmp, "home")
        return env

    def run_check(self, url, *extra):
        cmd = [NODE, str(CHECK_UI), "--url", url, "--chrome", CHROME,
               "--tap", "48", "--font-min", "12",
               "--width", "900", "--height", "420", *extra]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180,
                              env=self.env())
        return proc, json.loads(proc.stdout)

    def run_audit(self, url, screen=None, name="audit"):
        audit = os.path.join(self.tmp, f"{name}.json")
        shot = os.path.join(self.tmp, f"{name}.png")
        cmd = [NODE, str(CHECK_UI), "--url", url, "--chrome", CHROME,
               "--width", "900", "--height", "420", "--design-audit", audit,
               "--shot", shot, "--audit-wait", "80"]
        if screen is not None:
            cmd += ["--screen", screen]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180,
                              env=self.env())
        data = json.loads(Path(audit).read_text(encoding="utf-8")) if os.path.isfile(audit) else None
        return proc, data, shot

    def run_design_lint(self, *args):
        return subprocess.run([os.sys.executable, str(DESIGN_LINT), *args],
                              capture_output=True, text=True, timeout=180,
                              env=self.env())

    def test_scope_consistency_board_selector_and_independent_page(self):
        board = self.write("board.html", TWO_SCREEN_HTML)
        proc, normal = self.run_check(board)
        _, audit, _ = self.run_audit(board, name="board-doc")
        nscope = normal["reports"][0]["scope"]
        ascope = audit["scope"]
        self.assertEqual(nscope, ascope)
        self.assertEqual(nscope["mode"], "document")
        self.assertTrue(nscope["multiScreen"])
        self.assertEqual(nscope["screenCount"], 2)
        self.assertFalse(nscope["comparableAsSingleScreen"])
        self.assertTrue(nscope["reason"])

        proc, normal_a = self.run_check(board, "--screen", "#a")
        _, audit_a, shot_a = self.run_audit(board, screen="#a", name="board-a")
        nscope = normal_a["reports"][0]["scope"]
        ascope = audit_a["scope"]
        self.assertEqual(nscope, ascope)
        self.assertEqual(ascope["mode"], "screen")
        self.assertEqual(ascope["selector"], "#a")
        self.assertTrue(ascope["screenScoped"])
        self.assertTrue(ascope["comparableAsSingleScreen"])
        self.assertFalse(ascope["multiScreen"])
        self.assertEqual(ascope["screenCount"], 1)
        rect = ascope["renderedRect"]
        self.assertEqual(ascope["viewport"], f"{rect['w']}x{rect['h']}")
        self.assertGreater(rect["w"], 160)
        self.assertGreater(rect["h"], 280)
        with Image.open(shot_a) as im:
            self.assertEqual(im.size, (rect["w"], rect["h"]))

        single = self.write("single.html", SINGLE_HTML)
        proc, normal_s = self.run_check(single)
        _, audit_s, _ = self.run_audit(single, name="single")
        nscope = normal_s["reports"][0]["scope"]
        ascope = audit_s["scope"]
        self.assertEqual(nscope, ascope)
        self.assertEqual(ascope["mode"], "document")
        self.assertFalse(ascope["multiScreen"])
        self.assertTrue(ascope["comparableAsSingleScreen"])
        self.assertIsNone(ascope["reason"])

    def test_invalid_targets_are_rejected_consistently(self):
        board = self.write("board-invalid.html", BOARD_HTML)
        cases = [
            ("body", "body", "body/html"),
            ("duplicate", ".screen", "必须唯一"),
            ("hidden", "#hidden", "不可见或尺寸为零"),
            ("zero", "#zero", "不可见或尺寸为零"),
            ("transformed", "#scaled", "transform/zoom"),
            ("wrapper", "#board", "包含多个/其他独立屏幕"),
        ]
        for name, selector, needle in cases:
            with self.subTest(case=name):
                proc, normal = self.run_check(board, "--screen", selector)
                self.assertNotEqual(proc.returncode, 0)
                report = normal["reports"][0]
                self.assertFalse(report.get("pass"))
                self.assertIn(needle, report.get("error", ""))
                aproc, audit, _ = self.run_audit(board, screen=selector,
                                                  name="invalid-" + name)
                self.assertNotEqual(aproc.returncode, 0)
                self.assertTrue(audit is None or not audit.get("scope"))

    def test_compare_rejects_missing_or_multiscreen_scope_and_keeps_skeleton(self):
        board1 = self.write("board1.html", TWO_SCREEN_HTML)
        board2 = self.write("board2.html", TWO_SCREEN_HTML.replace("屏幕A", "屏幕A2"))
        p1 = os.path.join(self.tmp, "board1.html")
        p2 = os.path.join(self.tmp, "board2.html")
        proc = self.run_design_lint("compare", p1, p2)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("不可作单屏比较", proc.stdout)
        self.assertIn("文档范围不代表单屏", proc.stdout)

        dl = load_module("dw_design_lint_v6", DESIGN_LINT)
        fake_missing = [
            {"path": p1, "scope": None},
            {"path": p2, "scope": {"mode": "document", "comparableAsSingleScreen": False,
                                    "reason": "检测到多个屏幕"}},
        ]
        with mock.patch.object(dl, "collect", return_value=fake_missing):
            with mock.patch("sys.stdout") as out:
                rc = dl.cmd_compare(argparse.Namespace(
                    files=[p1, p2], viewport=(900, 420), min_body=14,
                    min_label=12, screen=None, brand=False, ignore_layout=False))
        self.assertEqual(rc, 2)
        printed = "".join(call.args[0] for call in out.write.call_args_list)
        self.assertIn("缺少 scope 事实", printed)
        self.assertIn("不可作单屏比较", printed)

        a = self.write("same-a.html", SAME_SKELETON_A)
        b = self.write("same-b.html", SAME_SKELETON_B)
        pa = os.path.join(self.tmp, "same-a.html")
        pb = os.path.join(self.tmp, "same-b.html")
        variants = [
            ((), "normal"),
            (("--ignore-layout",), "ignore"),
            (("--brand",), "brand"),
            (("--brand", "--ignore-layout"), "brand+ignore"),
        ]
        cors = []
        for flags, label in variants:
            with self.subTest(variant=label):
                proc = self.run_design_lint("compare", pa, pb, *flags)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                m = re.search(r"骨架相关 ([0-9.]+)", proc.stdout)
                self.assertIsNotNone(m, proc.stdout)
                cors.append(float(m.group(1)))
                if "--ignore-layout" in flags:
                    self.assertIn("--ignore-layout 已弃用", proc.stdout)
                if "--brand" in flags:
                    self.assertNotIn("色板几乎相同", proc.stdout)
        self.assertEqual(len(set(cors)), 1, cors)

    def test_scoped_collection_isolated_from_outside_panel(self):
        board = self.write("isolation.html", TWO_SCREEN_HTML)
        local = os.path.join(self.tmp, "isolation.html")
        dl = load_module("dw_design_lint_v6_iso", DESIGN_LINT)
        facts = dl.collect([local], viewport=(900, 420), screen="#a")[0]
        self.assertIsNone(facts.get("fatal"))
        scope = facts["scope"]
        self.assertEqual(scope["mode"], "screen")
        self.assertTrue(scope["comparableAsSingleScreen"])
        self.assertEqual(facts["bg"], [240, 240, 240, 1])
        self.assertFalse(facts.get("panels"))
        top = facts["palette"][0]["rgb"]
        self.assertTrue(all(abs(c - 240) <= 3 for c in top), top)
        self.assertIn(scope["renderedRect"]["w"], (224,))
        proc, audit, shot = self.run_audit(board, screen="#a", name="iso")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(audit["scope"], scope)
        with Image.open(shot) as im:
            self.assertEqual(im.size, (224, 384))
            self.assertEqual(im.convert("RGB").getpixel((5, 5)), (240, 240, 240))

    def test_scope_roots_reject_arbitrary_nested_and_self_scaled_targets(self):
        no_root = self.write("no-root.html", NO_ROOT_HTML)
        proc, normal = self.run_check(no_root, "--screen", "button")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("不是可识别的独立屏幕范围",
                      normal["reports"][0].get("error", ""))

        nested = self.write("nested-explicit.html", NESTED_EXPLICIT_HTML)
        proc, outer = self.run_check(nested, "--screen", "#outer")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("包含多个/其他独立屏幕",
                      outer["reports"][0].get("error", ""))
        proc, inner = self.run_check(nested, "--screen", "#inner")
        report = inner["reports"][0]
        self.assertNotIn("error", report)
        self.assertEqual(report["scope"]["mode"], "screen")
        self.assertEqual(report["scope"]["selector"], "#inner")

        mixed = self.write("mixed-marked.html", MIXED_MARKED_HTML)
        proc, doc = self.run_check(mixed)
        dscope = doc["reports"][0]["scope"]
        self.assertEqual(dscope["mode"], "document")
        self.assertTrue(dscope["multiScreen"])
        self.assertEqual(dscope["screenCount"], 2)
        self.assertFalse(dscope["comparableAsSingleScreen"])
        proc, heur = self.run_check(mixed, "--screen", "#heur")
        hreport = heur["reports"][0]
        self.assertNotIn("error", hreport)
        self.assertEqual(hreport["scope"]["mode"], "screen")
        self.assertEqual(hreport["scope"]["selector"], "#heur")

        scaled = self.write("scaled-self.html", SCALED_SELF_HTML)
        proc, bad = self.run_check(scaled, "--screen", "#self")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("transform/zoom", bad["reports"][0].get("error", ""))

    def test_polish_shot_valid_screen_and_invalid_selector_no_log(self):
        board = self.write("polish-board.html", TWO_SCREEN_HTML)
        page = os.path.join(self.tmp, "polish-board.html")
        ok = subprocess.run([os.sys.executable, str(POLISH), "shot", page,
                             "--screen", "#a", "--viewport", "900x420", "--wait", "100"],
                            capture_output=True, text=True, timeout=180, env=self.env())
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("范围=screen", ok.stdout)
        out = Path(self.tmp) / "polish" / "polish-board" / "round-1" / "screen-01.png"
        log = Path(self.tmp) / "polish-log.md"
        self.assertTrue(out.is_file())
        self.assertTrue(log.is_file())
        self.assertIn("--screen #a", log.read_text(encoding="utf-8"))

        bad_page = Path(self.tmp) / "bad-polish.html"
        bad_page.write_text(TWO_SCREEN_HTML, encoding="utf-8")
        bad = subprocess.run([os.sys.executable, str(POLISH), "shot", str(bad_page),
                              "--screen", ".screen", "--viewport", "900x420", "--wait", "100"],
                             capture_output=True, text=True, timeout=180, env=self.env())
        self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)
        self.assertFalse((Path(self.tmp) / "polish" / "bad-polish").exists())
        self.assertNotIn("第 1 轮截图", bad.stdout)
        self.assertFalse((Path(self.tmp) / "polish-log.md").read_text(
            encoding="utf-8").count("bad-polish"))


@unittest.skipUnless(PIL_OK and NODE,
                     "需要 Pillow 与 Node 才能调用 polish 的截图路径（使用模拟 check-ui 输出）")
class PolishScopeValidationTest(unittest.TestCase):
    def test_polish_rejects_invalid_scope_from_audit_without_writing(self):
        tmp = Path(tempfile.mkdtemp(prefix="dw-v6-polish-"))
        try:
            page = tmp / "page.html"
            page.write_text("<html><body>page</body></html>", encoding="utf-8")
            polish = load_module("dw_polish_v6", POLISH)
            scope_bad = {
                "mode": "document", "selector": None, "screenScoped": False,
                "multiScreen": True, "screenCount": 2,
                "comparableAsSingleScreen": False, "reason": "多屏展示板",
            }

            def fake_run(cmd, **kwargs):
                audit = Path(cmd[cmd.index("--design-audit") + 1])
                shot = Path(cmd[cmd.index("--shot") + 1])
                audit.write_text(json.dumps({"errors": [], "scope": scope_bad,
                                             "screen": "#x"}), encoding="utf-8")
                shot.write_bytes(PNG_1PX)
                return types.SimpleNamespace(returncode=0, stderr="", stdout="")

            with mock.patch.object(polish.subprocess, "run", side_effect=fake_run):
                with mock.patch("sys.stdout") as out:
                    rc = polish.cmd_shot(argparse.Namespace(
                        file=str(page), viewport=(900, 500), screen="#x", wait=50))
            self.assertEqual(rc, 2)
            printed = "".join(call.args[0] for call in out.write.call_args_list)
            self.assertIn("无效单屏范围", printed)
            self.assertFalse((tmp / "polish").exists())
            self.assertFalse((tmp / "polish-log.md").exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_polish_rejects_contradictory_scope_and_png_size_mismatch(self):
        base = {
            "mode": "screen", "selector": "#x", "screenScoped": True,
            "multiScreen": False, "screenCount": 1,
            "comparableAsSingleScreen": True, "reason": None,
            "viewport": "100x100",
            "renderedRect": {"x": 0, "y": 0, "w": 100, "h": 100},
        }
        variants = [
            ("reason_with_comparable", {"reason": "仍有问题"}),
            ("missing_count", {"screenCount": None}),
            ("bool_count", {"screenCount": True}),
            ("missing_screen_match", {"screen_data": "#other"}),
            ("viewport_mismatch", {"viewport": "90x90"}),
            ("png_size_mismatch", {}),
        ]
        for name, patch in variants:
            with self.subTest(case=name):
                tmp = Path(tempfile.mkdtemp(prefix="dw-v6-polish-bad-"))
                try:
                    page = tmp / "page.html"
                    page.write_text("<html><body>page</body></html>", encoding="utf-8")
                    polish = load_module(f"dw_polish_v6_{name}", POLISH)
                    scope = dict(base)
                    screen_data = "#x"
                    for k, v in patch.items():
                        if k == "screen_data":
                            screen_data = v
                        elif k == "screenCount" and v is None:
                            scope.pop("screenCount", None)
                        else:
                            scope[k] = v

                    def fake_run(cmd, **kwargs):
                        audit = Path(cmd[cmd.index("--design-audit") + 1])
                        shot = Path(cmd[cmd.index("--shot") + 1])
                        audit.write_text(json.dumps({
                            "errors": [], "scope": scope, "screen": screen_data,
                        }), encoding="utf-8")
                        shot.write_bytes(PNG_1PX)  # 1x1 与 renderedRect 100x100 不一致
                        return types.SimpleNamespace(returncode=0, stderr="", stdout="")

                    with mock.patch.object(polish.subprocess, "run", side_effect=fake_run):
                        with mock.patch("sys.stdout") as out:
                            rc = polish.cmd_shot(argparse.Namespace(
                                file=str(page), viewport=(900, 500), screen="#x",
                                wait=50))
                    self.assertEqual(rc, 2)
                    printed = "".join(call.args[0] for call in out.write.call_args_list)
                    self.assertTrue(
                        "无效单屏范围" in printed or "无效单屏截图" in printed, printed)
                    self.assertFalse((tmp / "polish").exists())
                    self.assertFalse((tmp / "polish-log.md").exists())
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)


class ScopeComparatorTest(unittest.TestCase):
    def test_scope_comparable_requires_complete_consistent_scope(self):
        dl = load_module("dw_design_lint_scope_cmp", DESIGN_LINT)
        valid_screen = {
            "mode": "screen", "selector": "#a", "screenScoped": True,
            "multiScreen": False, "screenCount": 1,
            "comparableAsSingleScreen": True, "reason": None,
        }
        self.assertEqual(dl._scope_comparable({"scope": valid_screen}, "#a"),
                         (True, ""))
        bad_cases = [
            ("missing", {}),
            ("comparable_string", {"scope": valid_screen | {"comparableAsSingleScreen": "true"}}),
            ("reason_present", {"scope": valid_screen | {"reason": "多屏"}}),
            ("multi_missing", {"scope": {k: v for k, v in valid_screen.items() if k != "multiScreen"}}),
            ("multi_true", {"scope": valid_screen | {"multiScreen": True}}),
            ("count_missing", {"scope": {k: v for k, v in valid_screen.items() if k != "screenCount"}}),
            ("count_bool", {"scope": valid_screen | {"screenCount": True}}),
            ("count_two", {"scope": valid_screen | {"screenCount": 2}}),
            ("scoped_false", {"scope": valid_screen | {"screenScoped": False}}),
            ("selector_missing", {"scope": valid_screen | {"selector": None}}),
            ("selector_mismatch", {"scope": valid_screen}),
            ("unknown_mode", {"scope": valid_screen | {"mode": "unknown"}}),
        ]
        for name, facts in bad_cases:
            with self.subTest(case=name):
                screen = "#other" if name == "selector_mismatch" else "#a"
                ok, reason = dl._scope_comparable(facts, screen)
                self.assertFalse(ok, name)
                self.assertTrue(reason, name)

    def test_collect_rejects_conflicting_scope_sources(self):
        dl = load_module("dw_design_lint_scope_conflict", DESIGN_LINT)
        tmp = Path(tempfile.mkdtemp(prefix="dw-v6-lint-conflict-"))
        try:
            page = tmp / "page.html"
            page.write_text("<html><body>x</body></html>", encoding="utf-8")
            top = {
                "mode": "screen", "selector": "#a", "screenScoped": True,
                "multiScreen": False, "screenCount": 1,
                "comparableAsSingleScreen": True, "reason": None,
            }
            nested = dict(top, selector="#b")
            with mock.patch.object(dl, "_audit_once", return_value=(
                {"scope": top, "facts": {"scope": nested, "errors": []}}, Path("/dev/null")
            )):
                out = dl.collect([str(page)])
            self.assertIn("scope 来源冲突", out[0].get("fatal", ""))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class PolishLogParserTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dw-v6-polish-log-"))
        self.mod = load_module("dw_polish_log_v6", POLISH)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_unfilled_rounds_parse_v6_fields_without_crossing_headings(self):
        log = self.tmp / "polish-log.md"
        log.write_text(
            "# 打磨记录\n\n"
            "## page.html · 第 1 轮 · 2026-12-17\n\n"
            "问题（最伤的一处）：\n\n"
            "改动（改前→改后）：\n\n"
            "同条件复看（保留或撤销）：\n\n"
            "## page.html · 第 2 轮 · 2026-12-17\n\n"
            "问题：层级不清\n中段说明\n"
            "改动：调整标题层级\n"
            "同条件复看：同设备保留\n\n"
            "## page.html · 第 3 轮 · 2026-12-17\n\n"
            "问题：按钮太挤\n"
            "改动：\n\n"
            "同条件复看：未改\n",
            encoding="utf-8")
        self.assertEqual(self.mod.unfilled_rounds(log, "page.html"), [1, 3])
        proc = subprocess.run([os.sys.executable, str(POLISH), "log", str(self.tmp)],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("第 1、3 轮没写问题/改动", proc.stdout)
        # 第 2 轮正文里的「中段说明」不能被当成第 3 轮的改动内容
        self.assertEqual(self.mod.unfilled_rounds(log, "other.html"), [])

    def test_filled_v6_round_passes(self):
        log = self.tmp / "polish-log.md"
        log.write_text(
            "## page.html · 第 1 轮 · 2026-12-17\n\n"
            "问题：首屏读数不突出\n改动：放大主读数组件\n同条件复看：同数据同设备保留\n",
            encoding="utf-8")
        self.assertEqual(self.mod.unfilled_rounds(log, "page.html"), [])
        proc = subprocess.run([os.sys.executable, str(POLISH), "log", str(self.tmp)],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
