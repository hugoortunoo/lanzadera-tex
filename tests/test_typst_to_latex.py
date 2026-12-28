import pathlib
import tempfile
import unittest

from lanzadera_tex.typst_to_latex import (
    build_document_tex,
    convert_blocks_in_text,
    convert_inline,
    typst_math_to_latex,
)


class TestTypstToLatex(unittest.TestCase):
    def test_typst_math_conversions(self):
        self.assertEqual(typst_math_to_latex("frac(v^2, 2 g)"), r"\frac{v^2}{2 g}")
        self.assertEqual(typst_math_to_latex("(q^2)/(2 g y^2)"), r"\frac{q^2}{2 g y^2}")
        self.assertIn(r"\alpha", typst_math_to_latex("alpha >= beta"))
        self.assertIn(r"\ge", typst_math_to_latex("alpha >= beta"))
        self.assertIn("0{,}40", typst_math_to_latex('nu = 0","40'))
        self.assertIn(r"E_{\min}", typst_math_to_latex("E_(min)"))
        self.assertIn(r"\mathrm{Fr}", typst_math_to_latex("Fr = 1"))
        self.assertEqual(typst_math_to_latex("cancel(x) + floor(y) + ceil(z)"), r"\cancel{x} + \lfloor y \rfloor + \lceil z \rceil")

    def test_typst_matrices_vectors_and_cases(self):
        mat_tex = typst_math_to_latex("mat(a, b; c, d)")
        self.assertEqual(mat_tex, r"\begin{pmatrix} a & b \\ c & d \end{pmatrix}")

        bmat_tex = typst_math_to_latex('mat(delim: "[", 1, 0; 0, 1)')
        self.assertEqual(bmat_tex, r"\begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix}")

        vec_tex = typst_math_to_latex("vec(y, q)")
        self.assertEqual(vec_tex, r"\begin{pmatrix} y \\ q \end{pmatrix}")

        cases_tex = typst_math_to_latex('cases(x & "if " x >= 0, -x & "if " x < 0)')
        self.assertIn(r"\begin{cases}", cases_tex)
        self.assertIn(r"\text{if }", cases_tex)
        self.assertIn(r"\end{cases}", cases_tex)

    def test_inline_formatting_links_and_math_protection(self):
        out = convert_inline('El *calado crítico* $y_c$ cumple _Fr = 1_ en #link("https://example.com/a_b")[ver docs].')
        self.assertIn(r"\textbf{calado crítico}", out)
        self.assertIn(r"\textit{Fr = 1}", out)
        self.assertIn(r"\href{https://example.com/a\_b}{ver docs}", out)

    def test_blocks_tables_images_code_callouts_and_nested_lists(self):
        src = (
            "= Capítulo 1\n"
            "#esencial[Energía $E = y + frac(v^2, 2 g)$.]\n"
            '#image("figs/channel.pdf", width: 80%)\n'
            "- Punto 1\n"
            "  - Subpunto 1.1\n"
            "```python\n"
            "q = 2.5\n"
            "```\n"
            "#tabla([Resumen], (1fr, 2fr), [A], [B], [1], [Dato])\n"
        )
        tex = convert_blocks_in_text(src)
        self.assertIn(r"\section{Capítulo 1}", tex)
        self.assertIn(r"\begin{lzcaja}", tex)
        self.assertIn(r"\includegraphics[width=0.80\linewidth]{figs/channel.pdf}", tex)
        self.assertIn(r"\begin{lzcode}[python]", tex)
        self.assertIn(r"\begin{itemize}", tex)
        self.assertIn(r"\begin{table}", tex)
        self.assertIn(r"\lzheadrow", tex)

    def test_build_document_tex_from_file_bilingual(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "ch1.typ"
            p.write_text("= Intro\n\nText with $alpha + beta$.\n", encoding="utf-8")
            doc = build_document_tex(
                tema="hidraulica",
                titulo="Hydraulics",
                subtitulo="Technical Notes",
                disciplina="Civil Engineering",
                referencia="v1.1",
                short_title="Hydraulics",
                chapter_typ_paths=[p],
                idioma="en",
            )
            self.assertIn(r"\usepackage[tema=hidraulica,idioma=en]{lanzadera_style}", doc)
            self.assertIn(r"\section{Intro}", doc)
            self.assertIn(r"$\alpha + \beta$", doc)

    def test_typst_citations_and_si_option(self):
        out = convert_inline("Ver ecuación de Manning (@chow_1959) y contacto test@example.com.")
        self.assertIn(r"\cite{chow_1959}", out)
        self.assertIn("test@example.com", out)

        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "ch1.typ"
            p.write_text("= Canal\n\nReferencia @chow_1959.\n", encoding="utf-8")
            doc = build_document_tex(
                tema="hidraulica",
                titulo="Hidráulica",
                subtitulo="Notas",
                disciplina="Ingeniería Civil",
                referencia="v1.2",
                short_title="Hidráulica",
                chapter_typ_paths=[p],
                bibliography="references.bib",
                bib_style="unsrt",
                si=True,
            )
            self.assertIn(r"\usepackage[tema=hidraulica,idioma=es,si=true]{lanzadera_style}", doc)
            self.assertIn(r"\cite{chow_1959}", doc)
            self.assertIn(r"\bibliographystyle{unsrt}", doc)
            self.assertIn(r"\bibliography{references}", doc)


if __name__ == "__main__":
    unittest.main()
