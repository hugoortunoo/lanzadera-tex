# Contributing to `lanzadera-tex`

Thank you for your interest in contributing to `lanzadera-tex`!

## Development Setup

```bash
git clone https://github.com/<your-username>/lanzadera-tex.git
cd lanzadera-tex
python -m venv .venv
# Activate your virtualenv, then:
pip install -e ".[dev]"
```

## Running the Test Suite

```bash
python -m unittest discover -s tests -v
```

If you have Tectonic or TeX Live installed, you can also verify end-to-end PDF compilation on the sample files in `examples/`:

```bash
lz-md2pdf examples/sample_engineering.md --tema hormigon --out examples/output/sample_engineering.pdf
lz-typ2tex examples/sample_notes.typ --tema hidraulica --compile --out examples/output/sample_notes.pdf
```

## Pull Request Guidelines

1. Keep transpilers and style helpers deterministic and dependency-light.
2. Add regression unit tests in `tests/` for every bug fix or new Typst/Markdown construct.
3. Preserve backward compatibility with `pdfLaTeX`, `XeLaTeX`, `LuaLaTeX`, and `Tectonic`.
4. Ensure all CI checks pass before requesting review.
