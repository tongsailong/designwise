#!/usr/bin/env python3
"""App UI 单一标准流程的 V7 文档契约测试（DesignWise 7.0）。

守的是 V7 重构后的稳定契约：

1. 单一流程 SG0–SG6：产品事实 → 产品/竞品研究 → 设计理念/艺术指导 → GPT Image 视觉创作与用户方向选择
   → 方向深化/设计体系/视觉还原基线 → 原生代表任务切片/同条件评审/体系冻结 → 原生扩展/真机验收。
2. 视觉创作默认由真实 GPT Image 高保真设计稿承担（创意探索/方向深化/精确制作；1..N 按需，不机械数量；
   取消必须先用代码/HTML 制作候选的限制）；真实 meta/prompt/sha256 绑定；失败如实记录。
3. 方向选择门：保留用户选择与三种合法豁免；不代选；`direction-approved.md` 在展示并取得选择前不得创建。
4. 原生工艺四问与同条件最小证据；SG5 两视角共用同一组证据；体验成立后才冻结；SG6 七维验收。
5. 工具盲区修复契约：`check-ui.mjs --screen`、`design_lint.py compare` 骨架始终比较/拒绝多屏、`polish.py --screen`。
6. 保留：六维+App 三项、工程/证据真实性、Copilot 治理与 GPT 认知分离、coverage/native-contract/证据绑定、
   视觉身份与产品原则、范围与渐进加载、不把单一产品规则固化为通用规范。

这些是文档契约测试：读真实文件、检查规则内容与跨文档一致性，不执行完整渲染、不调模型。
绿色只证明规则被写下与关键工具契约在源码中存在，不证明真实设计质量。
"""
import importlib.util
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

STAGES = {"0", "1", "2", "3", "4", "5", "6"}
RETIRED_PATHS = (
    "gpt-visual-workflow.md", "direction-gpt-path.md", "slide-decks.md", "editable-pptx.md",
    "pptx-from-rendered-html.md", "ui-demo-animation.md", "storyboard-basics.md",
    "camera-language.md", "cinematic-patterns.md", "launch-film-director-notes.md",
    "voiceover-pipeline.md", "audio-design-rules.md", "sfx-library.md", "video-export.md",
    "ai-video-review.md", "scene-templates.md", "animation-best-practices.md",
    "animation-pitfalls.md", "gsap-recipes.md", "hyperframes-backend.md",
    "apple-gallery-showcase.md", "hero-animation-case-study.md", "render-video.js",
    "render-narration.sh", "mix-voiceover.sh", "add-music.sh", "convert-formats.sh",
    "sfx-cues.sh", "export_deck_pdf.mjs", "export_deck_pptx.mjs", "export_deck_stage_pdf.mjs",
    "gen_deck_thumbs.mjs", "html2pptx.js", "narrate-pipeline.mjs", "pptx_from_rendered.py",
    "verify-video.sh", "design-gate-check.js", "design-gate-hook.sh",
    "design-gate-hook-hyperframes.sh", "check-assets.py", "assets/animations.jsx",
    "assets/deck_stage.js", "assets/deck_index.html", "assets/cursor.jsx",
    "assets/macos_window.jsx", "assets/browser_window.jsx", "assets/showcases",
    "assets/bgm-", "scripts/cloud/",
)
CORE_REFS = (
    "references/directions.md", "references/polish-loop.md", "references/native-craft.md",
    "references/routing-table.md", "references/app-visual-workflow.md", "references/workflow.md",
)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def section(text, heading, level=3):
    lines = text.splitlines()
    marker = "#" * level + " " + heading
    start = next((i for i, line in enumerate(lines) if line.startswith(marker)), None)
    if start is None:
        raise AssertionError("section not found: %r" % heading)
    end = len(lines)
    pat = re.compile(r"^#{1,%d} " % level)
    for i in range(start + 1, len(lines)):
        if pat.match(lines[i]):
            end = i
            break
    return "\n".join(lines[start:end])


class SingleFlowContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.workflow = read("references/workflow.md")
        cls.appwf = read("references/app-visual-workflow.md")
        cls.routing = read("references/routing-table.md")

    def test_01_one_flow_and_scope_scaled_depth(self):
        self.assertIn("一条流程 SG0–SG6", self.skill)
        self.assertIn("不设 L1/L2/L3", self.skill)
        self.assertIn("局部修正", self.skill)
        self.assertIn("整机 / 新体系 / 重大重设计", self.skill)

    def test_02_stage_table_is_the_single_authority(self):
        defined = set(re.findall(r"^\| \*\*SG(\d) ", self.skill, re.M))
        self.assertEqual(defined, STAGES)
        self.assertIn("阶段、产物与证据门", section(self.skill, "2.1 阶段、产物与证据门"))
        for bad in ("SG7", "阶段 7", "G7", "0–7"):
            self.assertNotIn(bad, self.skill)

    def test_03_workflow_and_app_workflow_defere_to_skill(self):
        self.assertIn("不是第二套流程", self.workflow)
        self.assertIn("以 `SKILL.md` 为准", self.workflow)
        self.assertIn("不是第二套流程", self.appwf)
        self.assertIn("以 `SKILL.md` 的阶段契约修正本文件", self.appwf)
        for i in range(7):
            self.assertRegex(self.appwf, r"## \d+\. SG%d " % i)

    def test_04_entry_and_iteration_reuse(self):
        entry = section(self.skill, "2.2 从哪进入（按产物成熟度）")
        for phrase in ("SG0", "SG1", "SG2", "SG3", "SG4", "SG5", "direction-approved.md",
                       "不重做已有效方向创作", "判不准按更高阶段处理", "局部修改"):
            self.assertIn(phrase, entry)
        self.assertIn("局部修改/既有设计还原", self.skill)
        self.assertIn("不重走方向门", self.skill)

    def test_05_gpt_image_led_and_native_first(self):
        for blob in (self.skill, self.workflow, self.appwf, self.routing):
            self.assertIn("原生代表任务切片", blob)
        self.assertIn("GPT Image 主导", self.skill)
        self.assertIn("取消创作阶段必须先用代码制作候选的限制", self.skill)
        self.assertIn("HTML 是原型/表达，不是产品", self.skill)
        self.assertIn("HTML 不得作为原生路线通过条件", self.appwf)
        for blob in (self.skill, self.routing):
            self.assertNotIn("HTML 是设计目标", blob)
        self.assertNotIn("三方向门 100%", self.skill)

    def test_06_removed_v5_forced_mechanisms(self):
        for phrase in ("最佳设计师×2", "现实参照×2", "秒数轮盘×2", "每方向一轮打磨",
                       "每轮只改最伤三处", "至少 2 轮",
                       "六张方向卡", "固定 4–6 屏", "默认 2–3 个可比较候选"):
            self.assertNotIn(phrase, self.skill, "SKILL.md 残留旧强制机制：%s" % phrase)
        self.assertIn("不设固定轮次", self.appwf)
        self.assertIn("不强制先做代码/HTML 候选", read("references/directions.md"))
        self.assertIn("取消创作阶段必须先用代码制作候选的限制", self.skill)

    def test_07_frontmatter_version(self):
        m = re.search(r"^version:\s*([0-9.]+)", self.skill, re.M)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "7.1.0")
        self.assertIn("description: DesignWise 7.1.0", self.skill)

    def test_08_v71_data_viewport_structure_mechanisms(self):
        art = read("references/art-direction.md")
        gen = read("references/image-generation.md")
        dirs = read("references/directions.md")
        cog = read("references/gpt-cognition-loop.md")
        for phrase in ("数据粒度与视觉映射（V7.1）", "目标视口与源图核验（V7.1）",
                       "结构问题回 SG2/SG3（V7.1）", "业务功能保留（V7.1）",
                       "42. **业务可达、视口与结构重构（V7.1）**"):
            self.assertIn(phrase, self.skill)
        self.assertIn("## 4.1 数据粒度、视觉编码与业务可达（V7.1）", art)
        for phrase in ("粒度先于图形", "视觉编码声明", "业务可达不是事实堆叠"):
            self.assertIn(phrase, art)
        for phrase in ("生成前检查与生成后核对", "结构问题不是局部编辑",
                       "源图尺寸/比例与裁切核验", "母题可跨页，构图不复制",
                       "无粒度却画峰谷/趋势"):
            self.assertIn(phrase, gen)
        for phrase in ("无逐时/逐日等粒度不画对应曲线/峰谷/趋势",
                       "结构问题不是局部修图", "视口/裁切失败"):
            self.assertIn(phrase, dirs)
        for phrase in ("实际发送 Prompt 即最终 Prompt", "视觉概念 ≠ 精确数据/交互"):
            self.assertIn(phrase, cog)
        for phrase in ("数据粒度", "视觉编码"):
            self.assertIn(phrase, self.appwf)
            self.assertIn(phrase, dirs)
        self.assertIn("结构问题回 SG2/SG3", self.appwf)
        self.assertIn("回 SG2 重推意图、SG3 重写 Prompt", dirs)
        self.assertIn("结构问题（任务关系/信息层级/母题/数据语义）回 SG2", self.workflow)


class DirectionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.dirs = read("references/directions.md")
        cls.checker = read("scripts/check-deliverables.py")
        cls.gen = read("references/image-generation.md")

    def test_01_gpt_image_three_modes(self):
        for phrase in ("创意探索", "方向深化", "精确制作", "最小集", "1..N", "不机械数量",
                       "真实调用 GPT Image", "高保真", "停等用户选择原话", "合法豁免"):
            self.assertIn(phrase, self.dirs)
        self.assertIn("三种工作模式", self.dirs)
        self.assertIn("不强制先做代码", self.dirs)
        self.assertIn("创意探索", self.gen)
        self.assertIn("方向深化", self.gen)
        self.assertIn("精确制作", self.gen)

    def test_02_mechanism_difference_not_style(self):
        for phrase in ("产品形态", "任务关系", "信息架构", "交互机制", "视觉论点"):
            self.assertIn(phrase, self.dirs)
        self.assertIn("颜色/字体/风格名/装饰变化不算机制差异", self.dirs)
        self.assertIn("只换颜色/字体/风格名不构成机制差异", self.skill)
        self.assertIn("不伪造多个方向", self.dirs)

    def test_03_user_selection_gate_and_exemptions(self):
        for phrase in ("100% 不可静默跳过", "停等用户选择原话", "融合", "全部拒绝",
                       "用户本次明说跳过", "同项目已选定方向后的迭代", "非设计机械操作",
                       "GPT/Copilot 只给建议", "不能投票、代选或审批"):
            self.assertIn(phrase, self.dirs)
        self.assertIn("`direction-approved.md` 在展示并取得选择", self.dirs)
        self.assertIn("不得用 GPT 咨询、自评、固定数量", self.skill)

    def test_04_records_generation_binding_and_default_answer(self):
        for phrase in ("设计稿路径", "sha256", "meta_file", "prompt_file", "prompt_sha256",
                       "request_id", "model", "designwise-image-meta/v1", "status: ok",
                       "默认答案测试", "换到同类产品是否仍成立", "能否被截图检验", "去掉是否变差",
                       "是否只是更贵的默认值"):
            self.assertIn(phrase, self.dirs)
        self.assertIn("默认答案测试", self.skill)
        self.assertIn("_concept_generation_bound", self.checker)
        self.assertIn("directions-generation-unbound", self.checker)
        self.assertIn("directions-mode-invalid", self.checker)

    def test_05_failure_handling(self):
        for phrase in ("换皮/同骨架", "全拒绝", "融合", "没有可运行原生条件", "跳过展示",
                       "生成失败", "不用代码绘图"):
            self.assertIn(phrase, self.dirs)

    def test_06_no_legacy_forcing(self):
        for old in ("default 2–3 comparable candidates", "directions-three-missing",
                    "direction-candidates-fewer-than-three",
                    "DEFAULT 2–3"):
            self.assertNotIn(old, self.dirs + self.checker)
        self.assertIn("directions-single-direction-unreasoned", self.checker)
        self.assertIn("native-first-artifacts-skipped", self.checker)
        self.assertNotIn("directions-candidates-missing（", self.checker)
        self.assertIn("1..N 按需", self.skill)


class NativeCraftContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.craft = read("references/native-craft.md")
        cls.polish = read("references/polish-loop.md")
        cls.routing = read("references/routing-table.md")

    def test_01_native_craft_exists_and_small(self):
        self.assertLess(len(self.craft.encode("utf-8")), 20000)
        self.assertIn("四问", self.craft)
        self.assertIn("references/native-craft.md", self.skill)
        self.assertIn("references/native-craft.md", self.routing)

    def test_02_four_questions(self):
        for phrase in ("Q1 此刻用户要知道什么", "Q2 视线如何完成阅读",
                       "Q3 用户直接操作哪个对象", "Q4 换状态和设备还成立吗"):
            self.assertIn(phrase, self.craft)
        self.assertIn("原生工艺四问", self.skill)
        self.assertIn("此刻用户要知道什么", self.skill)
        self.assertIn("换状态和设备还成立吗", self.skill)

    def test_03_view_complete_zero_action(self):
        for phrase in ("零主动作", "查看即完成", "授权/设置入口", "营销", "过度装饰"):
            self.assertIn(phrase, self.craft)
        self.assertIn("允许零主动作", self.skill)

    def test_04_numbers_and_data_semantics(self):
        for phrase in ("数字必须带语义与单位", "预测降级", "缺测画成 0", "比较基线"):
            self.assertIn(phrase, self.craft)
        self.assertIn("数字带单位/基线/范围", self.skill)

    def test_05_direct_manipulation_and_continuity(self):
        for phrase in ("控件靠近受控对象", "返回保留", "弹层", "底栏", "动效解释变化",
                       "触觉", "NOT_VERIFIED"):
            self.assertIn(phrase, self.craft)
        self.assertIn("自然滚动露边与永久遮挡区分", self.skill)

    def test_06_states_adaptation_cross_page(self):
        for phrase in ("大字号", "安全区", "跨页迁移", "dp/sp", "48dp", "减少动态"):
            self.assertIn(phrase, self.craft)
        self.assertIn("跨页单位/组件/导航语义一致", self.skill)

    def test_07_same_condition_and_minimal_evidence(self):
        for phrase in ("同数据/同设备/同初始态", "最小原生证据集合", "真实像素单屏",
                       "连续交互记录", "动效/触觉", "修前后对照", "coverage.json",
                       "evidence_facts.py"):
            self.assertIn(phrase, self.craft)
        self.assertIn("同条件比较", self.craft)

    def test_08_no_new_ledger_or_scoring(self):
        for phrase in ("不新增第二套账本", "不新增评分", "工具只给事实"):
            self.assertIn(phrase, self.craft)


class ToolBlindSpotContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checkui = read("scripts/check-ui.mjs")
        cls.lint = read("scripts/design_lint.py")
        cls.polish_py = read("scripts/polish.py")
        cls.skill = read("SKILL.md")

    def test_01_checkui_screen_scope(self):
        for phrase in ("--screen", "SCREEN_SELECTOR", "scopeError", "comparableAsSingleScreen",
                       "multiScreen", "screenScoped"):
            self.assertIn(phrase, self.checkui)
        self.assertIn("--screen <selector>", self.skill)

    def test_02_design_lint_no_ignore_layout_bypass(self):
        self.assertIn("--screen", self.lint)
        self.assertIn("comparableAsSingleScreen", self.lint)
        self.assertIn("已弃用", self.lint)
        self.assertIn("不可作单屏比较", self.lint)
        self.assertNotIn("if not ignore_layout:", self.lint)

    def test_03_polish_screen_and_v6_log(self):
        self.assertIn("--screen", self.polish_py)
        for phrase in ("问题（最伤的一处或多处", "改动（改前→改后", "同条件复看"):
            self.assertIn(phrase, self.polish_py)
        self.assertIn("polish.py shot --screen", self.skill)

    def test_04_skill_and_docs_describe_single_screen_rule(self):
        self.assertIn("工具给事实、单屏不混用", self.skill)
        self.assertIn("check-ui.mjs --screen", self.skill)
        self.assertIn("不再用 `--ignore-layout` 跳过骨架", self.skill)
        self.assertIn("单屏", read("references/polish-loop.md"))

    def test_05_no_showboard_single_screen_confusion(self):
        appwf = read("references/app-visual-workflow.md")
        self.assertIn("展示板仅展示", appwf)
        self.assertIn("comparableAsSingleScreen=false", appwf)
        self.assertIn("check-ui.mjs --screen", read("references/routing-table.md"))


class ReviewContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.polish = read("references/polish-loop.md")
        cls.appwf = read("references/app-visual-workflow.md")

    def test_01_v7_polish_loop(self):
        for phrase in ("问题 → 改动 → 同条件复看 → 保留或撤销", "删除固定", "停止判据",
                       "回退判据", "同条件比较"):
            self.assertIn(phrase, self.polish)
        self.assertIn("不设固定轮次", self.skill)

    def test_02_same_evidence_two_views(self):
        for phrase in ("SG5-A 体验与视觉观察", "SG5-B 设计意图/平台可行性与迁移",
                       "两视角", "共用同一组真实证据", "致命项清零"):
            self.assertIn(phrase, self.skill)
        self.assertIn("共用同一组真实证据", self.appwf)

    def test_03_six_dimensions_and_app_three_checks(self):
        for phrase in ("六维（上游原版", "App UI 三项附加检查", "状态完整性",
                       "交互真实性", "原生可实现性与适配风险", "原生质感与体验附加检查"):
            self.assertIn(phrase, self.skill)

    def test_04_six_root_causes(self):
        for cause in ("product_design", "visual_language", "interaction_design",
                      "native_handoff", "native_implementation", "platform_device_adaptation"):
            self.assertIn(cause, self.polish)
            self.assertIn(cause, self.skill)
        self.assertIn("回 SG1–SG3", self.polish)


class HandoffImplementationAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.appwf = read("references/app-visual-workflow.md")

    def test_01_sg4_draft_sg5_freeze_after_experience_held(self):
        for phrase in ("SG4 方向深化", "SG5 原生代表任务切片", "体验成立后才冻结",
                       "status=frozen", "十类规范域", "observable_pass", "requires_motion_demo=true",
                       "原生路线不要求 HTML 七件套/APK"):
            self.assertIn(phrase, self.appwf)
        self.assertIn("体验成立后才冻结", self.skill)
        self.assertIn("SG4 起草", self.skill)

    def test_02_sg6_intent_to_code(self):
        for phrase in ("Intent-to-Code", "project_root", "baseline_ref", "code_refs[]",
                       "change_type", "changed_scopes", "preservation", "impl_crosscheck.py",
                       "只改 token/颜色/圆角/字体不算结构/行为完成", "禁止把 HTML 嵌入 App",
                       "48dp"):
            self.assertIn(phrase, self.appwf)
        self.assertIn("impl_crosscheck.py", self.skill)

    def test_03_sg6_acceptance(self):
        for phrase in ("Visual Craft", "Native Feel", "Interaction Craft", "Motion Craft",
                       "Component Craft", "Accessibility", "Device Adaptation",
                       "device_screenshot", "screen_recording", "motion_keyframes",
                       "runtime_observation", "haptic_observation", "scope::observable",
                       "NOT_VERIFIED", "NOT_TESTED", "PARTIAL",
                       "HTML 截图、静态源码不能充作原生验收证据"):
            self.assertIn(phrase, self.appwf)
        self.assertIn("Native Craft Acceptance 七维", self.skill)

    def test_04_install_entry_and_no_vanity(self):
        for phrase in ("adb-auto-install.sh", "禁止裸 `adb install`", "设备序列号",
                       "不得用代码修改量/视觉变化%/页面数/测试数替代设计成功"):
            self.assertIn(phrase, self.appwf)


class CopilotAndGptContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.cop = read("references/copilot-integration.md")
        cls.gpt = read("references/gpt-cognition-loop.md")

    def test_01_copilot_governance_not_design_approver(self):
        for phrase in ("不做设计裁决", "不做设计判断、不做设计裁决", "不是审批节点",
                       "认知咨询不要求治理合同"):
            self.assertIn(phrase, self.cop)
        self.assertIn("不做设计裁决", self.skill)

    def test_02_gpt_cognition_loop_v7(self):
        for phrase in ("正式 Copilot", "原生代表任务切片诊断", "visual_understanding_check",
                       "ADOPTED", "cognition_record.py", "不代替用户选择",
                       "设计理念与艺术指导", "GPT Image", "证据边界"):
            self.assertIn(phrase, self.gpt)
        self.assertIn("重大设计原生代表页诊断", self.skill)
        self.assertIn("cognition_record.py verify", self.skill)

    def test_03_gpt_never_selects_direction(self):
        self.assertIn("不得代替用户选择", self.gpt)
        self.assertIn("不投票、不代选", self.skill)
        self.assertIn("不得用 GPT 咨询、自评、固定数量", self.skill)
        self.assertNotIn("由 GPT 决定方向", self.skill)

    def test_04_copilot_validation_boundary_kept(self):
        self.assertIn("copilot_verify_adapter.py", self.skill)
        self.assertIn("fallback", self.skill)
        self.assertIn("ruling_valid=false", self.skill)


class ProductAndIdentityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.pv = read("references/product-value.md")

    def test_01_product_principles_order(self):
        self.assertIn("有用 → 好懂 → 舒服 → 有意义", self.skill)
        self.assertIn("痛点/爽点/痒点", self.skill)
        self.assertIn("不是第五层", self.skill)
        self.assertIn("游戏化是手段", self.skill)
        self.assertIn("有用 → 好懂 → 舒服 → 有意义", self.pv)

    def test_02_precedence_and_safety(self):
        self.assertIn("项目规则优先", self.skill)
        self.assertIn("全局安全与授权", self.skill)
        self.assertIn("不得被放宽", self.skill)
        self.assertIn("质量要求", self.skill)

    def test_03_visual_identity_and_differentiation(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "references/visual-identity.md")))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "references/cross-product-differentiation.md")))
        self.assertIn("通用设计质量", self.skill)
        self.assertIn("按需，不是固定税", self.skill)
        blob = read("references/cross-product-differentiation.md")
        self.assertTrue("换色不算差异化" in blob or "不靠换色" in blob)

    def test_04_no_single_product_rule_hardcoded(self):
        self.assertIn("不把计步器或任何单一产品的具体规则固化为通用规范", self.skill)
        self.assertIn("单一产品", self.skill)


class CoverageAndEvidenceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.checker = read("scripts/check-deliverables.py")
        cls.appwf = read("references/app-visual-workflow.md")

    def test_01_coverage_schema_enums(self):
        for phrase in ("designwise-coverage/v1", "deferred-native", "not-applicable",
                       "native-runtime", "defer_reason", "native_verify: true",
                       "defects", "root_cause"):
            self.assertIn(phrase, self.skill)

    def test_02_native_route_skips_html_only_artifacts(self):
        self.assertIn('medium = dv.get("medium")', self.checker)
        self.assertNotIn('dv.get("media")', self.checker)
        self.assertIn("native-first-artifacts-skipped", self.checker)
        self.assertIn("原生路线以全部 `deferred-native`（单页/局部）或 `design_validation.medium=native-runtime`（多页/整机）声明", self.skill)

    def test_03_evidence_scripts_and_binding(self):
        for script in ("evidence_facts.py", "impl_crosscheck.py", "native_contract.py",
                       "cognition_record.py", "copilot_verify_adapter.py"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts", script)))
            self.assertIn(script, self.skill)
        self.assertIn("designwise-native-contract/v2", self.skill)
        self.assertIn("scope::observable", self.skill)

    def test_04_evidence_matrix_honest(self):
        for phrase in ("NOT_VERIFIED", "NOT_TESTED", "PARTIAL", "BLOCKED",
                       "HTML 截图、静态源码不能充作原生验收证据"):
            self.assertIn(phrase, self.appwf)


class ScopeRoutingAndDocsContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.routing = read("references/routing-table.md")

    def test_01_app_only_scope_and_retired_paths(self):
        self.assertIn("只做 App UI", self.skill)
        for word in ("幻灯片", "视频", "音频", "生产级 Web App", "纯代码重构"):
            self.assertIn(word, self.skill)
        for rel in RETIRED_PATHS:
            self.assertFalse(os.path.exists(os.path.join(ROOT, "references", rel)), rel)
            self.assertFalse(os.path.exists(os.path.join(ROOT, rel)), rel)
            self.assertNotIn(rel, self.skill)

    def test_02_all_references_catalogued_and_wired(self):
        refs = [n for n in sorted(os.listdir(os.path.join(ROOT, "references"))) if n.endswith(".md")]
        for name in refs:
            self.assertIn("references/" + name, self.routing, "未在 routing-table 编目：%s" % name)
        self.assertIn("references/native-craft.md", read("scripts/check-skill.py"))

    def test_03_routing_has_unique_authority_and_scenarios(self):
        self.assertIn("唯一权威", self.routing)
        for scenario in ("场景 N", "场景 A", "场景 B", "场景 C", "场景 D", "场景 E", "场景 F"):
            self.assertIn(scenario, self.routing)
        self.assertIn("禁止默认预加载全部", self.routing)
        self.assertIn("原生路线默认不加载 Web/HTML/showboard 规范", self.routing)
        self.assertIn("不建平行 native workflow", self.skill)
        self.assertIn("GPT Image", self.routing)
        self.assertNotIn("默认 2–3 个", self.routing)

    def test_04_readmes_and_docs(self):
        for rel in ("README.md", "README.en.md"):
            blob = read(rel)
            self.assertIn("7.1.0", blob, "%s 未更新版本" % rel)
            self.assertIn("SG0–SG6", blob, "%s 未写流程" % rel)
            self.assertIn("GPT Image", blob, "%s 未写 V7 主线" % rel)
        self.assertIn("原生", read("README.md"))
        self.assertIn("native", read("README.en.md").lower())

    def test_05_check_skill_passes(self):
        proc = subprocess.run([sys.executable, os.path.join("scripts", "check-skill.py")],
                              cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_06_core_refs_do_not_contradict_removed_commands(self):
        for rel in CORE_REFS:
            blob = read(rel)
            self.assertNotIn("compare dir-1.html dir-2.html dir-3.html --ignore-layout", blob)
            self.assertNotIn("六张方向卡", blob)
            self.assertNotIn("每方向一轮打磨", blob)
            self.assertNotIn("默认 2–3 个", blob)


if __name__ == "__main__":
    unittest.main(verbosity=2)
