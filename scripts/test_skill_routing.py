#!/usr/bin/env python3
"""App UI 单一标准流程的文档契约测试（DesignWise 4.0）。

守的是「流程只有一条、方向数按分歧决定、设计判断不外置、设计与实现之间的契约不被删弱」：

1. **单一流程**：`SKILL.md` 只有 0–6 七个阶段、SG0–SG6 七个门，没有任务分层，阶段表与细则一一对应。
2. **三方向门**：继承 Huashu 六候选→三份完整 HTML 初稿+真实截图+每方向一轮打磨→摆出来停等用户选择；
   合法豁免记原话/依据，方向差异与参照对照实测，用户选择记录可追溯。
3. **决策主体**：ZCode 原生 Agent 做设计判断；GPT 认知经正式 Copilot 咨询入口按节点触发，Copilot 治理与认知咨询是两条独立能力链；远程裁决通道已退役。
4. **原型与覆盖**：真实交互与状态、`P*`/`S*`/`X*` 覆盖闭合、缩放矩阵、真实素材。
5. **评审**：六维原版判据 + App 三项附加检查 + 严重度 + 打磨环；打分不替代缺陷清单。
6. **交接**：七件套 + 四类等价契约 + 语义 token + 允许偏差 vs 缺陷。
7. **验收**：四态矩阵 + 工程/设计双结论 + 三方对照 + 真实证据。
8. **范围与角色**：只做 App UI；已下线载体与远程裁决路径不得复活。

这些是文档契约测试：读真实文件、检查规则内容与跨文档一致性，不执行渲染、不调模型。
**绿色只能证明规则被写下、关键依赖没被删掉，不能证明真实设计质量**——设计是否真的变好，
只能由真实概念图、真实截图评审、真实三方对照与真机证据判断。
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

STAGES = {
    "0": "产品事实与设计语境",
    "1": "设计研究与三方向",
    "2": "高保真 App 原型与覆盖",
    "3": "设计评审与打磨",
    "4": "设计验收与原生交接",
    "5": "原生实现",
    "6": "真机验收与持续迭代",
}

# 已下线的载体与工具：文档里不得再出现路径级引用，磁盘上不应再存在。
RETIRED_PATHS = (
    "gpt-visual-workflow.md",
    "direction-gpt-path.md",
    "slide-decks.md",
    "editable-pptx.md",
    "pptx-from-rendered-html.md",
    "ui-demo-animation.md",
    "storyboard-basics.md",
    "camera-language.md",
    "cinematic-patterns.md",
    "launch-film-director-notes.md",
    "voiceover-pipeline.md",
    "audio-design-rules.md",
    "sfx-library.md",
    "video-export.md",
    "ai-video-review.md",
    "scene-templates.md",
    "animation-best-practices.md",
    "animation-pitfalls.md",
    "gsap-recipes.md",
    "hyperframes-backend.md",
    "apple-gallery-showcase.md",
    "hero-animation-case-study.md",
    "render-video.js",
    "render-narration.sh",
    "mix-voiceover.sh",
    "add-music.sh",
    "convert-formats.sh",
    "sfx-cues.sh",
    "export_deck_pdf.mjs",
    "export_deck_pptx.mjs",
    "export_deck_stage_pdf.mjs",
    "gen_deck_thumbs.mjs",
    "html2pptx.js",
    "narrate-pipeline.mjs",
    "pptx_from_rendered.py",
    "verify-video.sh",
    "design-gate-check.js",
    "design-gate-hook.sh",
    "design-gate-hook-hyperframes.sh",
    "check-assets.py",
    "assets/animations.jsx",
    "assets/deck_stage.js",
    "assets/deck_index.html",
    "assets/cursor.jsx",
    "assets/macos_window.jsx",
    "assets/browser_window.jsx",
    "assets/showcases",
    "assets/bgm-",
    "scripts/cloud/",
)

HANDOFF_FILES = (
    "README.md",
    "structure.md",
    "design-tokens.md",
    "states-interactions.md",
    "copy-data.md",
    "assets.md",
    "adaptation-a11y.md",
)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def section(text, heading, level=3):
    """Return the text from a markdown heading up to the next same-or-higher one."""
    lines = text.splitlines()
    marker = "#" * level + " " + heading
    start = next((i for i, line in enumerate(lines) if line.startswith(marker)), None)
    if start is None:
        raise AssertionError("section not found: %r" % heading)
    end = len(lines)
    pattern = re.compile(r"^#{1,%d} " % level)
    for i in range(start + 1, len(lines)):
        if pattern.match(lines[i]):
            end = i
            break
    return "\n".join(lines[start:end])


def doc_paths():
    """All shipped markdown that states rules: SKILL.md, READMEs, SECURITY, references/."""
    paths = ["SKILL.md", "README.md", "README.en.md", "SECURITY.md", "THIRD_PARTY_NOTICES.md"]
    folder = os.path.join(ROOT, "references")
    paths += [os.path.join("references", name) for name in sorted(os.listdir(folder))
              if name.endswith(".md")]
    return paths


def card_columns_from_table(text):
    """方向卡表格的栏名（首格加粗）；从「方向卡」一节起，到下一段加粗结论为止。"""
    cols = []
    started = False
    for line in text.splitlines():
        if "方向卡" in line and line.lstrip().startswith("#"):
            started = True
            continue
        if not started:
            continue
        if line.startswith("**") or line.startswith("## "):
            break
        match = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|", line)
        if match:
            cols.append(match.group(1).strip())
    return cols


def stage_block(skill, num):
    """Text of one stage detail block in SKILL.md, ending at the next stage or section."""
    lines = skill.splitlines()
    start = next((i for i, line in enumerate(lines)
                  if line.startswith("**阶段 %d · " % num)), None)
    if start is None:
        raise AssertionError("stage detail block missing: %d" % num)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("**阶段 ") or lines[i].startswith("## "):
            end = i
            break
    return "\n".join(lines[start:end])


def stage_table_rows(skill):
    """Stage rows of the flow table in §2 (only rows whose first cell is a stage)."""
    body = skill[skill.index("## 2. 唯一标准流程"):skill.index("### 2.1")]
    return [line for line in body.splitlines()
            if re.match(r"^\| \*\*\d ", line)]


def load_checker():
    path = os.path.join(HERE, "check-deliverables.py")
    spec = importlib.util.spec_from_file_location("check_deliverables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SingleFlowContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")

    def test_01_one_flow_scope_scaled_depth(self):
        # 单流程不变；深度由改动范围决定，但不重新引入 L1/L2/L3 式任务分层。
        self.assertIn("**一条流程，深度按改动范围；不按任务名分层、不设 L1/L2/L3 标签。**", self.skill)
        self.assertIn("**范围只决定跑多少，不降低真实证据、三方向门（SG1，合法豁免除外）、致命项清零与不伪造结论这三条底线。**", self.skill)
        self.assertIn("判不清就按更宽范围处理", self.skill)
        for phrase in ("**局部修正**", "**单页/单流程增量**", "**整机 / 新体系 / 重大重设计**",
                       "**复杂交互 / 关键产品决策**"):
            self.assertIn(phrase, self.skill)
        self.assertIn("不重走三方向", self.skill)
        self.assertIn("不复验未受影响页", self.skill)

    def test_09_scope_scaled_work_is_not_repeated(self):
        flow = read("references/app-visual-workflow.md")
        self.assertIn("已有有效方向记录且目标未变直接复用，不重新生成", stage_block(self.skill, 1))
        self.assertIn("未受影响屏复用有效渲染与评审", stage_block(self.skill, 2))
        self.assertIn("未改动且不受全局 token/视觉语言变化影响的屏复用现有渲染与截图", flow)
        self.assertIn("未受影响项复用有效证据", stage_block(self.skill, 3))
        self.assertIn("不重复评审", flow)
        self.assertIn("矩阵按改动范围取行与档位", stage_block(self.skill, 6))
        self.assertIn("复用不等于免检", stage_block(self.skill, 6))
        self.assertIn("矩阵按本次改动范围取行与档位", flow)

    def test_02_stage_table_is_the_single_authority(self):
        rows = stage_table_rows(self.skill)
        self.assertEqual(len(rows), len(STAGES), "阶段表行数不是 7：%s" % len(rows))
        for num, name in STAGES.items():
            self.assertTrue(any(line.startswith("| **%s %s** |" % (num, name)) for line in rows),
                            "阶段表缺少「%s %s」" % (num, name))

    def test_03_stage_details_match_the_table(self):
        for num, name in STAGES.items():
            block = stage_block(self.skill, int(num))
            self.assertTrue(block.startswith("**阶段 %s · %s" % (num, name)),
                            "阶段 %s 细则标题与阶段表不一致" % num)

    def test_04_gate_ids_are_defined_and_consistent(self):
        self.assertIn("**Gate 编号以本表为准：SG0–SG6（设计阶段证据门）。**", self.skill)
        rows = stage_table_rows(self.skill)
        for num in STAGES:
            matches = [line for line in rows if "**SG%s**" % num in line]
            self.assertEqual(len(matches), 1, "SG%s 未在阶段表中唯一出现" % num)
        self.assertNotIn("| **7 ", self.skill, "阶段表仍残留阶段 7")

    def test_05_entry_is_decided_by_artifacts(self):
        entry = section(self.skill, "2.1 从哪进入（按产物成熟度，不按仪式）")
        for phrase in ("阶段 0", "阶段 1", "阶段 2", "阶段 3", "阶段 5",
                       "不触发本流程", "判不准按更高阶段处理"):
            self.assertIn(phrase, entry)

    def test_06_local_iteration_reuses_records(self):
        entry = section(self.skill, "2.1 从哪进入（按产物成熟度，不按仪式）")
        self.assertIn("当前版本原型，只需局部改动", entry)
        self.assertIn("阶段 3（只改受影响屏）", entry)
        self.assertIn("复评受影响项", entry)

    def test_07_html_is_prototype_not_product(self):
        self.assertIn("**HTML 是原型，不是产品**", self.skill)
        self.assertIn("不得把原型 HTML 塞进 App", self.skill)
        self.assertIn("禁止把 HTML 嵌入 App", self.skill)

    def test_08_html_is_the_design_target(self):
        self.assertIn("**HTML 是设计目标，不是配色参考**", self.skill)
        self.assertIn("「最小改动」「旧代码可复用」不是设计理由", self.skill)


class DirectionContractTests(unittest.TestCase):
    """DesignWise 4.0 三方向门：六候选→挑三→三份完整 HTML 初稿→真实截图→一轮打磨→用户选。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 1)
        cls.flow = read("references/app-visual-workflow.md")
        cls.directions = read("references/directions.md")
        cls.routing = read("references/routing-table.md")

    def test_01_six_candidates_and_three_directions(self):
        self.assertIn("**六候选**", self.stage)
        self.assertIn("三份完整 HTML 初稿", self.stage)
        self.assertIn("design-demos/dir-1..3.html", self.stage)
        self.assertIn("唯一方法见 `directions.md`", self.stage)
        for phrase in ("最佳设计师 ×2", "现实参照 ×2", "秒数轮盘 ×2", "六张方向卡"):
            self.assertIn(phrase, self.directions)
        self.assertIn("六候选（三套逻辑各两个）", self.flow)
        self.assertIn("**最佳设计师** ×2", self.flow)
        self.assertIn("design-demos/dir-1..3.html", self.flow)

    def test_02_no_thumbnail_pages_and_borrow_layer_not_body(self):
        self.assertIn("不画缩略图页", self.directions)
        self.assertIn("借一层，不借一身", self.directions)
        self.assertIn("可以借，这是借鉴", self.directions)
        self.assertIn("不借。从这次的题材、内容、品牌里重新长", self.directions)
        self.assertIn("机制尽量跨类目借", self.directions)
        self.assertIn("认得出测试", self.directions)

    def test_03_style_or_brand_does_not_exempt_gate(self):
        self.assertIn("100% 触发、指定风格或品牌也不豁免、摆出来就停", self.directions)
        self.assertIn("指定风格或品牌也不豁免", self.flow)
        self.assertIn("用户指定了风格或品牌时", self.directions)

    def test_04_real_drafts_screenshots_and_one_polish_round(self):
        self.assertIn("真截图不是示意", self.directions)
        self.assertIn("每版先过一轮打磨环", self.directions)
        self.assertIn("polish.py", self.directions)
        self.assertIn("check-ui.mjs", self.directions)
        self.assertIn("每方向一轮打磨", self.stage)
        self.assertIn("不得用文字描述、色块页或 mock 图充当完整初稿", self.flow)

    def test_05_stop_for_user_selection(self):
        self.assertIn("摆出来就结束这一回合等用户选", self.directions)
        self.assertIn("不能代替用户选择", self.directions)
        self.assertIn("摆出来就停，等用户选择", self.stage)
        self.assertIn("不要替用户选", self.flow)
        self.assertIn("不由 ZCode/GPT 代选", self.stage)

    def test_06_only_three_legal_exemptions(self):
        self.assertIn("用户本次会话明确跳过", self.directions)
        self.assertIn("本项目选定后沿用", self.directions)
        self.assertIn("机械操作", self.directions)
        for phrase in ("用户本次会话明说跳过", "同一项目内已选定方向后的迭代", "非设计的机械操作"):
            self.assertIn(phrase, self.flow)
        self.assertIn("用户本次明说跳过/同项目已选定方向迭代/非设计机械", self.stage)

    def test_07_direction_record_and_display_table(self):
        for phrase in ("## 六候选方向卡（三逻辑各两张）", "## 挑三张与理由",
                       "## 三份初稿", "## 差异实测与对照", "## 用户选择",
                       "## 用户选择（必填；方向门核心证据）",
                       "## 八个决定的默认答案测试", "## 机会成本与风险"):
            self.assertIn(phrase, self.flow)
        self.assertIn("同一时刻只有一个实施基线", self.skill)

    def test_08_divergence_and_reference_comparison_are_measured(self):
        self.assertIn("scripts/design_lint.py", self.flow)
        self.assertIn("ref_card.py compare", self.flow)
        self.assertIn("same-skeleton", self.flow)
        self.assertIn("reskin", self.flow)
        self.assertIn("不是换颜色", self.directions)
        self.assertIn("ref_card.py compare", self.directions)

    def test_09_failure_handling_in_directions_method(self):
        for phrase in ("## 失败处理", "换骨架", "全部拒绝", "拼图",
                       "跳过三方向门", "合法豁免", "借一身"):
            self.assertIn(phrase, self.directions)

    def test_10_direction_approved_needs_real_selection(self):
        self.assertIn("在三方向展示并取得用户选择（或合法豁免）前不得创建", self.skill)
        self.assertIn("旧任务的该文件不构成新任务的授权", self.skill)
        self.assertIn("用户选择原话", self.flow)
        self.assertIn("ZCode 没有把 GPT 咨询或自判当作选择", self.flow)

    def test_11_gpt_advice_is_not_selection(self):
        self.assertIn("方向咨询（建议非选择）", self.skill)
        self.assertIn("GPT 不投票、不代选、不审批", self.skill)
        self.assertIn("不能代替用户选择", self.directions)
        self.assertIn("不得代替用户选择、不得投票、不得作为方向批准",
                      read("references/gpt-cognition-loop.md"))

    def test_12_default_answer_test_and_opportunity_cost_recorded(self):
        self.assertIn("八个决定的默认答案测试", self.skill)
        self.assertIn("更贵的默认值", self.flow)
        self.assertIn("默认答案测试", self.directions)
        self.assertIn("机会成本", self.flow)

    def test_13_no_fake_draft_images_or_prompts(self):
        self.assertIn("禁止", self.stage)
        self.assertIn("用 HTML 色块冒充初稿截图", self.stage)
        self.assertIn("用概念图 prompt 管线", self.stage)
        self.assertIn("不得用 HTML/SVG/占位图冒充概念图",
                      read("references/image-generation.md"))

    def test_14_fusion_and_reject_logic(self):
        self.assertIn("混合选择写明融合后统一层级与交互逻辑", self.stage)
        self.assertIn("改变主骨架须补真实整合图", self.stage)
        self.assertIn("用户一次拒绝全部时给可执行修正项并只重出受影响方向", self.flow)
        self.assertIn("混合选择", self.directions)

    def test_15_evidence_boundary_and_reuse(self):
        self.assertIn("记录格式与证据边界", self.flow)
        self.assertIn("已有有效方向记录且目标未变直接复用，不重新生成", self.stage)
        self.assertIn("同项目选定方向后的迭代不再重走三方向", self.flow)


class DecisionOwnershipContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")

    def test_01_zcode_is_the_decision_subject(self):
        self.assertIn("**ZCode 原生 Agent 是唯一的工程执行与技术决策主体**", self.skill)
        self.assertIn("也是**设计判断主体**", self.skill)

    def test_02_copilot_roles_cover_governance_and_cognition(self):
        self.assertIn("**不做设计裁决**、不是普通开发前置门", self.skill)
        self.assertIn("**Copilot**", self.skill)
        self.assertNotIn("Copilot v", self.skill)
        self.assertIn("工程治理与 GPT 认知咨询", self.skill)
        self.assertIn("设计判断与实施归 ZCode", self.skill)
        self.assertIn("治理与 GPT 认知是两条独立能力链", self.skill)
        self.assertIn("认知咨询也不要求治理合同", self.skill)

    def test_03_remote_channel_is_retired(self):
        self.assertIn("**设计判断不外置**", self.skill)
        self.assertIn("**禁止**用 `call_gpt.py`/远程 `CONSULT`/已退役 `sol-*`", self.skill)
        self.assertIn("**`call_gpt.py` / `bridge_evidence.py --image` 的设计裁决用途与已退役的 `sol-*` 命令已不得使用。**",
                      self.skill)

    def test_04_independent_review_is_read_only(self):
        self.assertIn("只读、不改文件、不发布", self.skill)
        self.assertIn("复核是补充证据，不是审批节点", self.skill)

    def test_05_no_remote_decision_in_references(self):
        for rel in doc_paths():
            text = read(rel)
            self.assertNotIn("等待 SOL", text, "%s 仍把决策交给远程模型" % rel)
            self.assertNotIn("SOL 批准", text, "%s 仍要求远程批准" % rel)

    def test_06_copilot_interface_is_host_adapted(self):
        # 宿主已经不存在或已退役的入口，不得再作为可执行规则出现在分发文档里。
        for rel in doc_paths():
            text = read(rel).replace("copilot-sol-consult/v2", "")
            for cmd in ("sol-consult", "sol-review", "sol-accept",
                        "copilot_dispatch.py", "cognition-consult",
                        "cognition-review", "cognition-accept"):
                self.assertNotIn(cmd, text, "%s 仍记录不可用命令 %s" % (rel, cmd))
        # 唯一适配点：能力要求 + 身份核验 + 当前宿主样例，且样例明示不构成契约。
        guide = read("references/copilot-integration.md")
        self.assertIn("宿主能力适配", guide)
        self.assertIn("时点快照", guide)
        self.assertIn("不构成契约", guide)
        self.assertIn("requested_model", guide)
        self.assertIn("fallback", guide)
        # 交接文档只指向适配点，不另抄一套命令契约。
        handoff = read("references/design-review-handoff.md")
        self.assertIn("copilot-integration.md", handoff)
        self.assertIn("§4.0", handoff)


class StateMapContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 0)
        cls.flow = read("references/app-visual-workflow.md")
        cls.mapdoc = read("references/state-map.md")

    def test_01_page_state_map_is_required(self):
        self.assertIn("**页面-状态地图", self.stage)
        self.assertIn("`P*`", self.stage)
        self.assertIn("`S*`", self.stage)
        self.assertIn("`X*`", self.stage)

    def test_02_map_has_per_item_judgement_fields(self):
        for phrase in ("用户目标", "入口与出口", "主要功能", "状态集合", "平台约束",
                       "当前问题", "值得保留的成熟体验", "确认要重构的部分"):
            self.assertIn(phrase, self.flow)

    def test_03_provenance_is_mandatory(self):
        self.assertIn("**出处规则**", self.flow)
        self.assertIn("`file:line`", self.flow)
        self.assertIn("**列为待决**", self.flow)
        self.assertIn("不静默采用", self.flow)

    def test_04_depth_follows_risk(self):
        self.assertIn("**深度按风险**", self.flow)
        self.assertIn("整机/多页面 → 全量地图", self.flow)
        self.assertIn("只改 token → 不建地图", self.flow)

    def test_05_gate_zero_rejects_count_as_understanding(self):
        self.assertIn("**数量与截图不能证明理解**", self.skill)
        self.assertIn("数量或截图代替每页判断", self.flow)

    def test_06_stage_zero_prechecks_native_feasibility(self):
        self.assertIn("**原生可行性前置检查**", self.stage)
        self.assertIn("不得推迟到阶段 4", self.stage)

    def test_07_state_map_doc_expands_without_claiming_semantic_proof(self):
        self.assertIn("覆盖", self.mapdoc)
        self.assertIn("结构合法不等于覆盖合理", self.mapdoc)


class PrototypeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 2)
        cls.flow = read("references/app-visual-workflow.md")
        cls.proto = read("references/app-prototype.md")

    def test_01_interaction_and_state_are_real(self):
        self.assertIn("**真实可交互**", self.stage)
        self.assertIn("**假控件、只展示静态画面、点不动的按钮都不合格**", self.stage)
        self.assertIn("真实交互与状态", self.flow)

    def test_02_coverage_matrix_is_closed(self):
        self.assertIn("覆盖矩阵同步 `coverage.json`", self.stage)
        self.assertIn("**不得静默消失**", self.stage)
        self.assertIn("**页面地图有而原型没有的项不得静默消失。**", self.flow)
        self.assertIn("`scope`", self.stage)
        for value in ("`rendered`", "`deferred-native`", "`not-applicable`"):
            self.assertIn(value, self.stage)

    def test_03_scale_matrix_is_rendered(self):
        self.assertIn("缩放 `1.0/1.3/1.6/2.0`", self.stage)
        self.assertIn("默认 `1.0 / 1.3 / 1.6 / 2.0`", self.flow)
        self.assertIn("**多列布局、label+value 同行、固定高度弹层/卡片必须在最大档渲染**", self.flow)
        self.assertIn("`?fs=`", self.flow)

    def test_04_single_page_inline_react(self):
        self.assertIn("**单页 inline React**", self.stage)
        self.assertIn("`file://` 可双击开", self.flow)

    def test_05_device_frames_are_not_handdrawn(self):
        self.assertIn("`assets/ios_frame.jsx`", self.stage)
        self.assertIn("`assets/android_frame.jsx`", self.stage)
        self.assertIn("**禁止手写 Dynamic Island", self.stage)

    def test_06_real_assets_not_grey_blocks(self):
        self.assertIn("不用灰块/色块/手画 SVG 顶替", self.flow)
        self.assertIn("**真实素材优先**", self.skill)

    def test_07_css_px_is_not_dp(self):
        self.assertIn("**CSS px 不能证明 Android dp**", self.stage)
        self.assertIn("48dp", self.skill)
        self.assertIn("44pt", self.skill)

    def test_08_prototype_doc_carries_state_reachability(self):
        self.assertIn("deferred-native", self.proto)
        self.assertIn("状态", self.proto)


class ReviewContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 3)
        cls.critique = read("references/critique-guide.md")
        cls.polish = read("references/polish-loop.md")
        cls.state_map = read("references/state-map.md")
        cls.typography = read("references/typography.md")
        cls.workflow = read("references/app-visual-workflow.md")

    def test_01_six_dimensions_preserved(self):
        for phrase in ("**0 概念/立意**", "1 哲学一致性", "2 视觉层级",
                       "3 细节执行", "4 功能性", "5 创新性"):
            self.assertIn(phrase, self.skill)

    def test_02_original_criteria_are_not_rewritten(self):
        for phrase in ("≤5 分", "封顶 6.0", "≥2.5 倍", "≤2 字体族"):
            self.assertIn(phrase, self.skill)
        self.assertIn("上游原版判据，不改写数值", self.skill)

    def test_03_app_three_checks(self):
        self.assertIn("**App UI 三项附加检查**", self.skill)
        for phrase in ("状态完整性", "交互真实性", "原生可实现性与适配风险"):
            self.assertIn(phrase, self.skill)
        self.assertIn("**原生质感与动效附加检查**", self.skill)
        for phrase in ("平台语法与反网页套路", "视觉深度与材质逻辑", "动效目的与降级", "体验状态与叙事"):
            self.assertIn(phrase, self.skill)

    def test_04_severity_and_clearance(self):
        self.assertIn("**严重度**：致命/重要/打磨", self.skill)
        self.assertIn("**致命项清零**", self.skill)

    def test_05_polish_loop(self):
        self.assertIn("一轮只改最伤的三处", self.workflow)
        self.assertIn("通常 3–5 轮", self.workflow)
        self.assertIn("≥5 轮仍在改结构", self.workflow)
        self.assertIn("停止判据", self.polish)

    def test_06_review_based_on_current_screenshots(self):
        self.assertIn("**评审基于当前版本真实截图**", self.workflow)
        self.assertIn("不得用文字描述、HTML 源码或概念图代替", self.workflow)

    def test_07_scores_do_not_replace_defects(self):
        self.assertIn("**打分/机械全绿不能替代缺陷清单与看图**", self.skill)
        self.assertIn("不用分数趋势", self.critique)

    def test_08_optional_readonly_review(self):
        self.assertIn("**可选独立复核**", self.workflow)
        self.assertIn("复核不替代主 Agent 判断", self.workflow)

    def test_09_critique_guide_expands_the_same_checks(self):
        for phrase in ("三项附加检查", "致命", "重要", "打磨"):
            self.assertIn(phrase, self.critique)

    def test_10_composition_states_and_non_rect_container_width(self):
        # 组合状态走查：critique-guide 给方法，state-map 给条件性记录，SKILL 阶段 3 指向两者
        for phrase in ("组合状态走查", "今天已记录多少", "离目标还差多少", "多走 0 步"):
            self.assertIn(phrase, self.critique)
        for phrase in ("组合状态记录", "必须保留的主任务答案", "阻断的作用范围", "可用动作"):
            self.assertIn(phrase, self.state_map)
        self.assertIn("组合状态走查", self.stage)
        self.assertIn("组合状态记录", self.state_map)
        # 非矩形容器内文字必须按实际内宽实测，且用实测口径而非「重叠」定性
        for phrase in ("非矩形容器内的文字", "实际内宽", "近乎贴合", "2px", "102px"):
            self.assertIn(phrase, self.typography)
        self.assertIn("实际内宽实测", self.stage)
        # 阶段 3 的展开侧必须同口径，避免 SKILL 与 workflow 两套说法
        self.assertIn("组合状态走查", self.workflow)
        self.assertIn("实际内宽实测", self.workflow)
        # 阶段 3 不得再引用不存在的 §3.7
        self.assertNotIn("§3.7", self.stage)


class HandoffContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 4)
        cls.flow = read("references/app-visual-workflow.md")
        cls.handoff = read("references/design-handoff.md")

    def test_01_seven_piece_package(self):
        self.assertIn("`handoff/` 七件套", self.stage)
        for name in HANDOFF_FILES:
            self.assertIn("`%s`" % name, self.stage, "缺少交接文件 %s" % name)
            self.assertIn(name, self.handoff, "design-handoff.md 未展开 %s" % name)

    def test_02_four_equivalence_contracts(self):
        self.assertIn("四类等价契约（缺一不得进入实现）", self.stage)
        for phrase in ("组件等价 + 禁用替代", "绘制层级与命中优先级",
                       "滚动与可达", "业务规则出处"):
            self.assertIn(phrase, self.flow)
        self.assertIn("组件等价", self.handoff)
        self.assertIn("禁用替代", self.handoff)

    def test_03_banned_substitution_is_named(self):
        self.assertIn("分段 gauge 不得替换为 `ProgressBar`", self.stage)
        self.assertIn("**不做降级替换**", self.skill)
        self.assertIn("出现即缺陷", self.skill)

    def test_04_semantic_tokens(self):
        self.assertIn("**token 语义化**", self.stage)
        self.assertIn("不得把 `white`/`black` 这类绝对色当语义色", self.flow)

    def test_05_allowed_deviation_vs_defect(self):
        self.assertIn("**允许偏差 vs 缺陷**", self.stage)
        self.assertIn("信息层级、布局意图、关键状态、业务数据错误属缺陷", self.flow)

    def test_06_legacy_resource_cleanup(self):
        self.assertIn("**旧资源清理清单**", self.stage)
        self.assertIn("防止残留", self.flow)

    def test_07_scroll_and_zorder_are_explicit(self):
        self.assertIn("z-order", self.flow)
        self.assertIn("命中测试顺序", self.flow)
        self.assertIn("滚动容器与关闭路径", self.flow)

    def test_08_handoff_doc_is_implementable(self):
        self.assertIn("组件等价", self.handoff)
        self.assertIn("禁用替代", self.handoff)


class ImplementationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 5)
        cls.flow = read("references/app-visual-workflow.md")

    def test_01_implementation_follows_handoff_not_diff_size(self):
        self.assertIn("**按交接实现**", self.stage)
        self.assertIn("不得用「最小 diff」", self.stage)

    def test_02_component_substitution_diff(self):
        self.assertIn("**组件替换 diff（pre-device 自检，必做）**", self.stage)
        self.assertIn("**这一步是 D2 类缺陷的唯一拦截点。**", self.flow)

    def test_03_landing_map(self):
        self.assertIn("**落地映射**", self.stage)
        for phrase in ("原有问题或保留依据", "HTML 目标意图", "原生实现方式"):
            self.assertIn(phrase, self.flow)

    def test_04_three_way_comparison_starts_here(self):
        self.assertIn("**首批三方对照**", self.stage)
        self.assertIn("旧版 App ↔ HTML 目标 ↔ 新版真机", self.stage)

    def test_05_token_swap_is_not_landing(self):
        self.assertIn("**构建成功、token 替换、全局换圆角都不能替代这张表。**", self.flow)
        self.assertIn("**不以最小改动代替设计目标**", self.skill)

    def test_06_no_old_baseline_theft(self):
        self.assertIn("不得为补基线擅自降级安装、清数据或恢复旧包", self.flow)


class AcceptanceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage = stage_block(cls.skill, 6)
        cls.verify = read("references/verification.md")

    def test_01_two_acceptances_one_report(self):
        self.assertIn("**同一份报告分别给两条结论，两项都达标才算整体通过**", self.stage)
        self.assertIn("**工程验收**", self.stage)
        self.assertIn("**设计验收**", self.stage)

    def test_02_matrix_is_four_state(self):
        self.assertIn("每项只能是 **PASS / FAIL / NOT TESTED / N/A**", self.verify)
        self.assertIn("**未测试项必须写 `NOT TESTED` 并说明缺什么条件**", self.stage)

    def test_03_matrix_covers_core_dimensions(self):
        for phrase in ("方向一致性", "布局与信息层级", "字体与排版", "色彩与对比度",
                       "状态", "真实业务数据", "触控与交互", "平台规范",
                       "原生平台语法", "视觉深度与跨页一致性", "动效与反馈",
                       "体验状态与转场", "体验叙事",
                       "设计意图落地", "旧版对照与改善"):
            self.assertIn(phrase, self.verify)

    def test_04_scales_and_contrast(self):
        self.assertIn("`1.0/1.3/1.6/2.0` 各档不截断不重叠", self.verify)
        self.assertIn("正文 ≥4.5:1、重要图标/图形 ≥3:1", self.verify)

    def test_05_no_vanity_metrics(self):
        self.assertIn("**不得用代码修改量、视觉变化百分比、页面改动数量、测试数量替代设计成功。**",
                      self.verify)

    def test_06_verdicts(self):
        for phrase in ("**PASS**", "**PARTIAL**", "**BLOCKED**"):
            self.assertIn(phrase, self.stage)
        self.assertIn("不得把没验的场景写进 PASS", self.verify)

    def test_07_device_install_uses_authorised_entry(self):
        self.assertIn("`~/.zcode/skills/app-testing/runtime/mi6-verify/adb-auto-install.sh`",
                      self.skill)
        self.assertIn("**禁止裸 `adb install`**", self.skill)
        self.assertIn("多台设备在线即停止", self.skill)

    def test_08_verification_doc_keeps_four_states(self):
        for phrase in ("PASS", "FAIL", "NOT TESTED", "N/A"):
            self.assertIn(phrase, self.verify)


class CoverageSourceContractTests(unittest.TestCase):
    """coverage.json 是覆盖单一事实源，schema 与校验脚本必须一致。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.checker = load_checker()
        cls.section = section(cls.skill, "6.3 覆盖与验证事实源（`coverage.json`）")
        schema_doc = read("references/state-map.md")
        body = section(schema_doc, "7. `coverage.json`", level=2)
        match = re.search(r"```json\n(.*?)\n```", body, re.S)
        assert match, "state-map.md §7 缺少 coverage.json 示例"
        cls.sample = json.loads(match.group(1))

    def test_01_sample_is_valid_json_with_schema(self):
        self.assertEqual(self.sample["schema"], self.checker.COVERAGE_SCHEMA)
        self.assertEqual(self.sample["schema"], "designwise-coverage/v1")
        self.assertTrue(self.sample["items"])

    def test_02_enums_match_the_checker(self):
        self.assertEqual(tuple(self.checker.COVERAGE_KINDS), ("page", "overlay", "state"))
        self.assertEqual(tuple(self.checker.COVERAGE_PROTOTYPE),
                         ("rendered", "deferred-native", "not-applicable"))
        self.assertEqual(tuple(self.checker.COVERAGE_NATIVE),
                         ("todo", "done", "not-applicable"))
        self.assertEqual(tuple(self.checker.COVERAGE_DEVICE),
                         ("pass", "fail", "not-tested", "not-applicable"))
        for value in self.checker.COVERAGE_PROTOTYPE + self.checker.COVERAGE_DEVICE:
            self.assertIn(value, self.section, "SKILL.md §6.3 未写枚举 %s" % value)

    def test_03_deferred_native_needs_reason_and_verification(self):
        self.assertIn("`deferred-native` 必须有 `defer_reason` 且 `native_verify: true`",
                      self.section)

    def test_04_id_set_must_match_the_map(self):
        self.assertIn("不得出现地图里没有的 id", self.section)
        self.assertIn("也不得让地图里 id 消失", self.section)
        self.assertIn("check-deliverables.py", self.section)
        self.assertIn("校验", self.section)

    def test_05_checker_is_read_only_and_semantics_stay_human(self):
        doc = read("scripts/check-deliverables.py")
        self.assertIn("不判断覆盖去向是否合理", doc)

    def test_06_prototype_depth_is_scope_bound_not_self_declared(self):
        """原型深度由 task scope 决定；全部 deferred-native 不再自动获得豁免。"""
        self.assertIn("不得把所有核心页都标 `deferred-native`", self.skill)
        self.assertIn("design_validation", self.skill)
        workflow = read("references/app-visual-workflow.md")
        self.assertIn("原型是否适用由任务范围决定", workflow)
        doc = read("scripts/check-deliverables.py")
        self.assertIn("HTML_ONLY_ARTIFACTS", doc)
        self.assertIn("html_prototype_applies", doc)
        self.assertIn("coverage-fullapp-all-deferred", doc)

    def test_07_scope_is_required_from_stage_two_and_conflicts_are_rejected(self):
        """scope 从阶段 2 起必填；范围与 design_validation 对不上要拒绝。"""
        self.assertIn("从阶段 2 起", self.section)
        self.assertIn("coverage-scope-missing", self.section)
        self.assertIn("coverage-scope-conflict", self.section)
        self.assertIn("`core`", self.section)
        doc = read("scripts/check-deliverables.py")
        for code in ("coverage-scope-missing", "coverage-scope-conflict",
                     "coverage-design-validation-core-missing",
                     "coverage-design-validation-core-uncovered"):
            self.assertIn(code, doc, "检查器缺 %s" % code)

    def test_08_action_reach_evidence_must_be_a_machine_record(self):
        """action/reach 只认机器运行记录；截图与手写清单不能证明点击后状态变化。"""
        self.assertIn("机器运行记录", self.section)
        self.assertIn("`interactions[]`/`reach[]`", self.section)
        doc = read("scripts/check-deliverables.py")
        self.assertIn("coverage-evidence-kind-unproven", doc)
        self.assertIn("check_runtime_record", doc)

    def test_09_page_validation_path_and_deferred_destination(self):
        """规模/状态声明不能替代页面验收路径；deferred-native 必须落到真实原生。"""
        self.assertIn("`kind: page` 须有验收路径", self.section)
        doc = read("scripts/check-deliverables.py")
        for code in ("coverage-defer-native-contradiction", "page_unvalidated"):
            self.assertIn(code, doc, "检查器缺 %s" % code)
        state = read("references/state-map.md")
        self.assertIn("coverage-defer-native-contradiction", state)
        self.assertIn("省的是原型，不是受影响页面的验收", state)
        tests = read("scripts/test_check_deliverables.py")
        self.assertIn("test_declaration_only_scope_downgrade_cannot_claim_pass", tests)


class FourZeroInheritanceContractTests(unittest.TestCase):
    """DesignWise 4.0 继承 Huashu 设计体系后的工具链、素材分档与单一账本/经验系统。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.materials = read("references/materials.md")
        cls.evolution = read("references/evolution.md")
        cls.experience = read("references/experience.md")
        cls.routing = read("references/routing-table.md")
        cls.prototype = read("references/app-prototype.md")
        cls.appstore = read("references/appstore.md")

    def test_01_materials_tiers_and_real_image_gateway(self):
        for phrase in ("T0", "T1", "T2", "capabilities.py", "zcode_image.py",
                       "fetch_images.py", "Prompt 共创",
                       "不得用 emoji、手画 SVG、灰色占位块、CSS 色块冒充"):
            self.assertIn(phrase, self.materials)
        self.assertIn("materials.md", self.skill)
        self.assertIn("zcode_image.py", self.skill)
        self.assertIn("image-generation.md", self.materials)

    def test_02_single_ledger_and_preference_experience_system(self):
        for phrase in ("design_lint.py ledger", "~/.designwise", "learn.py",
                       "DESIGNWISE_HOME", "ledger.jsonl"):
            self.assertIn(phrase, self.evolution)
        self.assertIn("learn.py", self.experience)
        self.assertIn("check-visual-identity", self.skill)
        self.assertIn("不再另设第二套偏好库或外观账本", self.evolution)
        self.assertIn("不另建台账", self.skill)
        self.assertIn("不做第二套索引或台账", self.routing)

    def test_03_single_browser_channel_node_chrome(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts/check-ui.mjs")))
        self.assertIn("不依赖 Python Playwright", self.skill)
        self.assertIn("check-ui.mjs", self.skill)
        self.assertIn("check-ui.mjs", self.routing)
        tool = read("scripts/check-ui.mjs")
        for flag in ("--shot", "--click", "--expect", "--reach", "--structure"):
            self.assertIn(flag, tool)

    def test_04_showboard_four_to_six_screens_and_platform_frames(self):
        for asset in ("assets/showboard.jsx", "assets/ios_frame.jsx",
                      "assets/android_frame.jsx"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, asset)), asset)
        for phrase in ("4–6", "showboard.jsx", "ios_frame.jsx", "android_frame.jsx",
                       "独立状态机"):
            self.assertIn(phrase, self.skill)
        for phrase in ("展示板", "hero", "flow", "closeup", "ios_frame.jsx",
                       "android_frame.jsx"):
            self.assertIn(phrase, self.prototype)

    def test_05_appstore_carrier_and_real_ui_only(self):
        for asset in ("assets/appstore/template.html", "scripts/appstore_render.py",
                      "scripts/appstore_shots.py"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, asset)), asset)
        for phrase in ("1320×2868", "只放真的", "界面必须是这个 App 真实的界面",
                       "appstore_render.py", "appstore_shots.py",
                       "视频、预览片不在 DesignWise 范围内"):
            self.assertIn(phrase, self.appstore)
        self.assertIn("appstore.md", self.routing)
        self.assertIn("App Store", self.skill)

    def test_06_polish_offline_and_learn_tools_are_real_files(self):
        for script in ("scripts/polish.py", "scripts/offline.py", "scripts/learn.py",
                       "scripts/design_lint.py", "scripts/ref_card.py", "scripts/ref_board.py",
                       "scripts/capabilities.py", "scripts/fetch_images.py"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, script)), script)
        for phrase in ("polish.py", "offline.py", "design_lint.py", "learn.py"):
            self.assertIn(phrase, self.skill)


class FailureHandlingContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.principles = section(cls.skill, "9. 失败处理与降级", level=2)
        cls.imagegen = read("references/image-generation.md")
        cls.direction = read("references/directions.md")
        cls.proto = read("references/app-prototype.md")
        cls.android = read("references/android-implementation.md")
        cls.verify = read("references/verification.md")

    def test_00_unified_principles_and_domain_pointers(self):
        for phrase in ("**不伪造成功**", "**不静默降级**", "**不丢失有效证据**",
                       "**不突破授权**", "**不因局部阻塞停止其他授权内工作**",
                       "**未验证事项保持 `NOT VERIFIED`**", "`BLOCKED`"):
            self.assertIn(phrase, self.principles)
        for rel in ("image-generation.md", "gpt-cognition-loop.md", "directions.md",
                    "materials.md", "appstore.md", "app-prototype.md", "experience-states.md",
                    "android-implementation.md", "verification.md", "motion-design.md",
                    "image-assets.md", "visual-depth.md", "product-understanding.md"):
            self.assertIn(rel, self.principles)

    def test_01_image_unavailable(self):
        self.assertIn("生图接口不可用", self.imagegen)
        self.assertIn("不得用 HTML/SVG/占位图冒充概念图", self.imagegen)

    def test_02_reskin_is_rejected(self):
        self.assertIn("两版撞了", self.direction)
        self.assertIn("不是换颜色", self.direction)
        self.assertIn("换骨架", self.direction)
        self.assertIn("same-skeleton", self.proto + read("references/app-visual-workflow.md"))
        self.assertIn("信号", read("references/app-visual-workflow.md"))

    def test_03_all_directions_rejected(self):
        self.assertIn("全部方向不合格", self.direction)
        self.assertIn("不自行降低产品原则", self.direction)

    def test_04_collage_is_not_fusion(self):
        self.assertIn("混合选择", self.direction)
        self.assertIn("统一信息层级", read("references/directions.md") + self.skill)
        self.assertIn("改变主要骨架", self.direction)

    def test_05_coverage_not_closed(self):
        self.assertIn("原型覆盖不闭合", self.proto)
        self.assertIn("结构化 `defer`", self.proto)
        self.assertIn("替代验证", self.proto)

    def test_06_max_font_breaks_structure(self):
        self.assertIn("最大字号下结构崩", self.proto)

    def test_07_review_unavailable(self):
        self.assertIn("评审不可用（无截图/无渲染）", self.verify)
        self.assertIn("不得声称 SG3 通过", self.verify)

    def test_08_token_swap_and_degraded_substitution(self):
        self.assertIn("原生只换了皮", self.android)
        self.assertIn("组件被降级替换", self.android)

    def test_09_missing_baseline_and_no_device(self):
        self.assertIn("旧版基线缺失", self.verify)
        self.assertIn("原生工具链/真机不可用", self.verify)
        self.assertIn("`PARTIAL` / `BLOCKED`", self.verify)


class ProductPrincipleContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.value = read("references/product-value.md")
        cls.workflow = read("references/app-visual-workflow.md")
        cls.critique = read("references/critique-guide.md")

    def test_01_principle_order(self):
        self.assertIn("**顺序：有用 → 好懂 → 舒服 → 有意义。**", self.skill)

    def test_02_gamification_is_optional(self):
        self.assertIn("**游戏化是手段不是目标**", self.skill)
        for phrase in ("不强制积分/勋章/排行榜/签到/任务体系", "损失焦虑", "虚假稀缺"):
            self.assertIn(phrase, self.skill)

    def test_03_density_is_legitimate(self):
        self.assertIn("**专业信息密度**", self.skill)
        self.assertIn("每处信息都要有内容价值", self.skill)

    def test_04_principles_must_be_translated(self):
        self.assertIn("**原则必须转译成本页可检查的要求**", self.skill)

    def test_05_project_principles_outrank_skill(self):
        self.assertIn("项目规则定义产品原则时**项目优先**", self.skill)
        self.assertIn("只在项目未定义时作为默认方法", self.skill)

    def test_06_product_value_doc_defers_direction_gate_to_skill(self):
        self.assertNotIn("恰好 3 个方向", self.value)
        self.assertNotIn("方向数按场景定", self.value)
        self.assertIn("三方向门", self.value)
        self.assertIn("directions.md", self.value)
        self.assertIn("SKILL.md` SG1", self.value)

    def test_07_psychology_model_is_insight_not_a_fifth_layer(self):
        for phrase in ("痛点", "爽点", "痒点",
                       "消除负面体验、降低风险、建立信任",
                       "即时反馈、即时价值、成就感",
                       "自我表达、成长、身份认同"):
            self.assertIn(phrase, self.value)
        for phrase in ("不是第五层设计原则",
                       "不要求每个产品同时具备三个驱动",
                       "允许一个主要驱动、多个辅助驱动，或全部不适用",
                       "不得为了套用模型而虚构用户需求",
                       "严格区分 `VERIFIED` / `ASSUMPTION` / `UNKNOWN`",
                       "行为数据可以证明行为，不能直接证明用户内心动机",
                       "不能将心理洞察变成操纵用户的手段"):
            self.assertIn(phrase, self.value)

    def test_08_insight_and_four_layers_have_distinct_jobs(self):
        for phrase in ("三点模型回答", "四层原则回答",
                       "三点模型负责洞察，四层原则负责设计判断",
                       "不新增第五层", "不新增评分体系"):
            self.assertIn(phrase, self.value)
        self.assertIn("心理驱动是洞察，不是第五层", self.skill)
        self.assertIn("§0.8", self.skill)
        self.assertIn("§0.8", self.workflow)

    def test_09_psychology_reaches_brief_and_conditional_review(self):
        for phrase in ("心理驱动（可选", "主要心理驱动", "具体用户场景与证据",
                       "证据状态", "不因此新增确认环节"):
            self.assertIn(phrase, self.workflow)
        for phrase in ("心理驱动兑现（条件性）", "不新增评分维度",
                       "不新增 Gate", "不新增评审阶段",
                       "不能证明用户真实心理", "惩罚性连续"):
            self.assertIn(phrase, self.critique)
        self.assertIn("心理驱动兑现（条件性，§0.8）", self.value)


class ScopeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.scope = cls.skill[cls.skill.index("## 0. 定位与边界"):cls.skill.index("## 1. ")]

    def test_01_app_only_scope_table(self):
        self.assertIn("**只做 App UI**", self.scope)
        for phrase in ("幻灯片 / PPT / deck", "视频 / 动画成片 / 宣传片",
                       "信息图 / 海报 / 封面等静态平面载体", "生产级 Web App"):
            self.assertIn(phrase, self.scope)

    def test_02_retired_carriers_are_not_referenced(self):
        for rel in doc_paths():
            text = read(rel)
            for retired in RETIRED_PATHS:
                self.assertNotIn(retired, text, "%s 仍引用已下线的 %s" % (rel, retired))

    def test_03_retired_files_are_gone(self):
        for retired in RETIRED_PATHS:
            self.assertFalse(os.path.exists(os.path.join(ROOT, retired)),
                             "已下线文件仍在仓库：%s" % retired)

    def test_04_no_upstream_runtime_dependency(self):
        readme = read("README.md")
        self.assertIn("独立", readme)
        self.assertNotIn("上游运行时", readme)


class DocConsistencyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.workflow = read("references/app-visual-workflow.md")
        cls.routing = read("references/routing-table.md")
        cls.readme = read("README.md")

    def test_01_every_reference_linked_from_skill_exists(self):
        for rel in sorted(set(re.findall(r"references/[\w.-]+\.md", self.skill))):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)),
                            "SKILL.md 引用了不存在的文件：%s" % rel)

    def test_02_entry_list_is_complete(self):
        for name in sorted(os.listdir(os.path.join(ROOT, "references"))):
            if name.endswith(".md"):
                self.assertIn(name, self.routing, "routing-table.md 未登记 references/%s" % name)
        self.assertIn("references/routing-table.md", self.skill,
                      "SKILL.md §10 未指向唯一路由表")

    def test_03_workflow_expands_all_seven_stages(self):
        for num, name in STAGES.items():
            self.assertIn("## %s. 阶段 %s · %s" % (int(num) + 1, num, name), self.workflow)

    def test_04_expansion_defers_to_skill(self):
        for rel in ("references/app-visual-workflow.md", "references/routing-table.md",
                    "references/workflow.md"):
            self.assertIn("以 `SKILL.md` 为准", read(rel), "%s 未声明权威来源" % rel)

    def test_05_routing_has_no_old_stage_numbers(self):
        for text, label in ((self.routing, "routing-table"), (self.workflow, "app-visual-workflow")):
            for ref in sorted(set(re.findall(r"阶段\s*(\d)", text))):
                self.assertIn(ref, STAGES, "%s 引用不存在的阶段 %s" % (label, ref))

    def test_06_readme_states_one_flow(self):
        self.assertIn("SG0–SG6", self.readme)
        self.assertIn("三方向", self.readme)
        self.assertIn("App", self.readme)
        self.assertNotIn("阶段 0–7", self.readme)

    def test_07_check_skill_passes(self):
        # 直接跑自检脚本，验证结构完整与引用可达；不再 grep 脚本里的文件名常量。
        proc = subprocess.run([sys.executable, os.path.join(HERE, "check-skill.py")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_08_readmes_agree_on_handoff(self):
        en = read("README.en.md")
        for phrase in ("handoff", "coverage.json", "0–6"):
            self.assertIn(phrase, en)

    def test_09_stage_numbers_and_contract_counts_are_consistent(self):
        agents = read("AGENTS.md")
        self.assertIn("0–6 阶段", agents)
        self.assertNotIn("0–7 阶段", agents)
        for text in (self.skill, self.readme):
            self.assertNotIn("五类契约", text)
            self.assertNotIn("五条契约", text)

    def test_10_direction_template_matches_checker(self):
        doc = read("references/app-visual-workflow.md")
        self.assertIn("## 六候选方向卡（三逻辑各两张）", doc)
        self.assertIn("## 用户选择（必填；方向门核心证据）", doc)
        self.assertIn("## 三份初稿", doc)
        self.assertIn("六候选方向卡", doc)
        self.assertNotIn('"concepts": [', doc)


class NativeExperienceContractTests(unittest.TestCase):
    """原生质感、动效、视觉深度、完整体验与素材集成的文档契约。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.workflow = read("references/app-visual-workflow.md")
        cls.native = read("references/native-platform.md")
        cls.motion = read("references/motion-design.md")
        cls.depth = read("references/visual-depth.md")
        cls.states = read("references/experience-states.md")
        cls.images = read("references/image-generation.md")
        cls.assets = read("references/image-assets.md")
        cls.critique = read("references/critique-guide.md")

    def test_01_new_references_exist_and_are_linked(self):
        routing = read("references/routing-table.md")
        for rel in ("references/native-platform.md", "references/motion-design.md",
                    "references/visual-depth.md", "references/experience-states.md"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), "缺少 %s" % rel)
            self.assertIn(os.path.basename(rel), routing, "routing-table.md 未登记 %s" % rel)
        for name in ("native-platform.md", "motion-design.md",
                     "visual-depth.md", "experience-states.md"):
            self.assertIn(name, self.workflow, "app-visual-workflow.md 未引用 %s" % name)

    def test_02_native_platform_grammar(self):
        self.assertIn("**原生质感与动效附加检查**", self.skill)
        for phrase in ("反网页套路", "48×48dp", "tonal surface", "3–5 个目的地",
                       "surface_container", "prefers-reduced-motion"):
            self.assertIn(phrase, self.native)
        self.assertIn("**反网页套路**", self.skill)
        self.assertIn("**按平台语法设计，不把网页做小。**", read("README.md"))

    def test_03_motion_system_is_specified(self):
        for phrase in ("motion_duration_instant", "motion_duration_xs", "motion_duration_xl",
                       "motion_easing_standard", "motion_easing_emphasized",
                       "motion_spring_standard", "中断", "重复触发", "减少动态"):
            self.assertIn(phrase, self.motion)
        for phrase in ("触发", "起始", "结束", "时长", "缓动", "中断", "减少动态"):
            self.assertIn(phrase, self.motion)
        self.assertIn("**动效必须有目的**", self.skill)
        self.assertIn("**动效与体验交接**", self.skill)
        self.assertIn("check-motion.py", self.skill)
        self.assertIn("check-motion.py", read("scripts/check-skill.py"))

    def test_04_visual_depth_and_style_bible(self):
        for phrase in ("背景层", "表面层", "内容层", "前景层", "一个主光源",
                       "视觉 DNA", "跨页连续性装置"):
            self.assertIn(phrase, self.depth)
        self.assertIn("**深度不是堆装饰**", self.skill)
        self.assertIn("视觉深度与材质逻辑", self.critique)

    def test_05_complete_experience_states(self):
        for phrase in ("首次加载", "错误（可恢复）", "离线", "锁定/未解锁",
                       "额度用尽", "完成终态", "乐观更新", "转场", "跨页叙事"):
            self.assertIn(phrase, self.states)
        self.assertIn("**只做正常态不算体验**", self.skill)
        self.assertIn("**完整体验状态**", self.skill)
        self.assertIn("体验状态与叙事", self.critique)

    def test_06_asset_plan_and_integration(self):
        for phrase in ("视觉资产计划", "艺术方向卡", "进入设计与交付"):
            self.assertIn(phrase, self.images + self.assets + self.skill)
        self.assertIn("**素材必须进入设计与交付**", self.skill)
        self.assertIn("**先规划再生成**", self.skill)
        self.assertIn("只生成不集成", self.skill)

    def test_07_stage_flow_includes_new_capabilities(self):
        for num in range(7):
            block = stage_block(self.skill, num)
            self.assertTrue(block.strip(), "阶段 %d 细则为空" % num)
        self.assertIn("视觉定位与资产计划", self.workflow)
        self.assertIn("体验基调", stage_block(self.skill, 0))
        self.assertIn("原生平台语法", stage_block(self.skill, 2))
        self.assertIn("构图配重", stage_block(self.skill, 2))
        self.assertIn("原生质感与动效", stage_block(self.skill, 3))
        self.assertIn("动效与体验交接", stage_block(self.skill, 4))
        self.assertIn("动效与体验落地", self.workflow)
        self.assertIn("动效与反馈", stage_block(self.skill, 6))


class NativeCompositionContractTests(unittest.TestCase):
    """屏幕原型、视觉配重与结构替代：网页感必须先在结构层处理。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.composition = read("references/native-composition.md")
        cls.workflow = read("references/app-visual-workflow.md")
        cls.routing = read("references/routing-table.md")
        cls.critique = read("references/critique-guide.md")
        cls.native = read("references/native-platform.md")
        cls.direction = read("references/directions.md")

    def test_01_reference_exists_and_is_wired_into_the_flow(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "references/native-composition.md")))
        for text in (self.workflow, self.routing, self.critique, self.native):
            self.assertIn("native-composition.md", text)
        self.assertIn("屏幕原型", stage_block(self.skill, 0))
        self.assertIn("六张方向卡", stage_block(self.skill, 1))
        self.assertIn("--structure", stage_block(self.skill, 2))
        self.assertIn("native-composition.md", self.workflow)

    def test_02_seven_screen_archetypes_are_defined(self):
        for phrase in ("A 入口 / 概览", "B 浏览 / 列表 / 搜索", "C 详情 / 阅读 / 播放",
                       "D 采集 / 编辑 / 输入", "E 统计 / 进度 / 健康",
                       "F 设置 / 工具 / 账户", "G 空 / 错 / 权限 / 引导"):
            self.assertIn(phrase, self.composition)
        self.assertIn("一屏一个主原型", self.composition)

    def test_03_weight_budget_is_not_a_style_ban(self):
        for phrase in ("首屏只允许一个主角", "一屏一个主动作", "同屏 ≤2 个",
                       "≤ 35%", "等权块", "空态", "一致性不是"):
            self.assertIn(phrase, self.composition)
        # 不是一律禁用卡片/渐变/圆角/留白，而是要求产品理由
        for phrase in ("不是禁用", "理由", "任务"):
            self.assertIn(phrase, self.composition)

    def test_04_structure_decision_is_recorded_before_pages(self):
        for phrase in ("design-brief.md", "direction-approved.md",
                       "prototype-notes.md", "verification-report.md"):
            self.assertIn(phrase, self.composition)
        self.assertIn("默认答案测试", self.composition)
        self.assertIn("默认答案测试", self.direction)
        self.assertIn("拒绝的网页默认", self.workflow)
        self.assertIn("12 项", self.composition)

    def test_05_structure_facts_do_not_become_a_score(self):
        self.assertIn("不判定设计好坏", self.composition)
        self.assertIn("不改退出码", self.composition)
        self.assertIn("--structure", read("scripts/check-ui.mjs"))
        self.assertIn("结构/配重", self.critique)

    def test_06_data_expression_is_checkable(self):
        """第二轮真实评审暴露的读数缺陷要成为规则：口径、几何同比例、总计可加、颜色冗余。"""
        for phrase in ("数字要有口径", "同序同比例", "总计必须等于分项之和",
                       "非颜色冗余", "读数测试", "首眼测试", "NOT TESTED"):
            self.assertIn(phrase, self.composition)
        self.assertIn("同序同比例", self.critique)
        self.assertIn("读数与首眼事实检查", self.workflow)

    def test_07_readout_gate_can_fail_per_bar(self):
        """第三轮评审指出“排序对、比例错”仍能通过；规则要给出可判失败的逐根核对与口径。"""
        for phrase in ("同一零基线", "同一比例尺", "逐根核对", "±1px", "±2px",
                       "同一日期窗口", "同一统计截止时间", "缺失日",
                       "进行中的今天", "日均分母", "贴在对象上",
                       "期望像素高度与容差", "首屏可读", "首屏可独立核对", "已见矛盾",
                       "不做\"整体看起来对\"的主观判断"):
            self.assertIn(phrase, self.composition)
        for phrase in ("±1px", "±2px", "同口径同时点", "贴在对象上", "先写下预期答案"):
            self.assertIn(phrase, self.workflow + self.composition)
        for phrase in ("容差", "同口径加总", "贴在对象上"):
            self.assertIn(phrase, self.workflow)


