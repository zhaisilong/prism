# Changelog

Each release heading matches the root [VERSION](VERSION) file. Dates use the `Asia/Shanghai` time zone.

Earlier release notes are covered in [Architecture](ARCHITECTURE.md), the [decision record](DECISIONS.md) and the [user guide](docs/guide.md).

## Unreleased

## v0.5.7 2026-12-24

- `prism init --force` and the skill installer work when the target and the Prism checkout are on different filesystems. They used to stop with `Invalid cross-device link`. A failed copy leaves the original in place, and a failed restore names the backup.

## v0.5.6 2026-12-24

- Numbered headings that look confidential but are not recognized, such as `3. 给编辑的其他说明`, now stop the build. They used to stay in the author report.
- Text before the first numbered point of a Major or Minor section is kept. It was dropped without a message.
- Wrapped lines in reviews are no longer turned into headings, and a numbered point that wraps stays in one piece. An unmarked heading now needs a blank line before and after it. Chinese Markdown headings, bold lines and `#` comments in code keep their meaning.
- Labels that only name private data, such as `Private test set:` or `代码不公开：`, no longer send notes to the review workflow or stop a review. Messages about unclear private labels quote the line.
- Word drafts keep automatic numbers and bullets, and merged cells are read once. Tracked insertions, footnotes, equations, text boxes and content controls stop the build, because their text used to disappear.

## v0.5.5 2026-12-24

- Builds no longer read `latexmkrc` files from the project, the user or the system. These files are Perl code, so a downloaded project could run commands despite `-no-shell-escape`. `prism build` and `prism doctor` warn about an ignored project file. Projects that depend on custom latexmk rules need to call latexmk directly.
- A failed strict check saves the full TeX log and names its location, as compile errors already did. Saved logs are readable only by their owner.
- Compiler output that is not valid UTF-8 no longer hides the real TeX error behind a decoding error.

## v0.5.4 2026-12-24

- Markdown, text and TeX input for notes and reviews must be UTF-8, or UTF-16 with a byte order mark. Other encodings stop with a conversion hint. Prism used to read GBK and Big5 files as Latin-1, so a Chinese confidential heading went unrecognized and editor comments could appear in the author report.
- Strict builds catch every undefined `natbib` citation. TeX wrapped log lines at 79 columns, which hid the warning for keys of about 24 characters or more. Logs now keep each warning on one line.
- Note dates come only from the metadata block at the top and must be calendar dates. Lines such as `Updated: docking box enlarged` were removed from the body and printed as the date.
- An inline `Note: ...` in public review comments stops the build and asks for the audience. It used to move all later comments to the editor copy without a message.

## v0.5.3 2026-12-22

- Notes and reviews share one Markdown renderer. Notes now embed local images and typeset italics, nested lists, `~~~` fences and Unicode subscripts. Missing, remote or unsupported images show a placeholder and a warning, and stop strict builds. Reviews gain tables, links and nested lists and show images as placeholders.
- Links containing `%` or `#` now compile inside headings, bold text and table cells, and `<https://...>` autolinks lose their angle brackets.
- `Recommendation` or `建议` in an ordinary note no longer selects the review workflow unless a review verdict follows. When Prism chose the review workflow from the text and details are missing, the message names `--as note`.
- Strict builds tolerate overfull boxes up to 3 pt instead of 2 pt. The Elsevier class overruns by 2.6 pt in TeX Live 2023, which stopped new Drug Discovery Today, European Journal of Medicinal Chemistry and Dyes and Pigments projects from building.
- `build-info.json` records only the fonts found in the PDF. `fonts_unresolved` counts fonts whose files TeX could not locate by name.
- `--check-deps` and `prism doctor` look up all TeX files in one call and finish in under a second.
- Template files that were identical in several journals are stored once in `assets/shared/`. New projects receive the same files under the same names.
- Removed `--template-source` for Oxford University Press journals and Science Advances, whose official files are bundled. The Nature import is unchanged.
- Each starter is compiled once per article type and language in `tests/catalog/test_template_contracts.py`. The repeated compile tests in other modules were removed.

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
