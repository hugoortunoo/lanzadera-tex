# -*- coding: utf-8 -*-
"""
md_to_latex.py — Deterministic Markdown-to-LaTeX/PDF publishing compiler.

Supports YAML frontmatter, BibTeX citations ([@key] / [@k1; @k2]), optional
localized siunitx (si=true), headings (H1-H4), inline/display math, Unicode Greek
and math operators, hyperlinks, figure images with optional width hints,
GitHub-style engineering callout alerts (> [!NOTE], > [!WARNING], ...),
nested lists, automatic tabularx/xltabular pagination, live --watch rebuilds,
and bilingual (es/en) ``lanzadera_style.sty`` compilation via Tectonic / pdfLaTeX / XeLaTeX / LuaLaTeX.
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
from .watcher import watch_and_run

VALID_THEMES = {
    "hormigon", "geotecnia", "hidraulica", "puertos", "ambiental",
    "acero", "transporte", "urbanismo", "proyectos", "fisica",
    "humanidades", "ciruela", "neutro",
}

VALID_LANGS = {"es", "en"}

CALLOUT_LABELS: dict[str, dict[str, tuple[str, str]]] = {
    "es": {
        "NOTE": ("lzcaja", "Nota"),
        "TIP": ("lzcaja", "Recomendación"),
        "IMPORTANT": ("lzcaja", "Importante"),
        "WARNING": ("lzcajanegra", "Advertencia"),
        "CAUTION": ("lzcajanegra", "Precaución"),
    },
    "en": {
        "NOTE": ("lzcaja", "Note"),
        "TIP": ("lzcaja", "Tip"),
        "IMPORTANT": ("lzcaja", "Important"),
        "WARNING": ("lzcajanegra", "Warning"),
        "CAUTION": ("lzcajanegra", "Caution"),
    },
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


def parse_frontmatter(md_text: str) -> tuple[dict[str, str], str]:
    """Parse optional simple ``key: value`` YAML frontmatter delimited by ``---`` lines."""
    lines = md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, md_text
    end_idx = None
    for idx in range(1, min(len(lines), 60)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, md_text

    meta: dict[str, str] = {}
    for ln in lines[1:end_idx]:
        st = ln.strip()
        if not st or st.startswith("#") or ":" not in st:
            continue
        key, val = st.split(":", 1)
        key = key.strip().lower()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        meta[key] = val
    body = "\n".join(lines[end_idx + 1:]).lstrip("\n")
    return meta, body


def _escape_url(url: str) -> str:
    return url.replace("%", r"\%").replace("#", r"\#").replace("_", r"\_")


def escape_tex_text(s: str) -> str:
    """Escape plain text for LaTeX while preserving math, code, citations, links, and Unicode symbols."""
    return "".join(SIGNOS.get(c, c) for c in _escapar(s))


def _escapar(s: str) -> str:
    """Escape plain text while protecting math, inline code, BibTeX citations, and Markdown links."""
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

    # Protect Pandoc/Markdown citations [@key] or [@key1; @key2] before escaping underscores.
    def _save_cite(m: re.Match[str]) -> str:
        keys = re.findall(r"@([A-Za-z][A-Za-z0-9_:-]*)", m.group(1))
        if not keys:
            return m.group(0)
        aparte.append(r"\cite{" + ",".join(keys) + "}")
        return f"\x00{len(aparte) - 1}\x00"

    t = re.sub(r"\[(@[A-Za-z][A-Za-z0-9_:-]*(?:\s*[;,]\s*@[A-Za-z][A-Za-z0-9_:-]*)*)\]", _save_cite, t)

    # Protect Markdown hyperlinks [label](url) before escaping special characters.
    def _save_link(m: re.Match[str]) -> str:
        label_raw, url_raw = m.group(1), m.group(2).strip()
        label_tex = _escape_plain_segment(label_raw, aparte)
        url_tex = _escape_url(url_raw)
        aparte.append(rf"\href{{{url_tex}}}{{{label_tex}}}")
        return f"\x00{len(aparte) - 1}\x00"

    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", _save_link, t)
    t = _escape_plain_segment(t, aparte)
    return re.sub("\x00(\\d+)\x00", lambda m: aparte[int(m[1])], t)


def _escape_plain_segment(t: str, aparte: list[str]) -> str:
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


def _format_blockquote(q_lines: list[str], idioma: str = "es") -> str:
    """Render a blockquote or GitHub-style alert (> [!NOTE], > [!WARNING], ...)."""
    if not q_lines:
        return ""
    first = q_lines[0].strip()
    m_alert = re.match(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$", first, re.IGNORECASE)
    if m_alert:
        kind = m_alert.group(1).upper()
        custom_title = m_alert.group(2).strip()
        env, default_title = CALLOUT_LABELS.get(idioma, CALLOUT_LABELS["es"])[kind]
        title = escape_tex_text(custom_title or default_title)
        body_lines = q_lines[1:]
        body = escape_tex_text(" ".join(ln for ln in body_lines if ln))
        return f"\\begin{{{env}}}[{title}]\n{body}\n\\end{{{env}}}"
    return "\\begin{lzcaja}\n" + escape_tex_text(" ".join(q_lines)) + "\n\\end{lzcaja}"


def _format_image(caption_raw: str, img_path: str) -> str:
    """Convert ``![Caption](path)`` or ``![Caption|0.8](path)`` into a LaTeX figure."""
    width = "0.94"
    caption = caption_raw.strip()
    if "|" in caption:
        parts = caption.rsplit("|", 1)
        try:
            val = float(parts[1].strip())
            if 0.1 <= val <= 1.0:
                width = f"{val:g}"
                caption = parts[0].strip()
        except ValueError:
            pass
    cap_tex = escape_tex_text(caption) if caption else ""
    cap_line = f"  \\caption{{{cap_tex}}}\n" if cap_tex else ""
    return (
        "\\begin{figure}[htbp]\n"
        "  \\centering\n"
        f"  \\includegraphics[width={width}\\linewidth]{{{img_path.strip()}}}\n"
        f"{cap_line}"
        "\\end{figure}"
    )


def markdown_to_tex_body(md_text: str, idioma: str = "es") -> str:
    """Convert a Markdown document body into LaTeX markup compatible with ``lanzadera_style``."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    list_stack: list[tuple[int, str]] = []
    in_code = False

    def close_to(target_indent: int) -> None:
        while list_stack and list_stack[-1][0] >= target_indent:
            _, ltype = list_stack.pop()
            out.append(rf"\end{{{ltype}}}")

    def close_lists() -> None:
        while list_stack:
            _, ltype = list_stack.pop()
            out.append(rf"\end{{{ltype}}}")

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if stripped.startswith("```"):
            close_lists()
            if not in_code:
                in_code = True
                lang_tag = stripped[3:].strip()
                if lang_tag:
                    out.append(rf"\begin{{lzcode}}[{escape_tex_text(lang_tag)}]")
                    out.append(r"\begin{verbatim}")
                else:
                    out.append(r"\begin{lzcode}")
                    out.append(r"\begin{verbatim}")
            else:
                in_code = False
                out.append(r"\end{verbatim}")
                out.append(r"\end{lzcode}")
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

        m_img = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if m_img:
            close_lists()
            out.append(_format_image(m_img.group(1), m_img.group(2)))
            i += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|") and i + 1 < len(lines) and "|" in lines[i + 1]:
            close_lists()
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl.append(lines[i])
                i += 1
            out.append(md_table_to_latex(tbl))
            continue

        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            close_lists()
            lvl = len(m_h.group(1))
            raw_h = m_h.group(2).strip()
            title = escape_tex_text(raw_h)
            cmd = {1: "section", 2: "subsection", 3: "subsubsection", 4: "paragraph"}[lvl]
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
            out.append(_format_blockquote(q_lines, idioma=idioma))
            continue

        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            close_lists()
            out.append(r"\par\smallskip\noindent\textcolor{gray}{\rule{\linewidth}{0.2pt}}\par\smallskip")
            i += 1
            continue

        m_ul = re.match(r"^(\s*)[-*]\s+(.*)$", ln)
        m_ol = re.match(r"^(\s*)(\d+)\.\s+(.*)$", ln)
        if m_ul or m_ol:
            if m_ul:
                indent = len(m_ul.group(1).replace("\t", "  "))
                ltype = "itemize"
                content = escape_tex_text(m_ul.group(2))
                start_num = 1
            else:
                assert m_ol is not None
                indent = len(m_ol.group(1).replace("\t", "  "))
                ltype = "enumerate"
                start_num = int(m_ol.group(2))
                content = escape_tex_text(m_ol.group(3))

            if not list_stack or indent > list_stack[-1][0]:
                list_stack.append((indent, ltype))
                if ltype == "enumerate" and start_num != 1:
                    out.append(rf"\begin{{enumerate}}\setcounter{{enumi}}{{{start_num - 1}}}")
                else:
                    out.append(rf"\begin{{{ltype}}}")
            elif indent < list_stack[-1][0]:
                close_to(indent + 1)
                if not list_stack or list_stack[-1][1] != ltype:
                    if list_stack and list_stack[-1][0] == indent:
                        _, old_t = list_stack.pop()
                        out.append(rf"\end{{{old_t}}}")
                    list_stack.append((indent, ltype))
                    out.append(rf"\begin{{{ltype}}}")
            elif list_stack[-1][1] != ltype:
                _, old_t = list_stack.pop()
                out.append(rf"\end{{{old_t}}}")
                list_stack.append((indent, ltype))
                out.append(rf"\begin{{{ltype}}}")
            out.append(r"  \item " + content)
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
        out.append(r"\end{lzcode}")
    return "\n".join(out)


