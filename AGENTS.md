# Agent guide

Prism is a single-repository local LaTeX workflow for notes, peer reviews and papers. This guide is for project maintenance and automation.

## Language and build principles

- **English is the primary language; Simplified Chinese is supporting.** Write README, `docs/`, AGENTS, CHANGELOG, SKILL.md and other documentation in English first.
- **Keep Chinese translations in sync for user-facing pages.** `README.md`, `docs/install.md`, `docs/guide.md`, `docs/reference.md`, `docs/templates.md` and `docs/templates/*.md` each have a `.zh-CN.md` sibling. When you change one of these English pages, update the Chinese sibling in the same change, or say in the pull request that the translation is pending. The English page is authoritative. Maintainer and agent docs are English only; don't add Chinese copies of them.
- **Code and CLI are English only:** identifiers, comments, docstrings, `--help`, command output and error messages. Write test assertions accordingly. Chinese strings in code are limited to parser aliases, bilingual fixtures and template content that intentionally exercise Chinese input.
- Builds are **English-first**: English fonts (TeX Gyre) and English journal templates are the base, and Chinese is layered on top through xeCJK or luatexja (`prism-cjk.sty`, `--language bilingual`).
- Translating a Chinese draft into English only requires `--language english`; section structure, templates and the build pipeline stay the same. Don't bake Chinese into template structure.

## Code and sources of truth

- The build implementation lives only in `scripts/lib/prism_latex/`; the three root entry points `scripts/latex-*.sh` call it through `scripts/lib/prism_run.py`. `skills/` holds only SKILL.md files, templates and references, with no Python entry points or compatibility shims; don't add any.
- Workflow instructions and templates are in `skills/`. Use `scripts/prism` with Python 3.13.x. The shell wrappers remain available for existing integrations.
- Global entries route to this checkout. Use `scripts/install-paper-skill.py --skill NAME` only when requested. Store backups and retired files in ignored `trash/`.
- The workspace layout is in `ARCHITECTURE.md`, and decisions are recorded in `DECISIONS.md`.

## Build conventions

- Every PDF build runs in a temporary directory; on success it publishes the PDF, `<name>.build-info.json` and an optional `prism-build.sh`.
- `<name>.build-info.json` records the engine and latexmk versions, font file hashes, source file hashes and a warning summary, so the build environment can be reconstructed later.
- `latexmk` runs with `-no-shell-escape` by default. Enabling shell escape requires an explicit option and must never become the default. It also runs with `-norc`, so system, user and project rc files are never read.
- When a build fails, the full log is saved to `$PRISM_FAILURE_LOG_DIR` (default `~/.cache/prism/failures/`, keeping the latest 20), never in the source or output directory; `--keep-work` is for debugging only.
- `--strict` tolerates Overfull boxes of up to 3pt by default; adjust with `--overfull-limit`.
- `prism-build.sh` records no absolute local paths. It locates the repository through `PRISM_PROJECT_DIR`, then by walking up the directory tree (each directory itself, then its `prism/` subdirectory), which covers standalone projects; rebuilding refreshes old scripts. `build-info.json` records only font file names and the inputs the build read (`.fls`, `.fdb_latexmk` and `.blg`), and warnings only by category and count, never their text (full warnings are printed to the terminal). Don't add free-text fields to the shareable JSON.

## New files

Use lowercase English words joined by underscores. Hyphens delimit fields. Use `peptide_affinity` for a project, `binding_analysis-20261214.md` for a dated note, `jcim-binding_model-r1.md` for a review and `nature_methods-resource-v20261214` for a pinned template. Existing research stays in place. Never infer public fields from editor-only material or publish a decision in the author report.

## Local data

- Research projects live next to the repository in `projects/Notes`, `Papers` and `Reviews`, reached through the ignored `projects` symlink; shared data is in `../informations/`.
- Keep local content such as `archives/`, root-level `.bib` files, `projects` and `authors.csv` untracked; never commit them.
- Don't use historical research PDFs as build test output; tests always use synthetic fixtures.

## Change process

- Every substantive workflow, directory policy or build change updates `CHANGELOG.md`: in-progress work goes under `Unreleased`, and finished work goes into a dated entry.
- Use `vX.Y.Z YYYY-MM-DD` in the root `VERSION` file. Use the release date in `Asia/Shanghai` and increment the version number for each release, even on the same day. The latest release heading in `CHANGELOG.md` must match `VERSION`.
- New workflows go in `skills/<name>/` with a concise `SKILL.md` and reusable resources, plus a stable root entry point in `scripts/`.

## Verification

```bash
scripts/test.sh --quick   # Run local checks without TeX
scripts/test.sh --full    # Run the full suite with TeX Live and PDF tools
```

For changes that affect PDFs, build synthetic fixtures in a temporary directory and visually inspect the first page and representative page breaks; cover confidentiality, bibliography resolution, keeping the old output on failure, and a clean source directory.

Before committing, confirm that no local data is tracked; the second command below must print nothing:

```bash
git status --short --ignored
git ls-files | rg '^(projects|archives)/|^[^/]+\.bib$'
```
