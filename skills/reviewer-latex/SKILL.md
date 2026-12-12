---
name: reviewer-latex
description: Format an existing peer-review draft (Markdown, TXT, DOCX or text-based PDF, in English or Chinese) into an author-facing PDF plus an optional confidential editor-notes PDF. Use to normalize review metadata and Overall, Major and Minor comments without changing the reviewer's scientific judgement.
---

# Reviewer LaTeX

Format an existing review, preserving the reviewer's wording, recommendations and scientific judgement. Supported inputs are Markdown, TXT, DOCX (requires python-docx) and PDFs with a text layer (require pypdf or pdftotext). The mapping of English and Chinese metadata labels and headings is in the [template notes](references/template-notes.md). If the audience of confidential content is unclear, ask the user before exporting.

```bash
scripts/latex-review.sh INPUT --strict
```

Outside the checkout, call the entry script by its absolute path. Add metadata with `--journal`, `--review-id`, `--title` or `--decision`. The author version contains the Overall, Major and Minor comments with continuous item numbering; editor-only content goes into a separate `_editor_notes` file.

Use `--outdir` to choose the output directory, or `--out` to override the author version's path. `--no-compile` exports archival TeX only and needs no compiler. When editing TeX in the Codex desktop app, prefer the host's built-in editor and compiler.

Before delivering, check both outputs, confirm that confidential content appears only in the editor version, and label each link with its audience. If a build fails while an old output remains, report the failure honestly. Only use the generated rebuild script after checking its input and output. See `--help` for engine, date and script options.
