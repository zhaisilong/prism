---
name: reviewer-latex
description: Format an existing academic peer-review draft from Markdown, TXT, DOCX, or a text-based PDF into an author-facing PDF and optional separate confidential editor-notes PDF. Use for restructuring reviewer metadata and Overall, Major, and Minor comments without changing the reviewer's scientific judgment.
---

# Reviewer LaTeX

Format an existing review while preserving the author's wording, recommendation, and scientific judgment. Accept Markdown, TXT, DOCX (python-docx), or a text-based PDF (pypdf or pdftotext). Read the [template notes](references/template-notes.md) to map Chinese or English metadata and headings. Clarify the audience of ambiguous confidential material before export.

```bash
scripts/latex-review.sh INPUT --strict
```

Run the wrapper by absolute path outside the checkout. Supply `--journal`, `--review-id`, `--title`, or `--decision` to fill in supplied metadata. The author copy contains Overall, Major, and Minor comments, with continuous point numbering. Editor-only material goes into the separate `_editor_notes` artifact.

Use `--outdir` for a destination directory or `--out` to override the author-facing path. Use `--no-compile` for persistent TeX without a compiler. For TeX editing in Codex desktop, use the native editor and compiler when available.

Inspect both rendered outputs before delivery. Verify confidential passages occur only in the editor file, and label each link by audience. If a previous output survives a failed build, report the failure. Use the generated rebuild script only after verifying its input and output. Run `--help` for engine, date and build-script options.
