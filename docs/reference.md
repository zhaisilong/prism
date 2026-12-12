# Advanced usage and troubleshooting

**English** · [简体中文](reference.zh-CN.md)

For everyday work, the [three-step guide](guide.md) is all you need. This page covers offline imports, supplementary material, troubleshooting and maintenance details; per-journal details are in the [template guides](templates.md).

## 1. Starting from a paper

```bash
scripts/latex-paper.sh --version
scripts/latex-paper.sh --list-templates
scripts/latex-paper.sh --check-deps
scripts/latex-paper.sh --init projects/Papers/my-paper --template prism
scripts/latex-paper.sh projects/Papers/my-paper --strict
```

The default `prism` template uses `article` and suits English or mixed Chinese–English drafts. Edit the author information in `main.tex`, the body in `sections/` and the references in `references.bib`. Initialization stops if the target directory is not empty; only an explicit `--force` backs up the whole directory and replaces it.

Figure, table and equation examples are collected in `examples.tex`, so you can copy the snippets you need without carrying every demo in the real manuscript:

```bash
scripts/latex-paper.sh projects/Papers/my-paper \
  --main examples.tex --strict --no-build-script
scripts/latex-paper.sh projects/Papers/my-paper \
  --main supplementary.tex --strict --no-build-script
```

These commands produce `examples.pdf` and `supplementary.pdf`. A standalone supplement resolves its references independently and does not inherit the main text's counters; Science Advances instead merges the supplement into the main text and shares its bibliography. `--no-build-script` keeps the main rebuild script.

Builds are English-first: journal templates keep their English layouts, and Chinese is layered on through XeLaTeX with `xeCJK` and the Fandol fonts (`prism` also supports LuaLaTeX). Bibliography entries are English. For the English build mode, initialize with `--language english` (which keeps pdfLaTeX); it does not translate the text. Bilingual drafts are meant for writing; before submission, check the fonts, engine and file formats against the journal's requirements.

Existing projects are never migrated automatically. If you do want to add Chinese to an older manuscript, back up the files you will edit, make sure the target directory has no conflicting `prism-cjk.sty`, copy `skills/paper-latex/assets/prism-cjk.sty` from the repository into the paper directory, and add `\usepackage{prism-cjk}` after `\documentclass` in the main text and in any standalone supplement or examples file that needs Chinese. Then run:

```bash
scripts/latex-paper.sh PAPER_DIR --check-deps --language bilingual
scripts/latex-paper.sh PAPER_DIR --engine xelatex
```

If the old manuscript already configures Chinese packages or fonts, check them for compatibility first to avoid duplicate settings. You can also ask Codex to make the change after it checks and backs up the files; existing research content and unrelated rebuild scripts should be preserved.

## 2. Using the Nature / NMI templates

```bash
scripts/latex-paper.sh --init projects/Papers/nmi-paper --template nmi
scripts/latex-paper.sh projects/Papers/nmi-paper --check-deps
scripts/latex-paper.sh projects/Papers/nmi-paper --strict
```

Use `--template nature` for Nature itself and `--template nmi` for Nature Machine Intelligence. Both create a Prism-maintained standard `article` draft offline by default. The main text, bibliography and standalone supplement are `main.tex`, `references.bib` and `supplementary.tex`; XeLaTeX and BibTeX are used by default for mixed Chinese–English text. For the English build mode, add `--language english` at initialization. The legacy `family/nature-nmi` identifier and existing `sn-jnl` projects remain supported and are not converted.

