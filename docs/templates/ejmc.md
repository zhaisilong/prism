# European Journal of Medicinal Chemistry

**English** · [简体中文](ejmc.zh-CN.md)

`ejmc` / `journal/european-journal-of-medicinal-chemistry` targets Elsevier's European Journal of Medicinal Chemistry and provides two original Prism skeletons, `research` (default) and `review`. The [official journal page](https://shop.elsevier.com/journals/european-journal-of-medicinal-chemistry/0223-5234) confirms that it accepts research papers and critical reviews.

```bash
scripts/latex-paper.sh --init projects/Papers/my-ejmc --template ejmc
scripts/latex-paper.sh --init projects/Papers/my-review --template ejmc --article-type review
```

It uses the [officially supported Elsevier `elsarticle`](https://www.elsevier.com/researcher/author/policies-and-guidelines/latex-instructions) and `elsarticle-num` from your local TeX distribution, as an A4 `preprint,12pt` single-column draft. Citations are numbered in order of first appearance, shown as inline square brackets, with full article titles and clickable DOIs. This configuration is independent of DDT, which keeps its own line spacing and superscript citations. Initialization is offline. XeLaTeX is the default and supports mixed Chinese and English; `--language english` uses pdfLaTeX. Both use BibTeX, and nothing is translated automatically.

When checked on 2026-11-08, the [guide for authors](https://www.sciencedirect.com/journal/european-journal-of-medicinal-chemistry/publish/guide-for-authors) returned HTTP 403. The draft follows the accessible official journal page and Elsevier's LaTeX instructions, and does not turn unverified abstract lengths, invitation procedures, keyword counts or graphical abstract requirements into hard rules. Check the current guide before submission.

The research main text has Introduction, Results and Discussion, Conclusion, and Experimental sections, to be filled with the actual design, synthesis, characterization and biological evaluation. The review uses numbered thematic sections, critical comparison, and Challenges and Outlook, without pre-filled search procedures, conclusions or author experience. The schemes, chemical structures, SAR table, values with uncertainties, multi-panel figure and equations are all synthetic layout examples and must be replaced with real content.

The project includes a standalone `graphical_abstract.tex` with a default landscape box of **120×48 mm**, plus an optional `highlights.txt`. These are Prism writing aids; the box size and placeholders do not represent verified mandatory journal requirements. Build the graphical abstract PDF with `scripts/latex-paper.sh PROJECT --main graphical_abstract.tex --no-build-script`.

The first page of the standalone `supplementary.tex` carries the title, authors and a table of contents, and pages, figures, tables, schemes and equations use S numbering. Fill it with the characterization, additional analyses or supporting evidence that actually accompany the paper. Build it with `--main supplementary.tex --no-build-script`, and the shared display examples with `--main examples.tex --no-build-script`; both keep the main rebuild script intact.

Data availability, author contributions, funding, competing interests and any applicable ethics statements must be supplied truthfully by the authors. The template supports writing and building; it does not package submission sources or certify compliance.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
