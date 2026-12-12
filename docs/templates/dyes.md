# Dyes and Pigments

**English** · [简体中文](dyes.zh-CN.md)

`dyes` / `journal/dyes-and-pigments` provides Prism-maintained `research` (default) and `review` skeletons for Elsevier's Dyes and Pigments. It is a submission draft, not an official journal-specific template, and does not claim to reproduce the final published layout.

```bash
scripts/latex-paper.sh --init projects/Papers/my-dyes --template dyes
scripts/latex-paper.sh --init projects/Papers/my-review --template dyes --article-type review
```

The draft is modelled on Elsevier's [Overleaf `elsarticle` generic template](https://www.overleaf.com/latex/templates/elsevier-article-elsarticle-template/vdzfjgjbckgz) and reuses `elsarticle` and `elsarticle-num` from your local TeX distribution. Numeric citations follow order of appearance and support DOIs; this is a drafting configuration, so check the journal requirements before submission. Initialization needs no network. XeLaTeX is the default and supports mixed Chinese and English; create the project with `--language english` to use pdfLaTeX. Both modes use BibTeX, and nothing is translated automatically.

The research skeleton organizes the introduction, design and synthesis, characterization, results and discussion, and conclusions. The review skeleton uses thematic sections, critical comparison and outlook. Figures, tables, schemes and equations are synthetic layout examples, not research results; replace them with content the authors have verified. The supplement `supplementary.tex` builds separately, with S numbering for pages, figures, tables and equations. The graphical abstract `graphical_abstract.tex` and `highlights.txt` are optional writing aids that can be deleted; they do not represent verified mandatory submission items.

```bash
scripts/latex-paper.sh projects/Papers/my-dyes --main supplementary.tex --no-build-script
scripts/latex-paper.sh projects/Papers/my-dyes --main graphical_abstract.tex --no-build-script
```

`examples.tex` builds the same way. `--no-build-script` keeps the main rebuild script intact.

The [official journal page](https://shop.elsevier.com/journals/dyes-and-pigments/0143-7208) describes the scope and excluded topics, and asks review authors to submit a [proposal form](https://legacyfileshare.elsevier.com/promis_misc/dypi-review-paper-proposal.docx) for editorial approval before submission. When checked on 2026-11-10, the [guide for authors](https://www.sciencedirect.com/journal/dyes-and-pigments/publish/guide-for-authors) returned HTTP 403, so specific requirements such as abstract length, graphical abstract and highlights have not been verified against it; check it again before submission. The template does not submit proposals or check submission compliance.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
