# -*- coding: utf-8 -*-
"""
typst_to_latex.py — Deterministic Typst-to-LaTeX transpiler for engineering documents.

Converts technical Typst chapters (math expressions, matrices, vectors, piecewise
``cases``, Greek symbols, fractions, sub/superscripts, tables with automatic
``longtable`` switching, figures, images, links, raw code blocks, callout macros,
headings, and nested lists) into bilingual ``lanzadera_style.sty`` LaTeX documents.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tempfile

from .md_to_latex import VALID_LANGS, VALID_THEMES, compile_tex, detect_latex_engine
from .watcher import watch_and_run

GREEK_AND_SYMS: dict[str, str] = {
    "alpha": r"\alpha", "beta": r"\beta", "gamma": r"\gamma", "delta": r"\delta",
    "epsilon": r"\epsilon", "varepsilon": r"\varepsilon", "zeta": r"\zeta",
    "eta": r"\eta", "theta": r"\theta", "vartheta": r"\vartheta", "iota": r"\iota",
    "kappa": r"\kappa", "lambda": r"\lambda", "mu": r"\mu", "nu": r"\nu",
    "xi": r"\xi", "pi": r"\pi", "rho": r"\rho", "sigma": r"\sigma",
    "tau": r"\tau", "upsilon": r"\upsilon", "phi": r"\phi", "varphi": r"\varphi",
    "chi": r"\chi", "psi": r"\psi", "omega": r"\omega",
    "Gamma": r"\Gamma", "Delta": r"\Delta", "Theta": r"\Theta",
    "Lambda": r"\Lambda", "Xi": r"\Xi", "Pi": r"\Pi", "Sigma": r"\Sigma",
    "Upsilon": r"\Upsilon", "Phi": r"\Phi", "Psi": r"\Psi", "Omega": r"\Omega",
    "approx": r"\approx", "equiv": r"\equiv", "prop": r"\propto", "sim": r"\sim",
    "tilde": r"\sim", "times": r"\times", "cdot": r"\cdot", "dot": r"\cdot",
    "circ": r"\circ", "infty": r"\infty", "infinity": r"\infty",
    "perp": r"\perp", "parallel": r"\parallel", "partial": r"\partial",
    "diff": r"\partial", "nabla": r"\nabla", "sum": r"\sum", "prod": r"\prod",
    "integral": r"\int", "in": r"\in", "subset": r"\subset", "forall": r"\forall",
    "exists": r"\exists", "quad": r"\quad", "qquad": r"\qquad",
    "pm": r"\pm", "mp": r"\mp", "angle": r"\angle", "ell": r"\ell", "arrow": r"\to",
    "sin": r"\sin", "cos": r"\cos", "tan": r"\tan", "cot": r"\cot",
    "sec": r"\sec", "csc": r"\csc", "arcsin": r"\arcsin", "arccos": r"\arccos",
    "arctan": r"\arctan", "sinh": r"\sinh", "cosh": r"\cosh", "tanh": r"\tanh",
    "ln": r"\ln", "log": r"\log", "exp": r"\exp", "min": r"\min", "max": r"\max",
    "lim": r"\lim", "sup": r"\sup", "inf": r"\inf", "det": r"\det", "deg": r"\deg",
    "Re": r"\mathrm{Re}", "St": r"\mathrm{St}", "Pe": r"\mathrm{Pe}",
    "Fr": r"\mathrm{Fr}", "Co": r"\mathrm{Co}", "CSD": r"\mathrm{CSD}",
    "CSV": r"\mathrm{CSV}", "Nu": r"\mathrm{Nu}", "Pr": r"\mathrm{Pr}",
}


def find_matching(s: str, pos: int, open_ch: str, close_ch: str) -> int:
    """Return the index of the balanced closing delimiter starting at ``pos``."""
    depth = 0
    brk_depth = 0
    in_str = False
    i = pos
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == '"':
            in_str = not in_str
            i += 1
            continue
        if not in_str:
            if open_ch == "(":
                if ch == "[":
                    brk_depth += 1
                elif ch == "]" and brk_depth > 0:
                    brk_depth -= 1
                elif brk_depth == 0:
                    if ch == open_ch:
                        depth += 1
                    elif ch == close_ch:
                        depth -= 1
                        if depth == 0:
                            return i
            else:
                if ch == open_ch:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        return i
        i += 1
    return n - 1


def split_top_level_args(s: str, sep: str = ",") -> list[str]:
    """Split an argument list by ``sep`` at top-level nesting depth."""
    args, buf = [], []
    d_par = d_brk = d_brc = 0
    in_str = False
    in_math = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            buf.append(ch)
            buf.append(s[i + 1])
            i += 2
            continue
        if ch == '"' and not in_math:
            in_str = not in_str
            buf.append(ch)
            i += 1
            continue
        if ch == "$" and not in_str:
            in_math = not in_math
            buf.append(ch)
            i += 1
            continue
        if not in_str and not in_math:
            if ch == "(":
                d_par += 1
            elif ch == ")":
                d_par -= 1
            elif ch == "[":
                d_brk += 1
            elif ch == "]":
                d_brk -= 1
            elif ch == "{":
                d_brc += 1
            elif ch == "}":
                d_brc -= 1
            elif ch == sep and d_par == 0 and d_brk == 0 and d_brc == 0:
                args.append("".join(buf).strip())
                buf = []
                i += 1
                continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        args.append(tail)
    return args


def strip_brackets(s: str) -> str:
    s = s.strip()
    if s.startswith("[") and s.endswith("]"):
        return s[1:-1]
    return s


def replace_func_call(s: str, fname: str, repl_fn) -> str:
    """Replace balanced ``fname(...)`` calls using ``repl_fn``."""
    out = []
    i = 0
    pat = re.compile(rf"(?<![A-Za-z\\]){re.escape(fname)}\(")
    while i < len(s):
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        p_open = m.end() - 1
        p_close = find_matching(s, p_open, "(", ")")
        inner = s[p_open + 1:p_close]
        out.append(repl_fn(inner))
        i = p_close + 1
    return "".join(out)


def _conv_mat(inner: str) -> str:
    """Convert Typst ``mat(a, b; c, d)`` (with optional ``delim: "["``) to LaTeX matrix."""
    env = "pmatrix"
    cleaned = inner.strip()
    m_delim = re.match(r'^delim\s*:\s*"([^"]+)"\s*,\s*', cleaned)
    if m_delim:
        d = m_delim.group(1)
        env = {"[": "bmatrix", "{": "Bmatrix", "|": "vmatrix", "(": "pmatrix"}.get(d, "pmatrix")
        cleaned = cleaned[m_delim.end():]
    rows_raw = split_top_level_args(cleaned, sep=";")
    latex_rows = []
    for row in rows_raw:
        cols = [typst_math_to_latex_inner(c) for c in split_top_level_args(row, sep=",")]
        latex_rows.append(" & ".join(cols))
    return rf"\begin{{{env}}} " + r" \\ ".join(latex_rows) + rf" \end{{{env}}}"


def _conv_vec(inner: str) -> str:
    """Convert Typst ``vec(a, b, c)`` to LaTeX column ``pmatrix``."""
    items = [typst_math_to_latex_inner(x) for x in split_top_level_args(inner, sep=",")]
    return r"\begin{pmatrix} " + r" \\ ".join(items) + r" \end{pmatrix}"


def _conv_cases(inner: str) -> str:
    """Convert Typst ``cases(a & cond1, b & cond2)`` to LaTeX ``cases``."""
    branches = [typst_math_to_latex_inner(b) for b in split_top_level_args(inner, sep=",")]
    return r"\begin{cases} " + r" \\ ".join(branches) + r" \end{cases}"


def typst_math_to_latex(expr: str) -> str:
    """Transpile a Typst math expression into valid ``amsmath`` LaTeX."""
    s = expr.strip()

    while "#res[" in s:
        idx = s.find("#res[")
        end = find_matching(s, idx + 4, "[", "]")
        inner = s[idx + 5:end]
        s = s[:idx] + r"\mathbf{" + inner + "}" + s[end + 1:]

    s = re.sub(r'(\d)\s*","\s*(\d)', r"\1{,}\2", s)
    s = s.replace('","', "{,}")

    text_tokens: list[str] = []

    def _save_str(m: re.Match[str]) -> str:
        val = m.group(1)
        val_esc = (
            val.replace("\\", r"\textbackslash{}")
            .replace("%", r"\%")
            .replace("&", r"\&")
            .replace("_", r"\_")
            .replace("#", r"\#")
        )
        tok = f"@@MSTR{len(text_tokens)}@@"
        if " " in val or any(ord(c) > 127 for c in val):
            text_tokens.append(r"\text{" + val_esc + "}")
        else:
            text_tokens.append(r"\mathrm{" + val_esc + "}")
        return tok

    # Preserve delim:"[" before converting string literals to \text{...}
    s = re.sub(r'delim\s*:\s*"([^"]+)"', lambda m: f"@@DELIM{m.group(1)}@@", s)
    s = re.sub(r'"([^"]*)"', _save_str, s)
    s = re.sub(r"@@DELIM([^@]+)@@", lambda m: f'delim: "{m.group(1)}"', s)

    for k, v in [
        ("arrow.r.double", r"\Rightarrow "),
        ("arrow.l.r.double", r"\Leftrightarrow "),
        ("arrow.l.r", r"\leftrightarrow "),
        ("arrow.r", r"\to "),
        ("arrow.l", r"\leftarrow "),
        ("arrow.t", r"\uparrow "),
        ("arrow.b", r"\downarrow "),
        ("plus.minus", r"\pm "),
        ("minus.plus", r"\mp "),
        ("dot.op", r"\cdot "),
        ("eq.not", r"\ne "),
        ("lt.eq", r"\le "),
        ("gt.eq", r"\ge "),
        ("tilde.op", r"\sim "),
        ("integral.cont", r"\oint "),
    ]:
        s = s.replace(k, v)

    for _ in range(4):
        s = replace_func_call(s, "mat", _conv_mat)
        s = replace_func_call(s, "vec", _conv_vec)
        s = replace_func_call(s, "cases", _conv_cases)
        s = replace_func_call(s, "frac", _conv_frac)
        s = replace_func_call(s, "sqrt", lambda inner: r"\sqrt{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "cancel", lambda inner: r"\cancel{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "floor", lambda inner: r"\lfloor " + typst_math_to_latex_inner(inner) + r" \rfloor")
        s = replace_func_call(s, "ceil", lambda inner: r"\lceil " + typst_math_to_latex_inner(inner) + r" \rceil")
        s = replace_func_call(s, "arrow", lambda inner: r"\vec{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "hat", lambda inner: r"\hat{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "bar", lambda inner: r"\bar{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "overline", lambda inner: r"\overline{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "bold", lambda inner: r"\mathbf{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "upright", lambda inner: r"\mathrm{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "cal", lambda inner: r"\mathcal{" + typst_math_to_latex_inner(inner) + "}")
        s = replace_func_call(s, "abs", lambda inner: r"\left|" + typst_math_to_latex_inner(inner) + r"\right|")
        s = replace_func_call(s, "norm", lambda inner: r"\left\|" + typst_math_to_latex_inner(inner) + r"\right\|")
        s = replace_func_call(s, "underbrace", _conv_underbrace)
        s = replace_func_call(s, "overbrace", lambda inner: _conv_underbrace(inner, over=True))

    s = s.replace(r"\e<<", r"\ell ").replace("e<<", r"\ell ")
    s = _convert_paren_fractions(s)
    s = _convert_sub_sup_parens(s)
    s = typst_math_to_latex_inner(s)

    for idx, val in enumerate(text_tokens):
        s = s.replace(f"@@MSTR{idx}@@", val)

    s = re.sub(r"([_^])(\\[A-Za-z]+)(?![A-Za-z{])", r"\1{\2}", s)
    s = re.sub(r" {2,}", " ", s).strip()
    return s


def _conv_frac(inner: str) -> str:
    parts = split_top_level_args(inner)
    if len(parts) == 2:
        return r"\frac{" + typst_math_to_latex_inner(parts[0]) + "}{" + typst_math_to_latex_inner(parts[1]) + "}"
    return r"\frac{" + typst_math_to_latex_inner(inner) + "}{}"


def _conv_underbrace(inner: str, over: bool = False) -> str:
    cmd = r"\overbrace" if over else r"\underbrace"
    sup = "^" if over else "_"
    parts = split_top_level_args(inner)
    if len(parts) < 2 and ";" in inner:
        parts = [p.strip() for p in inner.split(";", 1)]
    if len(parts) == 2:
        return f"{cmd}{{{typst_math_to_latex_inner(parts[0])}}}{sup}{{{typst_math_to_latex_inner(parts[1])}}}"
    return f"{cmd}{{{typst_math_to_latex_inner(inner)}}}"


def _convert_paren_fractions(s: str) -> str:
    """Convert ``(...)/(...)`` expressions into ``\\frac{...}{...}`` safely."""
    for _ in range(12):
        idx = s.find(")/(")
        if idx == -1:
            break
        depth = 0
        start = -1
        for k in range(idx, -1, -1):
            if s[k] == ")":
                depth += 1
            elif s[k] == "(":
                depth -= 1
                if depth == 0:
                    start = k
                    break
        if start == -1:
            break
        if start > 0 and (s[start - 1].isalpha() or s[start - 1] in "_^"):
            s = s[:idx] + ")@@SL@@(" + s[idx + 3:]
            continue
        end = find_matching(s, idx + 2, "(", ")")
        num = s[start + 1:idx]
        den = s[idx + 3:end]
        s = s[:start] + r"\frac{" + num + "}{" + den + "}" + s[end + 1:]
    return s.replace(")@@SL@@(", ")/(")


def _convert_sub_sup_parens(s: str) -> str:
    """Convert ``_(...)`` to ``_{...}`` and ``^(...)`` to ``^{...}`` respecting nesting."""
    for _ in range(10):
        m = re.search(r"([_^])\(", s)
        if not m:
            break
        op = m.group(1)
        p_open = m.end() - 1
        p_close = find_matching(s, p_open, "(", ")")
        inner = s[p_open + 1:p_close]
        s = s[:m.start()] + op + "{" + inner + "}" + s[p_close + 1:]
    return s


def typst_math_to_latex_inner(s: str) -> str:
    s = s.replace(r"\/", "/")
    s = s.replace(r"\|", r"\|")
    s = s.replace(">=", r"\ge ")
    s = s.replace("<=", r"\le ")
    s = s.replace("!=", r"\ne ")
    s = s.replace("->", r"\to ")
    s = s.replace("=>", r"\Rightarrow ")
    s = s.replace("<=>", r"\Leftrightarrow ")
    s = s.replace("...", r"\dots ")
    s = s.replace("‰", r"\text{‰}")
    s = s.replace("°", r"^\circ ")
    s = s.replace("·", r"\cdot ")
    s = s.replace("×", r"\times ")
    s = s.replace("±", r"\pm ")
    s = s.replace("≥", r"\ge ")
    s = s.replace("≤", r"\le ")
    s = s.replace("≠", r"\ne ")
    s = s.replace("≈", r"\approx ")
    s = s.replace("∞", r"\infty ")
    s = s.replace("−", "-")
    s = re.sub(r"(?<!\\)%", r"\%", s)

    def _repl_word(m: re.Match[str]) -> str:
        w = m.group(0)
        return GREEK_AND_SYMS.get(w, w)

    s = re.sub(r"(?<![\\A-Za-z@])[A-Za-z]+(?![A-Za-z@])", _repl_word, s)
    s = re.sub(r"([A-Za-z])'(_\{[^}]+\}|_[A-Za-z0-9])\^", r"{\1'\2}^", s)
    s = re.sub(r"([A-Za-z])'\^", r"{\1'}^", s)
    s = s.replace(r"\e<<", r"\ell ").replace("e<<", r"\ell ")
    return s


def escape_plain_text(s: str) -> str:
    """Escape plain-text LaTeX special characters and common Unicode math symbols."""
    s = s.replace(r"\/", "/")
    s = s.replace(r"\|", "|")
    s = s.replace(r"\#", "#")
    s = s.replace("\\", r"\textbackslash{}")
    s = s.replace("&", r"\&")
    s = s.replace("%", r"\%")
    s = s.replace("#", r"\#")
    s = s.replace("_", r"\_")
    s = s.replace("{", r"\{")
    s = s.replace("}", r"\}")
    s = s.replace("~", r"\textasciitilde{}")
    s = s.replace("^", r"\textasciicircum{}")
    s = s.replace("·", r"$\cdot$")
    s = s.replace("→", r"$\to$")
    s = s.replace("⇒", r"$\Rightarrow$")
    s = s.replace("≥", r"$\ge$")
    s = s.replace("≤", r"$\le$")
    s = s.replace("≠", r"$\ne$")
    s = s.replace("≈", r"$\approx$")
    s = s.replace("±", r"$\pm$")
    s = s.replace("×", r"$\times$")
    s = s.replace("°", r"$^\circ$")
    return s


def convert_inline(text: str, in_table: bool = False) -> str:
    """Convert Typst inline markup (*bold*, _italic_, $math$, #link, #res[...]) to LaTeX."""
    math_tokens: list[str] = []
    out_raw: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        pos = text.find("$", i)
        if pos == -1:
            out_raw.append(text[i:])
            break
        if pos > i:
            out_raw.append(text[i:pos])
        end = text.find("$", pos + 1)
        if end == -1:
            out_raw.append(text[pos:])
            break
        ltx = typst_math_to_latex(text[pos + 1:end])
        tok = f"@@MBLK{len(math_tokens)}@@"
        math_tokens.append("$" + ltx + "$")
        out_raw.append(tok)
        i = end + 1
    c = "".join(out_raw)

    # Convert Typst #link("url")[label]
    link_tokens: list[str] = []

    def _save_typ_link(m: re.Match[str]) -> str:
        url = m.group(1).replace("%", r"\%").replace("#", r"\#").replace("_", r"\_")
        lbl = escape_plain_text(m.group(2))
        tok = f"@@LNK{len(link_tokens)}@@"
        link_tokens.append(rf"\href{{{url}}}{{{lbl}}}")
        return tok

    c = re.sub(r'#link\(\s*"([^"]+)"\s*\)\[([^\]]+)\]', _save_typ_link, c)

    # Convert Typst citations @key (avoiding email addresses and internal @@TOK@@ markers)
    cite_tokens: list[str] = []

    def _save_typ_cite(m: re.Match[str]) -> str:
        key = m.group(1)
        tok = f"@@CITE{len(cite_tokens)}@@"
        cite_tokens.append(rf"\cite{{{key}}}")
        return tok

    c = re.sub(r"(?<![A-Za-z0-9_.%+-@])@([A-Za-z][A-Za-z0-9_:-]*)(?!@)", _save_typ_cite, c)

    while "#res[" in c:
        idx = c.find("#res[")
        end = find_matching(c, idx + 4, "[", "]")
        inner = c[idx + 5:end]
        c = c[:idx] + "@@RESB@@" + inner + "@@RESE@@" + c[end + 1:]

    c = re.sub(r"[ \t]+\\\s*(?=\n|$)", "@@NL@@", c)
    c = re.sub(r"[ \t]+\\[ \t]+", "@@NL@@", c)

    c = re.sub(r"\*([^*\n]+?)\*", r"@@B@@\1@@EB@@", c)
    c = re.sub(r"(?<![A-Za-z0-9@])_([^_\n]+?)_(?![A-Za-z0-9@])", r"@@I@@\1@@EI@@", c)

    c = escape_plain_text(c)

    c = c.replace("@@B@@", r"\textbf{").replace("@@EB@@", "}")
    c = c.replace("@@I@@", r"\textit{").replace("@@EI@@", "}")
    c = c.replace("@@RESB@@", r"\textbf{").replace("@@RESE@@", "}")
    nl_rep = r"\newline " if in_table else r"\\ "
    c = c.replace("@@NL@@", nl_rep)
    for idx, m_ltx in enumerate(math_tokens):
        c = c.replace(f"@@MBLK{idx}@@", m_ltx)
    for idx, lnk_ltx in enumerate(link_tokens):
        c = c.replace(f"@@LNK{idx}@@", lnk_ltx)
    for idx, cite_ltx in enumerate(cite_tokens):
        c = c.replace(f"@@CITE{idx}@@", cite_ltx)
    return c


def convert_blocks_in_text(body: str, figs_prefix: str = "figs/") -> str:
    """Convert a Typst document body into LaTeX blocks."""
    return _parse_stream(body, figs_prefix)


def _texorpdf_heading(title_typ: str) -> str:
    ltx = convert_inline(title_typ.strip())
    if "$" in ltx:
        plain = re.sub(r"\$[^$]*\$", lambda m: re.sub(r"\\[a-zA-Z]+|[{}$^_]", "", m.group(0)), ltx)
        plain = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", plain)
        plain = re.sub(r"\s+", " ", plain).strip()
        return rf"\texorpdfstring{{{ltx}}}{{{plain}}}"
    return ltx


def _short_mark(title_typ: str) -> str:
    plain = re.sub(r"\$[^$]*\$", "", title_typ)
    plain = plain.replace("*", "").replace("_", "").strip()
    plain = re.sub(r"\s+", " ", plain)
    if len(plain) > 42:
        plain = plain[:39].rsplit(" ", 1)[0] + "..."
    return escape_plain_text(plain)


def _convert_tabla_call(args_str: str) -> str:
    args = split_top_level_args(args_str)
    pos_args = [a for a in args if not re.match(r"^[a-zA-Z_-]+\s*:", a)]
    if len(pos_args) < 3:
        return ""
    titulo = convert_inline(strip_brackets(pos_args[0]))
    cols_raw = pos_args[1].strip()
    if cols_raw.startswith("(") and cols_raw.endswith(")"):
        col_specs = split_top_level_args(cols_raw[1:-1])
    else:
        col_specs = ["1fr", "1fr", "1fr"]
    ncols = len(col_specs)
    weights = []
    for cs in col_specs:
        m = re.search(r"([\d.]+)\s*fr", cs)
        weights.append(float(m.group(1)) if m else 1.0)
    tot_w = sum(weights)
    avail_cm = 16.0 - 0.35 * (ncols - 1)
    p_cols = [rf">{{\raggedright\arraybackslash}}p{{{avail_cm * w / tot_w:.2f}cm}}" for w in weights]
    col_def = "@{}" + "".join(p_cols) + "@{}"

    cells = pos_args[2:]
    rows = []
    idx = 0
    while idx < len(cells):
        c = cells[idx].strip()
        if c.startswith("#grupo("):
            inner = c[len("#grupo("):-1]
            g_args = split_top_level_args(inner)
            span = int(g_args[0]) if g_args else ncols
            g_txt = convert_inline(strip_brackets(g_args[1]), in_table=True) if len(g_args) > 1 else ""
            rows.append(("grupo", span, g_txt))
            idx += 1
        else:
            row_cells = []
            for _ in range(ncols):
                if idx < len(cells):
                    row_cells.append(convert_inline(strip_brackets(cells[idx]), in_table=True))
                    idx += 1
                else:
                    row_cells.append("")
            rows.append(("row", row_cells))

    if not rows:
        return ""

    header_row = rows[0][1] if rows[0][0] == "row" else [""] * ncols
    body_rows = rows[1:]
    total_chars = sum(len(" ".join(r[1])) if r[0] == "row" else len(r[2]) for r in body_rows)
    use_longtable = len(body_rows) >= 5 or total_chars > 1400

    hdr_line = r"\lzheadrow " + " & ".join(rf"\textbf{{{h}}}" for h in header_row) + r" \\"

    lines = []
    if use_longtable:
        lines += [
            r"{\small",
            rf"\begin{{longtable}}{{{col_def}}}",
            rf"\caption{{{titulo}}} \\",
            r"\toprule",
            hdr_line,
            r"\midrule",
            r"\endfirsthead",
            rf"\multicolumn{{{ncols}}}{{@{{}}l}}{{\footnotesize\itshape (Continuación de la tabla anterior)}} \\",
            r"\toprule",
            hdr_line,
            r"\midrule",
            r"\endhead",
            r"\bottomrule",
            r"\endfoot",
            r"\bottomrule",
            r"\endlastfoot",
        ]
    else:
        lines += [
            r"\begin{table}[htbp]",
            r"\centering",
            rf"\caption{{{titulo}}}",
            r"\small",
            rf"\begin{{tabular}}{{{col_def}}}",
            r"\toprule",
            hdr_line,
            r"\midrule",
        ]

    data_idx = 0
    for r_i, r in enumerate(body_rows):
        if r[0] == "grupo":
            span, gtxt = r[1], r[2]
            lines.append(rf"\lzheadrow \multicolumn{{{span}}}{{@{{}}l}}{{\textbf{{{gtxt}}}}} \\")
            lines.append(r"\lzmid")
            continue
        rcells = r[1]
        prefix = r"\lzzebra " if data_idx % 2 == 1 else ""
        lines.append(prefix + " & ".join(rcells) + r" \\")
        if r_i < len(body_rows) - 1:
            lines.append(r"\lzmid")
        data_idx += 1

    if use_longtable:
        lines += [r"\end{longtable}", r"}"]
    else:
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines)


