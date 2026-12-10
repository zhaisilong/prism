# Changelog

## Unreleased

## v0.2.0 — 2026.12.10.1

### 变更（不兼容）

- 删除 `skills/*/scripts/` 下的 `build_support.py`、`build_script.py` 兼容外壳，以及 `PRISM_LATEX_SKILLS_DIR` 覆盖；构建实现只保留在 `scripts/lib/prism_latex/`。
- `prism-build.sh` 不再写入构建机器的绝对路径，只按 `PRISM_PROJECT_DIR`、向上查找、同级 `prism/` 定位仓库。
- 删除未使用的 `atomic_copy` 与 notes、reviewer 中的死导入。
- 文档改为中文为主（AGENTS、公开同步说明、README、SKILL.md 及参考文档），并按单仓库重写；命令行、`--help`、报错和代码注释保持英文。

### 新增

- 每次成功构建在 PDF 旁生成 `<名称>.build-info.json`，记录引擎、latexmk、字体和源文件哈希。
- `latexmk` 默认 `-no-shell-escape`。
- 编译失败时把完整日志保存到 `~/.cache/prism/failures/`（可用 `PRISM_FAILURE_LOG_DIR` 改位置，保留最近 20 份），错误信息给出路径；新增 `--overfull-limit`。
- 新增 GitHub Actions：Python 3.9–3.13 快速测试，以及固定 TeX Live 的完整测试。
- 新增 `tests/workflows/test_provenance.py` 与 CHANGELOG 版本一致性测试。

## v0.1.0 — 2026.12.10

- 三个工作流随同一仓库发布。研究项目和共享作者资料分别存放，公开导出跳过整个本地项目入口。
- 重建脚本可从工作区中的研究目录找到同级 Prism 仓库。命令入口支持设置了 CDPATH 的 Bash 环境。
- 更新笔记、审稿和论文技能的输入、署名和交付说明，以及安装后的首次构建示例。
- 整理模板、期刊、工作流与公开导出的回归测试和快速测试清单。

## 2026.11.27

- 重构模板目录、笔记与审稿解析及公开导出规则，保留原有命令和兼容入口。
- 新增无需 TeX 的快速测试与完整测试入口，补充中文开发说明。

- Added a synthetic author CSV example and kept local author data ignored.
- Allowed the reviewed empty `.codex_rc` in public exports; nonempty content is rejected.

## 2026.11.13

### Added

- Added offline RSC Advances research and review drafts with bilingual and English modes, synthetic examples, supplementary information, and a TOC graphic placeholder.
- Added a dedicated RSC build profile using the TeX distribution bibliography style with isolated control files, article titles, and DOI links.

### Validation

- Passed all 247 regression tests, including offline initialization, complete template builds and RSC citation control-file isolation.
- Strictly compiled synthetic bilingual and English manuscripts and supplementary materials; reviewed representative pages and verified bibliography links, old-PDF protection and clean source directories.
- Validated 20 templates, synchronized documentation and audited the public export boundary.

## 2026.11.11.1

### Changed

- Separated Nature and Nature Machine Intelligence into distinct offline manuscript starters, retaining legacy Nature project metadata and explicit official-package import compatibility.
- Distinguished the JACS and JCIM manuscript drafts and guidance while retaining the shared ACS build and citations.

### Validation

- Passed all 243 regression tests, including legacy Nature identifiers, schema-1 variants and local ZIP import, NMI content profiles, overwrite protection and previous-PDF preservation.
- Strictly compiled synthetic Nature, NMI, JACS and JCIM main texts and supplements in both language modes; checked representative pages, references, source cleanliness and rebuild entrypoints.
- Validated all 19 catalog entries, synchronized the documentation and audited the 236-file public boundary. Research files and unrelated journal assets were not changed.

## 2026.11.11

### Added

