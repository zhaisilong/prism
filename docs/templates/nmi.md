# Nature Machine Intelligence

**English** · [简体中文](nmi.zh-CN.md)

`nmi` / `journal/nature-machine-intelligence` is a Prism-maintained offline writing draft with `article` (default), `analysis` and `review` types. Nature itself uses the [`nature`](nature.md) entry. The draft is not an official journal-specific class and does not claim to reproduce the published layout.

```bash
scripts/latex-paper.sh --init projects/Papers/my-nmi --template nmi
scripts/latex-paper.sh --init projects/Papers/my-analysis --template nmi --article-type analysis
scripts/latex-paper.sh --init projects/Papers/my-review --template nmi --article-type review
```

An Article centres on a research question and its evidence, an Analysis on systematic analysis, and a Review on literature synthesis and critical discussion. All figures, tables, values and examples are synthetic placeholders, not research results. XeLaTeX is the default and supports Chinese and mixed Chinese–English text; add `--language english` at creation to use pdfLaTeX. Both use BibTeX, and nothing is translated automatically.

Build the standalone supplement with `scripts/latex-paper.sh PROJECT --main supplementary.tex --no-build-script`, and the shared examples with `--main examples.tex --no-build-script`, to keep the main rebuild script intact.

See the [content types](https://www.nature.com/natmachintell/content), the [initial submission guidelines](https://www.nature.com/natmachintell/submission-guidelines/initial-formatting) and the [formatting requirements after acceptance](https://www.nature.com/natmachintell/submission-guidelines/aip-and-formatting). When checked on 2026-11-11, these pages redirected to a login when accessed directly, so the article type information is based on the search index of the official pages; recheck the current requirements before submission. Prism does not assess submission compliance or prepare the final submission package.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
