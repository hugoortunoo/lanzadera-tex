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

    def test_inline_formatting_and_math_protection(self):
        out = convert_inline("El *calado crítico* $y_c$ cumple _Fr = 1_ y $a <= b$.")
        self.assertIn(r"\textbf{calado crítico}", out)
        self.assertIn(r"\textit{Fr = 1}", out)
        self.assertIn(r"$a \le b$", out)

    def test_blocks_tables_callouts_and_nested_lists(self):
        src = (
            "= Capítulo 1\n"
            "#esencial[Energía $E = y + frac(v^2, 2 g)$.]\n"
            "- Punto 1\n"
            "  - Subpunto 1.1\n"
            "#tabla([Resumen], (1fr, 2fr), [A], [B], [1], [Dato])\n"
        )
        tex = convert_blocks_in_text(src)
        self.assertIn(r"\section{Capítulo 1}", tex)
        self.assertIn(r"\begin{lzcaja}", tex)
        self.assertIn(r"\begin{itemize}", tex)
        self.assertIn(r"\begin{table}", tex)
        self.assertIn(r"\lzheadrow", tex)

    def test_build_document_tex_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "ch1.typ"
            p.write_text("= Intro\n\nTexto con $alpha + beta$.\n", encoding="utf-8")
            doc = build_document_tex(
                tema="hidraulica",
                titulo="Hidráulica",
                subtitulo="Notas técnicas",
                disciplina="Ingeniería Civil",
                referencia="v1.0",
                short_title="Hidráulica",
                chapter_typ_paths=[p],
            )
            self.assertIn(r"\usepackage[tema=hidraulica]{lanzadera_style}", doc)
            self.assertIn(r"\section{Intro}", doc)
            self.assertIn(r"$\alpha + \beta$", doc)


if __name__ == "__main__":
    unittest.main()