def _convert_fig_call(args_str: str, figs_prefix: str) -> str:
    args = split_top_level_args(args_str)
    pos_args = [a for a in args if not re.match(r"^[a-zA-Z_-]+\s*:", a)]
    if len(pos_args) < 2:
        return ""
    raw_path = pos_args[0].strip().strip('"').strip("'")
    stem = pathlib.Path(raw_path).stem
    pdf_rel = f"{figs_prefix}{stem}.pdf"
    caption = convert_inline(strip_brackets(pos_args[1]))
    return (
        "\\begin{figure}[htbp]\n"
        "  \\centering\n"
        f"  \\includegraphics[width=\\linewidth]{{{pdf_rel}}}\n"
        f"  \\caption{{{caption}}}\n"
        "\\end{figure}"
    )


def _convert_image_call(args_str: str) -> str:
    args = split_top_level_args(args_str)
    if not args:
        return ""
    raw_path = args[0].strip().strip('"').strip("'")
    width = "0.90"
    for a in args[1:]:
        m_w = re.match(r"width\s*:\s*([\d.]+)\s*%", a.strip())
        if m_w:
            width = f"{float(m_w.group(1)) / 100.0:.2f}"
    return (
        "\\begin{center}\n"
        f"  \\includegraphics[width={width}\\linewidth]{{{raw_path}}}\n"
        "\\end{center}"
    )


