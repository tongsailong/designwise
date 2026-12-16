#!/usr/bin/env python3
"""test_prompts_contract.py — test-prompts.json（人工验收清单）的口径契约测试。

这份清单是人工/会话内逐条执行的断言集，没有运行期执行器，因此结构或口径漂移
不会自己报错。本文件只校验「它能被解析、字段完整、ID 唯一、不残留已废止的旧流程
表述、阶段与文件引用可解析、DesignWise 4.0 核心验收场景仍在」，防止清单随流程演进静默过期。

它锁结构与字面，不判断语义；措辞是否仍准确表达新流程由人工验收与独立复核确认。

运行：python3 scripts/test_prompts_contract.py
"""

import json
import os
import re
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROMPTS = os.path.join(ROOT, "test-prompts.json")
SKILL = os.path.join(ROOT, "SKILL.md")

KEYS = {"id", "prompt", "expected", "tests"}

# 已废止的旧体系表述：任务分层、固定三方向、远程裁决通道、已删除的文档与脚本。
DEPRECATED = (
    "L1 四步",
    "L2",
    "L3",
    "单一最佳方案",
    "恰好 3 个方向",
    "三张真实图片",
    "失败关闭六条件",
    "不重新探索三个方向",
    "生图前预审",
    "预审不选方向",
    "Copilot 裁决",
    "call_gpt",
    "bridge_evidence",
    "阶段 7",
    "0–7",
    "G7",
    "gpt-visual-workflow.md",
    "direction-gpt-path.md",
    "direction-strategy.md",
    "direction_divergence.py",
    "prompt_lint.py",
    "concept-index",
    "concept-prompts.md",
    "ui-demo-animation.md",
    "storyboard-basics.md",
    "launch-film-director-notes.md",
    "check-assets.py",
    "design-gate",
    "hyperframes",
    "deck_index",
    "render-video.js",
    "export_deck",
    "html2pptx",
    "huashu-gpt-image",
    "check-ui.mjs --ledger",
    "identity-frames",
    "按场景决定",
    "默认 3 个独立结构假设",
    "Copilot 只做治理",
    "Copilot 只做轻量治理",
    "不默认发起认知咨询",
    "DesignWise 不调度",
    "审美咨询完全可选",
    "设计任务不需要 GPT 参与",
)

