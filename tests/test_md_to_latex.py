import unittest

from lanzadera_tex import get_style_path
from lanzadera_tex.md_to_latex import (
    build_markdown_tex,
    escape_tex_text,
    markdown_to_tex_body,
    md_table_to_latex,
)


class TestMdToLatex(unittest.TestCase):
    def test_bundled_style_exists(self):
        sty = get_style_path()
        self.assertTrue(sty.is_file(), f"Missing bundled style: {sty}")
        self.assertIn(r"\ProvidesPackage{lanzadera_style}", sty.read_text(encoding="utf-8"))

    def test_escape_preserves_math_and_code(self):
        src = "Check **stress** $\\sigma_x = 10\\,\\%$ and `var_name_1` with α ≤ β."
        out = escape_tex_text(src)
        self.assertIn(r"\textbf{stress}", out)
        self.assertIn(r"\texttt{var\_name\_1}", out)
        self.assertIn(r"\ensuremath{\alpha}", out)
        self.assertIn(r"\ensuremath{\leq}", out)
        self.assertNotIn(r"\,\%", out)  # Spanish babel thin-space guard before %

    def test_short_table_uses_tabularx(self):
        lines = [
            "| Param | Value |",
            "|---|---|",
            "| f_ck | 30 MPa |",
            "| f_yk | 500 MPa |",
        ]
        tex = md_table_to_latex(lines)
        self.assertIn(r"\begin{tabularx}", tex)
        self.assertIn(r"\lzheadrow", tex)
        self.assertIn(r"\lzzebra", tex)

    def test_long_table_switches_to_xltabular(self):
        lines = ["| ID | Description |", "|---|---|"] + [
            f"| R{i:02d} | Detailed engineering description for row {i} |" for i in range(30)
        ]
        tex = md_table_to_latex(lines)
        self.assertIn(r"\begin{xltabular}", tex)
        self.assertIn(r"\endhead", tex)

    def test_markdown_body_blocks(self):
        md = (
            "# Section One\n\n"
            "> Callout note\n\n"
            "- Item A\n"
            "- Item B\n\n"
            "1. Step 1\n"
            "2. Step 2\n\n"
            "$$\na^2 + b^2 = c^2\n$$\n"
        )
        body = markdown_to_tex_body(md)
        self.assertIn(r"\section{Section One}", body)
        self.assertIn(r"\begin{lzcaja}", body)
        self.assertIn(r"\begin{itemize}", body)
        self.assertIn(r"\begin{enumerate}", body)
        self.assertIn("a^2 + b^2 = c^2", body)

    def test_build_document_rejects_invalid_theme(self):
        with self.assertRaises(ValueError):
            build_markdown_tex("# Hi", titulo="Test", tema="nonexistent")

    def test_default_metadata_has_valid_latex_ampersand(self):
        tex = build_markdown_tex("# Section", titulo="Demo")
        self.assertIn(r"Engineering \& Applied Sciences", tex)
        self.assertNotIn("Engineering & Applied Sciences", tex)


if __name__ == "__main__":
    unittest.main()
