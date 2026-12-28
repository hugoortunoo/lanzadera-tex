# lanzadera-tex

**Deterministic Markdown & Typst-to-LaTeX PDF publishing engine, 10 pt Latin Modern engineering stylesheet, and CAD-grayscale Matplotlib theme.**

`lanzadera-tex` provides a zero-LLM, fully reproducible technical publishing pipeline designed for engineering reports, structural/hydraulics calculations, and STEM lecture notes.

![Sample two-panel CAD-grayscale engineering figure generated with lanzadera-tex](docs/demo_fig.png)

## Features

- **`lanzadera_style.sty` (LaTeX2e package):**
  - Clean 10 pt **Latin Modern** typography on A4 with `microtype`, `amsthm` theorem/engineering environments (`definicion`, `teorema`, `metodo`, `criterio`, `notaexamen`), and `pdfLaTeX` / `XeLaTeX` / `LuaLaTeX` / **Tectonic** support.
  - **Strict black-bordered tables** (`#000000`) with subtle desaturated discipline header shading (`hormigon`, `geotecnia`, `hidraulica`, `puertos`, `ambiental`, `acero`, `transporte`, `urbanismo`, `proyectos`, `fisica`, `humanidades`, `neutro`).
  - Built-in **TikZ engineering styles** (`lzsteel`, `lzconcrete`, `lzsoil`, `lzcrack`, `lzdim`) matched to the Matplotlib theme.
- **Markdown → LaTeX/PDF (`lz-md2pdf`):**
  - Deterministic parser with automatic Unicode Greek/operator handling in Latin Modern (`α`, `ε`, `≤`, `≥`, `±`, subscripts/superscripts), Spanish `babel` `%` safety, automatic `tabularx` vs. multi-page `xltabular` table pagination, and automatic LaTeX engine detection (`tectonic`, `pdflatex`, `xelatex`, `lualatex`).
- **Typst → LaTeX/PDF (`lz-typ2tex`):**
  - Full deterministic transpiler converting Typst math (`frac`, `sqrt`, `underbrace`, `arrow.r.double`, parenthesized fractions, sub/superscripts, Greek names), tables (`tabular` / `longtable`), figures, nested lists, headings, and callout macros into clean `amsmath` LaTeX.
- **Technical CAD-Grayscale Matplotlib Theme (`lanzadera_tex.fig_style`):**
  - Computer Modern math/text rendering, high-contrast grayscale palette + single discipline accent, line-style discrimination for 100% B&W print legibility, lossless PDF/PNG export, and raster-to-technical-grayscale image conversion.

## Installation

```bash
pip install -e .
# With Matplotlib/Pillow figure utilities:
pip install -e ".[figures]"
```

To compile `.tex` directly to `.pdf`, install [Tectonic](https://tectonic-typesetting.github.io/) (recommended) or any standard TeX distribution (`pdflatex` / `xelatex` / `lualatex`). You can also emit `.tex` without a TeX engine via `--tex-only`.

## Quick Start

### 1. Compile Markdown to PDF (or `.tex`)

```bash
lz-md2pdf examples/sample_engineering.md \
  --tema hormigon \
  --titulo "Cracked Membrane Panel Mechanics" \
  --out sample_engineering.pdf

# Or emit .tex only (no LaTeX engine required):
lz-md2pdf examples/sample_engineering.md --tema hormigon --tex-only --out sample_engineering.tex
```

### 2. Transpile Typst chapters to LaTeX (and optionally PDF)

```bash
lz-typ2tex examples/sample_notes.typ \
  --tema hidraulica \
  --titulo "Open-Channel Hydraulics Notes" \
  --out sample_notes.tex

# Transpile and compile directly to PDF:
lz-typ2tex examples/sample_notes.typ --tema hidraulica --compile --out sample_notes.pdf
```

### 3. Generate B&W-safe vector engineering plots

```python
import matplotlib.pyplot as plt
import numpy as np
from lanzadera_tex.fig_style import apply_lanzadera_style, save_vector_fig

c = apply_lanzadera_style("hormigon")
x = np.linspace(0, 15, 200)
fig, ax = plt.subplots(figsize=(4.5, 2.8))
ax.plot(x, 1.0 / (1.0 + 0.11 * x), color=c["ink"], lw=1.6, label=r"$\nu(\varepsilon_{c1})$")
ax.axhline(0.40, color=c["accent"], lw=1.2, ls="--", label=r"$\nu_{\mathrm{lim}} = 0.40$")
ax.set_xlabel(r"$\varepsilon_{c1}\;(\times 10^{-3})$")
ax.set_ylabel(r"Softening factor $\nu$")
ax.legend()
save_vector_fig(fig, "figs/mcft_softening")
```

Or via CLI:

```bash
lz-figdemo --tema hormigon --out demo_fig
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

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Contributing

Contributions, bug reports, and Typst/LaTeX edge-case test fixtures are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).
