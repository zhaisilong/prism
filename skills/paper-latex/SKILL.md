---
name: paper-latex
description: Initialize academic LaTeX manuscripts, adapt existing manuscripts to Prism journal templates, or compile papers with bibliographies and supplements, including Chinese and bilingual drafts. Use for paper projects; route plain single-file notes to notes-latex.
---

# Paper LaTeX

The full Prism repository is the single source of truth. Outside the repository, call its root entry scripts by absolute path; the installed skill is only an entry point. If the repository moves, follow `PRISM_PROJECT_DIR`, and never fall back to an old installed copy of the build implementation.

## Choose the task

Read author data only when the manuscript needs bylines. Prefer a CSV the user names; otherwise read `../informations/authors.csv` next to the repository. Fill in the authors and order the user specifies for the target template, and verify identities when entries are missing or names are duplicated.

- **Create:** choose an implemented template, and an article type if the template supports them. Read only that template's guide, the one its `guide_path` in the catalog points to; the [template overview](../../docs/templates.md) links all guides.
- Use `--template nature-research` for Nature and `--template nmi-article` for Nature Machine Intelligence. Both create offline drafts; read the guide for the chosen journal.
- **Adapt:** read the [layout guide](references/layout.md) first. Confirm the template, document class, styles, overrides and build entry point actually in use. Within scope, proactively fix confirmed legacy formatting conflicts while preserving the scientific content, precision, units, citation keys and panel labels.
- **Build or troubleshoot:** inspect the existing project first and build following its actual cross-document steps for the main text and supplements. Keep its engine and language settings unless the user asks or the template requires otherwise. Options and troubleshooting are in [Advanced usage](../../docs/reference.md).

## Run

```bash
scripts/prism templates
scripts/prism templates --show nature_methods-resource
scripts/prism init peptide_affinity --template nature_methods-resource
scripts/prism doctor peptide_affinity
scripts/prism build peptide_affinity --all
```

For new projects use a short English topic such as `peptide_affinity`. Underscores join words within a field and hyphens separate fields. Use `fig-01-model_overview.pdf`, `fig-s01-binding_distribution.pdf` and `tab-01-performance.tex`. Separate content from layout in new work. Keep existing projects and filenames intact.

Choose a registered `journal-type` or `journal-type-vYYYYMMDD`. The generated `prism.toml` pins the exact version. Keep the local `references.bib` shared between main text and supplements and preserve existing keys. Doctor checks local syntax and files only.

Default starter templates initialize offline and support mixed Chinese–English text. **Builds are English-first:** English fonts and English journal templates are the base, and Chinese is layered on through CJK packages. Journal templates use XeLaTeX, and the generic Prism template also supports LuaLaTeX. At initialization, `--language english` selects a journal's pdfLaTeX mode; it does not translate text, and the structure stays the same when a Chinese draft is translated into English. Bibliography entries stay in English. Everyday usage is in the [user guide](../../docs/guide.md).

- Keep the existing project structure and cross-document build steps. When the user only wants a preview, work on a temporary copy. Replace sample text, authors and citations before delivery; never invent scientific conclusions, data or references.
- Keep the main `prism-build.sh` when building a standalone supplement or examples: use `--main supplementary.tex --no-build-script` or `--main examples.tex --no-build-script`. Science Advances merges its supplement into the main text.

## Verify and deliver

At normal reading size, compare against the target template: check the first page, the references, dense figures and tables, long captions and representative page breaks. A strict build does not prove template compliance, and text embedded in figures must be checked separately. Preserve vector quality and scientific content when making changes.

Give a link to the final PDF and the actual entry command, including project-specific targets. Only recommend `prism-build.sh` if it was generated in this run or you have confirmed it rebuilds this output; a kept unrelated script is not a rebuild entry point. Builds use a temporary directory and keep the previous PDF on failure; on success, `<name>.build-info.json` next to the PDF records the build environment. `--keep-work` is for debugging only; report the kept path.

## Options and boundaries

- `--check-deps` checks the engine and resources of an initialized project; `--version` needs no TeX. Report missing dependencies honestly and never install them silently.
- Initialization refuses a non-empty directory unless `--force` is given explicitly (which backs it up first). Keep unrelated build scripts unless `--force-build-script` is requested.
- Nature defaults to the Prism-maintained `article` draft. Existing `sn-jnl` projects remain supported; use `--template-source` to import a local official package explicitly. Read [Advanced usage](../../docs/reference.md) only when needed.
- The catalog lists the supported article types, document roles, sources and guide paths. Read only the chosen template's journal rules; they are writing guidance and do not mean submission requirements are met automatically. Build a standalone graphical abstract with `--no-build-script`; some templates put the TOC graphic on the last page of the main text.
- Existing projects keep their engine and language mode unless the user asks or the chosen template requires a change. To make a project bilingual, follow the manual steps in the docs and specify the engine explicitly. Keep unrelated rebuild scripts.
- Use `scripts/install-paper-skill.py` to install or update the local entry only when the user asks. Don't copy the shared implementation into a global skill or modify other skills.
- Keep research files and local installation paths private. Never submit manuscripts, publish research results or upload project content while typesetting.
- Route single-file notes to `notes-latex` and existing peer-review drafts to `reviewer-latex`. Don't turn Markdown, DOCX or PDF documents into full scientific papers.

When editing TeX in the desktop app, prefer the host's built-in editor and compiler; use the Prism entry scripts for template initialization and reproducible strict builds.