def _parse_stream(src: str, figs_prefix: str = "figs/") -> str:
    cleaned_lines = []
    for ln in src.splitlines():
        st = ln.strip()
        if st.startswith("#import ") or st.startswith("//"):
            continue
        cleaned_lines.append(ln)
    text = "\n".join(cleaned_lines)

    out_chunks: list[str] = []
    i = 0
    n = len(text)
    buf: list[str] = []

    def flush_buf() -> None:
        if buf:
            raw = "".join(buf)
            buf.clear()
            out_chunks.append(_convert_prose_and_lists(raw))

    box_defaults = {
        "esencial": ("lzcaja", "Ideas físicas esenciales y generalización"),
        "clave": ("lzcaja", "Clave técnica"),
        "cajaexamen": ("lzcaja", "Nota de examen"),
        "errores": ("lzcajanegra", "Errores frecuentes"),
        "planteamiento": ("lzcaja", "Planteamiento físico y estrategia"),
    }

    while i < n:
        if text[i] == "#" and (i == 0 or text[i - 1] in "\n\r \t"):
            m = re.match(r"#([a-zA-Z_][a-zA-Z0-9_-]*)", text[i:])
            if m:
                name = m.group(1)
                j = i + len(m.group(0))

                if name == "diap" and j < n and text[j] == "[":
                    flush_buf()
                    end = find_matching(text, j, "[", "]")
                    out_chunks.append(r"\lzdiap{" + convert_inline(text[j + 1:end]) + "}")
                    i = end + 1
                    continue

                if name == "fig" and j < n and text[j] == "(":
                    flush_buf()
                    end = find_matching(text, j, "(", ")")
                    out_chunks.append(_convert_fig_call(text[j + 1:end], figs_prefix))
                    i = end + 1
                    continue

                if name == "image" and j < n and text[j] == "(":
                    flush_buf()
                    end = find_matching(text, j, "(", ")")
                    out_chunks.append(_convert_image_call(text[j + 1:end]))
                    i = end + 1
                    continue

                if name == "tabla" and j < n and text[j] == "(":
                    flush_buf()
                    end = find_matching(text, j, "(", ")")
                    out_chunks.append(_convert_tabla_call(text[j + 1:end]))
                    i = end + 1
                    continue

                if name == "pregunta" and j < n and text[j] == "(":
                    flush_buf()
                    end = find_matching(text, j, "(", ")")
                    pargs = split_top_level_args(text[j + 1:end])
                    num = pargs[0] if len(pargs) > 0 else ""
                    q = convert_inline(strip_brackets(pargs[1])) if len(pargs) > 1 else ""
                    r = convert_inline(strip_brackets(pargs[2])) if len(pargs) > 2 else ""
                    out_chunks.append(
                        f"\\begin{{lzcajanegra}}[Cuestión P{num}]\n"
                        f"{q}\\par\\vspace{{3pt}}\n"
                        f"\\textbf{{Respuesta.}} {r}\n"
                        f"\\end{{lzcajanegra}}"
                    )
                    i = end + 1
                    continue

                if name in ("receta", "nota") and j < n and text[j] == "(":
                    flush_buf()
                    p_end = find_matching(text, j, "(", ")")
                    t_raw = strip_brackets(text[j + 1:p_end])
                    k = p_end + 1
                    while k < n and text[k] in " \t":
                        k += 1
                    if k < n and text[k] == "[":
                        b_end = find_matching(text, k, "[", "]")
                        body_inner = text[k + 1:b_end]
                        prefix = "Método general · " if name == "receta" else ""
                        title_ltx = convert_inline(prefix + t_raw)
                        out_chunks.append(
                            f"\\begin{{lzcaja}}[{title_ltx}]\n"
                            f"{_parse_stream(body_inner, figs_prefix)}\n"
                            f"\\end{{lzcaja}}"
                        )
                        i = b_end + 1
                        continue

                if name in box_defaults:
                    env_name, def_title = box_defaults[name]
                    k = j
                    custom_title = def_title
                    if k < n and text[k] == "(":
                        p_end = find_matching(text, k, "(", ")")
                        kw = text[k + 1:p_end]
                        mt = re.search(r"titulo\s*:\s*\[(.*)\]", kw, re.S)
                        if mt:
                            custom_title = mt.group(1)
                        k = p_end + 1
                    while k < n and text[k] in " \t":
                        k += 1
                    if k < n and text[k] == "[":
                        flush_buf()
                        b_end = find_matching(text, k, "[", "]")
                        body_inner = text[k + 1:b_end]
                        title_ltx = convert_inline(custom_title)
                        out_chunks.append(
                            f"\\begin{{{env_name}}}[{title_ltx}]\n"
                            f"{_parse_stream(body_inner, figs_prefix)}\n"
                            f"\\end{{{env_name}}}"
                        )
                        i = b_end + 1
                        continue

        buf.append(text[i])
        i += 1

    flush_buf()
    return "\n\n".join(c for c in out_chunks if c.strip())


