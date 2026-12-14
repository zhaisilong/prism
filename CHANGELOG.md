# Changelog

Each release heading matches the root [VERSION](VERSION) file. Dates use the `Asia/Shanghai` time zone.

Earlier release notes are covered in [Architecture](ARCHITECTURE.md), the [decision record](DECISIONS.md) and the [user guide](docs/guide.md).

## Unreleased

## v0.5.2 2026-12-14

- Automatic Markdown and text routing now sends decision, recommendation and editor-only labels to the review parser even without a structured filename. Missing review details stop the build before compilation. Ordinary Note and Notes headings still work in notes.
- Review conflicts now explain how to rebuild in a fresh output directory while preserving existing files and ownership records.

## v0.5.1 2026-12-14

- Projects pinned to an older template date keep building. `prism build` and `prism doctor` warn instead of failing, and the build record adds `template_registered` next to `template`.
- Automatic routing in `prism build` and `prism doctor` treats a Markdown or text file as a review only from its file name, leading review metadata, or a major or minor heading plus another review section. Notes with lines such as `Note:` or a `Notes` heading stay notes.
- Review ownership records identify the source relative to the output directory, so moving a review folder no longer blocks rebuilding. Existing records are accepted and updated. The refusal message names the record to delete.
- Documented that new projects default to `strict = true` (since v0.5.0) and that `[bibliography] file` is checked by `prism doctor` only.
- Moved the reference management plan from `doc/plans.md` to `docs/plans.md`.

## v0.5.0 2026-12-14

- Added prism init, build, templates and doctor with pinned template names, project TOML settings and local file, syntax and citation checks.
- Unified English naming guidance and repository-backed shortcuts for notes, reviews and manuscripts. Backups and retired files go to the ignored trash directory.

## v0.4.0 2026-12-14

- Removed the GitHub Actions workflow for pull requests and pushes to `main`. Both test suites remain available locally through `scripts/test.sh`.
- Restricted the runtime to Python 3.13.x and locked the local dependencies.
- Separated private recommendations from author reports, replaced manuscript IDs with rounds and guarded review publication against collisions and stale editor copies.
- Localized wrapped note dates and recorded PDF, bibliography and style hashes.

## v0.3.0 2026-12-12

- All four commands report `vX.Y.Z YYYY-MM-DD` with `--version`. New projects and build records use the same format for `prism_version`. Existing projects with date-only versions remain readable without migration.
- English is the primary documentation language. The README, user guides, template catalog and journal guides link to Simplified Chinese translations. Maintainer and agent documentation is in English, including the renamed [development guide](docs/development.md).
- `scripts/latex-templates.sh` now prints group labels in English. `scripts/sync-template-docs.py` updates template counts and tables in both languages.

## v0.2.0 2026-12-10

This release used `2026.12.10.1` in command output and build records.

- Single repository with Chinese-first documentation; code and CLI stay English; builds are English-first with Chinese layered on top.
- Every build writes `*.build-info.json` next to the PDF; `latexmk` disables shell escape by default; failure logs are saved to `~/.cache/prism/failures/`.
- Removed the compatibility shims under `skills/*/scripts/` and `PRISM_LATEX_SKILLS_DIR`. `prism-build.sh` no longer records absolute local paths and can locate standalone projects next to `prism/` (old scripts refresh on rebuild). `build-info.json` records only font file names and the project files the build actually read (from `latexmk -recorder`, so unreferenced drafts are excluded), and warnings only by category and count (no text, to avoid leaking local paths).
- Added `--overfull-limit` and GitHub Actions (quick tests on Python 3.9–3.13, full tests on a pinned TeX Live).
- Removed the public code sync (export script, per-file allowlist, related tests and docs), the empty `.codex_rc` and stale `.gitignore` entries.
- Removed the `templates.py` compatibility facade and the Python entry points under `skills/*/scripts/`; the three root entry points share `scripts/lib/prism_run.py`. The README and guides no longer keep their own template tables; the table is generated from the catalog into `docs/templates.md`.
- Starter template contracts now check file names and key metadata instead of whole-file hashes.
- Deduplicated and merged documentation: template details are maintained only in `docs/templates/` and the template catalog.
