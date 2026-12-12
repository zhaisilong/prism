# Advanced Science

**English** · [简体中文](advanced-science.zh-CN.md)

`advanced-science` / `journal/advanced-science` targets Wiley-VCH's Advanced Science and provides three original skeletons: `research` (default), `review` and `perspective`. It uses a plain single-column `article` layout (A4, 11 pt, 25 mm margins). Chinese mode only adds CJK fonts; the English and math typesetting are unchanged. Initialization is offline. XeLaTeX is the default; `--language english` switches to pdfLaTeX. Both modes process English references with BibTeX, and nothing is translated automatically.

The draft follows the first-submission Free Format and the manuscript content requirements in the [official author guidelines](https://advanced.onlinelibrary.wiley.com/hub/journal/21983844/author-guidelines), checked on 2026-11-08. The [official LaTeX ZIP](https://advanced.onlinelibrary.wiley.com/pb-assets/assets/vch/msp/LaTeX-template-1782154981423.zip) returned HTTP 403 during that check, so its class, fonts and redistribution licence are unverified. The repository therefore does not mirror it, and it does not reuse Angew's legacy two-column class for this journal. This skeleton does not claim to reproduce the official class or the final published layout.

| Article type | Main text focus |
| --- | --- |
| `research` | Introduction, Results and Discussion, Conclusion, Experimental/Methods; a Statistical Analysis placeholder closes the methods, to be filled in from the actual study |
| `review` | Thematic sections, critical comparison, knowledge gaps, and Challenges and Outlook; no experiments or search history are pre-filled |
| `perspective` | Background, core argument and evidence, open or contested questions, and future directions |

All three types prompt for an abstract of at most 200 words and 3–7 keywords, and include placeholders for funding, conflict of interest and data availability statements. If the work involved ethics approval or informed consent, fill in the confirmed details. Reviews may be submitted unsolicited; Perspectives are usually invited by the editors. Author photographs and biographies for Reviews and Perspectives are optional and their placeholders can be removed. Biographies should be at most 100 words, describe real experience and research interests, and not list counts of awards, papers or patents.

The last page of the main text holds the table-of-contents (TOC) entry. The text should be 50–60 words, written for a general audience in the third person, and summarize the actual content. The default image box is **55×50 mm**, and a comment explains how to switch to **110×20 mm**. Replace it with an original image you hold the rights to. Figures, tables, schemes and equations in the main text are synthetic layout examples. Keep in-figure text legible at final size, and preserve the real data, units, labels and precision when you replace the examples.

Each type has its own `supplementary.tex`, whose first page carries the title, authors and a table of contents, followed by methods detail, additional comparisons or supporting arguments as fits the article type. Pages, figures, tables, schemes and equations use S numbering, which is a Prism writing convention. Build it with `--main supplementary.tex --no-build-script`, and the shared display examples with `--main examples.tex --no-build-script`; both keep the main rebuild script intact.

`prism-wiley-numeric.bst` maintains a generic numeric citation style based on Prism's existing licensed adaptation. It keeps the original terms, and Prism's modifications are under LPPL 1.3c or later. In-text citations use inline square brackets, as the current guidelines specify, numbered in order of first citation. Each number refers to one work, with the full article title, journal name and DOI link. Up to six authors are listed in full; beyond six, the first three are followed by et al. Provide accurate English entries, because nothing is looked up automatically. The style gives consistent draft citations; the journal handles final reference formatting. Angew's existing citation resources are unaffected.

Build the standalone examples with `scripts/latex-paper.sh PROJECT --main examples.tex --no-build-script`. The template provides writing and build support only; authors must check the current journal guidelines before submission. Word limits, proposals and submission rules are not checked automatically.

[Back to template catalog](../templates.md) · [Everyday use](../guide.md) · [Advanced usage](../reference.md)
