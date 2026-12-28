# Roadmap

`lanzadera-tex` aims to remain a zero-LLM, deterministic, fast, and print-safe technical publishing toolkit for engineering and STEM workflows.

## Released

- **v1.0.0:** Core `lanzadera_style.sty` (Latin Modern 10 pt, 12 discipline themes, black-bordered tables), `lz-md2pdf`, `lz-typ2tex`, `lz-figdemo`, and Python CI.
- **v1.1.0:**
  - Bilingual `idioma=es|en` stylesheet with native English/Spanish theorem environments and `lzcode` boxes.
  - YAML frontmatter, images (`![cap|width](path)`), hyperlinks, GitHub-style engineering alerts (`> [!NOTE]` / `> [!WARNING]`), nested lists, and H4 support in `lz-md2pdf`.
  - Typst `mat()`, `vec()`, `cases()`, `cancel()`, `floor()`/`ceil()`, `#link()`, `#image()`, and raw code blocks in `lz-typ2tex`.
  - Deterministic preflight QA linter (`lz-check`) with JSON output for CI & agent pipelines.
  - Engineering Matplotlib helpers (`annotate_extremum`, `add_reference_band`, `apply_si_axis_formatter`).
  - End-to-end Tectonic PDF compilation in GitHub Actions CI.
- **v1.2.0:**
  - BibTeX citation support (`[@key]` in Markdown, `@key` in Typst, `--bib`, `--bib-style`, and automatic BibTeX resolution) + `LZ009` undefined citation / missing `.bib` QA checks (closes `#2`).
  - Optional localized `siunitx` integration (`si=true` / `--si`) with `\lzsi` and `\lznum` macros compatible with both `siunitx` v2 and v3 (closes `#3`).
  - Zero-dependency live `--watch` rebuild mode in `lz-md2pdf` and `lz-typ2tex`.
  - CI, Git hook, and AI-agent integration guide ([docs/INTEGRATIONS.md](INTEGRATIONS.md)).

## Planned

- **v1.3.0 — Civil & Structural Engineering Diagram Library (`#4`)**
  - Reusable TikZ & Matplotlib primitives for bending moment / shear force diagrams, Mohr's circle, reinforced-concrete cross-sections, and hydraulic specific-energy curves.
- **v1.4.0 — Distribution & Ecosystem**
  - Automated PyPI Trusted Publishing workflow + CTAN submission check for `lanzadera_style.sty`.
  - Automated PR review & regression PDF diffing in GitHub Actions.
