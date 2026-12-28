# CI, Git Hooks & AI Agent Integrations

`lanzadera-tex` is designed to operate deterministically in local shells, Git hooks, CI pipelines, and autonomous coding-agent workflows (Codex, Antigravity, Claude Code).

## 1. GitHub Actions CI

Validate every Markdown, Typst, and LaTeX technical document automatically on pull requests:

```yaml
- name: Lint technical documents
  run: lz-check docs/ examples/ --strict

- name: Machine-readable JSON report for PR automation
  run: lz-check docs/ --json > qa-report.json
```

## 2. Git `pre-commit` Hook

Place this in `.git/hooks/pre-commit` (chmod `+x`) to block broken `.tex` or `.typ` commits before they enter version control:

```sh
#!/bin/sh
staged=$(git diff --cached --name-only --diff-filter=ACM | grep -E '\.(tex|typ)$')
if [ -n "$staged" ] && command -v lz-check >/dev/null 2>&1; then
  echo "$staged" | tr '\n' '\0' | xargs -0 lz-check || exit 1
fi
```

## 3. Coding Agents (Codex, Antigravity, Claude Code)

Because `lz-check --json` emits structured line numbers and error codes (`LZ001`–`LZ009`), coding agents can self-correct broken math delimiters, mismatched `\begin`/`\end` environments, missing figure paths, or undefined BibTeX keys **before** invoking a TeX compiler:

```json
{
  "errors": 1,
  "warnings": 0,
  "issues": [
    {
      "file": "report.tex",
      "line": 42,
      "code": "LZ003",
      "severity": "ERROR",
      "message": "Unclosed LaTeX environment \\begin{itemize}."
    }
  ]
}
```

## 4. Live Editing with `--watch`

Rebuild PDFs automatically on every save (including edits to the `.bib` file):

```bash
lz-md2pdf report.md --watch --out report.pdf
lz-typ2tex chapter1.typ --bib references.bib --si --compile --watch --out chapter1.pdf
```