- Added offline Nature Methods Article, Resource and Analysis writing drafts, with bilingual XeLaTeX and English pdfLaTeX support.
- Added independent supplementary information and Extended Data examples with separate numbering, plus guidance on the journal's initial and acceptance-in-principle requirements.

### Changed

- Enabled Chinese typesetting in standalone Extended Data documents when initializing bilingual projects, without changing existing starters.

### Validation

- Passed all 236 regression tests; the final supplement heading adjustment was also rechecked in six focused Nature Methods tests.
- Strictly compiled synthetic main texts, supplements and Extended Data for all three content types in both languages, plus shared examples. Checked Chinese text, independent numbering, references, representative pagination, clean source directories and the main rebuild entrypoint.
- Validated all 18 catalog entries, synchronized the documentation and audited the 228-file public boundary. Existing starter assets and private research directories were unchanged.

## 2026.11.10.1

### Added

- Added offline Dyes and Pigments research and review drafts using the existing Elsevier numeric build profile, with mixed Chinese-English support and an English pdfLaTeX option.
- Added synthetic Scheme, spectra, table and equation examples, standalone S-numbered supplementary information and optional graphical abstract and highlights writing aids.
- Documented the Elsevier/Overleaf template source, the journal's review-proposal process and the limits of the currently inaccessible journal-specific author guide.

### Validation

- Passed all 230 regression tests, including six Dyes-specific tests for offline initialization, both article types and languages, protected overwrites, citations, DOI links and failed-build PDF preservation.
- Strictly compiled synthetic main texts and supplements for both article types and languages, plus graphical abstracts and examples; visually checked Chinese text, figures, tables, references and representative pagination. Verified clean source directories and the main rebuild entrypoint.
- Validated all 17 catalog entries and synchronized documentation. Audited the 219-file public boundary; existing journal assets and research files remained unchanged.

## 2026.11.10

### Changed

- Refined the original Prism single-column starter for clearer title metadata, section hierarchy, floats and pagination, while retaining the established manuscript interfaces and mixed Chinese-English support.
- Organized the standalone supplement with a contents page and S-prefixed pages, and added removable code availability and author contribution placeholders. Existing initialized manuscripts are not changed.
- Updated the generic template guide and added focused checks for the revised starter; journal starters and the shared examples remain unchanged.
- Added `placeins` to the Prism dependency profile so supplementary floats stay before their references without forcing a separate page.

### Validation

- Passed the 224-test regression suite; final supplementary pagination and compatibility baselines were rechecked separately after the float refinement.
- Strictly compiled synthetic main texts, supplements and examples with XeLaTeX and LuaLaTeX; inspected long bilingual titles, multiple authors, dense displays, references and supplement pagination. Verified the main rebuild entrypoint and clean source directories.
- Audited the public-file allowlist and verified that research files and the pre-existing untracked PDF remained outside the commit.

## 2026.11.08.3

### Added

- Added offline Journal of Medicinal Chemistry Research/Perspective and European Journal of Medicinal Chemistry Research/Review drafts, bringing the catalog to 16 templates. Both use schema 1, default bilingual XeLaTeX and optional English pdfLaTeX with BibTeX.
- Added synthetic chemistry Scheme, SAR/uncertainty table, multipanel figure and equation demonstrations, independent S-numbered supporting information, JMC last-page TOC graphics and Perspective biographies, and optional EJMC graphical abstract/highlights aids.
- Added dedicated ACS medicinal-chemistry and Elsevier numeric build profiles, retaining ACS control-file isolation and the existing ACS/DDT configurations. JMC uses explicit 15-author first-only truncation; EJMC uses inline square numerical citations, with article titles and DOI links in both.
- Added per-template Chinese guides, source and drafting-policy notices, query/detail roles and synchronized catalog/count blocks. The EJMC guide records the inaccessible author-guide page without inventing journal-specific limits.

### Validation