If you need the official `sn-jnl` / `sn-nature` layout, get the [pinned original ZIP](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12) from the [official author support page](https://www.springernature.com/gp/authors/campaigns/latex-author-support) and import it explicitly into a new directory:

```bash
scripts/latex-paper.sh --init projects/Papers/nature-official --template nature \
  --template-source path/to/official-template.zip
```

The import only reads local files and never downloads anything. The original ZIP's SHA-256 must match; a repackaged archive or an Overleaf export is not the same as the original package. A failed import does not touch the target. The official ZIP, class and styles stay in the generated local project under their upstream licence. The official class already sets the bibliography style, so `natbib` and Prism's font layout are not loaded again.

A first draft usually doesn't need to imitate the printed layout. Check and prepare the final submission requirements separately; this release does not export final submission packages. See the [Nature guide](templates/nature.md) and the [NMI guide](templates/nmi.md); for specific article types and submission stages, the journals' current official requirements are authoritative.

## 3. Figure-, table- and equation-heavy papers

Layout rules for figures, tables and equations are collected in the [layout guide](../skills/paper-latex/references/layout.md) and not repeated here. In short: prefer vector PDF figures; adjust column widths before resorting to landscape pages for wide tables; all example data is synthetic and must be replaced before delivery. Copyable demos are in each template's `examples.tex`.

## 4. Notes and existing reviews

```bash
scripts/latex-note.sh projects/Notes/note.md --strict
scripts/latex-review.sh projects/Reviews/Others/draft.md \
  --journal "Example Journal" --review-id "DEMO-001" \
  --title "Example manuscript" --decision "Major Revision" --strict
```

Reviews recognize headings such as "Overall Comments", "Major Concerns", "Minor Concerns" and "Confidential Comments to Editor", in English or Chinese (the full alias list is in the [reviewer template notes](../skills/reviewer-latex/references/template-notes.md)). Editor-only notes appear only in a separate `_editor_notes.pdf`. An ambiguous confidential heading stops the export and asks you to clarify the audience first. Check the author and editor versions separately before sending them. `--outdir` chooses the output directory, and `--out` sets the author version's path and takes precedence. `--no-compile` exports TeX only and needs no LaTeX compiler. DOCX input optionally requires `python-docx`, and text-based PDFs can be read with `pypdf` or `pdftotext`.

## 5. Rebuilding, troubleshooting and using Prism from Codex

Once the main text has built successfully and produced its `prism-build.sh`, you can run:

```bash
cd projects/Papers/my-paper
./prism-build.sh
```

The script records the inputs, outputs and effective options, but no absolute local paths. It locates Prism through `PRISM_PROJECT_DIR` first, then by walking up the directory tree (checking each directory itself, then its `prism/` subdirectory). Projects under `projects/…` and standalone projects next to `prism/` (such as `../first-paper`) are therefore found automatically; elsewhere, set `PRISM_PROJECT_DIR`. If the repository cannot be found, the script says so clearly.

An old `prism-build.sh` generated before the upgrade depends on the removed `skills/*/scripts/` and will wrongly report the repository as invalid. Rebuild once with the new wrapper (`scripts/latex-paper.sh <project-dir>`) to refresh it in place; `--force-build-script` is not needed. If you used `--no-build-script`, or an unrelated script with the same name was kept, run the actual wrapper command directly, for example `scripts/latex-paper.sh projects/Papers/my-paper --strict`, and don't treat a kept unrelated script as the entry point for the current output. After moving the repository, point `PRISM_PROJECT_DIR` at the new location or rerun the installer; don't look for this project's implementation in a global skill.

| Problem | What to do |
| --- | --- |
| Compiler or package not found | Run the wrapper's `--check-deps` and install the missing TeX Live dependencies it reports |
| Official Nature project is missing its class/BST | Initialize a new directory from the matching official package and check the original files you need; don't overwrite the original paper |
| `??` references or undefined citations | Check labels, citation keys, the `.bib` file and bibliography paths; `latexmk` runs as many passes as needed |
| Wide table or equation overflows | Adjust line breaks, column widths or equation splitting, rerun with `--strict` and check the PDF |
| Need the log of a failed build | The error message gives the location of the full log (by default `~/.cache/prism/failures/`; change it with `PRISM_FAILURE_LOG_DIR`). You can also add `--keep-work` to keep the temporary directory. The previous PDF is kept |
| Existing `prism-build.sh` was not replaced | Check whether it is your own script; if you do want to replace it, use `--force-build-script`, and the original is backed up |

If LuaLaTeX reports `no writeable cache path` in a restricted environment, point the font cache at a writable temporary directory for that command only:

```bash
PRISM_TEX_CACHE="$(mktemp -d)"
TEXMFCACHE="$PRISM_TEX_CACHE" TEXMFVAR="$PRISM_TEX_CACHE" XDG_CACHE_HOME="$PRISM_TEX_CACHE" \
  scripts/latex-paper.sh PAPER_DIR --engine lualatex
```

The same environment variables work with the note and review wrappers; there's no need to change system or global TeX configuration.

Example requests for Codex: "Use this repository's paper-latex to initialize a Nature template for me, then compile and check the main text and the supplement", or "Adjust this wide table following the layout guide, keeping every value and conclusion". The desktop app's built-in editor handles local multi-file projects; use the root wrappers to get the temporary builds, strict checks and rebuild scripts described here.

Run `scripts/latex-paper.sh --version` to see the version number and release date. All four commands read the same `vX.Y.Z YYYY-MM-DD` line from the root [VERSION](../VERSION) file.

## 6. Installing and updating paper-latex

Run `python3 scripts/install-paper-skill.py` from a full clone. Don't download `skills/paper-latex/` on its own, because it needs the repository's shared implementation. The installer updates an existing Prism entry first; a new install goes to `~/.agents/skills/paper-latex` by default, and `--skills-dir PATH` selects another skills directory. The new entry stays automatically invocable; if it doesn't show up, restart Codex. For how skill directories are discovered, see the [OpenAI docs](https://learn.chatgpt.com/docs/build-skills).

The installer only changes paper-latex. It first backs up the old directory to `prism-skill-backups`, outside the skills directory, and reinstalling the same entry does not create duplicate backups. A non-Prism skill with the same name, or a modified entry, is only backed up and replaced with an explicit `--force`; symbolic links, overlapping paths and concurrent changes stop the installer. Local paths and backups printed by the installer stay on your machine.

In a clone from GitHub, run `git pull --ff-only` to update the templates. The installed entry always points at the current repository and keeps no copy of the templates. After moving the repository, rerun the installer to update the path.