def _convert_prose_and_lists(raw: str) -> str:
    lines = raw.splitlines()
    out: list[str] = []
    stack: list[tuple[int, str]] = []
    in_code = False

    def close_to(target_indent: int) -> None:
        while stack and stack[-1][0] >= target_indent:
            _, ltype = stack.pop()
            out.append(rf"\end{{{ltype}}}")

    def close_all() -> None:
        while stack:
            _, ltype = stack.pop()
            out.append(rf"\end{{{ltype}}}")

    for ln in lines:
        stripped = ln.strip()

        if stripped.startswith("```"):
            close_all()
            if not in_code:
                in_code = True
                lang = stripped[3:].strip()
                out.append(rf"\begin{{lzcode}}[{escape_plain_text(lang)}]" if lang else r"\begin{lzcode}")
                out.append(r"\begin{verbatim}")
            else:
                in_code = False
                out.append(r"\end{verbatim}")
                out.append(r"\end{lzcode}")
            continue
        if in_code:
            out.append(ln)
            continue

        if not stripped:
            if not stack:
                out.append("")
            continue

        mh = re.match(r"^(={1,3})\s+(.*)$", stripped)
        if mh:
            close_all()
            lvl = len(mh.group(1))
            t_raw = mh.group(2).strip()
            t_ltx = _texorpdf_heading(t_raw)
            if lvl == 1:
                out.append(rf"\section{{{t_ltx}}}")
                out.append(rf"\sectionmark{{{_short_mark(t_raw)}}}")
            elif lvl == 2:
                out.append(r"\needspace{4\baselineskip}")
                out.append(rf"\subsection{{{t_ltx}}}")
            else:
                out.append(r"\needspace{3\baselineskip}")
                out.append(rf"\subsubsection{{{t_ltx}}}")
            continue

        if stripped.startswith("$ ") and stripped.endswith(" $") and stripped.count("$") == 2:
            ltx = typst_math_to_latex(stripped[2:-2])
            out.append("\\[\n  " + ltx + "\n\\]")
            continue

        m_ul = re.match(r"^(\s*)-\s+(.*)$", ln)
        m_ol = re.match(r"^(\s*)\d+\.\s+(.*)$", ln)
        if m_ul or m_ol:
            m = m_ul or m_ol
            indent = len(m.group(1).replace("\t", "  "))
            ltype = "itemize" if m_ul else "enumerate"
            content = convert_inline(m.group(2))
            if not stack or indent > stack[-1][0]:
                stack.append((indent, ltype))
                out.append(rf"\begin{{{ltype}}}")
            elif indent < stack[-1][0]:
                close_to(indent + 1)
                if not stack or stack[-1][1] != ltype:
                    if stack and stack[-1][0] == indent:
                        _, old_t = stack.pop()
                        out.append(rf"\end{{{old_t}}}")
                    stack.append((indent, ltype))
                    out.append(rf"\begin{{{ltype}}}")
            elif stack[-1][1] != ltype:
                _, old_t = stack.pop()
                out.append(rf"\end{{{old_t}}}")
                stack.append((indent, ltype))
                out.append(rf"\begin{{{ltype}}}")
            out.append(r"  \item " + content)
            continue

        if stack and (ln.startswith("  ") or ln.startswith("\t")):
            out.append("  " + convert_inline(stripped))
            continue

        close_all()
        out.append(convert_inline(stripped))

    close_all()
    if in_code:
        out.append(r"\end{verbatim}")
        out.append(r"\end{lzcode}")
    return "\n".join(out)


