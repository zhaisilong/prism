---
name: notes-latex
description: Compile one research note from Markdown, TXT, or TeX into a clean PDF with the project-local Prism workflow. Use for single-file notes and mixed Chinese-English formatting; route multi-file manuscript projects to paper-latex.
---

# Notes LaTeX

Use the Prism checkout to compile a single Markdown, text, or TeX note. Preserve research claims and citations. The note template handles mixed Chinese and English, math, lists, code, and simple tables. Complete TeX documents keep their own preamble and dates.

```bash
scripts/latex-note.sh SOURCE --strict
```

Run the wrapper by absolute path outside the checkout. The PDF defaults to the source directory. Set `--out` for another destination. Use `--title`, `--created-date`, or `--updated-date` when the user supplies metadata. For TeX editing in Codex desktop, use the host's native editor and compiler when available.

Inspect warnings and representative pages. Link the PDF and identify its rebuild command. Use the generated `prism-build.sh` only after verifying it belongs to this note. Preserve a conflicting script unless replacement was requested. For a failed build, use `--keep-work` when diagnosing the error and report the retained path. Use `--help` for engine, dependency and rebuild options.
