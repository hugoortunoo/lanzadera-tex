# Changelog

All notable changes to `lanzadera-tex` will be documented in this file.

## [1.0.0] - 2026-12-27

### Added
- Packaged `lanzadera_style.sty` (Latin Modern 10 pt editorial stylesheet with 12 desaturated discipline themes, black-bordered tables, `amsthm` environments, and TikZ engineering styles).
- Added deterministic Markdown → LaTeX/PDF compiler (`lz-md2pdf`) with Unicode math/Greek symbol conversion, Spanish `babel` compatibility, and automatic `tabularx`/`xltabular` switching.
- Added deterministic Typst → LaTeX/PDF transpiler (`lz-typ2tex`) with balanced math/fraction/sub-superscript conversion, table pagination, nested lists, and callout boxes.
- Added Matplotlib CAD-grayscale vector figure theme (`lanzadera_tex.fig_style` + `lz-figdemo`) and technical-grayscale raster converter.
- Added automated unit test suite and GitHub Actions CI workflow.