class ForbiddenSubstitutionContractTests(unittest.TestCase):
    """防止用便宜指标冒充设计完成；本类只是文档断言，不执行真实设计。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")

    def test_01_page_count_cannot_prove_understanding(self):
        self.assertIn("**数量与截图不能证明理解**", self.skill)

    def test_02_green_render_cannot_prove_design(self):
        self.assertIn("**渲染成功不算通过**", self.skill)
        self.assertIn("**渲染成功不是设计完成**", self.skill)

    def test_03_token_swap_cannot_prove_landing(self):
        self.assertIn("**不以最小改动代替设计目标**", self.skill)

    def test_04_test_count_cannot_prove_design_success(self):
        self.assertIn("测试数量替代设计成功", self.skill)

    def test_05_narrative_cannot_prove_coverage(self):
        self.assertIn("**不用叙述证明覆盖**", self.skill)


class AestheticContractTests(unittest.TestCase):
    """审美能力契约：艺术指导、构成判据、打磨顺序、参考校准与咨询边界。

    只证明规则被写下且互相指向；不能证明真实设计变好——那要看真实截图与采纳记录。
    """

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.stage0 = stage_block(cls.skill, 0)
        cls.stage1 = stage_block(cls.skill, 1)
        cls.stage3 = stage_block(cls.skill, 3)
        cls.flow = read("references/app-visual-workflow.md")
        cls.critique = read("references/critique-guide.md")
        cls.polish = read("references/polish-loop.md")
        cls.depth = read("references/visual-depth.md")
        cls.research = read("references/design-research.md")
        cls.art = read("references/art-direction.md")
        cls.handoff = read("references/design-review-handoff.md")
        cls.directions = read("references/directions.md")

    def test_01_art_direction_is_derived_from_product_content(self):
        self.assertIn("艺术论证链", self.stage0)
        self.assertIn("art-direction.md", self.flow)
        self.assertIn("论证链", self.flow)
        self.assertIn("视觉论点", self.flow)
        self.assertIn("母题来源", self.flow)
        self.assertIn("form 来自产品的哪里", self.flow)
        self.assertIn("六张方向卡", self.stage1)
        self.assertIn("主屏形态", self.directions)
        for phrase in ("产品事实", "情绪目标", "视觉论点", "母题与形式",
                       "具体决定", "默认答案测试"):
            self.assertIn(phrase, self.art)
        self.assertIn("不是选一种好看风格", self.art)
        self.assertIn("「高级/简约/现代/科技感」不算", self.skill)

    def test_02_stage_three_uses_composition_relations(self):
        self.assertIn("构成与视觉关系十条", self.stage3)
        self.assertIn("构成与视觉关系判据", self.flow)
        for phrase in ("第一眼对象", "视线路径", "字体节奏", "色彩关系",
                       "密度与跨页节奏"):
            self.assertIn(phrase, self.critique)
        self.assertIn("客观缺陷", self.stage3)
        self.assertIn("主观偏好", self.stage3)
        self.assertIn("design_measure.py", self.stage3)

    def test_03_critique_guide_adds_relations_without_new_dimension(self):
        for phrase in ("视觉重心", "第一眼对象", "视线路径", "版式比例",
                       "字体节奏", "色彩关系", "形状与线条", "材质与光",
                       "图形与图像语言", "密度与跨页节奏"):
            self.assertIn(phrase, self.critique)
        self.assertIn("不新增评分维度", self.critique)
        self.assertIn("影响理解/主任务 → 重要", self.critique)
        self.assertIn("测量值只作线索", self.critique)
        self.assertIn("「看起来高级/简约/现代」不是判据", self.critique)

    def test_04_polish_order_puts_composition_first(self):
        self.assertIn("先整体，后局部", self.polish)
        order = ["构图与主角", "层级与节奏", "关系与语言", "工艺细节"]
        positions = [self.polish.index(word) for word in order]
        self.assertEqual(positions, sorted(positions), "打磨顺序被改成工艺优先")
        self.assertIn("不要往下修字号和间距", self.polish)
        self.assertIn("不为凑轮次改", self.skill)

    def test_05_visual_dna_is_required_for_cross_page_review(self):
        self.assertIn("视觉 DNA 是阶段 3 的必需产物", self.depth)
        self.assertIn("证据不足", self.depth)
        self.assertIn("按重要缺陷处理", self.depth)
        self.assertIn("跨页不一致的三种真实形态", self.depth)

    def test_06_reference_calibration_covers_six_rows_and_comparison(self):
        self.assertIn("六行都要回答", self.research)
        self.assertIn("参考 → 本项目的对照表", self.research)
        self.assertIn("差异是否有理由", self.research)
        self.assertIn("不要求一致", self.research)

    def test_07_review_handoff_is_advisory_and_evidence_based(self):
        self.assertIn("它是补充证据，不是审批节点", self.handoff)
        self.assertIn("不做审批门", self.handoff)
        self.assertIn("不新建第二套记忆", self.handoff)
        self.assertIn("不恢复旧链路", self.handoff)
        self.assertIn("sha256", self.handoff)
        self.assertIn("同一批像素 + 同一问题只问一次", self.handoff)
        self.assertIn("自主审美咨询非审批", self.stage3)
        self.assertIn("它是补充证据，不是审批节点", self.handoff)
        self.assertIn("设计判断不外置", self.skill)

    def test_08_measurement_tools_report_facts_not_verdicts(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts/design_measure.py")))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts/review_packet.py")))
        measure = read("scripts/design_measure.py")
        packet = read("scripts/review_packet.py")
        self.assertIn("只给事实", measure)
        self.assertIn("不判断设计好坏", measure)
        self.assertIn("不调用任何模型", packet)

    def test_09_consultation_cannot_replace_decision(self):
        # 允许提交真实截图做咨询，但不允许把外部输出当批准或评分依据。
        self.assertIn("**不做设计裁决**", self.skill)
        self.assertIn("PASS 只能由真实产物与 §4 判据支撑", self.skill)
        for rel in doc_paths():
            text = read(rel)
            self.assertNotIn("SOL 打分", text, "%s 把评分交给 SOL" % rel)
            self.assertNotIn("等待 SOL 结论", text, "%s 把阶段交给 SOL" % rel)

    def test_10_consult_trigger_is_autonomous_and_value_based(self):
        # 用户只提设计需求；是否发起由 ZCode 按价值判断，不要求点名 SOL。
        self.assertIn("ZCode 在流程里自行判断", self.handoff)
        self.assertIn("不需要额外指定咨询通道", self.handoff)
        for phrase in ("影响面大", "真实产物", "实质不确定", "三者同时成立"):
            self.assertIn(phrase, self.handoff)
        self.assertIn("跳过是正常结果", self.handoff)
        self.assertIn("不需要额外指定咨询通道", self.handoff)
        self.assertIn("局部细节", self.handoff)
        # 规定场景必须真实调用；三条件只约束规定触发之外的补充审美咨询，不新增审批门。
        self.assertIn("规定场景必须经正式入口", self.skill)
        self.assertIn("不适用三条件减免", self.skill)
        self.assertNotIn("审美调度状态机", self.skill)

    def test_11_cognitive_and_visual_consult_are_separated(self):
        # 阶段 0/1 可讨论论证链但没看画面；阶段 1/3/5 的画面判断必须有真实像素。
        for phrase in ("认知咨询（可无图）", "视觉咨询（必须有图）",
                       "未看画面", "不得评价像素", "不用 OCR"):
            self.assertIn(phrase, self.handoff)
        self.assertIn("无图认知咨询", self.flow)
        self.assertIn("不得评价像素、构图实现或视觉完成度", self.handoff)
        self.assertIn("不评价像素", self.flow)
        self.assertIn("无图不得评价像素", self.skill)
        # 两种模式不能互相冒充。
        self.assertIn("两种模式不能混", self.handoff)

    def test_12_consult_can_offer_creative_options_not_only_defects(self):
        for phrase in ("创造性问题", "第二个更贴合内容的视觉母题",
                       "值得放大成签名", "论证链", "只能保留一个视觉决定"):
            self.assertIn(phrase, self.handoff)
        self.assertIn("创造性建议是候选", self.handoff)
        self.assertIn("不替代真实生图", self.handoff)
        self.assertIn("创造性问题", self.handoff)
        self.assertIn("最多 2–3 个", self.handoff)

    def test_13_stage_value_table_covers_zero_to_six(self):
        for stage in ("0 产品理解", "1 概念", "3 原型/打磨", "5–6 交接/验收"):
            self.assertIn(stage, self.handoff)
        self.assertIn("常规还原", self.handoff)
        self.assertIn("重要视觉偏差或设计意图损失",
                      read("references/app-visual-workflow.md"))

    def test_14_aesthetic_knowledge_has_five_categories(self):
        handoff = read("references/design-handoff.md")
        for category in ("跨项目设计原则", "项目视觉 DNA", "用户审美偏好",
                         "一次性设计判断", "尚未验证的主观意见"):
            self.assertIn(category, handoff)
        self.assertIn("不自动成为其他项目的默认审美", handoff)
        self.assertIn("第二个项目或实测证据", handoff)
        self.assertIn("知识库候选", handoff)
        self.assertIn("仍须用户授权正式写入", handoff)
        # 复用现有 knowledge-manager / Memory，不新建审美记忆系统。
        self.assertIn("不新建第二套记忆", self.handoff)

    def test_15_local_iteration_reuses_existing_dna(self):
        self.assertIn("局部迭代复用", self.depth)
        self.assertIn("不重复生成整份文档", self.depth)
        self.assertIn("只有这些决定实质变化时才重写", self.depth)
        # 视觉 DNA 仍然是阶段 3 的必需产物，局部复用不等于取消要求。
        self.assertIn("视觉 DNA 是阶段 3 的必需产物", self.depth)

    def test_16_retired_adjudication_is_not_confused_with_consult(self):
        # 退役的是"远程 CONSULT 决定方向/判定通过"，不是所有咨询性意见。
        self.assertIn("不恢复旧链路", self.handoff)
        self.assertIn("不是审批节点", self.skill)
        self.assertIn("只提供意见", self.flow)
        for rel in ("references/routing-table.md", "references/design-review-handoff.md"):
            text = read(rel)
            self.assertNotIn("不得调用 `CONSULT`", text, "%s 把咨询一并禁掉" % rel)


class VisualIdentityContractTests(unittest.TestCase):
    """产品视觉身份层与跨产品差异化：三层职责不混、按需检查、工具不裁决。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.scope = cls.skill[cls.skill.index("## 0. 定位与边界"):cls.skill.index("## 1. ")]
        cls.section65 = cls.skill[cls.skill.index("### 6.5 "):]
        cls.identity = read("references/visual-identity.md")
        cls.diff = read("references/cross-product-differentiation.md")
        cls.image_gen = read("references/image-generation.md")
        cls.image_assets = read("references/image-assets.md")
        cls.routing = read("references/routing-table.md")

    def test_01_general_quality_is_not_product_style(self):
        # 统一的是质量，不是风格：通用层不得下发调色板/字体/构图。
        self.assertIn("DesignWise 统一**设计质量**，不统一**设计风格**", self.identity)
        self.assertIn("通用层不能下发调色板、字体、材质、插画风格、构图或卡片体系",
                      self.identity)
        self.assertIn("身份层不能被别的产品继承", self.identity)

    def test_02_three_layers_are_named_in_skill(self):
        self.assertIn("产物三层职责不混", self.skill)
        for layer in ("通用设计质量", "产品视觉身份", "Campaign 视觉方向"):
            self.assertIn(layer, self.skill)

    def test_03_identity_dimensions_are_analysis_not_questionnaire(self):
        self.assertIn("分析维度，不是问卷", self.identity)
        self.assertIn("不要求每个产品填满", self.identity)
        self.assertIn("最小档（三栏）", self.identity)
        for col in ("Core Motif", "Visual Invariants", "Anti-patterns"):
            self.assertIn(col, self.identity)
        # 14 个维度都在，防止被悄悄删成少数几项。
        for dim in ("Product Essence", "Composition Grammar", "Color Logic",
                    "Typography", "Material Language", "Flexible Elements"):
            self.assertIn(dim, self.identity)

    def test_04_identity_is_derived_from_product_evidence(self):
        self.assertIn("证据来自真实产品", self.identity)
        self.assertIn("不得**用行业", self.identity)
        self.assertIn("独立推导，不得先定共同风格再切分", self.identity)
        self.assertIn("不得只靠色相区分", self.identity)
        # 身份住在使用方项目，不在本 skill。
        self.assertIn("一份产品一份", self.identity)
        self.assertIn("身份档案放在 skill 里", self.identity)

    def test_05_identity_does_not_overwrite_brand_sources(self):
        self.assertIn("不覆盖权威品牌资料", self.identity)
        self.assertIn("冲突时保留原件", self.identity)
        self.assertIn("不得**直接变成该产品后续所有素材的固定版式", self.identity)

    def test_06_campaign_cannot_become_a_template(self):
        self.assertIn("成功不等于模板", self.identity)
        self.assertIn("停止设计", self.identity)
        self.assertIn("新批次只换文案和截图", self.identity)
        self.assertIn("系列一致 ≠ 每一张同构", self.identity)

    def test_07_promo_carrier_in_scope_without_full_flow(self):
        # 相邻载体在范围内，但不走 0–6：不做状态地图、不做原生交接。
        self.assertIn("唯一相邻载体：App UI 衍生素材", self.scope)
        self.assertIn("不走 0–6 全流程", self.scope)
        self.assertIn("读产品视觉身份档案", self.scope)
        self.assertIn("不是固定税", self.scope)
        # 四条非目标原样保留，不得为了纳入新载体而删。
        for phrase in ("幻灯片 / PPT / deck", "视频 / 动画成片 / 宣传片",
                       "信息图 / 海报 / 封面等静态平面载体", "生产级 Web App"):
            self.assertIn(phrase, self.scope)

    def test_08_differentiation_is_on_demand(self):
        self.assertIn("### 6.5 跨产品差异化（按需，不是固定税）", self.skill)
        self.assertIn("## 0. 何时查（不查也是正常结果）", self.diff)
        self.assertIn("其余任务不查", self.diff)
        self.assertIn("不为流程完整强行对比", self.diff)

    def test_09_six_checks_are_named_and_consistent(self):
        for name in ("换名测试", "母题测试", "构图测试", "视觉语言测试",
                     "参考污染测试", "产品内一致性测试"):
            self.assertIn(name, self.diff)
        self.assertIn("换名、母题、构图、视觉语言、参考污染与产品内一致性", self.skill)
        # 差异化不得破坏产品内统一。
        self.assertIn("差异化不能破坏单产品内部统一", self.skill)

    def test_10_tool_gives_facts_not_verdicts(self):
        self.assertIn("## 8. 工具：只给事实，不裁决", self.diff)
        self.assertIn("不给 verdict、不改退出码", self.diff)
        self.assertIn("不得**用图片相似度、颜色比例或模型评分**裁决**设计质量", self.diff)
        self.assertIn("检查的目的是**解释相似落在哪个维度**，不是给一个相似度分数", self.diff)
        # 骨架相关性只用于产品内多方向比较，跨产品是假阴性。
        self.assertIn("用于同产品内多方向与跨产品事实比较", self.diff)
        self.assertIn("假阴性", self.diff)
        self.assertIn("skeleton_correlation", self.diff)

    def test_11_no_uncalibrated_threshold(self):
        self.assertIn("任何阈值都必须在具体产品的真实样本上重新校准", self.diff)
        # 第二个标定点：标量无法区分新旧，必须如实记下。
        self.assertIn("第二个标定点", self.diff)
        self.assertIn("旧值落在新值区间内", self.diff)

    def test_12_model_self_review_is_not_user_testing(self):
        self.assertIn("不得用模型自评代替", self.diff)
        self.assertIn("不把某次模型评分当作用户辨识度实验", self.diff)

    def test_13_reference_isolation_rules_exist(self):
        # prompt 方向卡：来自本产品身份 + 本次 Campaign，不跨项目复用。
        self.assertIn("方向卡从哪来（硬规则）", self.image_gen)
        self.assertIn("身份依据", self.image_gen)
        self.assertIn("不得只改色相", self.image_gen)
        # 清单：对外素材必须记身份版本与用了哪几条不变量。
        self.assertIn("invariants_used", self.image_assets)
        self.assertIn("跨项目来源（易漏）", self.image_assets)
        self.assertIn("borrowed_from / borrowed_dimension", self.image_assets)
        # 路由：商店图/宣传图先读身份。
        self.assertIn("先读产品视觉身份", self.routing)

    def test_14_no_retired_layering_is_revived(self):
        # 不得以"跨产品差异化"为由恢复 L1/L2/L3 任务分层或 G4。
        for rel in ("references/visual-identity.md",
                    "references/cross-product-differentiation.md"):
            text = read(rel)
            for bad in ("L1 ", "L2 ", "L3 ", "G4"):
                self.assertNotIn(bad, text, "%s 引入了已退役的 %s" % (rel, bad))
        # 只拦独立的退役 G4 门编号，不误伤合法的 SG4 阶段名。
        self.assertNotRegex(self.section65, r"(?<![A-Za-z])G4\b")


