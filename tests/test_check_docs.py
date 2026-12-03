import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts.check_docs import find_errors, main


def check(files: dict[str, str]) -> list[str]:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return find_errors(root)


class DocumentationCheckTest(unittest.TestCase):
    def test_valid_links_keep_chinese_and_duplicate_heading_navigation_working(self):
        errors = check(
            {
                "README.md": "[指南](docs/guide.md#目录-1)",
                "docs/guide.md": "# 目录\n# 目录\n[首页](../README.md)\n[本节](#目录-1)",
            }
        )
        self.assertEqual(errors, [])

    def test_missing_targets_report_their_source_lines(self):
        errors = check(
            {
                "index.md": "# Home\n\n[Missing](absent.md)\n[Bad](other.md#wrong)",
                "other.md": "# Real\n",
            }
        )
        self.assertEqual(len(errors), 2)
        self.assertIn("index.md:3: missing target", errors[0])
        self.assertIn("index.md:4: missing heading anchor", errors[1])

    def test_external_urls_and_angle_bracket_paths_are_not_false_failures(self):
        errors = check(
            {
                "index.md": "[Web](https://example.com)\n[Mail](mailto:a@example.com)\n[File](<docs/my file.md>)",
                "docs/my file.md": "# Contents\n",
            }
        )
        self.assertEqual(errors, [])

    def test_links_cannot_silently_depend_on_files_outside_the_repository(self):
        errors = check({"docs/index.md": "[Outside](../../private.md)"})
        self.assertEqual(len(errors), 1)
        self.assertIn("link leaves repository", errors[0])

    def test_fenced_examples_cannot_create_links_headings_or_duplicate_suffixes(self):
        errors = check(
            {
                "index.md": "```md\n[Ignored](missing.md)\n```\n[Fake](target.md#fake)\n[Real](target.md#real-1)",
                "target.md": "# Real\n```md\n# Real\n# fake\n```\n# Real\n",
            }
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("index.md:4: missing heading anchor: target.md#fake", errors[0])

    def test_atx_and_setext_heading_forms_keep_github_navigation_working(self):
        errors = check(
            {
                "index.md": "[Indented](target.md#foo)\n[Closed](target.md#foo-1)\n[Setext](target.md#setext)",
                "target.md": "   # foo\n# foo ###\nSetext\n===\n",
            }
        )
        self.assertEqual(errors, [])

    def test_parentheses_and_escaped_parentheses_in_paths_are_not_truncated(self):
        errors = check(
            {
                "index.md": '[One](docs/file(1).md "First")\n' + r"[Two](docs/file\)name.md)",
                "docs/file(1).md": "# One\n",
                "docs/file)name.md": "# Two\n",
            }
        )
        self.assertEqual(errors, [])

    def test_invalid_paths_return_a_located_error_without_aborting_the_scan(self):
        errors = check({"index.md": "[NUL](%00)"})
        self.assertEqual(len(errors), 1)
        self.assertIn("index.md:1: invalid target: %00", errors[0])

    def test_nested_checkouts_are_not_scanned_as_repository_docs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("[指南](docs/guide.md)\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs/guide.md").write_text("# 指南\n", encoding="utf-8")
            nested = root / ".claude/worktrees/copy"
            nested.mkdir(parents=True)
            (nested / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
            (nested / "broken.md").write_text("[缺失](missing.md)\n", encoding="utf-8")
            self.assertEqual(find_errors(root), [])

    def test_cli_reports_failures_on_stderr_and_returns_nonzero(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch(
            "scripts.check_docs.find_errors",
            return_value=["index.md:1: missing target: bad.md"],
        ), redirect_stdout(stdout), redirect_stderr(stderr):
            result = main()
        self.assertEqual(result, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("index.md:1: missing target: bad.md", stderr.getvalue())
        self.assertIn("FAILED", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
