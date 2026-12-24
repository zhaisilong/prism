# Review report template notes

Use these notes to map an existing review onto the maintained parser. Preserve the scientific wording, and keep editor-only comments separate from the author-facing output.

## Metadata

A metadata line consists of a recognized English or Chinese label, `:` or `：`, and a value. Markdown heading markers and common bold-label formats are accepted. English labels are case-insensitive, and bilingual labels are recognized too:

| Field | Recognized labels |
| --- | --- |
| Journal | `Journal`, `期刊`, `期刊名称` |
| Running-head abbreviation | `Journal abbreviation`, `Journal short`, `Journal short name`, `期刊简称`, `期刊缩写` |
| Review round | `Review Round`, `Round`, `审稿轮次`, `轮次` |
| English short title | `Short Title`, `英文短题`, `短标题` |
| Title | `Paper title`, `Manuscript title`, `Manuscript`, `Title`, `论文标题`, `稿件标题`, `标题` |
| Recommendation | `Decision`, `Recommendation`, `建议`, `处理建议`, `审稿建议` |

Put metadata before sections and body text. Command options override header metadata, followed by fields from a structured filename. Supply a journal abbreviation, English short title and positive integer round. Legacy manuscript ID labels are ignored in the header. Keep identifiers in the text only when the reviewer supplied them for that audience. `--date` sets the printed date.

## Heading aliases

- Overall: `Overall`, `Overall Assessment`, `Overall Comments`, `Summary`, `General Comments`, `Comments to Authors`, `总体评价`, `总体意见`, `给作者的意见`
- Major: `Major`, `Major Concerns`, `Major Comments`, `Major Issues`, `Major Revision Concerns`, `Critical Concerns`, `主要问题`, `主要意见`
- Minor: `Minor`, `Minor Concerns`, `Minor Comments`, `Minor Issues`, `次要问题`, `次要意见`
- Editor only: `Notes`, `Note to Editor`, `Notes to Editor`, `Confidential Comments`, `Confidential Comments to Editor`, `Editor Notes`, `给编辑的保密意见`, `致编辑保密意见`

Matching ignores common heading markers and punctuation, and also accepts singular forms of comment, concern and issue, as well as mixed Chinese–English headings. A bare `Recommendation` or `建议` selects the review workflow automatically only when a verdict follows; with `--as review` it is always a decision. An unrecognized ordinary heading stays in the current section, so check its placement before delivery. An unrecognized confidential or editor-only label, or ambiguous confidential metadata, aborts the export; confirm the audience with the user before changing such a label. The message quotes the line. Labels that only name private or unpublished data, such as `Private test set` or `代码不公开`, are ordinary text. Note in particular that a section titled `Notes` is confidential editor material. An inline `Note: ...` or `Notes: ...` in public comments also aborts the export because its audience is unclear.

Major and Minor items are numbered continuously. Decisions and recommendations are confidential even without a separate notes section. In a private section, metadata-like lines and general headings stay private. Only an explicit `Comments to Authors` or `给作者的意见` heading resumes the author report.

## Output

For `jcim-binding_model-r1.md` the default outputs are `jcim-binding_model-r1-author.pdf` and, when needed, `jcim-binding_model-r1-editor.pdf`. `--outdir` selects a directory. `--basename` changes the shared prefix. `--out` specifies the author file and takes precedence. `--no-compile` exports TeX with the same audience suffixes. `--decision` suppresses rebuild script generation to keep the recommendation private.

Keep `.prism/` with the local project. It records ownership and output hashes. An unknown, edited or conflicting output stops publication. When private material disappears, the next successful export of that format moves its verified editor copy to the repository's ignored `trash/`. Share only the verified audience-specific PDF.

## Style

The current template uses a single accent colour, clear metadata and unnumbered section headings. PDF builds use XeLaTeX or LuaLaTeX with the TeX Gyre English fonts; when Chinese is present, the Fandol fonts and the chosen engine's CJK package are layered on. DOCX input requires `python-docx`, and PDF input with a text layer requires `pypdf` or `pdftotext`; these input dependencies apply to TeX-only export as well. Word drafts with tracked insertions, footnotes, equations, text boxes or content controls stop the build; ask the user to accept the changes or paste that content as ordinary text.
