#!/usr/bin/env python3
"""check-skill.py 的表格结构与 frontmatter 版本校验：列数不一致必须报出，转义竖线与行内代码不得误判。"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check-skill.py")
spec = importlib.util.spec_from_file_location("check_skill", SCRIPT)
check_skill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_skill)


class SplitTableRowTest(unittest.TestCase):
    def test_plain_row(self):
        self.assertEqual(check_skill.split_table_row("| a | b | c |"), ["a", "b", "c"])

    def test_escaped_pipe_is_not_a_separator(self):
        cells = check_skill.split_table_row(r"| a \| b | c |")
        self.assertEqual(cells, ["a | b", "c"])

    def test_inline_code_pipe_is_not_a_separator(self):
        cells = check_skill.split_table_row("| `a|b` | c |")
        self.assertEqual(cells, ["`a|b`", "c"])

    def test_multi_backtick_code_span_pipe_is_not_a_separator(self):
        """`` 开启的代码跨度只由同长度反引号闭合；里面的 | 不是分隔符。"""
        cells = check_skill.split_table_row("| ``a|b`` | c |")
        self.assertEqual(cells, ["``a|b``", "c"])

    def test_missing_trailing_pipe_still_splits(self):
        self.assertEqual(check_skill.split_table_row("| a | b"), ["a", "b"])


class CheckTablesTest(unittest.TestCase):
    def write(self, body):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        doc = Path(tmp.name) / "references" / "t.md"
        doc.parent.mkdir(parents=True)
        doc.write_text(body, encoding="utf-8")
        return tmp.name

    def test_consistent_table_passes(self):
        root = self.write("| a | b |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n")
        self.assertEqual(check_skill.check_tables(root), [])

    def test_short_row_is_reported_with_line(self):
        root = self.write("| a | b | c |\n|---|---|---|\n| 1 | 2 |\n")
        errors = check_skill.check_tables(root)
        self.assertEqual(len(errors), 1)
        self.assertIn("references/t.md:3", errors[0])
        self.assertIn("3 列", errors[0])
        self.assertIn("2 列", errors[0])

    def test_escaped_pipe_row_is_not_flagged(self):
        root = self.write("| a | b |\n|---|---|\n| x \\| y | z |\n")
        self.assertEqual(check_skill.check_tables(root), [])

    def test_inline_code_pipe_row_is_not_flagged(self):
        root = self.write("| a | b |\n|---|---|\n| `x|y` | z |\n")
        self.assertEqual(check_skill.check_tables(root), [])

    def test_delimiter_mismatch_is_reported(self):
        root = self.write("| a | b |\n|---|\n| 1 | 2 |\n")
        errors = check_skill.check_tables(root)
        self.assertTrue(any("分隔行" in e for e in errors), errors)

    def test_fenced_code_block_is_ignored(self):
        root = self.write("```\n| a | b |\n|---|---|\n| 1 |\n```\n")
        self.assertEqual(check_skill.check_tables(root), [])

    def test_nested_fence_is_not_closed_by_shorter_fence(self):
        """4 反引号围栏包住 3 反引号代码块：内部表格不该被扫描，也不该提前闭合。"""
        body = "````\n```python\n| a | b |\n|---|---|\n| 1 |\n```\n````\n"
        root = self.write(body)
        self.assertEqual(check_skill.check_tables(root), [])

    def test_fence_with_suffix_does_not_close_block(self):
        """同长度但带后缀的围栏行是伪结束：其后的少列表格不该被扫到，围栏外才报。"""
        body = (
            "````\n"            # 1 开围栏（4 反引号）
            "```python\n"        # 2 内层 3 反引号代码块
            "code\n"             # 3
            "```\n"              # 4 内层闭合
            "````extra\n"        # 5 同长度带后缀：伪结束，不能闭合
            "| a | b |\n"        # 6 围栏内的少列表格，不该被扫
            "|---|---|\n"          # 7
            "| 1 |\n"            # 8
            "````\n"             # 9 真闭合
            "| a | b |\n"        # 10 围栏外的真表格
            "|---|---|\n"          # 11
            "| 2 |\n"            # 12 少一列，必须报
        )
        root = self.write(body)
        errors = check_skill.check_tables(root)
        self.assertEqual(len(errors), 1, errors)   # 只报围栏外那一处
        self.assertIn("references/t.md:12", errors[0])

    def test_table_after_nested_fence_is_still_checked(self):
        """围栏按同长度闭合后，后面的真表格仍要查列数。"""
        body = "````\n```\ncode\n```\n````\n| a | b |\n|---|---|\n| 1 |\n"
        root = self.write(body)
        errors = check_skill.check_tables(root)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("references/t.md:8", errors[0])

    def test_non_table_pipe_lines_are_ignored(self):
        root = self.write("| not a table\n| still prose\n")
        self.assertEqual(check_skill.check_tables(root), [])


class FrontmatterVersionTest(unittest.TestCase):
    def test_accepts_semver(self):
        fm = "name: designwise\ndescription: x\nversion: 3.0.0\n"
        self.assertEqual(check_skill.check_frontmatter(fm), [])

    def test_rejects_missing_version(self):
        errors = check_skill.check_frontmatter("name: designwise\ndescription: x\n")
        self.assertTrue(any("version:" in e for e in errors), errors)

    def test_rejects_non_semver(self):
        for bad in ("3", "3.0", "v3.0.0", "3.0.0-beta", ""):
            errors = check_skill.check_frontmatter(
                f"name: designwise\ndescription: x\nversion: {bad}\n")
            self.assertTrue(any("x.y.z" in e for e in errors), (bad, errors))

    def test_repo_skill_md_declares_formal_version(self):
        skill = SCRIPT.parent.parent / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        fm = text[4:text.find("\n---", 4)]
        self.assertEqual(check_skill.check_frontmatter(fm), [])
        self.assertIn("\nversion: 3.0.0\n", "\n" + fm + "\n")


if __name__ == "__main__":
    unittest.main()