# 核心场景必须仍被覆盖：用该场景特有的判据短语，且必须出现在**某一条目自身的
# expected** 里，避免用泛词在别处蹭到。
REQUIRED_COVERAGE = {
    "页面-状态地图": "页面-状态地图",
    "稳定 id 与三类对象": "稳定 id",
    "出处到 file:line": "file:line",
    "文档规则与 UI 冲突待决": "文档规则 ≠ UI 路径",
    "产品三问": "产品三问",
    "原生可行性前置": "原生可行性前置检查",
    "范围冻结": "范围冻结",
    # Huashu 三方向门与用户选择（4.0 取代旧的按场景方向数量）
    "三方向门": "三方向门",
    "六候选三逻辑": "六候选",
    "三逻辑各两候选": "最佳设计师",
    "现实参照": "现实参照",
    "秒数轮盘": "秒数轮盘",
    "六张候选卡": "六张候选",
    "挑三张最强最不同": "挑三张最强",
    "完整 HTML 初稿": "三份完整 HTML 初稿",
    "真实截图与一轮打磨": "每方向一轮打磨",
    "用户选择停下": "用户选择",
    "用户原话记录": "用户原话",
    "direction-approved": "direction-approved",
    "合法豁免": "豁免",
    "GPT 只建议不代选": "不代选",
    "方向差异实测": "design_lint.py compare",
    "参照对照实测": "ref_card.py compare",
    "参照测量": "ref_card.py measure",
    "真实参考截图": "真实参考",
    "结构层实质不同": "结构层",
    "拼图不是融合": "拼图不是融合",
    "全部拒绝出口": "全部拒绝",
    "方向卡 form 归属": "form 来自产品的哪里",
    "八个决定": "八个决定",
    "机会成本": "机会成本",
    "初稿探针不是 UI 真相": "不是 UI 真相",
    # 材料分档、真实生图与提示词
    "能力分档": "capabilities.py",
    "T0 与 T1 分档": "T1",
    "T0 真实素材": "T0",
    "真实图片网关": "zcode_image.py",
    "封闭事实清单": "封闭事实清单",
    "Prompt 九字段": "完整优化版 Prompt",
    "Prompt 共创": "Prompt 共创",
    "先复用再生成": "先复用再生成",
    "素材三态": "素材三态",
    "素材实际集成": "实际进入原型",
    "生图不可用时诚实暂停": "不得用 HTML/CSS/SVG",
    "脚本只给事实": "脚本只给事实",
    "不设未校准阈值": "未经真实样本校准",
    # 设计体系与质量
    "ZCode 设计判断主体": "设计判断",
    "不把方向交给 Copilot": "不拥有设计决策权",
    "不做设计裁决": "不做设计裁决",
    "咨询不是审批": "不是审批节点",
    "咨询图像指纹": "sha256",
    "无图认知咨询": "无图认知咨询",
    "无图不得评价像素": "不得评价像素",
    "创造性建议是候选": "创造性建议是候选",
    "局部迭代不触发咨询": "不发起审美咨询",
    "提示词任务与原则": "原则",
    "产品原则顺序": "有用 → 好懂 → 舒服 → 有意义",
    "心理驱动三点模型": "痛点 / 爽点 / 痒点",
    "心理洞察不是第五层": "不是第五层",
    "心理证据三态": "VERIFIED / ASSUMPTION / UNKNOWN",
    "行为不证明动机": "行为数据可以证明行为",
    "不虚构心理需求": "不得为了套用模型而虚构",
    "心理驱动条件性评审": "心理驱动兑现（条件性）",
    "设计表达不等于心理验证": "不能证明用户真实心理",
    "品牌资产不猜": "不猜品牌色",
    "复杂度转嫁评审": "复杂度转嫁",
    "六维评审": "六维",
    "App 三项附加检查": "App 三项附加检查",
    "原生质感与动效附加检查": "原生质感与动效附加检查",
    "打磨环": "打磨环",
    "一轮三处": "最伤的三处",
    "机械通过不等于设计通过": "机械通过不等于设计通过",
    "原生平台语法": "原生平台语法",
    "反网页套路": "反网页套路",
    "动效 token": "motion token",
    "减少动态": "减少动态",
    "动效静态校验": "check-motion.py",
    "视觉资产计划": "视觉资产计划",
    "艺术方向卡": "艺术方向卡",
    "槽位合同": "槽位合同",
    "系列锚点": "画风锚点",
    "系列漂移只重出失败": "只重出失败",
    "AI vs 原生路由": "AI vs 原生路由",
    "编辑局部性量测": "edit_quality.py",
    "不承诺像素级保持": "不承诺像素级保持",
    "视觉深度与 DNA": "视觉 DNA",
    "深度不是堆装饰": "深度不是堆装饰",
    "动效交接": "动效与体验交接",
    "动效基准目录": "baselines/motion",
    "视觉深度验收": "视觉深度与跨页一致",
    "动效反馈验收": "动效与反馈",
    "体验状态转场验收": "体验状态与转场",
    "体验叙事验收": "体验叙事",
    "艺术指导论证": "视觉论点",
    "母题来自内容": "母题来源",
    "构成十条判据": "构成与视觉关系判据",
    "客观缺陷与主观偏好": "客观缺陷与主观偏好",
    "跨页 DNA 必需": "视觉 DNA 是阶段 3 的必需产物",
    "参考六行": "六行都要回答",
    "参考对照表": "差异是否有理由",
    "打磨顺序": "构图与主角",
    "测量只作线索": "测量值只作线索",
    # 覆盖、状态、原生落地与验收
    "交互真实": "交互与状态必须真实",
    "延迟到原生": "deferred-native",
    "覆盖不静默消失": "不得静默消失",
    "覆盖 id 集合": "coverage.json",
    "缩放矩阵": "1.0/1.3/1.6/2.0",
    "浏览器 zoom 不算": "浏览器 zoom",
    "真实素材": "真实素材",
    "临时素材拦截": "status=temp",
    "cover 不等于 CENTER_CROP": "CENTER_CROP",
    "触控 48dp": "48dp",
    "组件等价映射": "组件等价",
    "禁用替代": "禁用替代",
    "绘制层级": "绘制层级",
    "滚动与可达": "滚动与可达",
    "业务规则出处": "业务规则出处",
    "token 换肤不算落地": "token 换肤",
    "三方对照": "三方对照",
    "真机装包入口": "adb-auto-install.sh",
    "验收四态": "NOT TESTED",
    "工程与设计双验收": "两项都达标才算整体通过",
    "测试能力边界": "测试能力边界",
    "范围边界": "只做 App UI",
    "游戏化可选": "游戏化是手段不是目标",
    "设计自由度": "设计自由度",
    # 产品视觉身份层与跨产品差异化
    "三层职责不混": "通用设计质量",
    "宣传图不走全流程": "不走 0–6 全流程",
    "最小身份档案": "最小三栏",
    "各自独立推导": "不得先定家族风格再切分",
    "成功不等于模板": "成功不等于模板",
    "只换文案与截图即停止设计": "停止设计",
    "他人任务材料": "他人任务材料",
    "借用维度要记录": "borrowed_dimension",
    "工具不裁决": "不输出通过/不通过",
    # 与 Copilot 的协作契约：准入两问、三个独立判断与失败分流。
    "治理准入两问": "可指名的跟踪对象",
    "就地验收不入管": "不建合同",
    "治理与认知独立": "认知咨询不要求治理合同",
    "规定场景必须触发需求认知": "阶段 0 规定场景",
    "正式生成前 Prompt 共创": "首次正式生成方向图/主视觉/重要素材前",
    "用户要求视觉诊断": "用户明确要求或关键素材评审",
    "失败如实降级": "图片未成功传递时不得声称完成视觉诊断",
    "迭代前后版本保留": "保留 Prompt 哈希、图片哈希、GPT 咨询记录与 ZCode 处置结果",
    "设计实现双责任分流": "ZCode 修复、DesignWise 复验",
    "两类缺口分开记": "各自保留未满足条件",
    # GPT 全流程设计认知闭环
    "需求认知五类区分": "已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策",
    "现场证据回传": "--prior-consult",
    "方向咨询": "真实结构差异",
    "建议处置三态": "ADOPTED",
    "生成记录绑定": "cognition_record.py verify",
    "真实像素诊断": "visual_understanding_check",
    "迭代版本链": "parent",
    "诚实降级": "未完成真实主模型认知",
    # DesignWise 4.0 继承 App 原型与交付工具链
    "多屏 showboard": "showboard.jsx",
    "4–6 核心屏独立状态机": "独立状态机",
    "真实 platform frame": "ios_frame.jsx",
    "Android frame": "android_frame.jsx",
    "离线自包含": "offline.py",
    "App Store 截图规格": "1320×2868",
    "App Store 渲染": "appstore_render.py",
    "App Store 取真实截图": "appstore_shots.py",
    "经验沉淀": "learn.py",
    "经验住所": "~/.designwise/experience.md",
    "外观单一账本": "design_lint.py ledger",
    # DesignWise 4.2 P1 原生设计工艺
    "任务关系构图": "任务→视觉关系→构图",
    "不机械审美": "不把卡片、圆角、阴影、渐变、毛玻璃当默认答案",
    "原生交互前中后": "关键任务「前 / 中 / 后」拆解",
    "动效触觉策略": "不是每个按钮都要加动效和震动",
    "同条件真机验收": "同条件比较",
    "六类根因": "root_cause` 记六类根因",
    "身份工具不另建账": "不另建第二本账",
}

