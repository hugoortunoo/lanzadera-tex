# -*- coding: utf-8 -*-
"""
md_to_latex.py — Deterministic Markdown-to-LaTeX/PDF publishing compiler.

Converts technical Markdown documents (headings, inline/display math, Unicode Greek
and math operators, tables with automatic xltabular pagination, blockquotes, lists,
and code blocks) to LaTeX and PDF using ``lanzadera_style.sty``.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import get_style_path

VALID_THEMES = {
    "hormigon", "geotecnia", "hidraulica", "puertos", "ambiental",
    "acero", "transporte", "urbanismo", "proyectos", "fisica",
    "humanidades", "ciruela", "neutro",
}


def detect_latex_engine() -> str:
    """Return the first available LaTeX engine, preferring tectonic, pdflatex, xelatex, lualatex."""
    for eng in ("tectonic", "pdflatex", "xelatex", "lualatex"):
        found = shutil.which(eng)
        if found:
            return found
    for candidate in (
        Path.home() / ".local" / "bin" / "tectonic.exe",
        Path.home() / ".local" / "bin" / "tectonic",
    ):
        if candidate.exists():
            return str(candidate)
    raise RuntimeError(
        "No LaTeX engine found (tectonic, pdflatex, xelatex, or lualatex). "
        "Install Tectonic or TeX Live/MiKTeX and ensure it is on PATH, or pass --tex-only."
    )


# Latin Modern lacks many Unicode Greek/operator glyphs in text mode: compose them in math mode.
SIGNOS = dict(zip(
    "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩ",
    (
        "alpha beta gamma delta varepsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma "
        "tau upsilon varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega"
    ).split(),
))
SIGNOS |= {
    "ϕ": "phi", "ϵ": "epsilon", "ϑ": "vartheta", "∆": "Delta",
    "≤": "leq", "≥": "geq", "≠": "neq", "≈": "approx", "≃": "simeq", "≅": "cong", "∼": "sim",
    "≡": "equiv", "≪": "ll", "≫": "gg", "→": "rightarrow", "←": "leftarrow", "↔": "leftrightarrow",
    "⇒": "Rightarrow", "⟹": "Rightarrow", "⇔": "Leftrightarrow", "↑": "uparrow", "↓": "downarrow",
    "∞": "infty", "∂": "partial", "∇": "nabla", "∑": "sum", "∏": "prod", "∫": "int",
    "√": "surd", "∈": "in", "∉": "notin", "∀": "forall", "∃": "exists", "∅": "emptyset",
    "∩": "cap", "∪": "cup", "⊂": "subset", "⊥": "perp", "∥": "parallel", "∝": "propto",
    "∠": "angle", "×": "times", "÷": "div", "±": "pm", "∓": "mp", "⋅": "cdot", "∙": "cdot",
    "′": "prime", "″": "prime\\prime", "✓": "checkmark", "✔": "checkmark", "□": "square", "ℓ": "ell",
}
SIGNOS = {k: rf"\ensuremath{{\{v}}}" for k, v in SIGNOS.items()} | {"−": r"\ensuremath{-}"}
SIGNOS |= {c: rf"\ensuremath{{_{{{n}}}}}" for c, n in zip("₀₁₂₃₄₅₆₇₈₉₊₋", "0123456789+-")}
SIGNOS |= {c: rf"\ensuremath{{^{{{n}}}}}" for c, n in zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ", "0123456789+-n")}


def escape_tex_text(s: str) -> str:
    """Escape plain text for LaTeX while preserving math/code spans and Unicode symbols."""
    return "".join(SIGNOS.get(c, c) for c in _escapar(s))


def _escapar(s: str) -> str:
    """Escape plain text while protecting inline math ($...$), display math ($$...$$), and code (`...`)."""
    aparte: list[str] = []

    def apartar(m: re.Match[str]) -> str:
        tok = m[0]
        if tok.startswith("`"):
            tok = tok[1:-1].replace("\\", r"\textbackslash{}")
            for ch, rep in [
                ("{", r"\{"), ("}", r"\}"), ("_", r"\_"), ("%", r"\%"),
                ("#", r"\#"), ("&", r"\&"), ("$", r"\$"), ("^", r"\^{}"), ("~", r"\~{}"),
            ]:
                tok = tok.replace(ch, rep)
            tok = r"\texttt{" + tok.replace(r"\textbackslash\{\}", r"\textbackslash{}") + "}"
        else:
            # Accented words inside math lose glyphs in Latin Modern unless wrapped in \text{...}.
            tok = re.sub(
                r"\\text(?:rm|bf|it)?\{[^{}]*\}|[A-Za-zÀ-ÿ]*[À-ÖØ-öø-ÿ][A-Za-zÀ-ÿ]*",
                lambda p: p[0] if p[0][0] == "\\" else rf"\text{{{p[0]}}}",
                tok,
            )
            # Spanish babel inserts thin space before %; redundant thin space causes compile errors.
            tok = re.sub(r"\\[,;:!]\s*(?=\\%)", "", tok)
        aparte.append(tok)
        return f"\x00{len(aparte) - 1}\x00"

    t = re.sub(r"\$\$[\s\S]*?\$\$|\$[^$\n]+?\$|`[^`\n]+?`", apartar, s)
    t = re.sub(r"\*\*(?!\s)((?:(?!\*\*)[^\n])+?)\*\*", r"@@BOLD@@\1@@ENDBOLD@@", t)
    t = re.sub(r"(?<!\*)\*(?!\s)([^\n*]+?)\*(?!\*)", r"@@ITAL@@\1@@ENDITAL@@", t)
    for ch, rep in [
        ("\\", "\x01"), ("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_"),
        ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"), ("\x01", r"\textbackslash{}"),
    ]:
        t = t.replace(ch, rep)
    t = t.replace("@@BOLD@@", r"\textbf{").replace("@@ENDBOLD@@", "}")
    t = t.replace("@@ITAL@@", r"\textit{").replace("@@ENDITAL@@", "}")
    return re.sub("\x00(\\d+)\x00", lambda m: aparte[int(m[1])], t)


def md_table_to_latex(lines: list[str]) -> str:
    """Convert a Markdown pipe table to ``tabularx`` or multi-page ``xltabular``."""
    rows = []
    for ln in lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        rows.append(cells)
    if len(rows) < 2:
        return ""
    header = rows[0]
    body = rows[2:] if all(re.fullmatch(r":?-+:?", c) for c in rows[1]) else rows[1:]
    ncols = len(header)
    primera = "l" if ncols > 1 and max(len(r[0]) for r in [header] + body) <= 28 else "X"
    colspec = "@{}" + primera + "X" * max(0, ncols - 1) + "@{}"

    ancho = max(12, 95 // ncols)
    larga = sum(max(1, max((-(-len(c) // ancho) for c in row), default=1)) for row in body) > 25
    if larga:
        inicio = [r"\begingroup\small", rf"\begin{{xltabular}}{{\linewidth}}{{{colspec}}}"]
        fin = [r"\bottomrule", r"\end{xltabular}", r"\endgroup"]
    else:
        inicio = [r"\begin{table}[H]", r"\centering", r"\small", rf"\begin{{tabularx}}{{\linewidth}}{{{colspec}}}"]
        fin = [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]

    out = inicio + [
        r"\toprule",
        r"\lzheadrow " + " & ".join(rf"\textbf{{{escape_tex_text(c)}}}" for c in header) + r" \\",
        r"\midrule",
    ] + ([r"\endhead"] if larga else [])
    for idx, row in enumerate(body):
        row = (row + [""] * ncols)[:ncols]
        prefix = r"\lzzebra " if idx % 2 == 1 else ""
        out.append(prefix + " & ".join(escape_tex_text(c) for c in row) + r" \\")
    out += fin
    return "\n".join(out)


def markdown_to_tex_body(md_text: str) -> str:
    """Convert a Markdown document body into LaTeX markup compatible with ``lanzadera_style``."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_itemize = False
    in_enum = False
    in_code = False

    def close_lists() -> None:
        nonlocal in_itemize, in_enum
        if in_itemize:
            out.append(r"\end{itemize}")
            in_itemize = False
        if in_enum:
            out.append(r"\end{enumerate}")
            in_enum = False

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if stripped.startswith("```"):
            close_lists()
            if not in_code:
                in_code = True
                out.append(r"\begin{verbatim}")
            else:
                in_code = False
                out.append(r"\end{verbatim}")
            i += 1
            continue
        if in_code:
            out.append(ln)
            i += 1
            continue

        if stripped.startswith("$$") and stripped.count("$$") == 1:
            fin = next((j for j in range(i + 1, len(lines)) if "$$" in lines[j]), None)
            if fin is not None:
                close_lists()
                out.append("\n".join(b for b in lines[i:fin + 1] if b.strip()))
                i = fin + 1
                continue

        if stripped.startswith("|") and stripped.endswith("|") and i + 1 < len(lines) and "|" in lines[i + 1]:
            close_lists()
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl.append(lines[i])
                i += 1
            out.append(md_table_to_latex(tbl))
            continue

        m_h = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if m_h:
            close_lists()
            lvl = len(m_h.group(1))
            raw_h = m_h.group(2).strip()
            title = escape_tex_text(raw_h)
            cmd = {1: "section", 2: "subsection", 3: "subsubsection"}[lvl]
            out.append(rf"\{cmd}{{{title}}}")
            if lvl == 1:
                short_h = re.sub(r"[`*$]", "", raw_h).strip()
                if len(short_h) > 36:
                    short_h = short_h[:33].rsplit(" ", 1)[0] + "..."
                out.append(rf"\sectionmark{{{escape_tex_text(short_h)}}}")
            i += 1
            continue

        if stripped.startswith(">"):
            close_lists()
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(r"\begin{lzcaja}")
            out.append(escape_tex_text(" ".join(q_lines)))
            out.append(r"\end{lzcaja}")
            continue

        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            close_lists()
            out.append(r"\par\smallskip\noindent\textcolor{gray}{\rule{\linewidth}{0.2pt}}\par\smallskip")
            i += 1
            continue

        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_ul:
            if in_enum:
                out.append(r"\end{enumerate}")
                in_enum = False
            if not in_itemize:
                out.append(r"\begin{itemize}")
                in_itemize = True
            out.append(r"  \item " + escape_tex_text(m_ul.group(1)))
            i += 1
            continue

        m_ol = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m_ol:
            if in_itemize:
                out.append(r"\end{itemize}")
                in_itemize = False
            if not in_enum:
                out.append(rf"\begin{{enumerate}}\setcounter{{enumi}}{{{int(m_ol.group(1)) - 1}}}")
                in_enum = True
            out.append(r"  \item " + escape_tex_text(m_ol.group(2)))
            i += 1
            continue

        if not stripped:
            close_lists()
            out.append("")
            i += 1
            continue

        close_lists()
        out.append(escape_tex_text(ln))
        i += 1

    close_lists()
    if in_code:
        out.append(r"\end{verbatim}")
    return "\n".join(out)


