# Nature

**English** · [简体中文](nature.zh-CN.md)

`nature` / `journal/nature` is a Prism-maintained writing draft for Nature itself, created offline by default; Nature Machine Intelligence has its own [`nmi`](nmi.md) entry. The draft uses the standard `article` class rather than the publisher's journal-specific class, and does not claim to reproduce the final published layout.

```bash
scripts/latex-paper.sh --init projects/Papers/my-nature --template nature
scripts/latex-paper.sh projects/Papers/my-nature --strict
```

XeLaTeX is the default and supports mixed Chinese and English; add `--language english` at initialization to use pdfLaTeX. Both modes use BibTeX, and nothing is translated automatically. The figures, tables and examples are synthetic placeholders to be replaced before real use. Build the standalone supplement and `examples.tex` with `--main FILENAME --no-build-script` to keep the main rebuild script intact.

The [Nature initial submission guidelines](https://www.nature.com/nature/for-authors/initial-submission) allow a flexibly organized first draft; the [final submission guidelines](https://www.nature.com/nature/for-authors/final-submission) add requirements for a single TeX file, a standard class and embedded numeric references. The Prism draft does not prepare the final submission package.

The legacy `family/nature-nmi` identifier, existing projects and official `sn-jnl` projects remain supported. Importing a local official ZIP explicitly is described in [Advanced usage](../reference.md). Use `--template nmi` for new NMI projects.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