- Passed all 222 tests without skips, retaining the previous 214 cases and all 42 pre-refactor starter-file contracts. Added eight tests covering aliases, content types, languages, offline initialization, Chinese paths, legacy metadata, backups, missing resources, author/citation boundaries, DOI links, ACS isolation and failed-build PDF preservation.
- Strictly compiled 22 retained synthetic PDFs covering all four new content profiles in both languages, their supplements, shared examples and EJMC graphical abstracts. Rechecked the four JMC main texts after the final widow/orphan controls; normal-scale page review covered Chinese typography, dense Scheme/SAR displays, long captions, biographies, TOC, references and supporting pagination. Verified both new main rebuild scripts and clean source directories.
- Passed offline catalog validation, documentation synchronization checks and all nine wrapper help/version/dependency checks. Audited the exact 209-file public boundary; all 92 prior assets and the compatibility fixture remained byte-identical. Research files stayed untracked, the independent public checkout and global skills stayed unchanged, and no push or remote release was made.

## 2026.11.08.2

### Added

- Added versioned template details (`latex-templates.sh --show NAME --json`) and offline validation of definitions, every content recipe, local resources, licensed upstream hashes and guide links.
- Added explicit documentation synchronization with `sync-template-docs.py --check` and `--write`; generated blocks share the catalog, while submission guidance remains manually maintained.
- Recorded fixed-date renderer and all 42 template/content/language initialization contracts before the refactor.

### Changed

- Split immutable catalog models, build profiles, project configuration, source verification and safe initialization plans into shared modules. Metadata is read once per paper command; schema 1, aliases, legacy Nature variants and ACS isolation remain compatible.
- Moved all three workflow implementations into the shared library, retaining the skill-local compatibility entrypoints. Shared jobs compile without publishing; explicit artifact batches roll back ordinary publication failures, including author/editor PDF and TeX pairs.
- Preserved owned/manual workspace lifetimes, no-compiler TeX export, existing PDF protection and actual rebuild entrypoints.
- Organized all three skills by task, execution, verification and delivery; split venue guidance into 14 pages with legacy anchors preserved. Clarified bilingual review handling and reuse source discovery/UI metadata in the installer.
- Shared temporary environments, fake compilers, PDF extraction and source inventories in tests; registered content profiles drive generic build contracts. Existing template assets and layout bytes remain unchanged.

### Validation

- Passed all 214 tests without skips, retaining all 180 original test cases. Strictly compiled every registered content profile in both languages, its standalone supplement and shared examples, plus NAR graphical abstracts and Prism LuaLaTeX; retained citation-boundary, Science bibliography, ACS isolation and legacy-project checks.
- Verified all 42 starter-file contracts and fixed-date rendered TeX against the pre-refactor baseline. Seven representative PDF pages retained identical geometry, extracted text and page-image hashes. Independently checked bilingual notes, Chinese confidential review outputs and a temporary synthetic manuscript adaptation, including content preservation, pagination, working rebuild scripts and clean sources.
- Audited the exact 194-file public boundary and all 92 unchanged template assets. Verified the independent public checkout, research tracking boundary and global skills remained unchanged. Created only local commits on `codex/refactor-skills` with noreply identity; no push or remote release.

## 2026.11.08.1

### Added

- Added three offline Advanced Science content profiles: Research Article, Review and Perspective, using original single-column article drafts and a shared numeric bibliography adaptation.
- Added journal-specific TOC graphic and text placeholders, independent supporting information, and optional review/perspective biography and portrait slots.

### Changed

- Kept Advanced Science separate from the historical Wiley/Angew rendering profile and from AAAS Science Advances, while reusing schema 1, language profiles and safe initialization.

### Validation

- Passed all 180 regression tests without skips, including eight Advanced Science tests covering three article types, both languages, metadata compatibility, resource checks, bibliography boundaries and failed-build PDF preservation.
- Strictly compiled all six main texts and their independent supplements, plus shared examples in both languages; visually checked first pages, dense displays, biographies, TOC graphics and supplementary pagination. Reinitialized and rechecked four Review/Perspective main texts after the final portrait-slot adjustment.
- Audited the 159-file public boundary, verified all 15 upstream hashes and kept the existing Angew style byte-identical. Used only synthetic temporary projects, preserved clean sources and kept the independent public checkout and global skills unchanged; no push or remote release was made.

