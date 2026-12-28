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

    def test_bib_and_undefined_citation_rules_lz009(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = pathlib.Path(tmp) / "refs.bib"
            bib.write_text("@book{known2020,\n  author={A},\n  title={B},\n  year={2020}\n}\n", encoding="utf-8")

            md_ok = pathlib.Path(tmp) / "ok.md"
            md_ok.write_text("---\nbibliography: refs.bib\n---\n\nSee [@known2020].\n", encoding="utf-8")
            self.assertEqual(check_file(md_ok), [])

            md_bad = pathlib.Path(tmp) / "bad_cite.md"
            md_bad.write_text("---\nbibliography: refs.bib\n---\n\nSee [@missing_key].\n", encoding="utf-8")
            codes = {i.code for i in check_file(md_bad)}
            self.assertIn("LZ009", codes)

            tex_bad = pathlib.Path(tmp) / "bad_bib.tex"
            tex_bad.write_text(
                "\\documentclass{article}\n\\begin{document}\n\\cite{unknown_key}\n\\bibliography{refs}\n\\end{document}\n",
                encoding="utf-8",
            )
            tex_codes = {i.code for i in check_file(tex_bad)}
            self.assertIn("LZ009", tex_codes)


if __name__ == "__main__":
    unittest.main()