def build_markdown_tex(
    md_text: str,
    titulo: str,
    tema: str = "neutro",
    subtitulo: str = r"Technical document compiled with Lanzadera--Schuller 10\,pt",
    disciplina: str = r"Engineering \& Applied Sciences",
    autor: str = "",
    referencia: str = "Automated LaTeX Build",
    sin_portada: bool = False,
) -> str:
    """Wrap a Markdown document into a complete standalone ``.tex`` source string."""
    if tema not in VALID_THEMES:
        raise ValueError(f"Unknown theme '{tema}'. Valid options: {sorted(VALID_THEMES)}")

    body = markdown_to_tex_body(md_text)
    short_t = titulo if len(titulo) <= 42 else (titulo[:39].rsplit(" ", 1)[0] + "...")
    portada_block = "" if sin_portada else (
        "\\pagenumbering{roman}\n"
        f"\\hacerportada{{{escape_tex_text(titulo)}}}{{{subtitulo}}}{{{disciplina}}}{{{autor or '—'}}}{{{referencia}}}\n"
        f"\\setshorttitle{{{escape_tex_text(short_t)}}}\n"
        "\\tableofcontents\n\\newpage\n\\pagenumbering{arabic}\n"
    )

    return (
        "\\documentclass[10pt,a4paper]{article}\n"
        f"\\usepackage[tema={tema}]{{lanzadera_style}}\n\\usepackage{{xltabular,float}}\n\n"
        "\\begin{document}\n"
        f"{portada_block}\n"
        f"{body}\n"
        "\\end{document}\n"
    )


