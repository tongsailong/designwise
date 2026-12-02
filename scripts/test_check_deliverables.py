#!/usr/bin/env python3
"""check-deliverables.py 的离线回归：只验机械一致性，不验设计判断。

fixture 用临时目录 + 最小 PNG（只改尾部字节制造不同指纹），不读仓库真实任务。
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "check-deliverables.py"

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082"
)


class CheckDeliverablesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dw-deliv-")
        self.root = Path(self.tmp.name)
        self.task = self.root / "design-demos" / "t1"
        (self.task / "concepts" / "prompts").mkdir(parents=True)
        (self.task / "design-brief.md").write_text("# brief\n", encoding="utf-8")
        (self.task / "concept-prompts.md").write_text("# prompts\n", encoding="utf-8")
        self.concepts = {}
        for i, tag in enumerate(("A", "B", "C")):
            data = PNG_1PX + bytes([i + 1])
            path = self.task / "concepts" / f"{tag}.png"
            path.write_bytes(data)
            (self.task / "concepts" / "prompts" / f"{tag}.md").write_text(
                f"# {tag}\n", encoding="utf-8")
            self.concepts[tag] = data

    def tearDown(self):
        self.tmp.cleanup()

    # --- fixtures ---
    def sha(self, tag):
        import hashlib
        return hashlib.sha256(self.concepts[tag]).hexdigest()

    def write_concept_index(self, mutate=None, tags=("A", "B", "C")):
        data = {
            "task": "t1",
            "requested_size": "1x1",
            "concepts": [
                {
                    "id": tag,
                    "name": f"方向{tag}",
                    "file": f"design-demos/t1/concepts/{tag}.png",
                    "sha256": self.sha(tag),
                    "width": 1,
                    "height": 1,
                    "prompt_file": f"design-demos/t1/concepts/prompts/{tag}.md",
                }
                for tag in tags
            ],
        }
        if mutate:
            mutate(data)
        (self.task / "concept-index.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def write_direction(self, status="实施基线", exit_line="采用", extra="", tags=("A", "B", "C"),
                        decorate=False, default_answer=None):
        def cell(value):
            return f"`{value}`" if decorate else value
        rows = "\n".join(
            f"| {tag} | {cell('design-demos/t1/concepts/' + tag + '.png')} | {cell(self.sha(tag))} | 方向{tag} | 结构 |"
            for tag in tags
        )
        if default_answer is None:
            default_answer = (
                "## 默认答案测试\n"
                "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
                "|---|---|---|---|---|---|\n"
                "| 1 | 视觉论点 | 否，纸堆层数只在囤积型产品成立 | 能，层数可数 | 会 | 否 |\n"
                "| 2 | 色彩关系 | 是 | 能，面积比可测 | 会 | 是，已补产品理由 |\n"
                "| 3 | 字体声音 | 是 | 能，字号可测 | 会 | 是，已降级为可替换默认 |\n"
                "| 4 | 构图与主角 | 否，比例由产品结构决定 | 能，占比可测 | 会 | 否 |\n"
            )
        body = (
            "# 方向确认 · t1\n\n## 状态\n"
            f"- 状态：{status}\n"
            "- 生效范围：本任务阶段 2 起以此文件为目标方案依据\n"
            "- 被取代关系：无\n\n"
            "## 候选\n| id | 文件 | sha256 | 方向名 | 结构定位 |\n|---|---|---|---|---|\n"
            f"{rows}\n\n## 决策记录\n"
            f"- 决策出口：{exit_line}\n- 采用方向：A\n"
            + extra
            + default_answer
        )
        (self.task / "direction-approved.md").write_text(body, encoding="utf-8")

    def write_brief(self, ids=("P1", "X6"), priority=True):
        rows = "\n".join(f"| {i} | 页面 |" for i in ids)
        extra = ""
        if priority:
            extra = (
                "\n## 信息优先级\n| id | 第一眼看什么 | 下一层 | 不进首屏 |\n|---|---|---|---|\n"
                + "\n".join(f"| {i} | 主任务 | 次级信息 | 明细 |" for i in ids) + "\n"
            )
        (self.task / "design-brief.md").write_text(
            "# brief\n\n| id | 标题 |\n|---|---|\n" + rows + "\n" + extra, encoding="utf-8")

    @staticmethod
    def coverage_items():
        return [
            {"id": "P1", "kind": "page", "title": "今日", "prototype": "rendered",
             "screens": ["p1-today"], "scales_rendered": ["1.0", "1.6"],
             "review": "reviewed",
             "native": "done", "device": {"1.0": "pass", "1.6": "not-tested"},
             "notes": "1.6 未测：设备只有 1.0/1.45/1.6，待补"},
            {"id": "X6", "kind": "state", "title": "激励视频不可用",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "HTML 无法模拟广告 SDK 回调，原生用假配额驱动",
             "native_verify": True, "native": "todo", "device": {}},
        ]

    def write_coverage(self, items=None, mutate=None, schema="designwise-coverage/v1"):
        data = {
            "schema": schema,
            "scales": ["1.0", "1.3", "1.6", "2.0"],
            "items": items if items is not None else self.coverage_items(),
        }
        if mutate:
            mutate(data)
        (self.task / "coverage.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def run_check(self, *extra, stage="1", task=None):
        cmd = [sys.executable, str(SCRIPT), "--root", str(self.root),
               "--task-dir", str(task or self.task), "--stage", stage, "--json", *extra]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return proc, json.loads(proc.stdout)

    def codes(self, data):
        return [e["code"] for e in data["errors"]] + [w["code"] for w in data["warnings"]]

    # --- cases ---
    def test_consistent_task_passes(self):
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])
        self.assertNotIn("brief-priority-missing", self.codes(data))

    def test_brief_without_info_priority_warns(self):
        """信息优先级是四原则在生图前的输入；缺了只提示，不阻断局部任务。"""
        self.write_concept_index()
        self.write_direction()
        self.write_brief(priority=False)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("brief-priority-missing", self.codes(data))

    def test_brief_priority_is_checked_via_state_map_too(self):
        """只把页面 id 写进 state-map 也不能绕过信息优先级检查。"""
        self.write_concept_index()
        self.write_direction()
        (self.task / "design-brief.md").write_text("# brief\n\n无优先级\n", encoding="utf-8")
        (self.task / "state-map.md").write_text(
            "# 地图\n\n| id | 标题 |\n|---|---|\n| P1 | 今日 |\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("brief-priority-missing", self.codes(data))

    def test_stage5_inherited_handoff_warns_not_errors(self):
        """从阶段 5 承接既有 handoff：缺本目录方向记录要提示，但不当作伪造通过。"""
        (self.task / "handoff").mkdir()
        (self.task / "handoff" / "README.md").write_text("# handoff\n", encoding="utf-8")
        proc, data = self.run_check("--skip-artifacts", stage="5")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("direction-record-missing",
                      [w["code"] for w in data["warnings"]])

    def test_stage2_requires_direction_record(self):
        self.write_concept_index()
        proc, data = self.run_check(stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-record-missing", self.codes(data))

    def test_stage1_without_direction_record_is_allowed(self):
        self.write_concept_index()
        proc, data = self.run_check(stage="1")
        self.assertEqual(proc.returncode, 0, data)

    def test_assets_without_manifest_are_rejected(self):
        self.write_concept_index()
        self.write_direction()
        images = self.task / "assets" / "images"
        images.mkdir(parents=True)
        (images / "hero.png").write_bytes(PNG_1PX)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("manifest-missing", self.codes(data))

    def test_decoy_status_field_is_not_read_as_baseline(self):
        """「体验状态：实施基线」不是方向记录的状态字段，不能被当成实施基线。"""
        self.write_concept_index()
        rows = "\n".join(
            f"| {tag} | design-demos/t1/concepts/{tag}.png | {self.sha(tag)} | 方向{tag} | 结构 |"
            for tag in ("A", "B", "C")
        )
        body = ("# 方向确认 · t1\n\n## 候选\n"
                "| id | 文件 | sha256 | 方向名 | 结构定位 |\n|---|---|---|---|---|\n"
                f"{rows}\n\n- 体验状态：实施基线\n- 决策出口：采用\n- 采用方向：A\n")
        (self.task / "direction-approved.md").write_text(body, encoding="utf-8")
        proc, data = self.run_check(stage="1")
        self.assertIn("direction-status-missing", self.codes(data))

    def test_sha_mismatch_is_reported(self):
        def mutate(data):
            data["concepts"][0]["sha256"] = "0" * 64
        self.write_concept_index(mutate)
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("concept-sha-mismatch", self.codes(data))

    def test_missing_stage_artifact_is_reported(self):
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check(stage="4")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing-artifact", self.codes(data))
    def test_duplicate_concepts_are_reported(self):
        # B 的图被换成与 A 逐字节相同：两个方向其实是一张图（声明的 sha 也随之改）
        (self.task / "concepts" / "B.png").write_bytes(self.concepts["A"])
        self.concepts["B"] = self.concepts["A"]
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("concept-duplicate", self.codes(data))

    def test_missing_status_is_warning_unless_strict(self):
        self.write_concept_index()
        self.write_direction(status="")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("direction-status-missing", self.codes(data))
        strict, strict_data = self.run_check("--strict")
        self.assertEqual(strict.returncode, 1)
        self.assertFalse(strict_data["ok"])

    def test_two_baselines_in_same_task_are_reported(self):
        """同一任务内的两条实施基线（含嵌套实验记录）互斥。"""
        self.write_concept_index()
        self.write_direction()
        nested = self.task / "experiments" / "r2"
        nested.mkdir(parents=True)
        (nested / "direction-approved.md").write_text(
            "# 方向确认 · t1/r2\n\n## 状态\n- 状态：实施基线\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("multiple-baselines", self.codes(data))

    def test_baselines_in_separate_tasks_do_not_conflict(self):
        """不同任务各自有实施基线是合法状态，不跨任务计数。"""
        self.write_concept_index()
        self.write_direction()
        other = self.root / "design-demos" / "t2"
        other.mkdir()
        (other / "direction-approved.md").write_text(
            "# 方向确认 · t2\n\n## 状态\n- 状态：实施基线\n", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("multiple-baselines", self.codes(data))

    def test_fusion_without_integration_image_warns(self):
        self.write_concept_index()
        self.write_direction(exit_line="融合")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("direction-fusion-unverified", self.codes(data))

    def test_manifest_verification_is_delegated(self):
        self.write_concept_index()
        self.write_direction()
        (self.task / "asset-manifest.json").write_text("{}", encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("manifest-verify-failed", self.codes(data))

    def test_manifest_is_optional_without_assets(self):
        """asset-manifest.json 是「有素材才必需」，没有素材不算缺项。"""
        self.write_concept_index()
        self.write_direction()
        (self.task / "prototype").mkdir()
        (self.task / "prototype" / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.task / "prototype-notes.md").write_text(
            "# notes\n\n## 设计评审\n- 评审轮次：1\n- 评审范围：P1\n",
            encoding="utf-8")
        proc, data = self.run_check(stage="3")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("missing-artifact", self.codes(data))

    def test_skip_artifacts_allows_iteration_tasks(self):
        """局部迭代任务可以只校验已存在记录的绑定，不要求完整流程的全部产物。"""
        self.write_direction()
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("missing-artifact", self.codes(data))

    # --- 自适应方向数（V3：1..N 个，按实质分歧决定） ---
    def test_candidate_table_tolerates_inline_code_markers(self):
        """表格里用 `path` 包起来是自然写法，不能因此判成"没有候选图"。"""
        self.write_concept_index()
        self.write_direction(decorate=True)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("direction-candidates-missing", self.codes(data))

    def test_single_direction_is_accepted(self):
        self.write_concept_index(tags=("A",))
        self.write_direction(tags=("A",))
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("concept-count", self.codes(data))

    def test_default_answer_test_is_required(self):
        """默认答案测试只写在方法文件里不会被执行，必须落进决策记录。"""
        self.write_concept_index()
        self.write_direction(default_answer="")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-missing", self.codes(data))

    def test_default_answer_heading_alone_is_not_enough(self):
        """只留标题、不逐条回答，等于没做。"""
        self.write_concept_index()
        self.write_direction(default_answer="## 默认答案测试\n- 已按 art-direction.md 执行\n")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_synonyms_count_as_one_question(self):
        """同一问题的两种写法只算一类：只答「换到同类/换产品名」不得通过。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "换到同类产品是否仍成立？成立。换产品名是否仍成立？成立。\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_only_counts_within_section(self):
        """正文别处的「去掉 / 截图检验」不能当作默认答案的回答。"""
        self.write_concept_index()
        self.write_direction(
            extra="- 设计备注：去掉首字下沉，截图检验留待原生\n",
            default_answer="## 默认答案测试\n换到同类产品是否仍成立？否。\n")
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_header_only_table_is_not_coverage(self):
        """只抄四问表头、不填结论行，等于没做——表头不能给自己作证。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_placeholder_cell_is_not_coverage(self):
        """某一问整列用「-」占位，说明这一问没答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 是 | - | 会 | 否 |\n"
            "| 2 | 色彩 | 否 | - | 会 | 是 |\n"
            "| 3 | 字体 | 否 | - | 会 | 是 |\n"
            "| 4 | 构图 | 是 | - | 会 | 否 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_full_prose_passes(self):
        """四问都用正文答齐是合法形式；只答一部分会被拦。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品仍成立：是（任何阅读器都能这么说）→ 重写\n"
            "- 能否被截图检验：能（重心可测）\n"
            "- 去掉是否变差：会\n"
            "- 只是更贵的默认值：是 → 降级\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 0, data)

    def test_default_answer_partial_prose_is_rejected(self):
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品仍成立：是 → 重写\n"
            "- 去掉是否变差：会\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_too_few_rows_is_rejected(self):
        """表格只填一两行说明八个决定没逐条答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 是 | 能 | 会 | 否 |\n"
            "| 2 | 色彩 | 否 | 能 | 会 | 是 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-too-few-rows", self.codes(data))

    def test_default_answer_repeated_decision_rows_are_not_coverage(self):
        """四行都写同一个决定，是凑行数不是逐条作答。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 2 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 3 | 视觉论点 | 是 | 能 | 会 | 否 |\n"
            "| 4 | 视觉论点 | 是 | 能 | 会 | 否 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-duplicate-decisions", self.codes(data))

    def test_default_answer_table_pending_cell_is_not_coverage(self):
        """表格填「稍后补充」是承诺不是结论，不能算答过。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "| # | 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 论点 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 2 | 色彩 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 3 | 字体 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"
            "| 4 | 构图 | 稍后补充 | 稍后补充 | 稍后补充 | 稍后补充 |\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_pending_prose_is_not_coverage(self):
        """「稍后补充」是承诺补答，不是答过；「会」不能当中途的单字用。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品是否仍成立：稍后会补充\n"
            "- 能否被截图检验：稍后会补充\n"
            "- 去掉是否变差：稍后会补充\n"
            "- 只是更贵的默认值：稍后会补充\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("direction-default-answer-incomplete", self.codes(data))

    def test_default_answer_two_questions_per_line_is_allowed(self):
        """一行用「；」分列两条结论是合法写法，不该被当成罗列问题整行丢弃。"""
        self.write_concept_index()
        self.write_direction(default_answer=(
            "## 默认答案测试\n"
            "- 换到同类产品成立；能否被截图检验：能；去掉会变差；只是更贵的默认值：否\n"))
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 0, data)

    # --- coverage.json（SKILL.md §6.3 / references/state-map.md §7） ---
    def test_valid_coverage_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_coverage_schema_and_enums_are_checked(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["schema"] = "coverage/v0"
            data["items"][0]["kind"] = "screen"
            data["items"][0]["prototype"] = "html"
            data["items"][0]["native"] = "wip"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        for code in ("coverage-schema", "coverage-kind-invalid",
                     "coverage-prototype-invalid", "coverage-native-invalid"):
            self.assertIn(code, codes)

    def test_legacy_coverage_format_is_rejected(self):
        """旧版 pages/overlays/global_states 不是交付覆盖，不能被静默当成通过。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        legacy = {
            "pages": [{"id": "P1", "title": "今日"}],
            "overlays": [{"id": "S1", "title": "纪念卡"}],
            "global_states": [{"id": "X1", "title": "离线"}],
        }
        (self.task / "coverage.json").write_text(
            json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-legacy-format", codes)
        self.assertNotIn("coverage-schema", codes)
        message = " ".join(e["message"] for e in data["errors"])
        self.assertIn("items", message)

    def test_native_first_coverage_passes_at_stage_one(self):
        """既有产品直接改原生：没有 HTML 不等于没有覆盖证据。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=[
            {"id": "P1", "kind": "page", "title": "今日",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "既有 App 无 HTML 原型，直接在原生工程改",
             "native_verify": True, "native": "todo", "device": {}},
        ])
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])

    def test_native_first_stage6_skips_html_artifacts(self):
        """全部 deferred-native 且原生已验：不要求原型与七件套，但状态与真机证据仍要齐。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage(items=[
            {"id": "P1", "kind": "page", "title": "今日",
             "prototype": "deferred-native", "screens": [],
             "defer_reason": "既有 App 无 HTML 原型，直接在原生工程改",
             "native_verify": True, "native": "done",
             "device": {"1.0": "pass", "1.6": "pass"}, "notes": "落地对照见验证报告"},
        ])
        (self.task / "verification-report.md").write_text(
            "# 验证报告\n\n## 工程验收\n- 构建与真机通过\n\n## 设计验收\n- 设计意图逐项对照\n",
            encoding="utf-8")
        proc, data = self.run_check(stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["errors"], [])
        self.assertIn("native-first-artifacts-skipped", self.codes(data))

    def test_native_first_exemption_needs_a_valid_coverage(self):
        """没有合法 coverage 时不能享受原生优先豁免：原型产物仍要求。"""
        self.write_brief(("P1",))
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check(stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing-artifact", self.codes(data))
        self.assertNotIn("native-first-artifacts-skipped", self.codes(data))

    def test_coverage_device_state_and_notes_are_checked(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["device"] = {"1.0": "fail", "1.6": "maybe"}
            data["items"][0].pop("notes")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-device-invalid", codes)   # maybe 不是合法四态
        self.assertIn("coverage-notes-missing", codes)    # fail 必须有 notes

    def test_coverage_fail_notes_satisfied(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["device"] = {"1.0": "fail"}
            data["items"][0]["notes"] = "1.0 下步数卡溢出：已开缺陷，待修后复验"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-notes-missing", self.codes(data))

    def test_open_defect_is_explicit_and_does_not_block(self):
        """device 只验布局；已知交互缺陷必须有缺陷条目，整体只能 PARTIAL（warning，不误杀交付）。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格被外层卡片拦截，点不到",
                "status": "open",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-open-defect", self.codes(data))

    def test_fixed_defect_requires_evidence_and_verified_version(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格点不到", "status": "fixed",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-fixed-unverified", self.codes(data))

    def test_fixed_defect_with_evidence_and_version_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
                "summary": "奖章格点不到", "status": "fixed",
                "evidence": "followup-closure.md §F2",
                "verified_version": "9b44bbb4 / after/C-achievements-1.0.png",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-defect-fixed-unverified", self.codes(data))

    def test_defect_must_reference_a_known_item_and_enums(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P99", "scale": "9.9", "kind": "animation",
                "summary": "", "status": "wip",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        for code in ("coverage-defect-item-missing", "coverage-defect-kind",
                     "coverage-defect-summary-missing", "coverage-defect-status",
                     "coverage-defect-scale"):
            self.assertIn(code, codes)

    def test_accepted_risk_requires_reason(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["defects"] = [{
                "id": "D1", "item": "P1", "kind": "platform",
                "summary": "Android 13 主题图标未测", "status": "accepted-risk",
            }]

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-defect-risk-unapproved", self.codes(data))

    def test_deferred_native_requires_reason_and_verify(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item.pop("defer_reason")
            item.pop("native_verify")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-defer-reason-missing", codes)
        self.assertIn("coverage-defer-verify-missing", codes)

    def test_not_applicable_requires_reason(self):
        # N/A 不是跳过必需状态的通道：必须写清该状态为何在这个产品里不存在。
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["prototype"] = "not-applicable"
            item.pop("defer_reason", None)
            item.pop("native_verify", None)

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-na-notes-missing", self.codes(data))

    def test_not_applicable_with_reason_passes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["prototype"] = "not-applicable"
            item.pop("defer_reason", None)
            item.pop("native_verify", None)
            item["notes"] = "本产品无广告位，激励视频状态不存在"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertNotIn("coverage-na-notes-missing", self.codes(data))

    def test_coverage_id_set_must_match_map(self):
        self.write_brief(("P1", "P2"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()                       # 含 P1、X6
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        codes = self.codes(data)
        self.assertIn("coverage-id-missing", codes)   # P2 在地图里消失
        self.assertIn("coverage-id-unmapped", codes)  # X6 不在 map 里

    def test_stage6_rejects_unfinished_native_item(self):
        """阶段 6 不得留下 native=todo：没实现就如实 PARTIAL，不得改标 not-applicable 凑齐。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        self.write_coverage()
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-native-incomplete", self.codes(data))

    def test_stage6_native_done_requires_device_evidence(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            item = data["items"][1]
            item["native"] = "done"
            item["device"] = {}

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-device-missing", self.codes(data))

    def test_stage6_all_untested_device_is_warning_only(self):
        """全 not-tested 是诚实的 PARTIAL，不阻断结构自检，但也只能支撑 PARTIAL。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            for item in data["items"]:
                item["native"] = "done"
                item["device"] = {"1.0": "not-tested"}
                item["notes"] = "设备未连：本轮无真机证据"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-device-untested", self.codes(data))

    def test_rendered_requires_screen_names(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["screens"] = []

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-screens-missing", self.codes(data))

    def test_rendered_requires_review_from_stage3(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0].pop("review")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-missing", self.codes(data))

    def test_not_reviewed_requires_notes(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["review"] = "not-reviewed"
            data["items"][0].pop("notes")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-notes-missing", self.codes(data))

    def test_stage6_rejects_unreviewed_rendered_item(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["review"] = "not-reviewed"
            data["items"][0]["notes"] = "1.6 档待复评"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="6")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-review-incomplete", self.codes(data))

    def test_rendered_requires_actual_rendered_scales(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0].pop("scales_rendered")

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check("--skip-artifacts", stage="2")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("coverage-scales-missing", self.codes(data))

    def test_stage3_prototype_notes_require_review_record(self):
        self.write_concept_index()
        self.write_direction()
        (self.task / "prototype").mkdir()
        (self.task / "prototype" / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.task / "prototype-notes.md").write_text("# notes\n", encoding="utf-8")
        proc, data = self.run_check(stage="3")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("prototype-notes-review-missing", self.codes(data))

    def test_coverage_missing_is_warning_when_map_exists(self):
        """地图有 id 但无 coverage.json：整机/多页面必需，但局部迭代可忽略 → warning。"""
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-missing", self.codes(data))

    def test_unknown_scale_only_warns(self):
        self.write_brief(("P1", "X6"))
        self.write_concept_index()
        self.write_direction()

        def mutate(data):
            data["items"][0]["device"]["1.45"] = "pass"

        self.write_coverage(mutate=mutate)
        proc, data = self.run_check()
        self.assertEqual(proc.returncode, 0, data)
        self.assertIn("coverage-scale-unknown", self.codes(data))


if __name__ == "__main__":
    unittest.main()
