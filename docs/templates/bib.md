# Briefings in Bioinformatics

**English** · [简体中文](bib.zh-CN.md)

BIB uses the [OUP authoring template](https://ctan.org/pkg/oup-authoring-template) 1.5 (2026-07-14) with the options `unnumsec,webpdf,contemporary,large` and the default numeric citations of that release. The `numbered` option from the old journal configuration table interferes with numbering in the new class, so it is omitted. Initialization verifies and copies the pinned class and copyright files stored in the repository; advanced users can still import the pinned official ZIP with `--template-source`. The main text uses the official two-column layout, and the standalone supplement uses a single-column `article`. References use `unsrt`, numbered in order of first citation. The [BIB author guidelines](https://academic.oup.com/bib/pages/author-guidelines) and the [OUP template notes](https://academic.oup.com/pages/for-authors/journals/preparing-and-submitting-your-manuscript) are authoritative for the final format. Upstream files are redistributed under their original licence; the sources, README, upstream manifest and trimming notes live in `assets/upstream/oup/1.5/`.

Build the standalone examples with `scripts/latex-paper.sh PROJECT --main examples.tex --no-build-script`. The template provides writing and build support only; authors must check the current journal guidelines before submission. Word limits, proposals and submission rules are not checked automatically.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