def compile_tex(tex_path: Path, out_pdf: Path, engine: str, asset_dir: Path | None = None) -> None:
    """Compile a ``.tex`` file with the selected LaTeX engine and copy the PDF to ``out_pdf``."""
    work_dir = tex_path.parent
    sty_src = get_style_path()
    sty_dst = work_dir / "lanzadera_style.sty"
    if not sty_dst.exists():
        shutil.copy2(sty_src, sty_dst)

    if asset_dir and asset_dir.exists() and asset_dir.resolve() != work_dir.resolve():
        for item in asset_dir.iterdir():
            dst = work_dir / item.name
            if dst.exists():
                continue
            if item.is_dir():
                shutil.copytree(item, dst)
            elif item.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg"}:
                shutil.copy2(item, dst)

    if Path(engine).stem.lower() == "tectonic":
        cmd = [engine, "-X", "compile", str(tex_path.name)]
        res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"Tectonic compilation failed:\n{res.stdout}\n{res.stderr}")
        perdidos = sorted(set(re.findall(r'could not represent character "([^"]+)"', res.stdout + res.stderr)))
        if perdidos:
            print(f"[WARN] Missing font glyphs omitted in PDF: {' '.join(perdidos)}", file=sys.stderr)
    else:
        for _ in range(2):
            cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", str(tex_path.name)]
            res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode != 0:
                raise RuntimeError(f"{engine} compilation failed:\n{res.stdout[-2000:]}\n{res.stderr}")

    built_pdf = work_dir / (tex_path.stem + ".pdf")
    if not built_pdf.exists():
        raise RuntimeError(f"Expected output PDF not found: {built_pdf}")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built_pdf, out_pdf)


