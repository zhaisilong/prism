# Using Prism

**English** · [简体中文](guide.zh-CN.md)

If you use a Prism workspace, first link your research directories as described in the [workspace layout](../ARCHITECTURE.md). Run the commands below from the `prism/` repository; source files can live anywhere.

## Notes and reviews

```bash
prism build projects/Notes/binding_analysis-20261214.md --as note --strict
prism build projects/Reviews/jcim-binding_model/jcim-binding_model-r1.md --as review --strict
```

A review draft may contain comments meant only for the editor. Before sending the author version, confirm that confidential sections appear only in the separate editor file. Use `--no-compile` to export TeX without building a PDF.

## Paper authorship

Store author details you reuse across projects in `../informations/authors.csv`, next to the repository. The header may include `name,email,affiliation,orcid,notes,github_email`. When you use paper-latex, name the authors and their order, or point it to a different CSV file. The skill fills in author information following the structure of the chosen journal; the build commands only compile the bylines already in the manuscript.

## Paper templates

Prism starts from each target journal's English manuscript structure and layout, with Chinese and mixed Chinese–English text supported by default. Chinese support mainly adds CJK fonts and keeps the original English and math typesetting. You can draft in Chinese and later turn the text into an English submission; nothing is translated automatically.

- Titles, authors, body text, captions and supplementary material all support Chinese. Default section headings are in English and can be edited.
- Bibliography entries are currently English only.
- Add `--language english` when creating a journal project to select the English build mode. It does not translate anything, and existing projects are not converted.

You can also simply ask Codex (or another coding agent with the skill installed):

> Use $paper-latex to create a paper from the Nature template in `projects/Papers/peptide_affinity` and compile it.

Before the first use, run `.venv/bin/python scripts/install-paper-skill.py` from a full clone of the repository to install the skill entry (see the [installation guide](install.md)).

To do it yourself, follow the three steps below from the Prism root directory.

## 1. Choose a template and create the project

Use lowercase English words joined by underscores within a field. Hyphens separate fields. The format is `journal-type-vYYYYMMDD`. Omit the date to select the current default. Initialization pins the resolved name in `prism.toml`.

```bash
prism templates --group-by publisher
prism templates --show nature_methods-resource
prism init projects/Papers/peptide_affinity --template jacs-research
```

See the [catalog](templates.md) for all article types. Use `nature-research` for Nature and `nmi-article` for Nature Machine Intelligence. Separate content from layout in new papers. Keep existing projects intact.

## 2. Write the content

Open the project folder and edit:

- `main.tex`: title, authors and main text. In the Prism template the body lives in `sections/`.
- `references.bib`: the bibliography.
- `supplementary.tex`: supplementary material, when you need it. Science Advances keeps its supplementary material in `main.tex`.

See `examples.tex` for figure, table and equation patterns. Replace all sample text and data in the template before real use.

For an existing manuscript, you can say: "Use $paper-latex to reformat this paper for the JACS template, fix the inherited figure and table formatting, keep the content and data, and show me a preview on a copy first." The agent adjusts each element to the target template. Fonts inside images can only be changed reliably if you have the editable source figures.

Name new figures and tables `fig-01-model_overview.pdf`, `fig-s01-binding_distribution.pdf` and `tab-01-performance.tex`. Use the local `references.bib` for both main and supplementary documents. Preserve cited keys.

## 3. Build the PDF

```bash
prism doctor projects/Papers/peptide_affinity
prism build projects/Papers/peptide_affinity --all
```

Open `main.pdf` in the project folder; `main.build-info.json` next to it records the engine, fonts and source file hashes of the build. Repeat this step after each change.

For a standalone supplement:

```bash
prism build projects/Papers/peptide_affinity --main supplementary.tex --no-build-script
```

This writes `supplementary.pdf` to the same directory and keeps the main rebuild script. Build a standalone graphical abstract or the examples the same way, giving the actual file name.

You can hand further tasks to Codex, such as "compile the supplement", "lay out this wide table more clearly" or "fix the build error". Importing official templates, notes, reviews and troubleshooting are covered in [Advanced usage](reference.md).
