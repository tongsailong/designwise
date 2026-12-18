#!/usr/bin/env python3
"""test_prompts_contract.py — test-prompts.json（人工验收清单）的 V6 口径契约测试。

只校验「能被解析、字段完整、ID 连续、无已废止旧流程表述、阶段与文件引用可解析、
V6 核心验收场景仍在」。它锁结构与字面，不判断语义；措辞是否准确由真实使用与独立复核确认。
"""
import json
import os
import re
import unittest

import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROMPTS = os.path.join(ROOT, "test-prompts.json")
SKILL = os.path.join(ROOT, "SKILL.md")

KEYS = {"id", "prompt", "expected", "tests"}

# 已废止的旧流程表述（不得出现在 expected/tests；prompt 是用户话术，不扫描）。
DEPRECATED = (
    "L1 四步", "L2", "L3", "单一最佳方案", "恰好 3 个方向", "三张真实图片",
    "失败关闭六条件", "生图前预审", "预审不选方向", "Copilot 裁决", "call_gpt",
    "bridge_evidence", "阶段 7", "0–7", "G7", "gpt-visual-workflow.md",
    "direction-gpt-path.md", "direction-strategy.md", "direction_divergence.py",
    "prompt_lint.py", "concept-index", "concept-prompts.md", "ui-demo-animation.md",
    "storyboard-basics.md", "launch-film-director-notes.md", "check-assets.py",
    "design-gate", "hyperframes", "deck_index", "render-video.js", "export_deck",
    "html2pptx", "huashu-gpt-image", "check-ui.mjs --ledger", "identity-frames",
    "按场景决定", "默认 3 个独立结构假设", "1 个最优方向",
    "Copilot 只做治理", "不默认发起认知咨询", "DesignWise 不调度",
    "审美咨询完全可选", "设计任务不需要 GPT 参与",
    "每方向一轮打磨", "六张方向卡", "三逻辑各两候选", "三方向门",
    "最佳设计师×2", "现实参照×2", "秒数轮盘×2",
    "--ignore-layout 跳过",
)

