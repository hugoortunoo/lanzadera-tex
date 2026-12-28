# lanzadera-tex

[![CI](https://github.com/hugoortunoo/lanzadera-tex/actions/workflows/ci.yml/badge.svg)](https://github.com/hugoortunoo/lanzadera-tex/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-black.svg)](pyproject.toml)

**Deterministic Markdown & Typst-to-LaTeX PDF publishing engine, bilingual 10 pt Latin Modern engineering stylesheet, preflight QA linter, and CAD-grayscale Matplotlib theme.**

`lanzadera-tex` provides a zero-LLM, fully reproducible technical publishing pipeline designed for engineering reports, structural/hydraulics calculations, and STEM lecture notes—built to run identically on local workstations and headless CI/agent pipelines.

![Sample two-panel CAD-grayscale engineering figure generated with lanzadera-tex](docs/demo_fig.png)

## Architecture & CLI Tools

| Command | Module | Purpose |
|---|---|---|
| `lz-md2pdf` | `lanzadera_tex.md_to_latex` | Compiles Markdown (YAML frontmatter, BibTeX `[@key]`, `siunitx`, math, Unicode Greek/operators, images, links, GitHub alerts, nested lists, auto `tabularx`/`xltabular`, `--watch`) to LaTeX/PDF |
| `lz-typ2tex` | `lanzadera_tex.typst_to_latex` | Transpiles Typst chapters (math, `mat`, `vec`, `cases`, `frac`, BibTeX `@key`, `siunitx`, tables, figures, `#link`, `#image`, callouts, nested lists, `--watch`) to LaTeX/PDF |
| `lz-check` | `lanzadera_tex.qa_check` | Deterministic preflight QA linter (`LZ001`–`LZ009`) for `.md`, `.typ`, and `.tex` files (including `.bib` key validation) with `--json` and `--strict` CI modes |
| `lz-figdemo` | `lanzadera_tex.fig_style` | Technical CAD-grayscale Matplotlib theme, engineering callout/band helpers, SI axis formatters, and lossless PDF/PNG export |

## Key Features

- **Bilingual `lanzadera_style.sty` (`idioma=es|en`):**
  - Clean 10 pt **Latin Modern** typography on A4 with `microtype`, `amsthm` theorem/engineering environments (`theorem`/`teorema`, `definition`/`definicion`, `criterion`/`criterio`, `method`/`metodo`, `examnote`/`notaexamen`), framed `lzcode` blocks, and `pdfLaTeX` / `XeLaTeX` / `LuaLaTeX` / **Tectonic** support.
  - **Strict black-bordered tables** (`#000000`) with subtle desaturated discipline header shading (`hormigon`, `geotecnia`, `hidraulica`, `puertos`, `ambiental`, `acero`, `transporte`, `urbanismo`, `proyectos`, `fisica`, `humanidades`, `neutro`).
  - Built-in **TikZ engineering styles** (`lzsteel`, `lzconcrete`, `lzsoil`, `lzcrack`, `lzdim`) matched to `fig_style.py`.
- **Preflight QA Linter (`lz-check`):**
  - Catches unclosed code fences (`LZ001`), unbalanced `$`/`$$` math (`LZ002`), mismatched `\begin`/`\end` environments (`LZ003`), missing figure files (`LZ004`), inconsistent Markdown table columns (`LZ005`), unescaped `&` in title commands (`LZ006`), unclosed YAML frontmatter (`LZ007`), raw Unicode glyphs dropped by Latin Modern (`LZ008`), and missing `.bib` files or undefined BibTeX citation keys (`LZ009`).
- **BibTeX Citations, SI Units & Live Watch:**
  - Use `[@key]` / `[@k1; @k2]` in Markdown or `@key` in Typst with `--bib references.bib` (or `bibliography:` in frontmatter).
  - Pass `--si` (or `si: true`) for localized `siunitx` decimal formatting (`es` comma / `en` dot) with portable `\lzsi{val}{unit}` and `\lznum{val}` macros.
  - Pass `--watch` to auto-rebuild PDFs on every save.
- **Print-Safe CAD-Grayscale Plots (`lanzadera_tex.fig_style`):**
  - Computer Modern rendering, single discipline accent + line-style differentiation for 100% B&W legibility, `annotate_extremum()`, `add_reference_band()`, `apply_si_axis_formatter()`, and raster-to-technical-grayscale conversion.

## Installation

```bash
pip install -e .
# With Matplotlib/Pillow figure utilities:
pip install -e ".[figures]"
# Full development toolchain (ruff, pytest, build, figures):
pip install -e ".[dev]"
```

To compile `.tex` directly to `.pdf`, install [Tectonic](https://tectonic-typesetting.github.io/) (recommended) or any standard TeX distribution (`pdflatex` / `xelatex` / `lualatex`). You can also emit `.tex` without a TeX engine via `--tex-only`.

## Quick Start

### 1. Preflight QA check before compiling

```bash
lz-check examples --strict
# Machine-readable output for CI or coding agents:
lz-check examples --json
```

### 2. Compile Markdown (with YAML frontmatter) to PDF or `.tex`

```bash
lz-md2pdf examples/sample_engineering.md --out sample_engineering.pdf

# Override theme/language from CLI or emit .tex without a TeX engine:
lz-md2pdf examples/sample_engineering.md --tema hormigon --lang en --tex-only --out sample_engineering.tex
```

### 3. Transpile Typst chapters (including matrices & cases) to LaTeX/PDF

```bash
lz-typ2tex examples/sample_notes.typ \
  --tema hidraulica \
  --lang es \
  --titulo "Hidráulica de canales abiertos" \
  --compile \
  --out sample_notes.pdf
```

### 4. Generate B&W-safe vector engineering plots

```python
import matplotlib.pyplot as plt
import numpy as np
from lanzadera_tex.fig_style import (
    add_reference_band,
    annotate_extremum,
    apply_lanzadera_style,
    apply_si_axis_formatter,
    save_vector_fig,
)

c = apply_lanzadera_style("hormigon")
theta = np.linspace(20, 70, 200)
rad = np.deg2rad(theta)
factor = np.tan(rad) + 1.0 / np.tan(rad)

fig, ax = plt.subplots(figsize=(4.6, 2.8))
add_reference_band(ax, 21.8, 45.0, label="EC2 strut range", orientation="vertical", tema="hormigon")
ax.plot(theta, factor, color=c["ink"], lw=1.6, label=r"$\tan\theta + \cot\theta$")
annotate_extremum(ax, 45.0, 2.0, r"Min $(45^\circ, 2.0)$", tema="hormigon")
apply_si_axis_formatter(ax, axis="y", decimals=1)
ax.set_xlabel(r"Strut angle $\theta\;(^\circ)$")
ax.set_ylabel(r"$\sigma_{c2}/|\tau|$")
ax.legend()
save_vector_fig(fig, "figs/strut_demand")
```

## Available Discipline Themes

| Theme (`--tema`) | Accent Hex | Header Tint | Intended Discipline |
|---|---|---|---|
| `hormigon` | `#525960` | `#E6E8EA` | Structural concrete & mechanics |
| `geotecnia` | `#66584E` | `#EDEAE7` | Geotechnics & foundations |
| `hidraulica` | `#445C6E` | `#E5EBEF` | Hydraulics & fluid mechanics |
| `puertos` | `#334457` | `#E3E7EC` | Coastal & port engineering |
| `ambiental` | `#495E53` | `#E6ECE9` | Environmental engineering |
| `acero` | `#485260` | `#E6E8EC` | Steel & composite structures |
| `transporte` | `#5C574E` | `#EAE8E4` | Transport & infrastructure |
| `urbanismo` | `#6B534D` | `#EEE9E7` | Urban planning |
| `proyectos` | `#614950` | `#ECE7E9` | Project management |
| `fisica` | `#454D61` | `#E6E8EE` | Physics & mathematics |
| `humanidades` | `#574F5C` | `#EAE8EC` | Humanities & law |
| `neutro` | `#404040` | `#E8E8E8` | Neutral default |

## Testing & Verification

```bash
python -m unittest discover -s tests -v
lz-check examples --strict
```

## Roadmap, Integrations, Contributing & Security

- CI, Git Hooks & AI Agent Integrations: [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md)
- Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)
- Security Policy: [SECURITY.md](SECURITY.md)
- License: MIT ([LICENSE](LICENSE))