## 2026.11.08

### Added

- Added an offline Chemical Reviews regular Review starter using the shared ACS build profile, with a numbered contents page, critical-review structure, author-biography placeholders, a last-page TOC graphic and independent supporting information.
- Configured complete titles, citation-order superscripts, ten-author truncation and DOI links through the installed ACS bibliography package without forking its class or style.

### Maintenance

- Recorded the previously audited maintenance code as a local baseline using the exact public-file list; kept research data and the independent public repository unchanged.

### Validation

- Passed all 172 regression tests without skips, including six Chemical Reviews tests for bilingual and English initialization, strict builds, citation order, ten-author boundaries, DOI links and failed-build PDF preservation.
- Strictly compiled both language modes of the main text, independent supplement and shared examples; visually checked contents pages, figures, tables, biographies, references, the last-page TOC graphic and S-prefixed supplementary pagination.
- Audited all 149 public files, checked wrapper help, versions and dependencies, and preserved clean source directories. Kept all commits local, with no push, global skill change or update to the independent public checkout.

## 2026.11.07.1

### Changed

- Made manuscript adaptation follow the selected template's class, maintained style and starter, with explicit checks for inherited caption, table and figure formatting.
- Scoped generic Prism typography to the generic template and clarified existing-project, supplementary and image-source handling.
- Reworked the README around project strengths, offline template choices and a short installation and writing workflow.

### Security

- Required an exact reviewed public-file list and added local protected-file hash checks to the code exporter, alongside existing credential, path, symlink and source-change checks.
- Anchored directory enumeration to checked file descriptors so replacement symlinks cannot expose external directory names during an audit.
- Kept migration examples synthetic and research-case validation in temporary local copies.

### Validation

- Passed all 166 regression tests without skips, including 29 public-export tests covering exact paths, protected copies, source changes, directory replacement races and publication rollback.
- Independently adapted and strictly compiled the synthetic bilingual JACS main text and supplement; checked every output page and preserved content, numerical precision, labels, references and the existing rebuild entrypoint.
- Verified wrapper help, versions and dependencies, skill metadata and all 15 upstream file hashes; audited the 145-file public boundary. Remote publication was deferred to the maintainer.

## 2026.11.07

### Added

- Added a publisher-grouped template catalog command while retaining the existing flat list interface.
- Added offline Angew research, communication, review and minireview starters using an attributed, Prism-maintained Wiley/Overleaf derivative and a journal-specific bibliography adaptation.

### Changed

- Generalized registered article-type selection and shared manuscript resources while preserving schema 1, NAR profiles and legacy projects.
- Retained the pinned Wiley class and CC BY 4.0 notices; maintained compatibility fixes under a separate class name without changing the original source.

### Documentation

- Explained the English journal layout and default Chinese-writing support in the short guide, with consistent README and paper workflow notes clarifying that language profiles do not translate content or convert existing projects.

### Validation

- Passed all 152 regression tests without skips, including grouped catalog queries without TeX, legacy flat output, NAR compatibility, and bibliography author-count boundaries.
- Strictly compiled the four Angew types in bilingual and English modes, corresponding supplements and shared examples; reran all eight Angew tests after the final biography pagination adjustment.
- Visually checked Chinese title and author rendering, the complete biography and portrait block, chemical figure/scheme/table examples, supplementary pagination and the final TOC page.
- Verified all 15 upstream file hashes, audited the code export, and kept research files and original Git history outside the public boundary. No commit, push or global skill change was made.

## 2026.11.06.2

### Added

