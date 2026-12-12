# Journal of Medicinal Chemistry

**English** · [简体中文](jmc.zh-CN.md)

`jmc` / `journal/journal-of-medicinal-chemistry` provides two original Prism drafts, `research` (default) and `perspective`. JMC does not mandate a template. This draft uses `article` with `achemso` / BibTeX from your TeX distribution: Letter paper, 12 pt, 1-inch margins, single column, double spacing and unnumbered section headings. Initialization is offline. XeLaTeX is the default and supports mixed Chinese and English; `--language english` uses pdfLaTeX. Chinese support only adds CJK fonts; it does not translate and does not replace the English or math typesetting.

```bash
scripts/latex-paper.sh --init projects/Papers/my-jmc --template jmc
scripts/latex-paper.sh --init projects/Papers/my-perspective --template jmc --article-type perspective
```

Checked against the [JMC author guidelines](https://researcher-resources.acs.org/publish/author_guidelines?coden=jmcmar) on 2026-11-08. The research main text has Introduction, Results and Discussion, Conclusion and Experimental sections. Synthetic procedures for all target compounds belong in the main-text Experimental section, not only in the SI. Authors supply purity, characterization, the actual assay conditions, errors, replicate counts and any applicable ethics statements; the template does not pre-fill claims that purity requirements are met. Submission requirements such as SMILES and associated data files are described in the official guidelines; this draft does not generate data tables or submission packages.

For review-style writing, JMC's official name is **Perspective**: built around a topic, it offers teaching points, critical comparison, limitations and future directions, rather than a pre-filled exhaustive literature search. Perspectives are usually invited by the editors, and unsolicited authors are advised to contact the editors first. Both types prompt for an abstract of about 150 words. A Perspective includes placeholders, before the references, for author biographies of fewer than 125 words each, to be filled with real experience. The main guidelines and the linked legacy Perspective document give different length guidance, so this draft does not fix page or reference limits.

The last page of both types has an **80×42 mm** box labelled **Table of Contents graphic**, which leaves margin inside the maximum area in the [ACS TOC graphics guidelines](https://pubsapp.acs.org/paragonplus/submission/toc_abstract_graphics_guidelines.pdf). Replace it with your own original image and check that labels are legible at final size. The main text includes synthetic schemes, chemical structures, an SAR table, values with errors, and figure, table and equation cross-references, all purely as layout demonstrations.

Citations are numbered in order of first appearance, shown as superscripts in the text, with full article titles and clickable DOIs. The draft explicitly uses `achemso`'s default author truncation: up to 15 authors in full, and the first author plus et al. beyond 15. This is the draft's citation configuration, not an automatic journal compliance rule. Authors must supply accurate journal abbreviations, titles and other English entry details. The build continues to isolate ACS control files so that a same-named `.bib` in the manuscript directory is neither overwritten nor misread.

The first page of the standalone `supplementary.tex` carries the title, authors and a table of contents, and pages, figures, tables, schemes and equations use S numbering. Build it with `scripts/latex-paper.sh PROJECT --main supplementary.tex --no-build-script`; the shared `examples.tex` likewise uses `--main examples.tex --no-build-script`, which keeps the main rebuild script intact. Fill the SI only with material that actually accompanies the paper, and do not invent experiments or review work.

The template provides writing support and reproducible PDFs; a strict build does not certify word counts, editorial invitations, data quality or final submission requirements.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
