import pathlib
import tempfile
import unittest

from lanzadera_tex.qa_check import check_file, check_paths


class TestQaCheck(unittest.TestCase):
    def test_clean_examples_have_zero_issues(self):
        examples_dir = pathlib.Path(__file__).resolve().parents[1] / "examples"
        issues = check_paths([examples_dir])
        self.assertEqual(issues, [], f"Unexpected issues in examples/: {issues}")

    def test_markdown_rules_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "bad.md"
            p.write_text(
                "---\n"
                "title: Unclosed\n\n"
                "Broken inline $x + 1\n"
                "![Missing](figs/does_not_exist.pdf)\n"
                "| A | B |\n"
                "|---|---|\n"
                "| 1 | 2 | 3 |\n"
                "```python\n"
                "x = 1\n",
                encoding="utf-8",
            )
            codes = {i.code for i in check_file(p)}
            self.assertIn("LZ007", codes)  # unclosed frontmatter
            self.assertIn("LZ002", codes)  # unbalanced $
            self.assertIn("LZ004", codes)  # missing image
            self.assertIn("LZ005", codes)  # table column mismatch
            self.assertIn("LZ001", codes)  # unclosed fence

    def test_latex_rules_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "bad.tex"
            p.write_text(
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\hacerportada{T}{S}{Civil & Structural}{A}{R}\n"
                "Raw Greek symbol α outside math.\n"
                "\\includegraphics{missing_fig.pdf}\n"
                "\\begin{itemize}\n"
                "  \\item Unclosed\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            codes = {i.code for i in check_file(p)}
            self.assertIn("LZ006", codes)  # unescaped & in \hacerportada
            self.assertIn("LZ008", codes)  # raw Unicode Greek outside math
            self.assertIn("LZ004", codes)  # missing image
            self.assertIn("LZ003", codes)  # mismatched/unclosed environment

    def test_typst_rules_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "bad.typ"
            p.write_text(
                "= Title\n"
                "Unbalanced $a + b\n"
                '#image("missing.png")\n'
                "```python\n"
                "y = 2\n",
                encoding="utf-8",
            )
            codes = {i.code for i in check_file(p)}
            self.assertIn("LZ002", codes)
            self.assertIn("LZ004", codes)
            self.assertIn("LZ001", codes)


if __name__ == "__main__":
    unittest.main()
