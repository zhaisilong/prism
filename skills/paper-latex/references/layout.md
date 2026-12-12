# Manuscript layout

Read this when adapting an existing manuscript or adjusting layout, tables or figures. The template and article type the user chose are the target: their document class, maintained companion styles and starter examples define the layout, and any project-level overrides must be checked against them. Prism's generic styles are covered separately at the end.

## Establish the target and scope

- Before editing, read the project metadata, the document class actually used, the preamble, the loaded styles and the rebuild entry point, and identify the main text, supplements, bibliography, figures and cross-document references. An existing supplement may be called `si.tex` or something else.
- Compare against a fresh temporary initialization of the same template, article type and language mode. If the metadata and document class disagree, settle the target before replacing the class; never reinitialize an existing manuscript just to migrate its formatting.
- When asked to align with the target template, proactively fix confirmed legacy conflicts. Preserve scientific wording, values, precision, units, missing-value notation, labels, citation keys and panel labels, and keep intentional semantic settings such as S numbering. For a preview only, copy the needed sources and resources into a temporary project and leave the original files and published PDFs untouched.
- Keep the project's engine and bilingual settings unless the target template requires a change. Chinese support only adds CJK fonts, keeps the template's English and math typesetting, and never translates text. Because builds are English-first with Chinese layered on top, translating a Chinese draft into English leaves the layout structure unchanged.

## Fix inherited overrides

Check both shared styles and local environments for overrides of font family and size, line spacing, page geometry, caption settings, table spacing, fixed dimensions, manual line breaks and float placement. A local companion style affects every figure and table, even when an individual figure looks clean in the source.

Only adjust settings that conflict with the chosen template or make the output hard to read. Don't globally remove `\small`, `\footnotesize`, `\tabcolsep` or every local length: some maintained starter templates use them on purpose. Distinguish caption settings, table body settings and text inside figures. Prefer small, scoped fixes over layering another global style on top of the manuscript. Leave upstream class files unchanged; use a Prism-maintained derivative or a suitable project-level adjustment.

## Tables

- Restore the target template's caption and table body style before optimizing density. Follow its caption placement and put `\label` after the caption. Use the template's table macros when it provides them; Prism-specific macros don't apply to every journal.
- Size tables to the current `\linewidth`, taking single columns, double columns and nested environments into account. Let text columns and long headers wrap before reducing the font size. Where supported, use `tabularx` or explicit column widths, and keep units consistent and row groups meaningful.
- Where compatible, align values and uncertainties with `siunitx`. Set `table-format` from the actual digits and keep the original precision and missing-value notation; for example, `S[table-format=1.3(3)]` accepts `0.385 +- 0.006`.
- If a table is still too wide, use a template-supported spanning `table*`, split it into related subtables, or arrange a suitable landscape page. Keep the content and a consistent style across subtables; don't default to scaling the whole table or using a tiny font.
- Where the template supports it, use `longtable` with repeated headers and continuation notes for multi-page tables, usually in a single-column supplement and never inside a float. Keep table notes at the size and width the template expects.

## Figures and captions

- Prefer vector PDF for plots and diagrams. Keep suitable raster originals and check their effective resolution at final size. Don't rasterize vector figures or stretch images to fill space.
- Where appropriate, replace inherited absolute sizes with explicit widths relative to the current `\linewidth`. If needed, cap the height with `keepaspectratio`, and leave room for the full caption, caption spacing and the template's surrounding space. A fixed fraction of `\textheight` alone cannot accommodate every long legend.
- Keep the caption's scientific content and panel labels, with position, font and spacing matching the target template. Use the template's supported multi-panel layouts so related panels are aligned and readable.
- Check axis labels, legends, units, annotations and panel labels at the final PDF size. Their embedded fonts do not change with the LaTeX fonts. If an editable plotting source is available in the authorized project, adjust the presentation and re-export, keeping the data, calculations, scales and labels unchanged, then check the new figure. Never recreate data or overwrite a flattened figure to imitate a font change.
- Without an editable source, try a larger display width, a template-supported spanning `figure*` or a different panel arrangement, but never crop content. Report any remaining legibility limits honestly, and don't claim that a caption change has fixed them.
- Start with the target template's normal float behaviour. Only remove inherited forced placement or manual spacing once it has been shown to cause problems; check that figures and tables sit near their first reference and that there are no unexplained large gaps.

## Equations, supplements and project builds

- Use `align` for related equations, `split` inside `equation` for one numbered multi-line expression, and `subequations` for a numbered group. Fit the column width while preserving mathematical meaning, symbols, labels and reference targets.
- Most starter templates provide a standalone `supplementary.tex` with S-prefixed counters and its own bibliography. Science Advances instead merges the supplement into the main text. Keep the chosen template's structure and the existing project's actual file names.
- Build a standalone starter supplement with `--main supplementary.tex --no-build-script`, and use the same option for `examples.tex` or a separate graphical abstract so the main rebuild entry is not overwritten. Existing projects with a shared bibliography or custom `all/main/si` steps must keep those steps: a single-target wrapper call may skip generating the reference map. Verify cross-document references against the real build output.
- Nature defaults to the Prism-maintained `article` draft. Existing or explicitly imported `sn-jnl` projects keep their class layout and project engine; don't add `prism-paper.sty` to them. These drafts do not replace the final file preparation the journal requires.

## Generic Prism template only

For `--template prism`, `prism-paper.sty` is a reusable presentation layer. Its A4, 11 pt starter uses TeX Gyre Termes for text and math, Heros for table and caption text, and Fandol for Chinese under XeLaTeX or LuaLaTeX. Captions are 9.5/12.5 pt, table cells 9.5/12 pt and table notes 8.5 pt; these are independent of body line spacing and are not journal template defaults.

Generic tables inherit `\paperTableStyle`; `Y` and `P{width}` provide text columns, and `\paperTableNote` and `\paperPanelTitle` handle table notes and subtable titles. The results section demonstrates top-aligned subfigures and `\paperFigurePlaceholder`. The standalone `examples.tex` contains a longtable with repeated headers, a landscape numeric table and equation examples. With other templates, copy only compatible environments and never inject the generic style wholesale. All demo data and graphics are synthetic, and sample citations are kept only where relevant.

## Verify and deliver

For existing projects, use their build process plus strict checks; for a simple temporary project, use `scripts/latex-paper.sh PAPER_DIR --strict --no-build-script`. A successful strict build only checks for missing glyphs, unresolved references and obvious horizontal overflow; it does not prove template compliance or figure legibility.

At normal reading size, compare against a PDF from the same template: check the first page, the densest figures and tables, long captions, the references, multi-page table headers and representative page breaks. Check both the main text and the supplements, and don't mechanically force the main-text layout onto the supplement. After changing fonts, run each affected engine and language mode, and confirm that no new build intermediates appear in the source directory. After editing, recheck the scientific text, values, citation keys, panel labels and reference resolution.

Deliver the PDF and the actual rebuild command, and summarize the formatting changes and any remaining figure-source limits. Private reports, file names and research-derived examples must never enter public documentation or release assets.
