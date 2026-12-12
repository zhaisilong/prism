# Bioinformatics

**English** · [简体中文](bioinformatics.zh-CN.md)

The Bioinformatics Original Paper draft shares the repository's pinned OUP 1.5 class with BIB. It uses `oup-abbrvnat.bst` for `namedate` author–year citations and provides a structured abstract. With `contemporary,large` a single column measures about 89.5 mm, whereas the [journal guidelines](https://academic.oup.com/bioinformatics/pages/author-guidelines) specify 86 mm, so the draft does not promise the final column width or submission format. The upstream class may report `Unused global option(s)`, but testing confirms that the two-column layout and author–year citations take effect. Projects are created offline by default; `--template-source` is only for explicitly importing the same official ZIP.

Build the standalone examples with `scripts/latex-paper.sh PROJECT --main examples.tex --no-build-script`. The template provides writing and build support only; authors must check the current journal guidelines before submission. Word limits, proposals and submission rules are not checked automatically.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