- Added three offline NAR content profiles under one journal identifier: research, Database and Web Server, with independent graphical abstracts and supplementary material.
- Added article-type selection and compatible project metadata, plus a renamed bibliography adaptation preserving upstream terms with LPPL Prism modifications, citation-order numbering and DOI/PMC/PubMed links.

### Changed

- Documented the short NAR workflow, current proposal requirements and the distinction between initial PDF submission and editable revision sources.

### Validation

- Passed all 138 regression tests with no skips, including three NAR article types in bilingual and English modes, bibliography links, metadata compatibility and failure preservation.
- Strictly compiled the NAR manuscripts, independent supplements, graphical abstracts and shared examples; visually checked main pages, references and continuing tables.
- Verified upstream file checksums and audited the public code boundary without exporting research files or original Git history. No commit, push or global skill change was made.

## 2026.11.06.1

### Added

- Added an offline Journal of Cheminformatics research-article draft with bilingual and English modes, synthetic examples, and a concise source and usage guide.

### Validation

- Passed 126 regression tests; compiled and visually reviewed the synthetic bilingual and English research drafts and supplementary materials.

## 2026.11.06

### Added

- Added default bilingual manuscript drafts with a shared Chinese-font setup and an optional original English journal mode.
- Added a concise macOS and Linux installation guide with dependency checks.

### Fixed

- Kept generated note dates and titles readable when the source body is English.
- Recognized Chinese and English review sections and metadata, separating editor-only comments and stopping on ambiguous confidential headings.

### Changed

- Preserved the engine and sources of existing manuscript projects while documenting an explicit bilingual setup for older drafts.

### Validation

- Passed 125 regression tests, including bilingual manuscripts, legacy English mode, LuaLaTeX and confidential-review separation.
- Compiled synthetic manuscript and review fixtures; inspected representative pages and preserved clean source directories.
- Verified the code export and kept local research data and original Git history outside the public snapshot.

## 2026.10.27.5

### Added

- Bundled reviewed OUP and Science source styles with original notices, licensing, provenance and per-file checksums for offline initialization.
- Added a backed-up, atomic paper-latex skill entrypoint installer pointing to the complete local checkout.

### Changed

- Removed automatic upstream downloads from manuscript initialization. Nature now defaults to an original article draft; explicit official imports and existing sn-jnl projects remain supported.
- Simplified paper-latex instructions and installation guidance. Kept private installation paths and research data outside public snapshots.
- Bound public copyright-email exceptions to reviewed upstream file paths and hashes without relaxing credential or personal-path scans.

### Validation

- Passed all 114 regression tests and focused export privacy checks, including malformed markers and duplicate entry protection.
- Strictly compiled all default template manuscripts, supplements and shared examples; checked citations, representative pages and clean sources.
- Updated and validated the local paper-latex entrypoint with a complete local backup; audited public exports without research data or original checkout history.

## 2026.10.27.4

### Added

- Added JACS research and Bioinformatics original-paper starters using shared ACS and OUP build profiles.

### Changed

- Reorganized manuscript templates under stable venue-based identifiers while retaining legacy aliases and project metadata compatibility.

### Validation

- Passed all 90 regression tests, including legacy project rebuilds, metadata validation, official package checks and ACS citation-control isolation.
- Strictly compiled JACS and Bioinformatics manuscripts, supplements and shared examples; visually checked representative pages and bibliography styles.
- Audited the public code export; upstream templates, research data and the original local Git history remain outside the snapshot.

## 2026.10.27.3

### Added

- Added a Science Advances research-paper starter with one bibliography for the main text and supplementary material.

### Changed

- Added verified local import of Science-family v1.0 style files and copyright notice from a directory or ZIP.

### Validation

- Passed all 79 regression tests, wrapper help checks, the paper skill validator, and the Science Advances dependency check.
- Strictly compiled and visually checked the Science Advances manuscript and shared examples; verified continuous citations, supplementary numbering, source cleanliness, and failure preservation.
- Audited the public code export; upstream style files, research data, and original local Git history remain outside the snapshot.

