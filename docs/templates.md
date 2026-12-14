# Choosing a paper template

**English** · [简体中文](templates.zh-CN.md)

Pick a template by submission target, then read its detailed guide. Prism versions and upstream versions are tracked separately. "Ready to initialize" means Prism provides writing and build support; the journal's current guidelines remain authoritative for submission. Maintainers check and record word limits, proposal rules and submission rules by hand; a strict build does not certify them.

Use `journal-type-vYYYYMMDD` with underscores within fields, for example `nature_methods-resource-v20261214`. Omit the date to select the default version. Legacy aliases in individual journal guides continue to work with the original wrappers.

```bash
prism templates
prism templates --show advanced_science-review
prism templates --show advanced_science-review --json
```

## Ready to initialize

<!-- prism:template-catalog:start -->
| Guide | Journal / purpose | Publisher | Template names |
| --- | --- | --- | --- |
| [`science_advances`](templates/science-advances.md) | Science Advances | AAAS | `science_advances-research-v20261214` |
| [`chemrev`](templates/chemrev.md) | Chemical Reviews | ACS | `chemrev-review-v20261214` |
| [`jcim`](templates/jcim.md) | Journal of Chemical Information and Modeling | ACS | `jcim-research-v20261214` |
| [`jmc`](templates/jmc.md) | Journal of Medicinal Chemistry | ACS | `jmc-research-v20261214`, `jmc-perspective-v20261214` |
| [`jacs`](templates/jacs.md) | Journal of the American Chemical Society | ACS | `jacs-research-v20261214` |
| [`ddt`](templates/ddt.md) | Drug Discovery Today | Elsevier | `ddt-review-v20261214` |
| [`dyes`](templates/dyes.md) | Dyes and Pigments | Elsevier | `dyes-research-v20261214`, `dyes-review-v20261214` |
| [`ejmc`](templates/ejmc.md) | European Journal of Medicinal Chemistry | Elsevier | `ejmc-research-v20261214`, `ejmc-review-v20261214` |
| [`bioinformatics`](templates/bioinformatics.md) | Bioinformatics | Oxford University Press | `bioinformatics-original-v20261214` |
| [`bib`](templates/bib.md) | Briefings in Bioinformatics | Oxford University Press | `bib-manuscript-v20261214` |
| [`nar`](templates/nar.md) | Nucleic Acids Research | Oxford University Press | `nar-research-v20261214`, `nar-database-v20261214`, `nar-web_server-v20261214` |
| [`rsc_advances`](templates/rsc-advances.md) | RSC Advances | Royal Society of Chemistry | `rsc_advances-research-v20261214`, `rsc_advances-review-v20261214` |
| [`jcheminformatics`](templates/jcheminformatics.md) | Journal of Cheminformatics | Springer Nature | `jcheminformatics-research-v20261214` |
| [`nature`](templates/nature.md) | Nature | Springer Nature | `nature-research-v20261214` |
| [`nature_communications`](templates/nature-communications.md) | Nature Communications | Springer Nature | `nature_communications-research-v20261214` |
| [`nmi`](templates/nmi.md) | Nature Machine Intelligence | Springer Nature | `nmi-article-v20261214`, `nmi-analysis-v20261214`, `nmi-review-v20261214` |
| [`nature_methods`](templates/nature-methods.md) | Nature Methods | Springer Nature | `nature_methods-article-v20261214`, `nature_methods-resource-v20261214`, `nature_methods-analysis-v20261214` |
| [`advanced_science`](templates/advanced-science.md) | Advanced Science | Wiley-VCH | `advanced_science-research-v20261214`, `advanced_science-review-v20261214`, `advanced_science-perspective-v20261214` |
| [`angew`](templates/angew.md) | Angewandte Chemie International Edition | Wiley-VCH | `angew-research-v20261214`, `angew-communication-v20261214`, `angew-review-v20261214`, `angew-minireview-v20261214` |
| [`prism`](templates/prism.md) | Prism | Generic | `prism-manuscript-v20261214` |
<!-- prism:template-catalog:end -->

Every default template initializes offline and supports Chinese and mixed Chinese–English text by default. Journal templates use XeLaTeX, and the generic `prism` template also supports LuaLaTeX. Create a journal project with `--language english` to use pdfLaTeX instead; this does not translate any text or convert existing projects. Bibliography entries are currently English.

Journal drafts are built on the English manuscript structure and layout of each journal. Chinese support only adds CJK fonts and does not apply Prism's generic English and math typesetting. Every template ships a synthetic `examples.tex`. Science Advances merges the supplementary material into `main.tex`; all other templates provide a standalone `supplementary.tex`. Build standalone material and examples with `--no-build-script` to keep the main rebuild script intact.

Sources, article types, writing scope and manual submission notes for each journal live in the template guides linked in the table above, so they are not repeated here.

## Other high-quality official templates

The following are curated pointers. This release does not register them as initialization options and does not promise that they have been build-tested in Prism.

| Family | Good for | Source and notes |
| --- | --- | --- |
| Elsevier `elsarticle` / CAS | Elsevier journals, single- and double-column | [elsarticle](https://ctan.org/pkg/elsarticle), [CAS](https://ctan.org/pkg/els-cas-templates); LPPL. Choose the class for the target journal; existing manuscripts are not switched automatically |
| IEEEtran | Engineering, electronics and computing journals and conferences | [Official CTAN package](https://ctan.org/pkg/ieeetran); LPPL. Use the configuration required by the target venue; an old release date on a stable package does not mean it is less useful |
| ACM `acmart` | ACM journals and conferences | [Official CTAN package](https://ctan.org/pkg/acmart); LPPL. Use the official release for production; format options are set by the venue |
| REVTeX | APS / AIP and other physics papers | [APS official page](https://journals.aps.org/revtex), [CTAN](https://ctan.org/pkg/revtex); LPPL. Keep the class's citation and layout rules |

Template quality is judged by an official source, a clear licence, math and figure capabilities and reproducible builds, not only by how close it looks to the printed journal. New templates are verified in a temporary directory before they are marked as supported, and third-party files of unknown version are never salvaged from old research directories.

## Maintaining upstream versions

Original demos and upstream files are maintained separately. `skills/paper-latex/assets/upstream/manifest.json` records the source, version, size and SHA-256 of every file, and the LICENSE and NOTICE files are copied into new projects along with the files that need them. Upstream files are not covered by Prism's MIT licence.

To update, a maintainer obtains the new version from the official source, checks the licence, keeps the original bytes and attribution, updates the manifest and the exported hashes of the reviewed copyright files, then runs the tests, builds strictly and inspects the pages before releasing it with Prism. Creating or building a project never checks for or downloads updates. Official sample figures and PDFs stay out of the repository, and existing papers are never rewritten when a template is upgraded.

Template fields, layering and the steps for adding a template are in the [maintenance notes](template-registry.md).