def build_document_tex(
    tema: str,
    titulo: str,
    subtitulo: str,
    disciplina: str,
    referencia: str,
    short_title: str,
    chapter_typ_paths: list[pathlib.Path],
    autor: str = "",
    idioma: str = "es",
    figs_prefix: str = "figs/",
    emblema: str | None = None,
    mostrar_indices: bool = True,
    bibliography: str | None = None,
    bib_style: str = "unsrt",
    si: bool = False,
) -> str:
    """Assemble one or more ``.typ`` chapter files into a complete standalone ``.tex`` document."""
    if tema not in VALID_THEMES:
        raise ValueError(f"Unknown theme '{tema}'. Valid options: {sorted(VALID_THEMES)}")
    if idioma not in VALID_LANGS:
        raise ValueError(f"Unknown language '{idioma}'. Valid options: {sorted(VALID_LANGS)}")

    bodies = []
    for cp in chapter_typ_paths:
        src = cp.read_text(encoding="utf-8")
        bodies.append(_parse_stream(src, figs_prefix=figs_prefix))

    emblema_line = f"\\setemblema{{{emblema}}}\n" if emblema else ""
    has_figs = any(r"\begin{figure}" in b for b in bodies)
    has_tabs = any((r"\begin{table}" in b or r"\begin{longtable}" in b) for b in bodies)

    toc_lines = ["\\tableofcontents"]
    if has_figs:
        toc_lines.append("\\vspace{0.6em}\n\\listoffigures")
    if has_tabs:
        toc_lines.append("\\vspace{0.6em}\n\\listoftables")
    toc_block = (
        "\\pagenumbering{roman}\n"
        f"\\hacerportada\n  {{{titulo}}}\n  {{{subtitulo}}}\n  {{{disciplina}}}\n"
        f"  {{{autor or '—'}}}\n  {{{referencia}}}\n\n"
        f"\\setshorttitle{{{short_title}}}\n\n"
        + ("\n".join(toc_lines) + "\n\\newpage\n\\pagenumbering{arabic}\n" if mostrar_indices else "\\pagenumbering{arabic}\n")
    )

    bib_block = ""
    if bibliography:
        bib_stem = pathlib.Path(bibliography).stem
        bib_block = f"\n\\bibliographystyle{{{bib_style}}}\n\\bibliography{{{bib_stem}}}\n"

    si_opt = ",si=true" if si else ""
    return (
        "\\documentclass[10pt,a4paper]{article}\n"
        f"\\usepackage[tema={tema},idioma={idioma}{si_opt}]{{lanzadera_style}}\n\n"
        f"{emblema_line}"
        "\\begin{document}\n"
        f"{toc_block}\n"
        + "\n\n\\clearpage\n\n".join(bodies)
        + f"\n{bib_block}"
        + "\\end{document}\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Transpile Typst chapters to Lanzadera-Schuller LaTeX/PDF.")
    ap.add_argument("inputs", nargs="+", help="One or more input .typ files")
    ap.add_argument("--tema", default="neutro", choices=sorted(VALID_THEMES), help="Discipline color accent")
    ap.add_argument("--idioma", "--lang", dest="idioma", default="es", choices=sorted(VALID_LANGS), help="Document language (es|en)")
    ap.add_argument("--titulo", default="Technical Notes", help="Cover page title")
    ap.add_argument("--subtitulo", default=r"Transpiled from Typst to Lanzadera--Schuller 10\,pt")
    ap.add_argument("--disciplina", default=r"Engineering \& Applied Sciences")
    ap.add_argument("--autor", default="")
    ap.add_argument("--referencia", default="Automated Typst-to-LaTeX Build")
    ap.add_argument("--short-title", default=None, help="Running header short title")
    ap.add_argument("--figs-prefix", default="figs/", help="Relative path prefix for figures")
    ap.add_argument("--emblema", default=None, help="Optional watermark image path for cover page")
    ap.add_argument("--bib", default=None, help="Optional BibTeX .bib file path")
    ap.add_argument("--bib-style", default="unsrt", help="BibTeX style (default: unsrt)")
    ap.add_argument("--si", action="store_true", help="Enable localized siunitx package (si=true)")
    ap.add_argument("--sin-indices", action="store_true", help="Omit table of contents / figures / tables")
    ap.add_argument("--out", default=None, help="Output .tex path (or .pdf when --compile is set)")
    ap.add_argument("--compile", action="store_true", help="Also compile the generated LaTeX to PDF")
    ap.add_argument("--watch", action="store_true", help="Rebuild automatically whenever input files change")
    args = ap.parse_args()

    paths = [pathlib.Path(p).resolve() for p in args.inputs]
    for p in paths:
        if not p.exists():
            sys.exit(f"ERROR: File not found: {p}")

    bib_file = None
    if args.bib:
        bp = pathlib.Path(args.bib)
        bib_file = bp.resolve() if bp.is_absolute() else (paths[0].parent / bp).resolve()

    short_title = args.short_title or (args.titulo if len(args.titulo) <= 42 else args.titulo[:39].rsplit(" ", 1)[0] + "...")

    def _build_once() -> None:
        tex_doc = build_document_tex(
            tema=args.tema,
            titulo=args.titulo,
            subtitulo=args.subtitulo,
            disciplina=args.disciplina,
            referencia=args.referencia,
            short_title=short_title,
            chapter_typ_paths=paths,
            autor=args.autor,
            idioma=args.idioma,
            figs_prefix=args.figs_prefix,
            emblema=args.emblema,
            mostrar_indices=not args.sin_indices,
            bibliography=bib_file.name if bib_file else None,
            bib_style=args.bib_style,
            si=args.si,
        )

        if args.compile:
            out_pdf = pathlib.Path(args.out).resolve() if args.out else paths[0].with_suffix(".pdf")
            engine = detect_latex_engine()
            with tempfile.TemporaryDirectory(prefix="lz_typ2pdf_") as tmp:
                tex_file = pathlib.Path(tmp) / "documento.tex"
                tex_file.write_text(tex_doc, encoding="utf-8")
                compile_tex(tex_file, out_pdf, engine, asset_dir=paths[0].parent, bib_path=bib_file)
            print(f"[OK] PDF compiled with {pathlib.Path(engine).name}: {out_pdf}")
        else:
            out_tex = pathlib.Path(args.out).resolve() if args.out else paths[0].with_suffix(".tex")
            out_tex.parent.mkdir(parents=True, exist_ok=True)
            out_tex.write_text(tex_doc, encoding="utf-8")
            print(f"[OK] LaTeX written: {out_tex}")

    if args.watch:
        watch_list = paths + ([bib_file] if bib_file else [])
        watch_and_run(watch_list, _build_once)
    else:
        _build_once()


if __name__ == "__main__":
    main()
