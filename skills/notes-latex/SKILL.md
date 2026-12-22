---
name: notes-latex
description: Compile one research note (Markdown, TXT or TeX) into a clean PDF with the in-repo Prism workflow, including Chinese and mixed Chinese–English notes. Use for single-file notes; route multi-file paper projects to paper-latex.
---

# Notes LaTeX

Use the Prism checkout to compile a single Markdown, text or TeX note. Preserve the research conclusions and citations. The note template supports mixed Chinese–English text, equations, nested lists, code, simple tables and local PDF, PNG or JPEG images; a complete TeX document keeps its own preamble and dates.

```bash
scripts/prism doctor binding_analysis-20261214.md --as note
scripts/prism build binding_analysis-20261214.md --as note --strict
```

For a new note, use a concise lowercase English topic with underscores between words. An optional date is a separate field, as in `binding_analysis-20261214.md`. Keep existing filenames. Wrapped notes use English dates unless the title or body contains Chinese.

Outside the checkout, call the entry script by its absolute path. The PDF is written next to the source by default; use `--out` for another location. When the user supplies metadata, pass `--title`, `--created-date` or `--updated-date`. When editing TeX in the Codex desktop app, prefer the host's built-in editor and compiler.

After a successful build, `<name>.build-info.json` next to the PDF records the engine, fonts and source file hashes. Check the warnings and representative pages, then give the PDF link and the rebuild command. Only use the generated `prism-build.sh` once you have confirmed it belongs to this note, and keep any conflicting script unless the user asks to replace it. When a build fails, the full log is saved under `~/.cache/prism/failures/`; for debugging, add `--keep-work` and report the kept path. See `--help` for engine, dependency and rebuild options.
