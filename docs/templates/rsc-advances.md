# RSC Advances

**English** · [简体中文](rsc-advances.zh-CN.md)

`rsc-advances` / `journal/rsc-advances` provides Prism-maintained two-column drafts: `research` (default) and `review`. It is modelled on the [Royal Society of Chemistry article template](https://www.overleaf.com/latex/templates/royal-society-of-chemistry-article-template/vffpnxpmxdfz) but uses original Prism typesetting; it is neither the official template nor the final published layout. The redistribution licence of the official template has not been verified, so the repository does not copy its files.

```bash
scripts/latex-paper.sh --init projects/Papers/my-rsc --template rsc-advances
scripts/latex-paper.sh --init projects/Papers/my-review --template rsc-advances --article-type review
```

Both types can be created offline. XeLaTeX is the default and supports Chinese and mixed Chinese–English text; add `--language english` at creation to use pdfLaTeX. Both modes use BibTeX and nothing is translated automatically. Chinese can be used for drafting, but the manuscript must be in English for submission.

The research skeleton has Introduction, Experimental, Results and Discussion, and Conclusion sections; the review uses thematic sections, critical comparison and outlook. Figures, tables, schemes, equations and values are synthetic examples to be replaced before use. Fill in data availability, author contributions, conflicts of interest and other statements truthfully. In-text citations are superscript numbers in order of appearance, using the `rsc` bibliography style from your TeX distribution, configured to show article titles and DOIs.

The end of the main text has an optional TOC entry placeholder. For revised manuscripts, the journal asks for a TOC graphic of at most 8×4 cm as a TIFF of at least 600 dpi, plus one or two sentences of editable text (at most 250 characters) that summarize the main finding rather than describe the image. The placeholder in the main text does not replace the submitted items. The standalone supplement uses S numbering; build it with the command below, which keeps the main rebuild script intact. The shared `examples.tex` builds the same way.

```bash
scripts/latex-paper.sh projects/Papers/my-rsc --main supplementary.tex --no-build-script
```

The [journal author guidelines](https://www.rsc.org/publishing/publish-with-us/publish-a-journal-article/rsc-advances) state that research papers and reviews use the same article template, and that reviews should critically discuss existing literature without unpublished research. LaTeX submissions need the source files and a PDF that includes the figures. Check the latest requirements before submission; Prism does not check submission compliance or package submission files.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
