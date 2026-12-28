# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `1.1.x` | Yes |
| `1.0.x` | Security fixes only |

## Security Model

- `lanzadera-tex` invokes local TeX compilers with **shell-escape disabled** (`-shell-escape` is never passed).
- Parsers and linters are purely deterministic and perform no network requests at runtime (Tectonic itself may download TeX bundles on first compile per its own configuration).

## Reporting a Vulnerability

Please report security issues (for example, LaTeX macro injection, path traversal in asset copying, or command-injection edge cases in CLI arguments) privately via GitHub Security Advisories on `hugoortunoo/lanzadera-tex` rather than opening a public issue.
