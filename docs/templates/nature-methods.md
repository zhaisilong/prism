# Nature Methods

**English** · [简体中文](nature-methods.zh-CN.md)

`nature-methods` / `journal/nature-methods` is a Prism-maintained writing draft with `article` (default), `resource` and `analysis` types. It uses the standard `article` class, is not an official journal template, and does not claim to reproduce the final published layout.

```bash
scripts/latex-paper.sh --init projects/Papers/my-method --template nature-methods
scripts/latex-paper.sh --init projects/Papers/my-resource --template nature-methods --article-type resource
scripts/latex-paper.sh --init projects/Papers/my-analysis --template nature-methods --article-type analysis
```

The three types focus on a method and its validation, a resource and its availability, and a comparison of existing methods, respectively. The sample content and values are synthetic layout material. Offline initialization uses XeLaTeX by default and supports Chinese and mixed Chinese–English text; `--language english` uses pdfLaTeX. Both modes use BibTeX, and nothing is translated automatically.

The [journal's content types page](https://www.nature.com/nmeth/content) lists the same limits for all three: an abstract of at most 150 words without references; typically 3,000 words of main text (the editors may allow up to 5,000); at most 6 display items; and about 50 references. The main text consists of an untitled introduction, Results, Discussion and Online Methods; Results and Methods use topical subheadings, and Discussion has none. Check the current guidelines and the editors' instructions; Prism does not check submission compliance.

The standalone supplement and Extended Data each have their own numbering; main-text references should match the material actually submitted. The commands below keep the main rebuild script intact, and `examples.tex` builds the same way:

```bash
scripts/latex-paper.sh projects/Papers/my-method --main supplementary.tex --no-build-script
scripts/latex-paper.sh projects/Papers/my-method --main extended_data.tex --no-build-script
```

The [initial submission guidelines](https://www.nature.com/nmeth/submission-guidelines/initial-formatting) accept a compiled PDF without special formatting. The [formatting requirements after acceptance in principle (AIP)](https://www.nature.com/nmeth/submission-guidelines/aip-and-formatting) require a standard document class, a single TeX file, the default Computer Modern font and numeric references embedded in the text, and set specific rules for Extended Data and supplementary material. This draft's BibTeX and bilingual settings are for writing; authors must prepare the final submission files separately according to the guidelines, and Prism does not package them.

Where applicable, check the [Nature Portfolio Reporting Summary requirements](https://www.nature.com/nature/editorial-policies/reporting-standards) and the editors' instructions. A [reference copy of the form](https://www.nature.com/documents/nr-reporting-summary-flat.pdf) is published, but obtain the current fillable version through the journal. The template does not copy or fill in official forms; data and code availability, author contributions, funding and competing interests statements must be completed truthfully.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
