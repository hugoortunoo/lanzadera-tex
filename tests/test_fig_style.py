import pathlib
import tempfile
import unittest

from lanzadera_tex.fig_style import THEMES, get_theme

try:
    import matplotlib  # noqa: F401
    import numpy  # noqa: F401
    from PIL import Image  # noqa: F401
    HAS_FIG_DEPS = True
except ImportError:
    HAS_FIG_DEPS = False


class TestFigStyle(unittest.TestCase):
    def test_get_theme_valid_and_fallback(self):
        for name in THEMES:
            t = get_theme(name)
            self.assertIn("accent", t)
            self.assertIn("ink", t)
            self.assertTrue(t["accent"].startswith("#"))
        self.assertEqual(get_theme("unknown")["accent"], get_theme("neutro")["accent"])

    @unittest.skipUnless(HAS_FIG_DEPS, "Optional [figures] dependencies not installed")
    def test_generate_demo_and_tech_gray(self):
        from lanzadera_tex.fig_style import convert_image_to_tech_gray, generate_demo_figure

        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / "demo"
            pdf_p, png_p = generate_demo_figure(base, tema="hormigon", dpi=150)
            self.assertTrue(pdf_p.is_file() and pdf_p.stat().st_size > 1000)
            self.assertIsNotNone(png_p)
            self.assertTrue(png_p.is_file() and png_p.stat().st_size > 1000)

            gray_out = pathlib.Path(tmp) / "demo_gray.png"
            convert_image_to_tech_gray(png_p, gray_out, tema="hidraulica")
            self.assertTrue(gray_out.is_file() and gray_out.stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main()