## 2026.10.27.2

### Added

- Added an offline Nature Communications research-paper starter using standard article and BibTeX with independent supplementary material.

### Validation

- Ran the full regression suite, wrapper help checks, paper skill validation, and the Nature Communications dependency check.
- Strictly compiled and visually inspected synthetic main, supplementary, and shared examples PDFs; verified bibliography resolution, supplementary numbering, rebuild-script and failure preservation, and clean sources.
- Audited the public code export; research data and original local Git history remain outside the snapshot.

## 2026.10.27.1

### Added

- Added a JCIM research-paper starter with independent supplementary material, a TOC graphic placeholder, and ACS BibTeX support.

### Changed

- Isolated JCIM builds from same-named source bibliography control files and documented the offline workflow.

### Validation

- Passed all 67 tests, the three wrapper help checks, the paper skill validator, and the JCIM dependency check.
- Strictly compiled and visually checked the JCIM manuscript, supplementary material, and shared examples; verified citation order, conflicting control-file isolation, and failure preservation.
- Audited the public code export; research data, archives, and original local Git history remain outside the snapshot.

## 2026.10.27

### Added

- Added a Drug Discovery Today (`ddt`) narrative-review starter using the installed Elsevier `elsarticle` class, with an independent supplement and optional highlights and teaser placeholders.

### Changed

- Registered the offline DDT template and its pdfLaTeX/BibTeX dependencies without modifying the existing journal templates.
- Kept the concise guide current and excluded Elsevier `.spl` build intermediates from code exports.

### Validation

- Passed all 63 regression tests, three wrapper help checks, the paper skill validator, and the DDT dependency check.
- Strictly compiled and visually checked DDT main, supplementary, and shared examples PDFs; verified numeric superscript references in first-citation order.
- Confirmed offline initialization, failed-build output preservation, main rebuild-script preservation, and source-directory cleanliness including `.spl` files.
- Audited the public code export; research data, archives, and the original local Git history remain outside the public snapshot.

## 2026.10.24.2

### Added

- Added a Briefings in Bioinformatics (`bib`) manuscript starter using the official OUP template, with supplementary material, figures, tables, equations, and numeric BibTeX citations.
- Reused verified official-package import, offline initialization, and project-specific dependency checks for the new journal starter.

### Changed

- Matched the current OUP class's default numeric citation mode and used plain draft page headers, keeping the downloaded class unchanged.
- Kept long supporting tables in an independent single-column supplement and retained the short three-step guide.

### Validation

- Passed all 58 regression tests, paper skill validation, and wrapper help/version checks.
- Strictly compiled BIB main, supplementary, and shared examples PDFs, checked representative pages, and verified actual numeric citation labels and first-appearance order.
- Confirmed source-directory cleanliness, main rebuild-script preservation, the existing Nature template's real strict build, and the public-code export audit.

## 2026.10.24.1

### Changed

- Simplified the README and Chinese guide to template selection, editing, and compilation, with a direct Codex request and two essential commands.
- Moved detailed usage and troubleshooting to an optional reference; build behavior is unchanged.

### Validation

- Checked documentation links, date-version output, and the public-code export audit.

## 2026.10.24

### Added

- Added date versions from a single root `VERSION`, exposed by all three wrapper commands without requiring TeX.
- Added selectable Prism and Nature manuscript starters, independent supplementary material, and synthetic examples for multi-panel figures, dense tables, and equations.
- Added verified import of a pinned official Springer Nature template package, with offline ZIP support and project-specific engine/dependency checks.
- Added a Chinese quick start, usage guide, template source catalog, and public synchronization guide.
- Added audited public-code exports with a file allowlist, content checks, copy verification, and independent Git history for remote synchronization.

### Changed

- Preserved existing Prism manuscript typography while keeping official Nature typography separate; corrected desktop multi-file compilation guidance.
- Kept research data, historical material, third-party template downloads, and the original local Git history outside the public code snapshot.

