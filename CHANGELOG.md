# Changelog

Version numbers come from the root `VERSION` file (date-based), and GitHub tags match them. Earlier per-version notes have been folded into the documentation; current behavior is described by [ARCHITECTURE](ARCHITECTURE.md), [DECISIONS](DECISIONS.md) and `docs/`.

## Unreleased

- English is now the primary documentation language, with Simplified Chinese as a supporting language. `README.md` and the user guides (`docs/install.md`, `docs/guide.md`, `docs/reference.md`, `docs/templates.md`, `docs/templates/*.md`) are English, and each keeps a `.zh-CN.md` translation with a language switcher. AGENTS, ARCHITECTURE, DECISIONS, the CHANGELOG, the development guide, the template registry notes and the `skills/` instructions are English only; `docs/development.zh-CN.md` became `docs/development.md`.
- `scripts/latex-templates.sh` group labels are now English (`Prism / Generic`, `Unspecified publisher`, `Purpose:`), in line with the English-only CLI rule.
- `scripts/sync-template-docs.py` generates the template table and count blocks for both the English and Chinese pages.

## v0.2.0 — 2026.12.10.1

- Single repository with Chinese-first documentation; code and CLI stay English; builds are English-first with Chinese layered on top.
- Every build writes `*.build-info.json` next to the PDF; `latexmk` disables shell escape by default; failure logs are saved to `~/.cache/prism/failures/`.
- Removed the compatibility shims under `skills/*/scripts/` and `PRISM_LATEX_SKILLS_DIR`. `prism-build.sh` no longer records absolute local paths and can locate standalone projects next to `prism/` (old scripts refresh on rebuild). `build-info.json` records only font file names and the project files the build actually read (from `latexmk -recorder`, so unreferenced drafts are excluded), and warnings only by category and count (no text, to avoid leaking local paths).
- Added `--overfull-limit` and GitHub Actions (quick tests on Python 3.9–3.13, full tests on a pinned TeX Live).
- Removed the public code sync (export script, per-file allowlist, related tests and docs), the empty `.codex_rc` and stale `.gitignore` entries.
- Removed the `templates.py` compatibility facade and the Python entry points under `skills/*/scripts/`; the three root entry points share `scripts/lib/prism_run.py`. The README and guides no longer keep their own template tables; the table is generated from the catalog into `docs/templates.md`.
- Starter template contracts now check file names and key metadata instead of whole-file hashes.
- Deduplicated and merged documentation: template details are maintained only in `docs/templates/` and the template catalog.
