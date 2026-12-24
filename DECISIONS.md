# Decision record

## Single repository with a local workspace

The three LaTeX workflows share their build code and version and are released together. Research projects and reusable personal data live next to the repository so they can be backed up independently. All commands read the shared release identifier from [VERSION](VERSION).

## Language policy

English is the primary language of the project; Simplified Chinese is a supporting language.

- **Code and CLI** are English only: identifiers, comments, docstrings, `--help`, command output and error messages.
- **Documentation** is written in English first. User-facing guides keep a Simplified Chinese translation alongside (`*.zh-CN.md`), and the English version is authoritative when they differ. Maintainer and agent documentation is English only, so there is a single source of truth for project rules.
- **Builds** are English-first: English fonts and English journal layouts (TeX Gyre, journal house styles) are the base, and Chinese is layered on top through `prism-cjk.sty` (xeCJK or luatexja). Translating a Chinese draft into English only requires switching to `--language english`; the structure stays the same. Prism never translates text automatically.
- **Chinese input** remains a supported feature: note and review parsers recognize Chinese metadata labels and headings, and bilingual mode is the default for new papers.

Until 2026-12, the documentation was Chinese-first. It was switched to English-first so the project can reach a wider audience, while the existing Chinese guides were kept as translations.

## Reproducibility and least trust

- Every successful build writes `<name>.build-info.json` next to the PDF (engine, latexmk, font and source file hashes) so the environment can be reconstructed later.
- `latexmk` runs with `-no-shell-escape` by default; enabling shell escape requires an explicit option.
- `latexmk` runs with `-norc`. Its rc files are Perl code that runs without shell escape, so a downloaded project could execute commands, and personal rc files would make builds differ between machines. Prism names an ignored project rc file in a warning.
- Builds run in a temporary directory and publish only on success; a failure keeps the previous PDF and writes the full log to a cache directory rather than the project directory.
- `prism-build.sh` records no absolute local paths. It finds the repository through `PRISM_PROJECT_DIR`, then by walking up the directory tree, checking each directory and its `prism/` subdirectory.

## One implementation, no compatibility shims

The build implementation lives only in `scripts/lib/prism_latex/` and is called by the shared launcher `scripts/lib/prism_run.py`; there are no Python files under `skills/`. Backward-compatibility shims, the `templates.py` facade and override variables are no longer maintained.

## Public code sync removed

This repository is the only public code repository, and research data stays outside it (enforced by `.gitignore`). The `export-public-code.py` script, its per-file allowlist and the related tests were therefore removed. Before committing, still check that no local data is tracked, as described in AGENTS.md.