### Fixed

- Reject paper PDF output paths that resolve to source files, including symbolic-link aliases, before invoking a compiler.
- Reject incompatible engines for registered templates and check the BibTeX executable for manuscript builds.

### Validation

- Passed all 51 regression tests, three skill validators, and all wrapper help, version, and dependency checks.
- Strictly compiled both starters' main documents, supplementary files, and rich examples; inspected title pages, figures, equations, numerical tables, landscape layout, and cross-page headers. Prism also passed LuaLaTeX with an isolated writable font cache.
- Strict note/review fixture builds passed; verified confidential text only appears in the editor output, supplementary builds preserve the main rebuild script, and source directories contain no compilation intermediates.
- Audited the 58-file public code snapshot with SHA-256 inventories; retained research, official downloads, and original Git objects only in local storage.

## 2026-10-10

### Changed

- Applied the shared manuscript typography to an active manuscript and its supplementary information; standardized table headings, captions, title layout, and PDF navigation while preserving scientific content and identifiers.
- Added landscape layouts for the two widest supplementary comparisons and wrapped other crowded tables at a readable font size. Both documents rebuild from one project root with shared style and bibliography resources.

### Validation

- Passed strict XeLaTeX builds for both documents, checked all 44 tables against their original cells and captions, and reviewed title pages, dense tables, figure pages, and pagination. Saved verified pre-change TeX/PDF snapshots and confirmed bibliography and figure files were unchanged.

## 2026-10-09

### Changed

- Added a reusable manuscript style with matched text/math and Chinese fonts, consistent table/caption typography, and controlled figure spacing.
- Added numeric uncertainty alignment, multi-panel figure, and repeating-header longtable examples; documented how to adapt existing manuscripts without changing scientific content.
- Extended the paper dependency check for the presentation packages and math font.

### Validation

- Passed all 19 regression tests, wrapper help checks, and paper dependency checks for both engines.
- Strict XeLaTeX builds and rendered-page checks passed for the template and a copied manuscript; LuaLaTeX passed mixed-language font and multi-page table checks with repeating headers. Verified that the reference manuscript, bibliography, original PDF, build script, and copied figures remained unchanged.

## 2026-09-30

### Changed

- Archived three additional manuscript projects after copy and hash verification, preserving all files and recording their migration manifests.
- Focused Prism on local workflows; retired plugin installation, independent skill distribution, and release packaging to ignored archives.
- Consolidated research material under Notes, Papers, Reviews, and External. Imported historical reviews by journal and manuscript with verified file hashes; preserved historical file contents and archived the Scientific Reports collection.
- Added ignored dated archives, migration manifests, pre-change snapshots, and backups of repaired project entrypoints. Root bibliography ignore rules no longer affect maintained template resources.
- Consolidated build helpers into one local implementation with compatibility shims; rebuild scripts discover the local Prism repository.
- Simplified skill instructions and made the paper initialization template general-purpose while preserving the previous resource-paper template.

### Fixed

- Review TeX-only export now persists author/editor sources without requiring an installed compiler.
- Review output directories now control final artifacts; explicit output paths take precedence and compilation remains isolated in temporary directories.
- Both review PDFs pass compilation and strict checks before existing outputs are updated. Rendering failures clean temporary work directories.
- Dependency checks report missing tools, packages, and fonts together; notes support local bibliography search paths.
- Repaired local project build-script and documented wrapper paths after migration without rebuilding research PDFs.

### Validation

- Added CLI and rebuild regression coverage for confidentiality, output locations, missing dependencies, failed builds, and local project discovery.
- Passed all 19 regression tests and all three wrapper help/dependency checks. Strict fixture builds and rendered-page inspection passed for mixed-language notes, author/editor review outputs, and the general paper template.
- Verified all 136 historical review files byte-for-byte, confirmed the original review directory was retired, and checked that research data and archives remain untracked.