# 核心场景必须仍被覆盖：判据短语必须出现在某条 expected 中。
REQUIRED_COVERAGE = {
    # SG0 / 事实
    "页面-状态地图": "页面-状态地图",
    "稳定 id 与三类对象": "稳定 id",
    "出处到 file:line": "file:line",
    "文档规则与 UI 冲突待决": "文档规则 ≠ UI 路径",
    "不可变约束与可探索结构": "不可变约束与可探索结构",
    "产品三问": "产品三问",
    "原生可行性前置": "原生可行性前置检查",
    "范围冻结": "范围冻结",
    "coverage 初版": "coverage.json",
    # V6 原生优先与 HTML 可选
    "原生代表任务切片优先": "原生代表任务切片优先",
    "HTML 可选不强制": "HTML 可选不强制",
    "单一流程不建平行流程": "不建平行 native workflow",
    "原生运行条件核实": "核实工程/设备/数据/授权",
    "SG3 同一组证据两视角": "同一组真实证据的两个视角",
    "SG4 体验成立后冻结": "体验成立后 SG4 才冻结",
    "原生不强制 HTML 七件套": "原生不强制 HTML 七件套/APK",
    "native-runtime 声明": "native-runtime",
    "deferred-native": "deferred-native",
    "skip HTML artifacts": "native-first-artifacts-skipped",
    # 方向选择
    "默认 2–3 候选": "默认 2–3 个可比较候选",
    "单方向依据": "单方向依据",
    "机制差异": "机制差异",
    "颜色不算差异": "颜色/字体不算机制差异",
    "用户选择停下": "停等用户选择原话",
    "不代选": "不代选",
    "direction-approved": "direction-approved",
    "合法豁免": "合法豁免",
    "同条件": "同数据同设备同初始态",
    "全部拒绝/融合": "拼图不是融合",
    "不伪造用户选择": "不把 ZCode/GPT 倾向写成用户选择",
    # 原生工艺
    "查看即完成": "查看即完成",
    "零主动作": "零主动作",
    "native-craft 四问": "native-craft 四问",
    "数字与单位": "数字单位",
    "预测降级/缺测": "预测降级",
    "直接操作": "控件靠近受控数据",
    "滚动状态连续": "区分正常滚动与永久遮挡",
    "状态与设备": "大字号 1.0/1.6/2.0",
    "dp/sp": "dp/sp 不照抄 CSS px",
    "触控 48dp": "48dp",
    "跨页迁移": "跨页迁移",
    # 工具盲区
    "check-ui --screen": "check-ui.mjs --screen",
    "compare 拒绝多屏": "compare 拒绝多屏",
    "ignore-layout 弃用": "--ignore-layout 已弃用",
    "骨架始终比较": "骨架始终比较",
    "same-skeleton 信号": "same-skeleton",
    "rounds 删除": "删除固定轮次与最伤三处配额",
    "打磨环": "问题→改动→同条件复看→保留或撤销",
    "design_lint compare": "design_lint.py compare",
    "ref_card compare": "ref_card.py compare",
    # 评审/握手/验收
    "六维与 App 三项": "六维 + App 三项",
    "原生工艺四问": "原生工艺四问",
    "SG4 冻结字段": "status=frozen",
    "十类规范域": "十类规范域",
    "Intent 可观察条件": "observable_pass",
    "Intent-to-Code": "Intent-to-Code 映射",
    "实现映射字段": "project_root",
    "impl_crosscheck": "impl_crosscheck.py",
    "token 换肤不算落地": "token 换肤不算落地",
    "七维验收": "七维验收",
    "四条事实轴": "四条事实轴",
    "targets 核销": "targets scope::observable",
    "原生证据类型": "仅原生证据类型",
    "HTML 不作原生证据": "HTML 截图、静态源码不能充作原生验收证据",
    "动态不能以截图替代": "静态图不能证明点击/滚动/动效/触觉",
    "六类根因": "六类根因",
    "开放缺陷只能 PARTIAL": "open 缺陷只能 PARTIAL",
    "未验证如实保留": "NOT_VERIFIED",
    # 竞品、GPT、素材
    "竞品机制学习": "从真实截图提炼机制",
    "看不到的交互": "看不到的交互 NOT_VERIFIED",
    "GPT 原生页阶段诊断": "原生代表页阶段诊断",
    "真实像素": "真实像素单屏",
    "gpt-cognition-loop": "gpt-cognition-loop",
    "视觉核验": "visual_understanding_check",
    "处置三态": "ADOPTED/MODIFIED/REJECTED",
    "认知记录校验": "cognition_record.py verify",
    "GPT 非审批": "不是审批",
    "Prompt 共创": "Prompt 共创",
    "完整优化版 Prompt": "完整优化版 Prompt",
    "素材能力分档": "materials.md",
    "真实图片网关": "zcode_image.py",
    "T1/T0": "T0",
    "素材清单": "asset-manifest.json",
    "App Store 规格": "1320×2868",
    "App Store 渲染": "appstore_render.py",
    # 产品原则、身份、Copilot、范围
    "原则顺序": "有用 → 好懂 → 舒服 → 有意义",
    "心理三点非第五层": "痛点/爽点/痒点不是第五层",
    "游戏化是手段": "游戏化是手段不是目标",
    "差异化不靠换色": "换色不算差异化",
    "Copilot 不裁决": "不做设计裁决",
    "治理与认知独立": "认知咨询不要求治理合同",
    "只做 App UI": "只做 App UI",
    "范围外说明": "不在范围内",
    "规则不降安全": "全局安全授权不放宽",
    "Git 需授权": "Git 交付需明确授权",
}

STAGES = {"0", "1", "2", "3", "4", "5", "6"}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load_prompts():
    with open(PROMPTS, encoding="utf-8") as fh:
        return json.load(fh)


def stage_numbers_in_skill(skill):
    """从 SKILL.md 的流程表取阶段编号（V6 使用 | **SGN ... |）。"""
    return set(re.findall(r"^\| \*\*SG(\d) ", skill, re.M))


class PromptsContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_prompts()
        cls.skill = read(SKILL)
        cls.blob = " ".join(e["expected"] + " " + e["tests"] for e in cls.entries)

    def test_01_schema_is_unchanged(self):
        self.assertIsInstance(self.entries, list)
        self.assertGreaterEqual(len(self.entries), 20, "验收场景数量不足")
        for entry in self.entries:
            self.assertEqual(set(entry), KEYS, "id=%s 字段集变化" % entry.get("id"))
            for key in ("prompt", "expected", "tests"):
                self.assertIsInstance(entry[key], str)
                self.assertTrue(entry[key].strip(), "id=%s %s 为空" % (entry["id"], key))
            self.assertGreaterEqual(len(entry["expected"]), 60, "id=%s expected 过短" % entry["id"])
            self.assertGreaterEqual(len(entry["tests"]), 20, "id=%s tests 过短" % entry["id"])

    def test_02_ids_unique_and_contiguous(self):
        ids = [entry["id"] for entry in self.entries]
        self.assertTrue(all(isinstance(i, int) for i in ids), "id 必须是整数")
        self.assertEqual(len(set(ids)), len(ids), "id 重复：%s" % ids)
        self.assertEqual(ids, list(range(1, len(ids) + 1)), "id 应从 1 连续编号")

    def test_03_no_deprecated_flow_wording(self):
        for entry in self.entries:
            blob = entry["expected"] + " " + entry["tests"]
            for phrase in DEPRECATED:
                self.assertNotIn(phrase, blob, "id=%s 残留废止表述《%s》" % (entry["id"], phrase))

    def test_04_v6_direction_gate_is_inherited(self):
        for phrase in ("方向选择门", "可比较候选", "机制差异", "单方向依据",
                       "direction-approved", "用户选择", "不代选", "豁免",
                       "design_lint.py compare", "ref_card.py compare",
                       "原生代表任务切片优先", "HTML 可选不强制"):
            self.assertIn(phrase, self.blob, "缺少 V6 方向/路线判据：%s" % phrase)
        for weak in ("按场景决定", "默认 3 个独立结构假设", "1 个最优方向"):
            self.assertNotIn(weak, self.blob, "残留旧方向数策略：%s" % weak)

    def test_05_stage_references_resolve(self):
        defined = stage_numbers_in_skill(self.skill)
        self.assertEqual(defined, STAGES, "SKILL.md 流程表阶段编号不是 0–6：%s" % sorted(defined))
        for ref in sorted(set(re.findall(r"阶段\s*(\d)", self.blob))):
            self.assertIn(ref, STAGES, "引用了不存在的阶段「阶段 %s」" % ref)

    def test_06_file_references_resolve(self):
        pattern = r"(?:references|assets|scripts)/[\w./-]+\.(?:md|jsx|py|mjs)"
        refs = set(re.findall(pattern, self.blob))
        self.assertTrue(refs, "清单没有引用任何实际文件")
        for rel in sorted(refs):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), "引用了不存在的文件：%s" % rel)

    def test_07_required_scenarios_still_covered(self):
        for name, phrase in REQUIRED_COVERAGE.items():
            self.assertTrue(
                phrase in self.blob,
                "缺少验收场景：%s（找不到判据短语「%s」）" % (name, phrase),
            )

    def test_08_lists_out_of_scope_without_building_it(self):
        entry = next(e for e in self.entries if "幻灯片" in e["prompt"])
        self.assertIn("不在范围内", entry["expected"])
        self.assertIn("视频", entry["expected"])
        self.assertIn("生产级 Web App", entry["expected"])

    def test_08b_mechanical_pass_scenario_requires_native_review(self):
        entry = next(e for e in self.entries if "脚本也都绿了" in e["prompt"])
        for phrase in ("七维验收", "四条事实轴", "原生证据仅限", "静态图不能证明点击/滚动/动效/触觉"):
            self.assertIn(phrase, entry["expected"])

    def test_09_coverage_vocabulary_matches_skill(self):
        blob = (self.blob.lower()
                .replace("not tested", "not-tested")
                .replace("not applicable", "not-applicable"))
        for value in ("rendered", "deferred-native", "not-applicable",
                      "pass", "fail", "not-tested"):
            self.assertIn(value, self.skill, "SKILL.md 缺少 coverage 枚举 %s" % value)
            self.assertIn(value, blob, "验收清单缺少 coverage 枚举 %s" % value)
        self.assertIn("designwise-coverage/v1", self.skill, "SKILL.md 缺少 schema 标识")

    def test_10_decision_is_not_outsourced(self):
        self.assertIn("不拥有设计决策权", self.blob)
        self.assertIn("用户选择", self.blob)
        self.assertIn("不代选", self.blob)
        self.assertIn("只给建议", self.blob)
        for entry in self.entries:
            for phrase in ("由 Copilot 决定", "等待远程模型", "SOL 裁决"):
                self.assertNotIn(phrase, entry["expected"] + entry["tests"],
                                 "id=%s 把设计裁决外置" % entry["id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