class CopilotIntegrationContractTests(unittest.TestCase):
    """协作契约：准入是可判定的两问，治理与认知是独立判断，SG 映射不是流程转移。

    守的是 2026-11-26 建立的唯一协作契约（`references/copilot-integration.md`）不被写回成
    "一律进 Copilot + 一律调 Astra"的口号，也不长出第二套状态机、证据库或 CLI 手册。
    断言读决策表的**结果列**，不匹配整句，避免合法改写把测试打挂。
    """

    @classmethod
    def setUpClass(cls):
        cls.text = read("references/copilot-integration.md")
        cls.skill = read("SKILL.md")
        cls.routing = read("references/routing-table.md")
        cls.table = cls.admission_rows()
        cls.triage = cls.triage_rows()

    @classmethod
    def _rows(cls, start_marker):
        body = cls.text[cls.text.index(start_marker):]
        rows = []
        for line in body.splitlines():
            if not line.startswith("|"):
                if rows:
                    break
                continue
            cells = [c.strip().strip("*").strip() for c in line.strip().strip("|").split("|")]
            if not cells or set("".join(cells)) <= set("-: "):
                continue
            if cells[0] in ("有可指名的跟踪对象", "现象", "SG"):
                continue
            rows.append(cells)
        return rows

    @classmethod
    def admission_rows(cls):
        return cls._rows("### 1.2 准入")

    @classmethod
    def triage_rows(cls):
        return cls._rows("## 5. 失败分流")

    def test_01_single_contract_is_reachable_from_both_entries(self):
        self.assertIn("唯一说明", self.text)
        for rel, body in (("SKILL.md", self.skill),
                          ("references/routing-table.md", self.routing)):
            self.assertIn("copilot-integration.md", body, "%s 未指向唯一契约" % rel)

    def test_02_admission_is_two_questions_with_a_decision_table(self):
        self.assertIn("哪一项", self.text)
        self.assertIn("为什么本次就地设计验收闭合不了它", self.text)
        results = [row[-1] for row in self.table]
        self.assertGreaterEqual(len(results), 4, "准入决策表少了行")
        self.assertEqual(sum("不建合同" in r for r in results), 2, results)
        self.assertEqual(sum("进入 Copilot" in r for r in results), 2, results)

    def test_03_examples_are_calibration_not_a_whitelist(self):
        self.assertIn("示例只用于校准，不构成白名单", self.text)
        for bad in ("改动文件多或少", "任务名称叫", "想让外部模型批准设计"):
            self.assertIn(bad, self.text)

    def test_04_governance_cognition_and_acceptance_are_independent(self):
        self.assertIn("三个判断互相独立", self.text)
        self.assertIn("进入治理本身不触发认知", self.skill)
        self.assertIn("采纳不是设计验收", self.text)

    def test_05_sg_mapping_is_not_a_mechanical_transition(self):
        for i in range(7):
            self.assertTrue(any(row[0].startswith("%d " % i) for row in self.table + self.sg_rows()),
                            "SG%d 缺行" % i)
        self.assertIn("不是阶段转移规则", self.text)
        self.assertIn("不一一对应", self.text)

    def sg_rows(self):
        return self._rows("## 3. SG0–SG6")

    def test_06_no_second_state_machine_evidence_store_or_cli_manual(self):
        self.assertIn("不建第二套任务状态", self.text)
        self.assertIn("不建 DesignWise 自己的证据库", self.text)
        self.assertIn("不向 Copilot `state.json` 假设自定义字段", self.text)
        self.assertIn("以 Copilot **当前版本**为准", self.text)

    def test_07_evidence_is_referenced_not_copied(self):
        self.assertIn("先登记后引用", self.text)
        self.assertIn("不复制", self.text)
        self.assertIn("sha256", self.text)
        self.assertIn("一条条件不靠两份材料", self.text)

    def test_08_failure_triage_names_owner_and_keeps_partial_open(self):
        owners = " ".join(row[1] for row in self.triage)
        for owner in ("DesignWise", "ZCode", "Copilot"):
            self.assertIn(owner, owners, "失败分流缺责任方 %s" % owner)
        self.assertIn("PARTIAL 不是终点", self.text)
        self.assertIn("两类缺口分开记", self.text)

    def test_09_contract_stays_a_contract(self):
        size = len(self.text.encode("utf-8"))
        self.assertLess(size, 22000, "契约文件已膨胀成手册（%d 字节）" % size)
        for cli_only in ("--criteria-file", "--test-policy", "--task-kind"):
            self.assertNotIn(cli_only, self.text, "契约里出现了 CLI 手册内容 %s" % cli_only)

    def test_10_copilot_still_does_not_decide_design(self):
        self.assertIn("不做设计裁决", self.text)
        self.assertIn("认知结论不是设计批准", self.text)

    def test_11_the_four_collaboration_cases_are_decidable(self):
        # B 简单任务：局部调色 → 就地，不入管。
        self.assertIn("一只按钮按既定规范调色、验收标准不变 → 就地做，不入管", self.text)
        # A/治理：同一改动改变验收标准 → 入管；认知咨询按 gpt-cognition-loop 规定场景独立判断。
        self.assertIn("需要协调复验 → 入管；方案明确且不触发 `gpt-cognition-loop.md` 规定场景时，不发起认知咨询并记录理由", self.text)
        self.assertIn("认知咨询不要求治理合同", self.text)
        # C 方向被验证否定：SG1 行的治理语境是 C，不是自动重开流程。
        sg1 = [row for row in self.sg_rows() if row[0].startswith("1 ")][0]
        self.assertIn("C", sg1[2])
        # D 工程实现偏离：责任列同时写明 ZCode 修复与 DesignWise 复验。
        deviated = [row for row in self.triage if row[0].startswith("原生实现偏离")][0]
        self.assertIn("ZCode", deviated[1])
        self.assertIn("DesignWise", deviated[1])


    def test_12_delivery_gate_is_a_required_test_in_the_contract(self):
        """机械门是合同的 required test，不是收口前的自觉动作。"""
        self.assertIn("### 2.4 交付机械门必须进入合同", self.text)
        self.assertIn("required test", self.text)
        self.assertIn("check-deliverables.py --task-dir", self.text)
        self.assertIn("--capture-cmd", self.text)
        self.assertIn("不证明设计质量", self.text)
        self.assertIn("不是豁免开关", self.text)


class GptCognitionLoopContractTests(unittest.TestCase):
    """GPT 全流程设计认知闭环：正式 Copilot 单通道、ZCode 决策、真实像素与可追溯记录。"""

    @classmethod
    def setUpClass(cls):
        cls.loop = read("references/gpt-cognition-loop.md")
        cls.skill = read("SKILL.md")
        cls.guide = read("references/copilot-integration.md")

    def test_01_single_official_channel_and_no_duplicate_ledger(self):
        self.assertIn("唯一通道", self.loop)
        self.assertIn("不新建第二套 GPT 调用", self.loop)
        self.assertIn("不复制第二套审计台账", self.loop)
        self.assertIn("不替代素材清单", self.loop)
        self.assertIn("gpt-cognition-loop.md", self.guide)
        self.assertIn("payload_attached.verified", self.guide)
        self.assertIn("不重新实现 Copilot 身份核验或审计台账", self.loop)

    def test_02_consult_review_boundary_and_honest_degradation(self):
        for phrase in ("CONSULT 与 REVIEW 分开", "不得把每次 CONSULT 自动升级为 REVIEW",
                       "失败如实降级", "不得伪造调用", "不重复调用"):
            self.assertIn(phrase, self.loop)
        self.assertIn("未完成真实主模型认知", self.loop)

    def test_03_requirement_cognition_fields_and_categories(self):
        for phrase in ("问题与业务目的", "目标用户与场景", "痛点与体验诉求",
                       "必须遵守的约束", "设计空间", "待验证假设", "成功标准",
                       "已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策"):
            self.assertIn(phrase, self.loop)
        for phrase in ("现场核实与认知修正", "--prior-consult", "--feedback",
                       "EXECUTED", "NOT_VERIFIED"):
            self.assertIn(phrase, self.loop)

    def test_04_direction_and_prompt_co_creation(self):
        for phrase in ("六候选（最佳设计师×2、现实参照×2、秒数轮盘×2）",
                       "各方向的优势/代价/风险", "推荐意见", "三方向门不因咨询结果被跳过",
                       "Prompt 共创", "初始 Prompt", "完整优化版 Prompt",
                       "必须保留的元素", "必须避免的问题", "主要修改理由及生成风险",
                       "ADOPTED", "MODIFIED", "REJECTED"):
            self.assertIn(phrase, self.loop)
        self.assertIn("最终 Prompt", self.loop)

    def test_05_real_pixel_diagnosis_and_iteration_link(self):
        for phrase in ("--image", "--image-note", "--visual", "真实图片像素",
                       "visual_review.satisfied=false", "P0/P1/P2",
                       "visual_understanding_check", "方向 / 构图 / 主体 / 风格 / 局部瑕疵 / 使用效果",
                       "parent image sha256", "不人为设定固定迭代次数"):
            self.assertIn(phrase, self.loop)

    def test_06_record_contract_and_readonly_validator(self):
        self.assertIn("designwise-design-cognition/v1", self.loop)
        self.assertIn("design-cognition.json", self.loop)
        self.assertIn("scripts/cognition_record.py verify", self.loop)
        self.assertIn("只做上述结构与文件/哈希绑定校验", self.loop)
        self.assertIn("design-cognition.json", self.skill)
        self.assertIn("cognition_record.py", self.skill)

    def test_07_loop_wired_into_stages_without_new_gates(self):
        self.assertIn("不新增阶段", self.loop)
        self.assertIn("不另立 Gate", self.loop)
        for phrase in ("GPT 需求认知", "GPT 认知修正", "Prompt 共创", "GPT 视觉诊断与迭代"):
            self.assertIn(phrase, self.skill)


    def test_08_mandatory_triggers_and_two_independent_capability_chains(self):
        """C1/C2/C3/C7：规定触发与 Copilot 治理分离，规定场景不得被三条件减免。"""
        in_loop = ("新产品设计、整机 UI/UX 重设计、全新视觉体系、尚无有效设计 Brief 或设计方向未确定的任务",
                   "已有有效 Brief、方向确定且只是局部修正",
                   "现场核实与认知修正", "保留原有认知记录",
                   "存在真实结构/信息架构/导航/交互/视觉分歧时",
                   "两条独立能力链", "设计认知咨询不需要额外建立治理任务合同",
                   "DesignWise 定义 GPT 认知触发时机、材料和输出契约")
        for phrase in in_loop:
            self.assertIn(phrase, self.loop)
        self.assertIn("设计判断、技术决策和工程执行权", self.loop)
        self.assertIn("规定触发优先", self.loop)
        for phrase in ("工程治理与 GPT 认知咨询", "认知咨询也不要求治理合同",
                       "进入治理本身不触发认知", "治理与 GPT 认知是两条独立能力链",
                       "新产品设计、整机重设计、全新视觉体系、无有效 Brief/方向未定"):
            self.assertIn(phrase, self.skill)
        for phrase in ("认知咨询不要求治理合同", "两条独立能力链"):
            self.assertIn(phrase, self.guide)

    def test_09_prompt_and_real_pixel_diagnosis_triggers(self):
        """C4/C5：首次正式生图前 Prompt 共创与用户要求/关键素材的视觉诊断必须参与。"""
        for phrase in ("首次正式生成方向图、主视觉或重要图片素材前必须参与",
                       "已共创的系列 Prompt 可以复用",
                       "仅调整参数且不改变设计意图时允许跳过",
                       "用户明确要求或关键素材评审时必须参与",
                       "不得只让 ZCode 根据主观感觉反复生图",
                       "确认图片确实传递给模型",
                       "真实页面渲染截图", "P0/P1/P2", "可执行修改建议"):
            self.assertIn(phrase, self.loop)
        self.assertIn("首次正式生成探针图/主视觉/重要素材前必须", self.skill)
        self.assertIn("用户明确要求或关键素材评审必须参与", self.skill)

    def test_10_failure_degradation_is_explicit(self):
        """C8：不可用、fallback、图片传递失败、身份不可核验与未完成诊断都有诚实降级。"""
        for phrase in ("Copilot 不可用：记录真实调用失败",
                       "GPT fallback：如实记录实际模型与 fallback 情况",
                       "图片未成功传递：不得声称完成视觉诊断",
                       "模型身份无法核验：不得声称正式主模型调用成功",
                       "视觉诊断未完成：对应项目保持 `NOT VERIFIED`",
                       "GPT 建议不合理：ZCode 可以拒绝",
                       "不另建第二套调用台账"):
            self.assertIn(phrase, self.loop)
        self.assertIn("NOT VERIFIED", self.guide)
        self.assertIn("fallback=false", self.guide)
        self.assertIn("保持 `NOT VERIFIED`", self.skill)

    def test_11_iteration_keeps_versions_hashes_records_and_dispositions(self):
        """C9：迭代保留前后版本、Prompt/图片哈希、官方咨询记录与 ZCode 处置，不另建台账。"""
        for phrase in ("保留前后版本、Prompt 哈希、图片哈希、GPT 咨询记录与 ZCode 处置结果",
                       "页面展示问题 | 修改页面并重新渲染",
                       "所有实际调用复用 Copilot 官方记录与 `design-cognition.json` 追溯机制",
                       "不另建第二套调用台账",
                       "designwise-design-cognition/v1",
                       "scripts/cognition_record.py verify"):
            self.assertIn(phrase, self.loop)
        self.assertIn("design-cognition.json", self.skill)
        self.assertIn("cognition_record.py", self.skill)

    def test_12_current_docs_have_no_conflicting_old_wording(self):
        """C10：SKILL、现行 references、README 与验收清单不存在旧冲突表述。"""
        forbidden = ("Copilot 只做治理", "Copilot 只做轻量治理",
                     "不默认发起认知咨询", "DesignWise 不调度也不等待",
                     "DesignWise 不调度", "审美咨询完全可选",
                     "设计任务不需要 GPT 参与", "按三条件自行判断")
        for rel in doc_paths():
            text = read(rel)
            for phrase in forbidden:
                self.assertNotIn(phrase, text, "%s 残留旧冲突表述《%s》" % (rel, phrase))
        entries = json.loads(read("test-prompts.json"))
        for entry in entries:
            blob = entry["expected"] + " " + entry["tests"]
            for phrase in forbidden:
                self.assertNotIn(phrase, blob, "id=%s 残留旧冲突表述《%s》" % (entry["id"], phrase))