def build_markdown_tex(
    md_text: str,
    titulo: str | None = None,
    tema: str | None = None,
    subtitulo: str | None = None,
    disciplina: str | None = None,
    autor: str | None = None,
    referencia: str | None = None,
    idioma: str | None = None,
    sin_portada: bool | None = None,
    bibliography: str | None = None,
    bib_style: str | None = None,
    si: bool | None = None,
) -> str:
    """Wrap a Markdown document (with optional YAML frontmatter) into a complete ``.tex`` source."""
    meta, clean_md = parse_frontmatter(md_text)

    eff_tema = tema or meta.get("tema") or meta.get("theme") or "neutro"
    eff_idioma = (idioma or meta.get("idioma") or meta.get("lang") or "es").lower()
    if eff_tema not in VALID_THEMES:
        raise ValueError(f"Unknown theme '{eff_tema}'. Valid options: {sorted(VALID_THEMES)}")
    if eff_idioma not in VALID_LANGS:
        raise ValueError(f"Unknown language '{eff_idioma}'. Valid options: {sorted(VALID_LANGS)}")

    eff_titulo = titulo or meta.get("titulo") or meta.get("title") or "Technical Document"
    eff_sub = (
        subtitulo
        or meta.get("subtitulo")
        or meta.get("subtitle")
        or r"Technical document compiled with Lanzadera--Schuller 10\,pt"
    )
    eff_disc = (
        disciplina
        or meta.get("disciplina")
        or meta.get("discipline")
        or r"Engineering \& Applied Sciences"
    )
    eff_autor = autor if autor is not None else (meta.get("autor") or meta.get("author") or "")
    eff_ref = (
        referencia
        or meta.get("referencia")
        or meta.get("reference")
        or "Automated LaTeX Build"
    )
    if sin_portada is None:
        fm_cover = (meta.get("portada") or meta.get("cover") or "true").lower()
        eff_sin_portada = fm_cover in {"false", "0", "no"}
    else:
        eff_sin_portada = sin_portada

    if si is None:
        fm_si = (meta.get("si") or meta.get("siunitx") or "false").lower()
        eff_si = fm_si in {"true", "1", "yes"}
    else:
        eff_si = si

    eff_bib = bibliography or meta.get("bibliography") or meta.get("bib") or None
    eff_bib_style = bib_style or meta.get("bib_style") or meta.get("bibstyle") or "unsrt"

    def _safe_meta(val: str) -> str:
        return re.sub(r"(?<!\\)&", r"\\&", val)

    body = markdown_to_tex_body(clean_md, idioma=eff_idioma)
    short_t = eff_titulo if len(eff_titulo) <= 42 else (eff_titulo[:39].rsplit(" ", 1)[0] + "...")
    portada_block = "" if eff_sin_portada else (
        "\\pagenumbering{roman}\n"
        f"\\hacerportada{{{escape_tex_text(eff_titulo)}}}{{{_safe_meta(eff_sub)}}}{{{_safe_meta(eff_disc)}}}{{{_safe_meta(eff_autor or '—')}}}{{{_safe_meta(eff_ref)}}}\n"
        f"\\setshorttitle{{{escape_tex_text(short_t)}}}\n"
        "\\tableofcontents\n\\newpage\n\\pagenumbering{arabic}\n"
    )

    bib_block = ""
    if eff_bib:
        bib_stem = Path(eff_bib).stem
        bib_block = f"\n\\bibliographystyle{{{eff_bib_style}}}\n\\bibliography{{{bib_stem}}}\n"

    si_opt = ",si=true" if eff_si else ""
    return (
        "\\documentclass[10pt,a4paper]{article}\n"
        f"\\usepackage[tema={eff_tema},idioma={eff_idioma}{si_opt}]{{lanzadera_style}}\n"
        "\\usepackage{xltabular,float}\n\n"
        "\\begin{document}\n"
        f"{portada_block}\n"
        f"{body}\n"
        f"{bib_block}"
        "\\end{document}\n"
    )


