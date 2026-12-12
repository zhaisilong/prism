# Review report template notes

Use these notes to map an existing review onto the maintained parser. Preserve the scientific wording, and keep editor-only comments separate from the author-facing output.

## Metadata

A metadata line consists of a recognized English or Chinese label, `:` or `：`, and a value. Markdown heading markers and common bold-label formats are accepted. English labels are case-insensitive, and bilingual labels are recognized too:

| Field | Recognized labels |
| --- | --- |
| Journal | `Journal`, `期刊`, `期刊名称` |
| Running-head abbreviation | `Journal abbreviation`, `Journal short`, `Journal short name`, `期刊简称`, `期刊缩写` |
| Manuscript or review ID | `Review ID`, `Reviewer ID`, `Review number`, `Manuscript number`, `Manuscript ID`, `MS number`, `稿件编号`, `审稿编号` |
| Title | `Paper title`, `Manuscript title`, `Manuscript`, `Title`, `论文标题`, `稿件标题`, `标题` |
| Recommendation | `Decision`, `Recommendation`, `建议`, `处理建议`, `审稿建议` |

The first non-empty recognized value is used, and metadata options given explicitly on the command line take precedence over parsed values. Missing fields keep an obvious "not specified" placeholder; never invent a journal, title, ID or recommendation. `--date` sets the printed date independently of the source metadata.

## Heading aliases

- Overall: `Overall`, `Overall Assessment`, `Overall Comments`, `Summary`, `General Comments`, `Comments to Authors`, `总体评价`, `总体意见`, `给作者的意见`
- Major: `Major`, `Major Concerns`, `Major Comments`, `Major Issues`, `Major Revision Concerns`, `Critical Concerns`, `主要问题`, `主要意见`
- Minor: `Minor`, `Minor Concerns`, `Minor Comments`, `Minor Issues`, `次要问题`, `次要意见`
- Editor only: `Notes`, `Note to Editor`, `Notes to Editor`, `Confidential Comments`, `Confidential Comments to Editor`, `Editor Notes`, `给编辑的保密意见`, `致编辑保密意见`

Matching ignores common heading markers and punctuation, and also accepts singular forms of comment, concern and issue, as well as mixed Chinese–English headings. An unrecognized ordinary heading stays in the current section, so check its placement before delivery. An unrecognized confidential or editor-only label, or ambiguous confidential metadata, aborts the export; confirm the audience with the user before changing such a label. Note in particular that a section titled `Notes` is confidential editor material.

Major and Minor items are numbered continuously. Editor-only comments never enter the author-facing report; they are written to a separate `_editor_notes` file.

## Output

The default output directory is the input file's directory. `--outdir` selects another final output directory, and `--out` overrides the author version's output path; the companion editor notes use that output's file name plus `_editor_notes`.

For PDF input, the author version's default file name gets a `_review` suffix to protect the source PDF. `--no-compile` writes archival TeX instead of a PDF and needs no compiler; in this mode the suffix of an explicit `--out` path is changed to `.tex`. Use `--basename` for a portable output name; it accepts only letters, digits, dots, underscores and hyphens, and must start with a letter or digit. Every successful build also writes `<name>.build-info.json` next to the PDF to record the build environment.

## Style

The current template uses a single accent colour, clear metadata and unnumbered section headings. PDF builds use XeLaTeX or LuaLaTeX with the TeX Gyre English fonts; when Chinese is present, the Fandol fonts and the chosen engine's CJK package are layered on. DOCX input requires `python-docx`, and PDF input with a text layer requires `pypdf` or `pdftotext`; these input dependencies apply to TeX-only export as well.