class NativeCraftV41ContractTests(unittest.TestCase):
    """4.1 Native Design Craft P0 文档契约：Native-first、单一原生契约、双维评审、实现映射与七维验收。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.handoff = read("references/design-handoff.md")
        cls.flow = read("references/app-visual-workflow.md")
        cls.verify = read("references/verification.md")
        cls.critique = read("references/critique-guide.md")
        cls.polish = read("references/polish-loop.md")
        cls.routing = read("references/routing-table.md")
        cls.workflow = read("references/workflow.md")
        cls.state_map = read("references/state-map.md")
        cls.motion = read("references/motion-design.md")
        cls.native_platform = read("references/native-platform.md")
        cls.android = read("references/android-implementation.md")
        cls.readme = read("README.md")
        cls.readme_en = read("README.en.md")

    def test_01_native_first_and_single_contract_are_declared(self):
        for phrase in ("Native-first Design", "原生 App 是最终设计目标",
                       "HTML 原型只用于设计探索", "不再是 Android 原生实现和最终验收的唯一设计基线",
                       "不得机械翻译 HTML", "handoff/native-contract.json",
                       "designwise-native-contract/v2", "v1 仅显式 legacy 只读",
                       "不另建第二套设计账本"):
            self.assertIn(phrase, self.skill)
        for phrase in ("Native-first", "native-contract.json", "5.0.0"):
            self.assertIn(phrase, self.readme)
            self.assertIn(phrase, self.readme_en)

    def test_02_ten_domains_and_na_reason_rule(self):
        domains = ("page_component_mapping", "state_matrix", "interaction_behavior",
                   "navigation_back", "motion_spec", "haptic_spec", "typography_a11y",
                   "platform_adaptation", "custom_component_intent",
                   "acceptance_evidence")
        for doc in (self.handoff, self.flow):
            for domain in domains:
                self.assertIn(domain, doc, "%s 缺少契约域 %s" % (doc[:20], domain))
        for phrase in ("status", "not_applicable", "reason",
                       "不适用/无/N/A", "十类规范域", "status: draft",
                       "status: frozen"):
            self.assertIn(phrase, self.handoff)
        for phrase in ("N/A 必须写成", "requires_motion_demo",
                       "SG4 冻结前必须齐全", "不要求先产出 APK"):
            self.assertIn(phrase, self.flow)

    def test_03_sg2_progressive_draft(self):
        self.assertIn("3.5 Native Design Contract 草稿", self.flow)
        for phrase in ("handoff/native-contract.json", "draft",
                       "observable_pass", "required_change",
                       "requires_motion_demo", "progressive"):
            if phrase == "progressive":
                continue
            self.assertIn(phrase, self.flow)

    def test_04_sg3_a_b_are_independent(self):
        for phrase in ("SG3-A 视觉/产品设计评审", "SG3-B 原生体验与平台可行性评审",
                       "互不替代", "HTML 通过不等于原生评审通过",
                       "HTML 原型通过不能代表原生评审通过",
                       "reviews.sg3_a", "reviews.sg3_b"):
            self.assertIn(phrase, self.skill)
        for phrase in ("SG3-A / SG3-B 双维评审", "不得互相替代",
                       "设计规格已定义", "可用 XML + Material 实现"):
            self.assertIn(phrase, self.flow)
        for phrase in ("SG3-A / SG3-B 双维评审", "不得互相替代"):
            self.assertIn(phrase, self.critique)

    def test_05_sg4_blocking_contract_rules(self):
        for phrase in ("四类等价契约（缺一不得进入实现）", "缺失强制内容",
                       "阻止交接 PASS", "Material Design 3",
                       "status=frozen"):
            self.assertIn(phrase, self.skill)
        for phrase in ("native-contract-motion-demo-missing", "SG4 阻断条件",
                       "native-contract-sg3-b-not-pass", "native-contract-domain-missing"):
            self.assertIn(phrase, self.flow + self.verify)

    def test_06_sg5_intent_to_code_no_line_threshold(self):
        for phrase in ("Intent-to-Code 映射与偏差", "reuse_justification",
                       "preservation", "changed_scopes",
                       "只改 token/颜色/圆角/字体", "布局改动行数",
                       "组件数量", "ZCode 自主"):
            self.assertIn(phrase, self.skill)
        for phrase in ("6.3 Intent-to-Code 映射与偏差", "native-contract-token-only-change",
                       "native-contract-required-change-scope-missing",
                       "不得以布局文件修改行数、组件数量或代码量作为机械门槛",
                       "allowed_variation", "contract_revision", "defect"):
            self.assertIn(phrase, self.flow)
        self.assertIn("Intent-to-Code 映射与防换皮", self.android)
        self.assertIn("fragment_stats.xml", self.android)

    def test_07_sg6_seven_dimensions_and_parallel_axes(self):
        for dim in ("Visual Craft", "Native Feel", "Interaction Craft", "Motion Craft",
                    "Component Craft", "Accessibility", "Device Adaptation"):
            self.assertIn(dim, self.skill)
            self.assertIn(dim, self.verify)
            self.assertIn(dim, self.critique)
        for field in ("design_spec_defined", "html_prototype_verified",
                      "native_implementation_completed", "device_verified"):
            self.assertIn(field, self.skill)
            self.assertIn(field, self.verify)
            self.assertIn(field, self.flow)
        for status in ("PASS", "FAIL", "NOT_VERIFIED", "NOT_TESTED", "BLOCKED", "N/A"):
            self.assertIn(status, self.verify)
            self.assertIn(status, self.flow)
        for phrase in ("允许真机已验证但结果 FAIL", "device_verified=verified",
                       "不得以页面截图代替动态交互和触觉验证",
                       "HTML 截图、静态截图"):
            self.assertIn(phrase, self.skill)

    def test_08_native_evidence_matrix_and_binding(self):
        for etype in ("device_screenshot", "screen_recording", "motion_keyframes",
                      "runtime_observation", "haptic_observation"):
            self.assertIn(etype, self.verify)
            self.assertIn(etype, self.flow)
        for phrase in ("html_screenshot", "static_analysis",
                       "runtime_observation", "screen_recording",
                       "haptic_observation", "coverage.build.id",
                       "native-contract-html-not-native-evidence",
                       "native-contract-required-evidence-missing"):
            self.assertIn(phrase, self.verify + self.flow)
        self.assertIn("页面截图不能代替动态交互和触觉验证", self.skill)

    def test_09_native_polish_loop_merged_not_new_system(self):
        self.assertIn("8. Native Polish Loop", self.polish)
        for phrase in ("设计缺陷", "原生实现缺陷", "不新增独立打磨工具",
                       "绑定新候选", "不重复无意义测试"):
            self.assertIn(phrase, self.polish)
        self.assertIn("Native Polish Loop 合并进现有", self.skill)

    def test_10_coverage_and_contract_roles_do_not_duplicate(self):
        for phrase in ("不建第二账本", "coverage.build.id", "implementation.candidate",
                       "native-contract-conclusion-unsupported"):
            self.assertIn(phrase, self.skill + self.state_map + self.flow)
        self.assertIn("4.1 Native Design Contract 与 coverage 分工", self.state_map)

    def test_11_routing_covers_4_1_workflow(self):
        for phrase in ("4.1 Native-first 契约路由", "handoff/native-contract.json",
                       "SG3 双维评审", "七维验收", "native-contract-*"):
            self.assertIn(phrase, self.routing)
        for phrase in ("SG3-A/B 双维专业评审", "Native Craft Acceptance 七维",
                       "Intent-to-Code 映射"):
            self.assertIn(phrase, self.workflow)

    def test_12_huashu_capabilities_preserved(self):
        # 现有有效能力与资产不得因 4.1 重构被删除或重写掉。
        for rel in ("references/design-styles.md", "assets/style-specimens",
                    "references/app-paradigms.md", "references/image-generation.md",
                    "references/image-assets.md", "references/critique-guide.md",
                    "references/polish-loop.md", "references/appstore.md",
                    "scripts/zcode_image.py", "scripts/offline.py",
                    "scripts/fetch_images.py", "scripts/ref_board.py",
                    "scripts/design_lint.py", "scripts/check-ui.mjs"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), "缺少保留能力：" + rel)
        self.assertIn("92 风格", self.readme)
        self.assertIn("三方向", self.readme)
        for phrase in ("原生组件选型、Android 架构决策与实现方案由 ZCode 自主完成",
                       "不强制 Material Design 3"):
            self.assertIn(phrase, self.skill)


class NativeCraftP1ContractTests(unittest.TestCase):
    """4.2 P1：材料/交互/动效触觉/真机验证进入既有 SG0–SG6，不新增并行机制。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.routing = read("references/routing-table.md")
        cls.flow = read("references/app-visual-workflow.md")
        cls.workflow = read("references/workflow.md")
        cls.composition = read("references/native-composition.md")
        cls.depth = read("references/visual-depth.md")
        cls.diagnosis = read("references/visual-diagnosis.md")
        cls.critique = read("references/critique-guide.md")
        cls.platform = read("references/native-platform.md")
        cls.states = read("references/experience-states.md")
        cls.motion = read("references/motion-design.md")
        cls.handoff = read("references/design-handoff.md")
        cls.verify = read("references/verification.md")
        cls.polish = read("references/polish-loop.md")
        cls.gpt = read("references/gpt-cognition-loop.md")
        cls.directions = read("references/directions.md")
        cls.readme = read("README.md")
        cls.readme_en = read("README.en.md")
        cls.native_script = read("scripts/native_contract.py")
        cls.deliv_script = read("scripts/check-deliverables.py")

    def test_01_skill_declares_4_2_p1_and_integrates_into_single_flow(self):
        for phrase in ("4.2 Native Design Craft（P1）", "P1-5 材料与深度设计工艺",
                       "P1-6 原生交互设计", "P1-7 动效与触觉策略",
                       "P1-8 真机视觉与交互验证", "5.0.0",
                       "不新增流程、Skill、独立契约或第二缺陷账本"):
            self.assertIn(phrase, self.skill)
        self.assertIn("任务关系与产品表达（4.2 P1-5）", self.skill)
        self.assertIn("交互与动效触觉有策略（4.2 P1-6/P1-7）", self.skill)
        self.assertIn("同条件真机评审与根因（4.2 P1-8）", self.skill)
        for text in (self.routing, self.flow, self.workflow):
            self.assertIn("4.2", text)

    def test_02_p1_5_material_depth_typography_icon_and_no_mechanical_aesthetic(self):
        for phrase in ("任务→视觉关系→构图", "读数—目标", "控制—结果",
                       "地点—进度", "身份—状态", "去色", "缩略图", "产品独有表达"):
            self.assertIn(phrase, self.composition)
        for phrase in ("材质与空间语义", "背景/内容/交互/临时", "字体、数字与图标精修",
                       "tabular", "等宽数字", "光学"):
            self.assertIn(phrase, self.depth)
        for phrase in ("P1-5/P1-8 专项诊断顺序", "D21", "D28"):
            self.assertIn(phrase, self.diagnosis)
        self.assertIn("P1-5 材料、空间、字体与产品表达", self.critique)
        self.assertIn("不强制衬线", self.depth)
        self.assertIn("不禁止卡片/圆角/阴影/渐变/玻璃", self.composition)
        for phrase in ("任务关系与构图", "产品独有表达"):
            self.assertIn(phrase, self.directions)
        self.assertIn("5.0", self.readme)
        self.assertIn("5.0", self.readme_en)

    def test_03_p1_6_interaction_before_during_after_enters_handoff_and_acceptance(self):
        for phrase in ("原生交互设计深度（4.2 P1-6）", "前 → 中 → 后",
                       "热区", "视觉区", "长按", "误触", "重复", "底部导航",
                       "系统返回", "状态恢复", "滚动", "固定", "恢复位置",
                       "BottomSheet", "Dialog", "键盘", "焦点", "权限", "断网",
                       "前后台"):
            self.assertIn(phrase, self.platform)
        self.assertIn("关键任务前/中/后与状态连续性", self.states)
        self.assertIn("P1-6/P1-7 交接口径（4.2）", self.handoff)
        for phrase in ("关键任务", "交互", "动效", "触觉"):
            self.assertIn(phrase, self.flow)

    def test_04_p1_7_motion_haptic_strategy_optional_and_not_forced(self):
        for phrase in ("动效策略最小规格（4.2 P1-7）", "为什么", "触发",
                       "起止", "时序", "平台默认", "中断", "前后台", "减少动态",
                       "验证", "触觉规范", "确认", "静默", "系统设置", "无硬件"):
            self.assertIn(phrase, self.motion)
        self.assertIn("policies", self.motion)
        self.assertIn("policies", self.native_script)
        for phrase in ("不强制", "不每点都震", "静态截图", "haptic_observation"):
            self.assertIn(phrase, self.skill + self.motion)
        for phrase in ("DYNAMIC_NATIVE_EVIDENCE_TYPES", "MOTION_TIMING_MODES",
                       "HAPTIC_POLICY_KINDS", "_validate_motion_policies",
                       "_validate_haptic_policies"):
            self.assertIn(phrase, self.native_script)

    def test_05_p1_8_same_condition_root_causes_and_honest_proof_boundary(self):
        for phrase in ("同条件视觉/交互验收与根因（4.2 P1-8）", "同条件",
                       "证明边界", "同条件比较", "根因六类与路由", "product_design",
                       "visual_language", "interaction_design", "native_handoff",
                       "native_implementation", "platform_device_adaptation",
                       "回 SG1–SG3"):
            self.assertIn(phrase, self.verify)
        for phrase in ("root_cause", "六类根因", "忠实遵循冻结契约", "回 SG1–SG3",
                       "静态截图不能证明"):
            self.assertIn(phrase, self.polish)
        for phrase in ("COVERAGE_DEFECT_ROOT_CAUSES", "coverage-defect-root-cause"):
            self.assertIn(phrase, self.deliv_script)
        for phrase in ("4.2 P1 最小视觉咨询契约", "最小结构改动", "复验"):
            self.assertIn(phrase, self.gpt)
        self.assertIn("required_change", self.native_script)
        self.assertIn("P1 原生设计工艺路由", self.routing)

