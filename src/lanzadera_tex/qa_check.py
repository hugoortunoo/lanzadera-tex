# -*- coding: utf-8 -*-
"""
qa_check.py — Deterministic Preflight & QA Linter (``lz-check``) for Markdown, Typst, and LaTeX.

Catches common publishing failures before compilation:
- LZ001: Unclosed fenced code blocks (```)
- LZ002: Unbalanced math delimiters ($ or $$)
- LZ003: Unbalanced LaTeX \\begin{...} / \\end{...} environments
- LZ004: Missing referenced image/figure asset paths
- LZ005: Inconsistent column counts in Markdown pipe tables
- LZ006: Unescaped '&' in LaTeX cover/title commands outside tables/math
- LZ007: Unclosed YAML frontmatter block in Markdown
- LZ008: Raw Unicode math/Greek characters in .tex that Latin Modern text mode silently drops
- LZ009: Missing .bib file or undefined BibTeX citation keys
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from .md_to_latex import SIGNOS, parse_frontmatter


@dataclass
class Issue:
    file: str
    line: int
    code: str
    severity: str  # "ERROR" or "WARN"
    message: str


def _strip_inline_code(line: str) -> str:
    return re.sub(r"`[^`]*`", "", line)


def parse_bib_keys(bib_path: Path) -> set[str]:
    """Extract all BibTeX entry citation keys from a ``.bib`` file."""
    text = bib_path.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", text))


def check_markdown(path: Path) -> list[Issue]:
    issues: list[Issue] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = str(path)

    # LZ007: Frontmatter check
    start_line = 0
    meta: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        closed = False
        for idx in range(1, min(len(lines), 60)):
            if lines[idx].strip() == "---":
                closed = True
                start_line = idx + 1
                break
        if not closed:
            issues.append(Issue(rel, 1, "LZ007", "ERROR", "Unclosed YAML frontmatter block (missing closing '---')."))
        else:
            meta, _ = parse_frontmatter(text)

    # LZ009: Optional bibliography file check
    bib_keys: set[str] | None = None
    raw_bib = meta.get("bibliography") or meta.get("bib")
    if raw_bib:
        bib_target = (path.parent / raw_bib).resolve()
        if not bib_target.exists():
            issues.append(Issue(rel, 1, "LZ009", "WARN", f"Referenced bibliography file not found: '{raw_bib}'."))
        else:
            bib_keys = parse_bib_keys(bib_target)

    in_code = False
    code_start = 0
    in_display_math = False
    math_start = 0
    table_cols: int | None = None

    for idx in range(start_line, len(lines)):
        lineno = idx + 1
        ln = lines[idx]
        st = ln.strip()

        if st.startswith("```"):
            if not in_code:
                in_code = True
                code_start = lineno
            else:
                in_code = False
            table_cols = None
            continue
        if in_code:
            continue

        if st.startswith("$$") and st.count("$$") == 1:
            if not in_display_math:
                in_display_math = True
                math_start = lineno
            else:
                in_display_math = False
            table_cols = None
            continue
        if in_display_math:
            if "$$" in st:
                in_display_math = False
            continue

        cleaned = _strip_inline_code(ln).replace(r"\$", "")
        no_dd = cleaned.replace("$$", "")
        if no_dd.count("$") % 2 != 0:
            issues.append(Issue(rel, lineno, "LZ002", "ERROR", "Unbalanced inline math delimiter '$'."))

        for m_img in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", ln):
            raw_target = m_img.group(1).strip()
            if raw_target.startswith(("http://", "https://")):
                continue
            target = (path.parent / raw_target).resolve()
            if not target.exists():
                issues.append(Issue(rel, lineno, "LZ004", "WARN", f"Referenced image not found: '{raw_target}'."))

        # LZ009: Undefined citation keys when .bib is declared
        if bib_keys is not None:
            for m_cite in re.finditer(r"\[(@[A-Za-z][A-Za-z0-9_:-]*(?:\s*[;,]\s*@[A-Za-z][A-Za-z0-9_:-]*)*)\]", cleaned):
                for key in re.findall(r"@([A-Za-z][A-Za-z0-9_:-]*)", m_cite.group(1)):
                    if key not in bib_keys:
                        issues.append(Issue(rel, lineno, "LZ009", "WARN", f"Undefined citation key '@{key}' (not in '{raw_bib}')."))

        if st.startswith("|") and st.endswith("|"):
            ncols = len([c for c in st.strip("|").split("|")])
            if table_cols is None:
                table_cols = ncols
            elif ncols != table_cols:
                issues.append(
                    Issue(rel, lineno, "LZ005", "WARN", f"Markdown table row has {ncols} columns (expected {table_cols}).")
                )
        else:
            table_cols = None

    if in_code:
        issues.append(Issue(rel, code_start, "LZ001", "ERROR", "Unclosed fenced code block ('```')."))
    if in_display_math:
        issues.append(Issue(rel, math_start, "LZ002", "ERROR", "Unclosed display math block ('$$')."))

    return issues


def check_typst(path: Path) -> list[Issue]:
    issues: list[Issue] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = str(path)

    in_code = False
    code_start = 0

    for idx, ln in enumerate(lines):
        lineno = idx + 1
        st = ln.strip()
        if st.startswith("//"):
            continue
        if st.startswith("```"):
            if not in_code:
                in_code = True
                code_start = lineno
            else:
                in_code = False
            continue
        if in_code:
            continue

        cleaned = _strip_inline_code(ln).replace(r"\$", "")
        if cleaned.count("$") % 2 != 0:
            issues.append(Issue(rel, lineno, "LZ002", "ERROR", "Unbalanced Typst math delimiter '$'."))

        for m_fig in re.finditer(r'#(?:fig|image)\(\s*"([^"]+)"', ln):
            raw_target = m_fig.group(1).strip()
            candidate = path.parent / raw_target
            pdf_alt = path.parent / "figs" / (Path(raw_target).stem + ".pdf")
            if not candidate.exists() and not pdf_alt.exists():
                issues.append(Issue(rel, lineno, "LZ004", "WARN", f"Referenced figure not found: '{raw_target}'."))

    if in_code:
        issues.append(Issue(rel, code_start, "LZ001", "ERROR", "Unclosed Typst raw code block ('```')."))
    return issues


def check_latex(path: Path) -> list[Issue]:
    issues: list[Issue] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = str(path)

    env_stack: list[tuple[str, int]] = []
    in_verbatim = False
    unicode_risks = set(SIGNOS.keys())
    bib_keys: set[str] | None = None
    cited_keys: list[tuple[int, str]] = []

    for idx, ln in enumerate(lines):
        lineno = idx + 1
        code_part = re.split(r"(?<!\\)%", ln, maxsplit=1)[0]

        if r"\begin{verbatim}" in code_part:
            in_verbatim = True
            env_stack.append(("verbatim", lineno))
            continue
        if r"\end{verbatim}" in code_part:
            in_verbatim = False
            if env_stack and env_stack[-1][0] == "verbatim":
                env_stack.pop()
            else:
                issues.append(Issue(rel, lineno, "LZ003", "ERROR", r"Unexpected \end{verbatim}."))
            continue
        if in_verbatim:
            continue

        for m_env in re.finditer(r"\\(begin|end)\{([A-Za-z0-9_*]+)\}", code_part):
            kind, name = m_env.group(1), m_env.group(2)
            if kind == "begin":
                env_stack.append((name, lineno))
            else:
                if not env_stack:
                    issues.append(Issue(rel, lineno, "LZ003", "ERROR", rf"Unexpected \end{{{name}}} with no open environment."))
                elif env_stack[-1][0] != name:
                    open_name, open_ln = env_stack[-1]
                    issues.append(
                        Issue(
                            rel,
                            lineno,
                            "LZ003",
                            "ERROR",
                            rf"Mismatched environment: expected \end{{{open_name}}} (opened line {open_ln}), found \end{{{name}}}.",
                        )
                    )
                else:
                    env_stack.pop()

        for m_inc in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", code_part):
            raw_img = m_inc.group(1).strip()
            candidates = [path.parent / raw_img] + [
                path.parent / f"{raw_img}{ext}" for ext in (".pdf", ".png", ".jpg", ".jpeg")
            ]
            if not any(c.exists() for c in candidates):
                issues.append(Issue(rel, lineno, "LZ004", "WARN", f"Referenced LaTeX image not found: '{raw_img}'."))

        for m_bib in re.finditer(r"\\bibliography\{([^}]+)\}", code_part):
            bib_keys = set()
            for part in m_bib.group(1).split(","):
                name = part.strip()
                cand = path.parent / (name if name.endswith(".bib") else f"{name}.bib")
                if not cand.exists():
                    issues.append(Issue(rel, lineno, "LZ009", "WARN", f"Referenced BibTeX file not found: '{cand.name}'."))
                else:
                    bib_keys |= parse_bib_keys(cand)

        for m_cite in re.finditer(r"\\cite[a-z]*(?:\[[^\]]*\])*\{([^}]+)\}", code_part):
            for k in m_cite.group(1).split(","):
                k = k.strip()
                if k:
                    cited_keys.append((lineno, k))

        if re.search(r"\\(?:hacerportada|title)\b", code_part) and re.search(r"(?<!\\)&", code_part):
            issues.append(Issue(rel, lineno, "LZ006", "ERROR", r"Unescaped '&' in title/cover command; use '\&'."))

        no_math = re.sub(r"\$\$[\s\S]*?\$\$|\$[^$]*\$", "", code_part)
        bad_chars = sorted({ch for ch in no_math if ch in unicode_risks})
        if bad_chars:
            issues.append(
                Issue(
                    rel,
                    lineno,
                    "LZ008",
                    "WARN",
                    f"Raw Unicode symbols in LaTeX text mode may be dropped by Latin Modern: {' '.join(bad_chars)}.",
                )
            )

    if bib_keys is not None:
        for lineno, k in cited_keys:
            if k not in bib_keys:
                issues.append(Issue(rel, lineno, "LZ009", "WARN", f"Undefined LaTeX citation key '{k}'."))

    for name, open_ln in reversed(env_stack):
        issues.append(Issue(rel, open_ln, "LZ003", "ERROR", rf"Unclosed LaTeX environment \begin{{{name}}}."))

    return issues


def check_file(path: Path) -> list[Issue]:
    ext = path.suffix.lower()
    if ext in {".md", ".markdown"}:
        return check_markdown(path)
    if ext == ".typ":
        return check_typst(path)
    if ext in {".tex", ".sty"}:
        return check_latex(path)
    return []


def check_paths(paths: list[Path]) -> list[Issue]:
    all_issues: list[Issue] = []
    for p in paths:
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if any(part in {".git", "__pycache__", ".venv", "output"} for part in child.parts):
                    continue
                if child.is_file() and child.suffix.lower() in {".md", ".markdown", ".typ", ".tex"}:
                    all_issues.extend(check_file(child))
        elif p.is_file():
            all_issues.extend(check_file(p))
    return all_issues


def main() -> None:
    ap = argparse.ArgumentParser(description="Deterministic preflight QA linter for Markdown, Typst, and LaTeX.")
    ap.add_argument("paths", nargs="+", help="Files or directories to check")
    ap.add_argument("--json", dest="as_json", action="store_true", help="Output findings as JSON")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as errors (exit code 1)")
    args = ap.parse_args()

    targets = [Path(p) for p in args.paths]
    missing = [str(p) for p in targets if not p.exists()]
    if missing:
        sys.exit(f"ERROR: Path(s) not found: {', '.join(missing)}")

    issues = check_paths(targets)
    n_err = sum(1 for i in issues if i.severity == "ERROR")
    n_warn = sum(1 for i in issues if i.severity == "WARN")

    if args.as_json:
        print(json.dumps({"errors": n_err, "warnings": n_warn, "issues": [asdict(i) for i in issues]}, indent=2))
    else:
        for i in issues:
            print(f"{i.file}:{i.line}: [{i.severity}] {i.code} {i.message}")
        print(f"[{'PASS' if n_err == 0 and (not args.strict or n_warn == 0) else 'FAIL'}] lz-check: {n_err} error(s), {n_warn} warning(s)")

    if n_err > 0 or (args.strict and n_warn > 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
