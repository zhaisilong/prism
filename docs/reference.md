# Advanced usage and troubleshooting

**English** · [简体中文](reference.zh-CN.md)

For everyday work, the [three-step guide](guide.md) is all you need. This page covers the Nature package import, supplementary material, troubleshooting and maintenance details; per-journal details are in the [template guides](templates.md).

## Configuration and checks

New papers have a `prism.toml` with `name`, `template` and `language` in `[project]`, `main` and optional `supplementary` in `[documents]`, `engine` and `strict` in `[build]`, and `file` in `[bibliography]`. Paths stay inside the project. Template and language must agree with `prism-template.json`. New projects set `strict = true`; set it to `false` for early drafts. `[bibliography] file` names the expected snapshot for `prism doctor`; the build itself uses whatever databases the TeX source selects. A pinned template date older than the registered one only prints a warning, because the project keeps its own copy of the template files, and the build record notes both names. Explicit `--engine`, `--strict`, `--no-strict` and `--main` take precedence. `--all` builds main and standalone supplementary documents and keeps the main rebuild script. The TeX source selects the databases and styles whose hashes appear in the build record.

`prism doctor PATH` checks local dependencies, names, braces, environments, linked files, labels and citation keys without writing or compiling. Dynamic macros can escape static checks. Compile to verify the result. Doctor does no content review. Warnings alone return 0, failed checks return 1 and usage errors return 2. Existing scripts remain available and older projects require no TOML file.

## 1. Starting from a paper

```bash
prism --version
prism templates
scripts/latex-paper.sh --check-deps
prism init projects/Papers/peptide_affinity --template prism-manuscript
prism build projects/Papers/peptide_affinity --strict
```

The default `prism` template uses `article` and suits English or mixed Chinese–English drafts. Edit the author information in `main.tex`, the body in `sections/` and the references in `references.bib`. Initialization stops if the target directory is not empty; only an explicit `--force` backs up the whole directory and replaces it.

Figure, table and equation examples are collected in `examples.tex`, so you can copy the snippets you need without carrying every demo in the real manuscript:

```bash
prism build projects/Papers/peptide_affinity \
  --main examples.tex --strict --no-build-script
prism build projects/Papers/peptide_affinity \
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
prism init projects/Papers/nmi_paper --template nmi-article
prism build projects/Papers/nmi_paper --check-deps
prism build projects/Papers/nmi_paper --strict
```

Use `--template nature` for Nature itself and `--template nmi` for Nature Machine Intelligence. Both create a Prism-maintained standard `article` draft offline by default. The main text, bibliography and standalone supplement are `main.tex`, `references.bib` and `supplementary.tex`; XeLaTeX and BibTeX are used by default for mixed Chinese–English text. For the English build mode, add `--language english` at initialization. The legacy `family/nature-nmi` identifier and existing `sn-jnl` projects remain supported and are not converted.