def main() -> None:
    ap = argparse.ArgumentParser(description="Compile Markdown to LaTeX/PDF with lanzadera_style.")
    ap.add_argument("input_md", help="Input Markdown file path")
    ap.add_argument("--tema", default="neutro", choices=sorted(VALID_THEMES), help="Discipline color accent")
    ap.add_argument("--titulo", default=None, help="Cover page title")
    ap.add_argument("--subtitulo", default=r"Technical document compiled with Lanzadera--Schuller 10\,pt")
    ap.add_argument("--disciplina", default=r"Engineering \& Applied Sciences")
    ap.add_argument("--autor", default="")
    ap.add_argument("--referencia", default="Automated LaTeX Build")
    ap.add_argument("--sin-portada", action="store_true", help="Omit cover page and table of contents")
    ap.add_argument("--out", default=None, help="Output PDF (or .tex with --tex-only) path")
    ap.add_argument("--save-tex", default=None, help="Also save the generated .tex source to this path")
    ap.add_argument("--tex-only", action="store_true", help="Emit .tex without invoking a LaTeX engine")
    args = ap.parse_args()

    in_path = Path(args.input_md).resolve()
    if not in_path.exists():
        sys.exit(f"ERROR: File not found: {in_path}")

    md_text = in_path.read_text(encoding="utf-8")
    titulo = args.titulo or in_path.stem.replace("_", " ")
    tex_doc = build_markdown_tex(
        md_text=md_text,
        titulo=titulo,
        tema=args.tema,
        subtitulo=args.subtitulo,
        disciplina=args.disciplina,
        autor=args.autor,
        referencia=args.referencia,
        sin_portada=args.sin_portada,
    )

    if args.tex_only:
        out_tex = Path(args.out).resolve() if args.out else in_path.with_suffix(".tex")
        out_tex.parent.mkdir(parents=True, exist_ok=True)
        out_tex.write_text(tex_doc, encoding="utf-8")
        print(f"[OK] LaTeX written: {out_tex}")
        return

    out_pdf = Path(args.out).resolve() if args.out else in_path.with_suffix(".pdf")
    engine = detect_latex_engine()

    with tempfile.TemporaryDirectory(prefix="lz_md2pdf_") as tmp:
        tex_file = Path(tmp) / "documento.tex"
        tex_file.write_text(tex_doc, encoding="utf-8")
        if args.save_tex:
            save_path = Path(args.save_tex).resolve()
            save_path.parent.mkdir(parents=True, exist_ok=True)
            save_path.write_text(tex_doc, encoding="utf-8")
        compile_tex(tex_file, out_pdf, engine, asset_dir=in_path.parent)

    print(f"[OK] PDF compiled with {Path(engine).name}: {out_pdf}")


if __name__ == "__main__":
    main()