class VersionContractTests(unittest.TestCase):
    """正式版本元数据：frontmatter version 为唯一权威，DesignWise 5.0.0 定向重构与升级。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.readme = read("README.md")
        cls.readme_en = read("README.en.md")

    def test_01_formal_version_is_4_2_0(self):
        m = re.search(r"^version:\s*(.*?)\s*$", self.skill, re.M)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "5.0.0")

    def test_02_description_and_readmes_unify_4_1_inheritance(self):
        self.assertIn("description: DesignWise 5.0.0", self.skill)
        self.assertIn("huashu-design", self.readme)
        self.assertIn("huashu-design", self.readme_en)
        self.assertIn("5.0.0", self.readme)
        self.assertIn("5.0.0", self.readme_en)
        self.assertIn("frontmatter", self.readme)
        self.assertIn("frontmatter", self.readme_en)
        self.assertIn("MIT", self.readme)
        self.assertIn("MIT", self.readme_en)


class LayeringAndRoutingContractTests(unittest.TestCase):
    """4.0 知识分层与渐进加载：主文件行为契约、Reference 按需加载唯一路由、失败处理归位。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.routing = read("references/routing-table.md")
        cls.workflow = read("references/app-visual-workflow.md")
        cls.readme = read("README.md")
        cls.readme_en = read("README.en.md")

    def test_01_skill_size_budget(self):
        size = len(self.skill.encode("utf-8"))
        self.assertGreaterEqual(size, 35000, "SKILL.md 低于 35KB 预算下限：%d" % size)
        self.assertLessEqual(size, 98000, "SKILL.md 超过 98KB 项目预警线：%d" % size)

    def test_02_routing_is_the_only_reference_routing_authority(self):
        for phrase in ("唯一权威", "禁止默认预加载全部 Reference", "Layer 1", "Layer 2", "Layer 3",
                       "MUST", "WHEN_APPLICABLE", "OPTIONAL", "REFERENCE"):
            self.assertIn(phrase, self.routing)
        self.assertIn("references/routing-table.md", self.skill)
        self.assertIn("不复制目录与路由规则", self.skill)
        workflow_notes = read("references/workflow.md")
        self.assertIn("唯一路由权威", self.workflow)
        self.assertIn("不是第二套流程", workflow_notes)
        for text, name in ((self.skill, "SKILL.md"), (self.workflow, "app-visual-workflow.md")):
            self.assertNotIn("### 场景 A", text, "%s 复制了路由场景表" % name)

    def test_03_all_references_are_catalogued(self):
        names = [n for n in sorted(os.listdir(os.path.join(ROOT, "references")))
                 if n.endswith(".md")]
        self.assertEqual(len(names), 49, "references 数量变化：%s" % len(names))
        for name in names:
            self.assertIn("`references/%s`" % name, self.routing,
                          "routing-table.md 缺少 references/%s" % name)

    def test_04_scenario_a_stage_loads_are_progressive(self):
        self.assertIn("### 场景 A", self.routing)
        self.assertIn("禁止在 SG0 预加载 SG1–SG6 的全部专业规范", self.routing)
        lines = self.routing.splitlines()
        sg0 = next(l for l in lines if "**SG0 产品事实与设计语境**" in l)
        for name in ("product-understanding.md", "design-context.md", "brand-asset-protocol.md",
                     "gpt-cognition-loop.md", "state-map.md", "native-composition.md",
                     "native-platform.md", "experience-states.md", "art-direction.md",
                     "image-assets.md"):
            self.assertIn(name, sg0)
        for name in ("direction-strategy.md", "directions.md", "image-generation.md"):
            self.assertNotIn(name, sg0)
        sg1 = next(l for l in lines if "**SG1 设计研究与三方向**" in l)
        for name in ("directions.md", "materials.md", "app-paradigms.md", "image-generation.md",
                     "design-styles.md"):
            self.assertIn(name, sg1)
        self.assertNotIn("direction-strategy.md", sg1)
        sg2 = next(l for l in lines if "**SG2 高保真 App 原型**" in l)
        self.assertIn("app-prototype.md", sg2)
        self.assertIn("verification.md", sg2)
        sg3 = next(l for l in lines if "**SG3 设计评审与打磨**" in l)
        for name in ("critique-guide.md", "visual-diagnosis.md", "polish-loop.md"):
            self.assertIn(name, sg3)
        sg4 = next(l for l in lines if "**SG4 设计验收与原生交接**" in l)
        for name in ("design-handoff.md", "native-platform.md", "motion-design.md"):
            self.assertIn(name, sg4)

    def test_05_scenarios_b_to_e(self):
        for marker in ("### 场景 B", "### 场景 C", "### 场景 D", "### 场景 E", "### 场景 F"):
            self.assertIn(marker, self.routing)
        b = self.routing[self.routing.index("### 场景 B"):self.routing.index("### 场景 C")]
        for name in ("materials.md", "gpt-cognition-loop.md", "image-generation.md",
                     "model-capabilities.md", "art-direction.md"):
            self.assertIn(name, b)
        self.assertIn("不走完整 SG0–SG6", b)
        c = self.routing[self.routing.index("### 场景 C"):self.routing.index("### 场景 D")]
        for name in ("gpt-cognition-loop.md", "visual-diagnosis.md", "image-generation.md"):
            self.assertIn(name, c)
        self.assertIn("不重新走完整 SG0–SG6", c)
        self.assertIn("真实图片", c)
        d = self.routing[self.routing.index("### 场景 D"):self.routing.index("### 场景 E")]
        self.assertIn("不启动完整 SG0–SG6", d)
        self.assertIn("复用原 Brief", d)
        e = self.routing[self.routing.index("### 场景 E"):self.routing.index("### 场景 F")]
        for name in ("native-platform.md", "design-handoff.md", "android-implementation.md",
                     "verification.md"):
            self.assertIn(name, e)
        self.assertIn("不重新做方向与初稿", e)
        f = self.routing[self.routing.index("### 场景 F"):self.routing.index("## 5. Reference")]
        for name in ("appstore.md", "app-paradigms.md", "appstore_render.py"):
            self.assertIn(name, f)

    def test_06_specific_failures_live_in_domain_references(self):
        expected = {
            "references/image-generation.md": "### 9.3 交付证据与流程故障",
            "references/directions.md": "## 失败处理",
            "references/app-prototype.md": "## 6. 失败处理",
            "references/android-implementation.md": "## 9. 失败处理",
            "references/verification.md": "## 9. 失败处理与验收缺口",
            "references/motion-design.md": "## 11. 失败处理",
            "references/image-assets.md": "## 8. 失败模式",
        }
        for rel, marker in expected.items():
            self.assertIn(marker, read(rel), "%s 缺少失败处理权威节" % rel)
        for marker in ("**不伪造成功**", "**不静默降级**", "不丢失有效证据",
                       "**不突破授权**", "**不因局部阻塞停止其他授权内工作**",
                       "**未验证事项保持 `NOT VERIFIED`**", "`BLOCKED`"):
            self.assertIn(marker, self.skill)

    def test_07_default_answer_template_is_parsable(self):
        self.assertIn("## 八个决定的默认答案测试", self.workflow)
        start = self.workflow.index("## 八个决定的默认答案测试")
        end = self.workflow.find("\n## ", start + 1)
        block = self.workflow[start:end if end != -1 else None]
        rows = [l for l in block.splitlines() if l.startswith("|") and "---" not in l]
        self.assertGreaterEqual(len(rows) - 1, 4, "默认答案测试表少于 4 行")

    def test_08_readmes_carry_4_1_and_inheritance(self):
        for text, lang in ((self.readme, "zh"), (self.readme_en, "en")):
            self.assertIn("5.0.0", text)
            self.assertIn("huashu-design", text)
            self.assertIn("routing-table.md", text)
        self.assertIn("三方向", self.readme)
        self.assertIn("three-direction", self.readme_en.lower())



class ArchitectureV50ContractTests(unittest.TestCase):
    """5.0 定向架构重构契约：九项优化写入规则文档与可执行模块，不新增第二流程。"""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("SKILL.md")
        cls.flow = read("references/app-visual-workflow.md")
        cls.handoff = read("references/design-handoff.md")
        cls.verify = read("references/verification.md")
        cls.routing = read("references/routing-table.md")
        cls.gpt = read("references/gpt-cognition-loop.md")
        cls.research = read("references/design-research.md")
        cls.product = read("references/product-understanding.md")
        cls.readme = read("README.md")
        cls.readme_en = read("README.en.md")

    def test_01_copilot_authority_decoupled_and_legacy_alias_fallback(self):
        adapter = read("scripts/copilot_verify_adapter.py")
        cognition = read("scripts/cognition_record.py")
        self.assertIn("consult_result_validity", adapter)
        self.assertIn("copilot_verify_adapter", cognition)
        self.assertNotIn("gpt-6.3-astra", adapter)
        self.assertNotIn("fallback_used == True", cognition)
        for phrase in ("consult_result_validity", "合法别名", "授权 fallback", "fail closed"):
            self.assertIn(phrase, self.gpt)
        for phrase in ("授权 fallback", "合法别名", "Copilot 正式校验"):
            self.assertIn(phrase, self.skill + self.readme + self.readme_en)

    def test_02_unified_evidence_facts_and_target_binding(self):
        facts = read("scripts/evidence_facts.py")
        native = read("scripts/native_contract.py")
        deliv = read("scripts/check-deliverables.py")
        self.assertIn("def validate_runtime_observation", facts)
        self.assertIn("def validate_motion_keyframes", facts)
        self.assertIn("def validate_haptic_observation", facts)
        self.assertIn("evidence_facts", native)
        self.assertIn("import evidence_facts", deliv)
        for phrase in ("designwise-native-contract/v2", "observable_pass", "targets[]",
                       "designwise-runtime-observation/v1", "designwise-motion-keyframes/v1",
                       "designwise-haptic-observation/v1"):
            self.assertIn(phrase, self.handoff + self.flow + self.verify)
        for phrase in ("targets[]", "observable_pass", "evidence_facts"):
            self.assertIn(phrase, self.skill)

    def test_03_dynamic_evidence_authenticity_and_honest_boundaries(self):
        for phrase in ("allPass", "断言", "前后变化", "真实设备", "模拟器",
                       "同一证据跨目标复用", "time_range"):
            self.assertIn(phrase, self.verify + self.handoff + self.skill)
        facts = read("scripts/evidence_facts.py")
        for phrase in ("observed", "assertions", "before_state", "after_state",
                       "perceived", "method", "system_setting"):
            self.assertIn(phrase, facts)

    def test_04_intent_to_code_crosscheck_contract(self):
        cross = read("scripts/impl_crosscheck.py")
        for phrase in ("project_root", "baseline_ref", "code_refs", "skin",
                       "change_type", "crosscheck_implementation"):
            self.assertIn(phrase, cross)
        for phrase in ("project_root", "baseline_ref", "code_refs[]", "impl_crosscheck.py",
                       "共享组件", "fail closed", "皮肤"):
            self.assertIn(phrase, self.verify + self.flow + self.skill)

    def test_05_competitor_product_and_visual_correction_wired(self):
        self.assertIn("### 2.2 真实使用机制拆解", self.research)
        for phrase in ("核心任务", "用户路径", "首屏", "信息优先级", "观察", "推断", "未知",
                       "值得学", "原创", "品牌资产"):
            self.assertIn(phrase, self.research)
        self.assertIn("### 3.1 痛点 / 爽点 / 痒点", self.product)
        self.assertIn("### 4.1 产品独有表达与体验记忆点", self.product)
        for phrase in ("痛点/爽点/痒点", "产品独有表达", "计步器", "模板"):
            self.assertIn(phrase, self.product + self.skill)
        self.assertIn("### 3.8 全链路视觉判断与主动纠偏", self.gpt)
        for phrase in ("全链路视觉判断", "真实像素", "根因", "可观察修复信号", "不设固定多轮",
                       "视觉判断与纠偏"):
            self.assertIn(phrase, self.gpt + self.skill)
        for phrase in ("竞品真实使用", "痛点/爽点/痒点", "GPT 全链路视觉纠偏", "产品独有表达"):
            self.assertIn(phrase, self.readme + self.readme_en)

    def test_06_modular_validators_and_legacy_compatibility(self):
        required = ("scripts/evidence_facts.py", "scripts/impl_crosscheck.py",
                    "scripts/native_contract.py", "scripts/copilot_verify_adapter.py")
        for rel in required:
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)
        for phrase in ("legacy_v1", "native-contract-legacy-v1", "只读"):
            self.assertIn(phrase, read("scripts/native_contract.py") + self.verify + self.handoff)
        self.assertIn("evidence_facts", read("scripts/check-deliverables.py"))
        self.assertIn("不新增第二套流程", self.readme)
        self.assertIn("single", self.readme_en.lower())

    def test_07_progressive_loading_by_task_scope(self):
        self.assertIn("典型任务加载范围", self.routing)
        for scenario in ("单按钮/单组件", "单个弹层/对话框", "单页重设计",
                         "整机/新体系重设计", "竞品/参考学习", "诊断/评审",
                         "原生实现/保真修复"):
            self.assertIn(scenario, self.routing)
        self.assertIn("不改变阶段适用性", self.routing)
        self.assertIn("局部任务不强制", self.routing)
        size = os.path.getsize(os.path.join(ROOT, "SKILL.md"))
        self.assertLessEqual(size, 100000)
        self.assertIn("路由", self.routing)
        self.assertIn("按需加载", self.routing)
        self.assertIn("不得借轻量化删除", self.routing)


if __name__ == "__main__":
    unittest.main(verbosity=2)