def compile_tex(
    tex_path: Path,
    out_pdf: Path,
    engine: str,
    asset_dir: Path | None = None,
    bib_path: Path | None = None,
) -> None:
    """Compile a ``.tex`` file with the selected LaTeX engine (including BibTeX when present)."""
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
            if item.is_dir() and item.name not in {".git", "__pycache__", ".venv", "output"}:
                shutil.copytree(item, dst)
            elif item.is_file() and item.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg", ".bib"}:
                shutil.copy2(item, dst)

    if bib_path and bib_path.exists():
        dst_bib = work_dir / bib_path.name
        if not dst_bib.exists() or dst_bib.resolve() != bib_path.resolve():
            shutil.copy2(bib_path, dst_bib)

    if Path(engine).stem.lower() == "tectonic":
        cmd = [engine, "-X", "compile", str(tex_path.name)]
        res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"Tectonic compilation failed:\n{res.stdout}\n{res.stderr}")
        perdidos = sorted(set(re.findall(r'could not represent character "([^"]+)"', res.stdout + res.stderr)))
        if perdidos:
            print(f"[WARN] Missing font glyphs omitted in PDF: {' '.join(perdidos)}", file=sys.stderr)
    else:
        has_bib = bool(bib_path) or (r"\bibliography{" in tex_path.read_text(encoding="utf-8", errors="ignore"))
        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", str(tex_path.name)]
        res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"{engine} compilation failed:\n{res.stdout[-2000:]}\n{res.stderr}")
        if has_bib and shutil.which("bibtex"):
            subprocess.run(["bibtex", tex_path.stem], cwd=work_dir, capture_output=True, text=True)
        for _ in range(2 if has_bib else 1):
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
    ap.add_argument("--tema", default=None, choices=sorted(VALID_THEMES), help="Discipline color accent")
    ap.add_argument("--idioma", "--lang", dest="idioma", default=None, choices=sorted(VALID_LANGS), help="Document language (es|en)")
    ap.add_argument("--titulo", default=None, help="Cover page title (overrides frontmatter)")
    ap.add_argument("--subtitulo", default=None, help="Cover page subtitle")
    ap.add_argument("--disciplina", default=None, help="Cover page discipline label")
    ap.add_argument("--autor", default=None, help="Cover page author")
    ap.add_argument("--referencia", default=None, help="Cover page reference")
    ap.add_argument("--bib", default=None, help="BibTeX .bib file path (overrides frontmatter)")
    ap.add_argument("--bib-style", default=None, help="BibTeX style (default: unsrt)")
    ap.add_argument("--si", action="store_true", default=None, help="Enable localized siunitx package (si=true)")
    ap.add_argument("--sin-portada", action="store_true", default=None, help="Omit cover page and table of contents")
    ap.add_argument("--out", default=None, help="Output PDF (or .tex with --tex-only) path")
    ap.add_argument("--save-tex", default=None, help="Also save the generated .tex source to this path")
    ap.add_argument("--tex-only", action="store_true", help="Emit .tex without invoking a LaTeX engine")
    ap.add_argument("--watch", action="store_true", help="Rebuild automatically whenever input files change")
    args = ap.parse_args()

    in_path = Path(args.input_md).resolve()
    if not in_path.exists():
        sys.exit(f"ERROR: File not found: {in_path}")

    def _resolve_bib(meta: dict[str, str]) -> Path | None:
        raw_bib = args.bib or meta.get("bibliography") or meta.get("bib")
        if not raw_bib:
            return None
        p = Path(raw_bib)
        return p.resolve() if p.is_absolute() else (in_path.parent / p).resolve()

    def _build_once() -> None:
        md_text = in_path.read_text(encoding="utf-8")
        meta, _ = parse_frontmatter(md_text)
        bib_file = _resolve_bib(meta)
        fallback_title = meta.get("titulo") or meta.get("title") or in_path.stem.replace("_", " ")
        tex_doc = build_markdown_tex(
            md_text=md_text,
            titulo=args.titulo or fallback_title,
            tema=args.tema,
            subtitulo=args.subtitulo,
            disciplina=args.disciplina,
            autor=args.autor,
            referencia=args.referencia,
            idioma=args.idioma,
            sin_portada=args.sin_portada,
            bibliography=bib_file.name if bib_file else None,
            bib_style=args.bib_style,
            si=args.si,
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
            compile_tex(tex_file, out_pdf, engine, asset_dir=in_path.parent, bib_path=bib_file)
        print(f"[OK] PDF compiled with {Path(engine).name}: {out_pdf}")

    if args.watch:
        meta0, _ = parse_frontmatter(in_path.read_text(encoding="utf-8"))
        bib0 = _resolve_bib(meta0)
        watch_list = [in_path] + ([bib0] if bib0 else [])
        watch_and_run(watch_list, _build_once)
    else:
        _build_once()


if __name__ == "__main__":
    main()