# 阶段编号：DesignWise 4.0 只有 0–6 七个阶段（SG0–SG6），SKILL.md 的流程表是唯一权威。
STAGES = {"0", "1", "2", "3", "4", "5", "6"}

# coverage.json 枚举必须在清单、SKILL.md 与校验脚本三处一致。
COVERAGE_PROTOTYPE = ("rendered", "deferred-native", "not-applicable")
COVERAGE_DEVICE = ("pass", "fail", "not-tested", "not-applicable")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load_prompts():
    with open(PROMPTS, encoding="utf-8") as fh:
        return json.load(fh)


def stage_numbers_in_skill(skill):
    """从 SKILL.md 的流程表取阶段编号，作为引用的落点。"""
    return set(re.findall(r"^\| \*\*(\d) ", skill, re.M))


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
            self.assertGreaterEqual(len(entry["expected"]), 60,
                                    "id=%s expected 过短" % entry["id"])
            self.assertGreaterEqual(len(entry["tests"]), 20,
                                    "id=%s tests 过短" % entry["id"])

    def test_02_ids_unique_and_contiguous(self):
        ids = [entry["id"] for entry in self.entries]
        self.assertTrue(all(isinstance(i, int) for i in ids), "id 必须是整数")
        self.assertEqual(len(set(ids)), len(ids), "id 重复：%s" % ids)
        self.assertEqual(ids, list(range(1, len(ids) + 1)), "id 应从 1 连续编号")

    def test_03_no_deprecated_flow_wording(self):
        # 只扫 expected + tests；prompt 是对抗性提问或反例，允许出现旧词。
        for entry in self.entries:
            blob = entry["expected"] + " " + entry["tests"]
            for phrase in DEPRECATED:
                self.assertNotIn(phrase, blob,
                                 "id=%s 残留废止表述《%s》" % (entry["id"], phrase))

    def test_04_three_direction_gate_is_inherited(self):
        # DesignWise 4.0 继承 Huashu 三方向门：六候选→三份完整初稿→用户选择；
        # 不能退回旧版按场景数量或让 GPT/ZCode 代选。
        for phrase in ("三方向门", "六候选", "三份完整 HTML 初稿", "每方向一轮打磨",
                       "用户选择", "direction-approved", "豁免", "不代选",
                       "design_lint.py compare", "ref_card.py compare"):
            self.assertIn(phrase, self.blob, "缺少三方向门判据：%s" % phrase)
        for weak in ("按场景决定", "默认 3 个独立结构假设", "1 个最优方向"):
            self.assertNotIn(weak, self.blob, "残留旧方向数策略：%s" % weak)

    def test_05_stage_references_resolve(self):
        defined = stage_numbers_in_skill(self.skill)
        self.assertEqual(defined, STAGES,
                         "SKILL.md 流程表阶段编号不是 0–6：%s" % sorted(defined))
        for ref in sorted(set(re.findall(r"阶段\s*(\d)", self.blob))):
            self.assertIn(ref, STAGES, "引用了不存在的阶段「阶段 %s」" % ref)

    def test_06_file_references_resolve(self):
        pattern = r"(?:references|assets|scripts)/[\w./-]+\.(?:md|jsx|py|mjs)"
        refs = set(re.findall(pattern, self.blob))
        self.assertTrue(refs, "清单没有引用任何实际文件")
        for rel in sorted(refs):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)),
                            "引用了不存在的文件：%s" % rel)

    def test_07_required_scenarios_still_covered(self):
        for name, phrase in REQUIRED_COVERAGE.items():
            self.assertTrue(
                any(phrase in e["expected"] for e in self.entries),
                "缺少验收场景：%s（找不到判据短语「%s」）" % (name, phrase),
            )

    def test_08_lists_out_of_scope_without_building_it(self):
        entry = next(e for e in self.entries if "幻灯片" in e["prompt"])
        self.assertIn("不在范围内", entry["expected"])
        self.assertIn("视频", entry["expected"])
        self.assertIn("生产级 Web App", entry["expected"])

    def test_08b_mechanical_pass_scenario_requires_native_motion_review(self):
        # id 39 是「脚本全绿是否算过」的评审场景；只写 App 三项会漏掉原生质感与动效。
        entry = next(e for e in self.entries if e["id"] == 39)
        four = ("平台语法与反网页套路", "视觉深度与材质逻辑",
                "动效目的与降级", "体验状态与叙事")
        for phrase in ("原生质感与动效附加检查",) + four:
            self.assertIn(phrase, entry["expected"])
            self.assertIn(phrase, entry["tests"])

    def test_09_coverage_vocabulary_matches_skill(self):
        # 清单、SKILL.md、校验脚本的 coverage 枚举必须一致，否则覆盖判据会各说各话。
        # 清单里验收状态写成大写/空格形式（PASS / NOT TESTED），比对前统一成枚举拼写。
        blob = (self.blob.lower()
                .replace("not tested", "not-tested")
                .replace("not applicable", "not-applicable"))
        for value in COVERAGE_PROTOTYPE + COVERAGE_DEVICE:
            self.assertIn(value, self.skill, "SKILL.md 缺少 coverage 枚举 %s" % value)
            self.assertIn(value, blob, "验收清单缺少 coverage 枚举 %s" % value)
        self.assertIn("designwise-coverage/v1", self.skill, "SKILL.md 缺少 schema 标识")

    def test_10_decision_is_not_outsourced(self):
        # 方向由用户选择；设计判断与技术实施归 ZCode；Copilot 治理层只做状态与证据。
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
