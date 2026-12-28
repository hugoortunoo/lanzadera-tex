import unittest

from lanzadera_tex import get_style_path
from lanzadera_tex.md_to_latex import (
    build_markdown_tex,
    escape_tex_text,
    markdown_to_tex_body,
    md_table_to_latex,
    parse_frontmatter,
)


class TestMdToLatex(unittest.TestCase):
    def test_bundled_style_exists_and_supports_idioma(self):
        sty = get_style_path()
        self.assertTrue(sty.is_file(), f"Missing bundled style: {sty}")
        content = sty.read_text(encoding="utf-8")
        self.assertIn(r"\ProvidesPackage{lanzadera_style}", content)
        self.assertIn(r"\DeclareStringOption[es]{idioma}", content)
        self.assertIn(r"\newtcolorbox{lzcode}", content)
        self.assertNotIn(r"\midrule[0.35pt]\relax", content)

    def test_frontmatter_parsing_and_build(self):
        md = (
            "---\n"
            "title: Retaining Wall Design\n"
            "tema: geotecnia\n"
            "lang: en\n"
            "discipline: Geotechnics & Foundations\n"
            "author: Engineering Team\n"
            "---\n\n"
            "# Stability\n\nCheck sliding.\n"
        )
        meta, body = parse_frontmatter(md)
        self.assertEqual(meta["title"], "Retaining Wall Design")
        self.assertEqual(meta["tema"], "geotecnia")
        self.assertTrue(body.startswith("# Stability"))

        tex = build_markdown_tex(md)
        self.assertIn(r"\usepackage[tema=geotecnia,idioma=en]{lanzadera_style}", tex)
        self.assertIn(r"Geotechnics \& Foundations", tex)
        self.assertIn(r"\section{Stability}", tex)

    def test_escape_preserves_math_code_and_links(self):
        src = "Check **stress** $\\sigma_x = 10\\,\\%$ and `var_name_1` with α ≤ β at [Docs](https://example.com/a_b#top)."
        out = escape_tex_text(src)
        self.assertIn(r"\textbf{stress}", out)
        self.assertIn(r"\texttt{var\_name\_1}", out)
        self.assertIn(r"\ensuremath{\alpha}", out)
        self.assertIn(r"\ensuremath{\leq}", out)
        self.assertIn(r"\href{https://example.com/a\_b\#top}{Docs}", out)
        self.assertNotIn(r"\,\%", out)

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

    def test_callouts_images_h4_nested_lists_and_code(self):
        md = (
            "# Section One\n\n"
            "> [!WARNING] Shear Check\n"
            "> Verify web crushing.\n\n"
            "![Strut plot|0.8](figs/strut.pdf)\n\n"
            "#### Sub-detail\n\n"
            "- Outer\n"
            "  - Inner A\n"
            "  - Inner B\n\n"
            "```python\n"
            "x = 1 + 1\n"
            "```\n"
        )
        body = markdown_to_tex_body(md, idioma="en")
        self.assertIn(r"\begin{lzcajanegra}[Shear Check]", body)
        self.assertIn(r"\includegraphics[width=0.8\linewidth]{figs/strut.pdf}", body)
        self.assertIn(r"\paragraph{Sub-detail}", body)
        self.assertEqual(body.count(r"\begin{itemize}"), 2)
        self.assertEqual(body.count(r"\end{itemize}"), 2)
        self.assertIn(r"\begin{lzcode}[python]", body)
        self.assertIn(r"\begin{verbatim}", body)

    def test_build_document_rejects_invalid_theme_and_lang(self):
        with self.assertRaises(ValueError):
            build_markdown_tex("# Hi", titulo="Test", tema="nonexistent")
        with self.assertRaises(ValueError):
            build_markdown_tex("# Hi", titulo="Test", idioma="fr")

    def test_default_metadata_has_valid_latex_ampersand(self):
        tex = build_markdown_tex("# Section", titulo="Demo")
        self.assertIn(r"Engineering \& Applied Sciences", tex)
        self.assertNotIn("Engineering & Applied Sciences", tex)

    def test_citations_and_siunitx_frontmatter(self):
        md = (
            "---\n"
            "title: Concrete Shear\n"
            "tema: hormigon\n"
            "idioma: en\n"
            "si: true\n"
            "bibliography: refs.bib\n"
            "bib_style: plain\n"
            "---\n\n"
            "According to MCFT [@vecchio_1986; @en_1992], check $f_{ck} = \\lzsi{30}{\\mega\\pascal}$.\n"
        )
        tex = build_markdown_tex(md)
        self.assertIn(r"\usepackage[tema=hormigon,idioma=en,si=true]{lanzadera_style}", tex)
        self.assertIn(r"\cite{vecchio_1986,en_1992}", tex)
        self.assertIn(r"\bibliographystyle{plain}", tex)
        self.assertIn(r"\bibliography{refs}", tex)


if __name__ == "__main__":
    unittest.main()
