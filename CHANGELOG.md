# Changelog

All notable changes to `lanzadera-tex` will be documented in this file.

## [1.2.0] - 2026-12-28

### Added
- **BibTeX Citation Support (`#2`):** `[@key]` / `[@k1; @k2]` in Markdown (`lz-md2pdf`) and `@key` in Typst (`lz-typ2tex`), YAML `bibliography:` / `bib_style:` support, `--bib` / `--bib-style` CLI flags, and automatic BibTeX pass in `compile_tex()`.
- **Localized SI Units (`#3`):** optional `si=true` (`--si`) mode in `lanzadera_style.sty` loading `siunitx` with automatic decimal localization (`es` comma, `en` dot) and `siunitx` v2/v3-compatible `\lzsi` & `\lznum` helpers.
- **Citation QA Linter Rule (`LZ009`):** `lz-check` validates `.bib` file existence and flags undefined citation keys before compilation.
- **Live `--watch` Mode:** zero-dependency polling watcher (`lanzadera_tex.watcher`) integrated into `lz-md2pdf --watch` and `lz-typ2tex --watch`.
- **Integrations Guide:** added `docs/INTEGRATIONS.md` covering GitHub Actions, Git `pre-commit` hooks, and coding-agent (`lz-check --json`) automation.

## [1.1.0] - 2026-12-28

### Added
- **Bilingual stylesheet (`idioma=es|en`):** `lanzadera_style.sty` now supports both Spanish and English `babel`, theorem environments (`theorem`/`teorema`, `definition`/`definicion`, `criterion`/`criterio`, `method`/`metodo`, `examnote`/`notaexamen`), and cover labels, plus a framed `lzcode` code block environment.
- **Preflight QA Linter (`lz-check`):** deterministic linter (`lanzadera_tex.qa_check`) checking 8 rules (`LZ001`–`LZ008`) across `.md`, `.typ`, and `.tex` files with `--json` and `--strict` CI modes.
- **Markdown Engine Upgrades (`lz-md2pdf`):** YAML frontmatter metadata parsing, hyperlinks (`[text](url)`), figure images with optional width hints (`![caption|0.8](path)`), GitHub-style engineering alerts (`> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`), H4 (`\paragraph`), nested lists, framed `lzcode` blocks, and `--idioma` / `--lang`.
- **Typst Transpiler Upgrades (`lz-typ2tex`):** `mat()` (with `delim` support), `vec()`, `cases()`, `cancel()`, `floor()`/`ceil()`, `#link()`, `#image()`, fenced code blocks, and `--idioma` / `--lang`.
- **Matplotlib Engineering Helpers (`fig_style.py`):** `annotate_extremum()`, `add_reference_band()`, and `apply_si_axis_formatter()`.
- **CI & Community Governance:** upgraded CI to GitHub Actions v7 (zero Node 20 deprecation warnings), added Ruff linting, `python -m build` packaging check, end-to-end Linux Tectonic PDF compilation job with artifact upload, issue/PR templates, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `docs/ROADMAP.md`.

### Fixed
- Fixed `\lzmid` trailing `\relax` in `lanzadera_style.sty` that caused `Misplaced \noalign` before `\lzzebra` under Tectonic/XeLaTeX.
- Increased `headheight` from `19pt` to `20pt` to eliminate `fancyhdr` warnings.

## [1.0.0] - 2026-12-27

### Added
- Packaged `lanzadera_style.sty`, `lz-md2pdf`, `lz-typ2tex`, `lz-figdemo`, unit tests, and initial GitHub Actions CI.
