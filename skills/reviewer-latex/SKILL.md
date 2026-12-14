---
name: reviewer-latex
description: Format an existing peer-review draft (Markdown, TXT, DOCX or text-based PDF, in English or Chinese) into an author-facing PDF plus an optional confidential editor-notes PDF. Use to normalize review metadata and Overall, Major and Minor comments without changing the reviewer's scientific judgement.
---

# Reviewer LaTeX

Format an existing review, preserving the reviewer's wording, recommendations and scientific judgement. Supported inputs are Markdown, TXT, DOCX (requires python-docx) and PDFs with a text layer (require pypdf or pdftotext). The mapping of English and Chinese metadata labels and headings is in the [template notes](references/template-notes.md). If the audience of confidential content is unclear, ask the user before exporting.

For a new review, use the journal abbreviation, a stable English short title of two to five words, and the confirmed round. Reuse the short title across rounds. Separate words with underscores and fields with hyphens. For example, keep `jcim-binding_model-r1.md` in `jcim-binding_model/`. Preserve existing source names and pass overrides when needed. Ask for missing information instead of inventing a round or deriving a title from confidential text.

```bash
scripts/prism doctor jcim-binding_model-r1.md --as review
scripts/prism build jcim-binding_model-r1.md --as review --strict
```

Outside the checkout, call the launcher by absolute path. Use `--journal-short jcim --short-title binding_model --round 1` to override the identity. Keep metadata above the first paragraph. Leave manuscript identifiers out of the header. The author copy ends in `-author.pdf`. Recommendations and confidential comments go only to `-editor.pdf`. Place private content last. Check any transition back to `Comments to Authors` carefully.

Use `--outdir` to choose the output directory, or `--out` to override the author version's path. `--no-compile` exports archival TeX only and needs no compiler. When editing TeX in the Codex desktop app, prefer the host's built-in editor and compiler.

Before delivering, check both outputs, confirm that confidential content appears only in the editor version, and label each link with its audience. If a build fails while an old output remains, report the failure honestly. Only use the generated rebuild script after checking its input and output. See `--help` for engine, date and script options.
