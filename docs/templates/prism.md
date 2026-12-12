# Prism generic template

**English** · [简体中文](prism.zh-CN.md)

An original, MIT-licensed Prism draft for general research writing. It borrows the clear heading hierarchy and the figure, table and supplement organization of journal papers, in a single-column layout that is easy to write and review. It is not a submission template for any particular journal. `main.tex` loads the section files in `sections/`. Chinese and mixed Chinese–English text are supported by default, and English and math use Prism's generic fonts and sizes. Journal templates keep their own layouts and do not apply these generic settings. Nothing is translated automatically, and submission compliance is not checked.

In `main.tex`, edit macros such as `\papertitle`, `\runningtitle`, `\paperauthors`, affiliations, corresponding author and keywords, and update the metadata lines for the actual authors and affiliations. Write the abstract and body in the files under `sections/`. Fill in the statements truthfully and delete those that do not apply. All template content is a writing or layout example to be replaced before real use.

The main text includes multi-panel figure and table examples. `examples.tex` goes further, with long captions, wide tables, long tables with repeated headers, alignment of values and uncertainties, multi-line equations and cross-references. Leave room for figures according to caption length, and check that text inside figures is legible at final size. All example numbers are synthetic.

Use XeLaTeX or LuaLaTeX with BibTeX. The standalone `supplementary.tex` has a title page and table of contents, with S numbering for sections, figures, tables, equations and pages; edit its title, authors and content in that file. The supplement uses `placeins` to keep floats in order. Check dependencies with `--check-deps --template prism`. Build the supplement and examples separately while keeping the main rebuild script intact:

```bash
scripts/latex-paper.sh PROJECT --main supplementary.tex --no-build-script
scripts/latex-paper.sh PROJECT --main examples.tex --no-build-script
```

Layout updates apply to newly initialized projects; existing projects are never changed automatically.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