If you need the official `sn-jnl` / `sn-nature` layout, get the [pinned original ZIP](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12) from the [official author support page](https://www.springernature.com/gp/authors/campaigns/latex-author-support) and import it explicitly into a new directory:

```bash
prism init projects/Papers/nature_official --template nature-research \
  --template-source path/to/official-template.zip
```

The import only reads local files and never downloads anything. The original ZIP's SHA-256 must match; a repackaged archive or an Overleaf export is not the same as the original package. A failed import does not touch the target. The official ZIP, class and styles stay in the generated local project under their upstream licence. The official class already sets the bibliography style, so `natbib` and Prism's font layout are not loaded again.

A first draft usually doesn't need to imitate the printed layout. Check and prepare the final submission requirements separately; this release does not export final submission packages. See the [Nature guide](templates/nature.md) and the [NMI guide](templates/nmi.md); for specific article types and submission stages, the journals' current official requirements are authoritative.

## 3. Figure-, table- and equation-heavy papers

Layout rules for figures, tables and equations are collected in the [layout guide](../skills/paper-latex/references/layout.md) and not repeated here. In short: prefer vector PDF figures; adjust column widths before resorting to landscape pages for wide tables; all example data is synthetic and must be replaced before delivery. Copyable demos are in each template's `examples.tex`.

## 4. Notes and existing reviews

```bash
prism build binding_analysis.md --as note --strict
prism doctor jcim-binding_model-r1.md --as review
prism build jcim-binding_model-r1.md --as review --strict
```

For Markdown and text files, `prism build` and `prism doctor` recognize reviews by a `journal-title-rN` filename, leading review metadata (round, journal abbreviation or review ID), or a major or minor heading plus another review heading. A decision or editor-only label anywhere in the draft also selects the review workflow. `Recommendation` or `建议` does so only when a verdict follows, such as "Major revision" or "小修后接收", so advice in an ordinary note stays a note. A plain `Note:` or `Notes` heading alone leaves the file in note mode.

Use `--as review` when in doubt. Missing review details stop the build before compilation, and the message names `--as note` when Prism chose the review workflow from the text. Use `--as note` only when the entire file can appear in a single PDF. Place metadata before the first paragraph. Keep the English short title stable across rounds and supply a positive round number.

Markdown, text and TeX input must be UTF-8, or UTF-16 with a byte order mark. Prism stops on other encodings such as GBK or Big5, because a wrong guess could hide a confidential heading.

Dates for the note header come from `Created:` and `Updated:` lines, or `创建日期` and `更新日期`, in the block of `Label: value` lines at the top, before or after the title. Only calendar dates such as `2026-12-24` or `2026年12月24日` count. Every other line stays in the text.

Notes and reviews share one Markdown renderer. It supports headings, bold and italic text, links, code, equations, pipe tables, quotes, fenced code with backticks or tildes, and lists nested up to four levels. Single `*` and `_` inside a word stay literal, as in `HLA-A*02:01`. Notes embed local PDF, PNG and JPEG images, shrunk to the page when needed. An image alone in its paragraph uses its alt text as caption. Missing, remote and other image types appear as `[Image: ...]` with a warning, and `--strict` stops the build. Reviews never embed images and show the same placeholder.

In reviews, a line is a heading when it has Markdown marks, is entirely bold, or stands alone between blank lines and reads like a title. A numbered point may wrap over several lines. A short title directly above its explanation becomes the heading of the point.

Word drafts keep automatic numbers and bullets, and merged table cells are read once. The build stops when the draft has tracked insertions, footnotes, equations, text boxes or content controls, because their text would be missing from the report. Accept the changes or paste the content as ordinary text.

```text
Journal Short: JCIM
Short Title: binding_model
Review Round: 1
Paper Title: Example manuscript
Decision: Major Revision

## Comments to Authors
Please clarify the validation protocol.

## Confidential Comments to Editor
Please check the accompanying disclosure.
```

`--journal-short`, `--short-title` and `--round` take precedence over metadata, followed by the structured filename. The author report `jcim-binding_model-r1-author.pdf` shows the round. Decisions and private comments appear only in `-editor.pdf`. A title inside private notes cannot change public metadata. Only an explicit `Comments to Authors` heading or its Chinese counterpart resumes public comments. Ambiguous private labels stop export. So does an inline `Note: ...` in public comments, because its audience is unclear: use `Comments to Editor:` for a private comment, or rephrase it for the authors. `--decision` suppresses rebuild script generation.

Use `--outdir` for a directory, `--out` for an explicit author path or `--no-compile` for TeX. Keep `.prism/` locally. Unknown, edited or conflicting outputs block replacement. To recover, keep the original files and their `.prism/` records together. Omit `--out` and rebuild with `--outdir` pointing to a new, empty directory. When private material is removed, a successful rebuild of the same format retires its verified editor copy to the repository's `trash/`. Inspect each audience's file separately. See the [review template notes](../skills/reviewer-latex/references/template-notes.md).

## 5. Rebuilding, troubleshooting and using Prism from Codex

Once the main text has built successfully and produced its `prism-build.sh`, you can run:

```bash
cd projects/Papers/peptide_affinity
./prism-build.sh
```

The script records the inputs, outputs and effective options, but no absolute local paths. It locates Prism through `PRISM_PROJECT_DIR` first, then by walking up the directory tree (checking each directory itself, then its `prism/` subdirectory). Projects under `projects/…` and standalone projects next to `prism/` (such as `../first_paper`) are therefore found automatically; elsewhere, set `PRISM_PROJECT_DIR`. If the repository cannot be found, the script says so clearly.

An old `prism-build.sh` generated before the upgrade depends on the removed `skills/*/scripts/` and will wrongly report the repository as invalid. Rebuild once with the new wrapper (`scripts/latex-paper.sh <project-dir>`) to refresh it in place; `--force-build-script` is not needed. If you used `--no-build-script`, or an unrelated script with the same name was kept, run the actual wrapper command directly, for example `prism build projects/Papers/peptide_affinity --strict`, and don't treat a kept unrelated script as the entry point for the current output. After moving the repository, point `PRISM_PROJECT_DIR` at the new location or rerun the installer; don't look for this project's implementation in a global skill.

| Problem | What to do |
| --- | --- |
| Compiler or package not found | Run the wrapper's `--check-deps` and install the missing TeX Live dependencies it reports |
| Official Nature project is missing its class/BST | Initialize a new directory from the matching official package and check the original files you need; don't overwrite the original paper |
| `??` references or undefined citations | Check labels, citation keys, the `.bib` file and bibliography paths; `latexmk` runs as many passes as needed |
| Wide table or equation overflows | Adjust line breaks, column widths or equation splitting, rerun with `--strict` and check the PDF. Strict builds tolerate up to 3 pt; `--overfull-limit` changes this |
| Need the log of a failed build | For compile errors and failed strict checks, the error message gives the location of the full log (by default `~/.cache/prism/failures/`; change it with `PRISM_FAILURE_LOG_DIR`). You can also add `--keep-work` to keep the temporary directory. The previous PDF is kept |
| Existing `prism-build.sh` was not replaced | Check whether it is your own script; if you do want to replace it, use `--force-build-script`, and the original is backed up |

Builds never read `latexmkrc` files, neither your own nor the project's, because they are Perl code that can run any command. Set the engine in `prism.toml` or with `--engine`. A project that needs custom latexmk rules has to be built with latexmk directly.

If LuaLaTeX reports `no writeable cache path` in a restricted environment, point the font cache at a writable temporary directory for that command only:

```bash
PRISM_TEX_CACHE="$(mktemp -d)"
TEXMFCACHE="$PRISM_TEX_CACHE" TEXMFVAR="$PRISM_TEX_CACHE" XDG_CACHE_HOME="$PRISM_TEX_CACHE" \
  scripts/latex-paper.sh PAPER_DIR --engine lualatex
```

The same environment variables work with the note and review wrappers; there's no need to change system or global TeX configuration.

Example requests for Codex: "Use this repository's paper-latex to initialize a Nature template for me, then compile and check the main text and the supplement", or "Adjust this wide table following the layout guide, keeping every value and conclusion". The desktop app's built-in editor handles local multi-file projects; use the root wrappers to get the temporary builds, strict checks and rebuild scripts described here.

Run `prism --version` to see the version number and release date. All four commands read the same `vX.Y.Z YYYY-MM-DD` line from the root [VERSION](../VERSION) file.

## 6. Installing and updating skills

See the [installation guide](install.md). Each invocation updates one entry. Select `notes-latex`, `reviewer-latex` or the default `paper-latex` with `--skill`. Choose a location with `--skills-dir`. Modified or unrelated skills require `--force`. Project, rebuild script, retired editor copy and skill backups stay in the checkout's ignored `trash/`, even when the project is on another drive. Repeat installation after moving the checkout.
