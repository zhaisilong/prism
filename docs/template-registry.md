# Template registry and compatibility

Public identifiers follow `journal-type-vYYYYMMDD`. `prism templates` lists the registered names. Use underscores inside the journal and article type fields. `names.py` maps them to existing resource directories and aliases. Each template definition carries its own calendar version. The initial date is `v20261214`. Avoid tying template dates to Prism releases. Update the registered version when a layout changes. Projects copy their template files at initialization, so an older pin keeps building: Prism warns, records both the pinned and the registered name in the build record, and leaves the project untouched. `prism init` accepts only registered versions.

Internal template IDs are organized around the submission target: `generic/`, `family/` and `journal/`; the publisher is descriptive metadata. Short names are stable compatibility aliases and do not change when a publisher does. Each registry entry selects a reusable build profile, which defines the engine, dependencies, import sources, examples and any required build isolation in one place.

The `prism-template.json` of an existing project is read-only and stays compatible. New projects use `schema_version: 1` and record the short name `template`, the canonical name `template_id`, the Prism version and the engine; both names must refer to the same template. Upstream file versions or hashes are recorded separately, and local source paths are never written. A `--template` passed explicitly to `--check-deps` still takes precedence over the project's recorded ID.

Conference templates will use `conference/<venue>/<year>` IDs in future, with `venue`, `edition`, `track` and `stage` recorded separately in the registry entry. Review policy and the template's author display mode are described separately; the specific modes, years and sources are implemented and verified by each conference template. Conferences that are not implemented do not appear in the list of available templates.

New Nature projects record `variant: prism-article` (the default offline draft) or `sn-jnl` (explicit local official import). Legacy Nature metadata without `variant` is treated as the original `sn-jnl` mode without rewriting files, and the dependency check selects resources according to the project's mode. Other templates do not accept this field.

Default initialization copies only the original skeletons and reviewed upstream files from the repository. Upstream files are kept in `skills/paper-latex/assets/upstream/`, where the manifest records version, source, size and SHA-256; the OUP templates share one set of resources. `--template-source` imports a local official Springer Nature package for the Nature template only and never makes network requests.

A new project's `language` is `bilingual` (default) or `english`. Bilingual journal projects use XeLaTeX with a separate CJK font style, the English mode keeps pdfLaTeX, and the generic Prism draft keeps XeLaTeX/LuaLaTeX. Legacy projects without this field keep their original engine and styles, and neither their metadata nor the paper is rewritten. `--check-deps --template NAME --language english` checks the English mode; running `--check-deps` on an existing project checks the mode it recorded.

Different content skeletons for the same journal are distinguished by article type rather than separate journal IDs. NAR declares `research` (default), `database` and `web-server`; Angew declares `research` (default), `communication`, `review` and `minireview`; Advanced Science declares `research` (default), `review` and `perspective`. The registry's `article_types` drive the available options and initialization: the shared directory is copied first, then the chosen article type's directory overrides the main text and its supplement, and the other article types never enter the project. The build profile declares the required shared files, typesetting resources and upstream licences, without adding journal-specific copy branches.

A file that several starters need exists once. Each registry entry lists its `shared_assets`: the source under `skills/paper-latex/assets/`, the name inside the project, and optionally the article types that receive it. Shared files are copied last, so they can replace a common file for some article types. Demonstration references, the Elsevier graphical abstract and highlights and the ACS supplement live in `assets/shared/`. Angew and Advanced Science share `prism-wiley-numeric.bst`; Angew projects receive it as `prism-angew.bst`, the name their sources use. Keep a file in the journal directory when its text is specific to that journal.

`--article-type` is only for initializing, or previewing dependencies of, templates with several article types; regular builds reject it. Multi-type projects record `article_type` in schema 1, falling back to the registry default when the field is missing; an unknown type is rejected without rewriting the old project. This field is separate from Nature's source `variant`.

## Querying and validation

`scripts/latex-templates.sh` is a thin entry point that groups templates by publisher by default. Both the grouping and the content come from the same registry: generic templates are listed first, the remaining groups are sorted by publisher name, and entries within a group by journal name and alias. Only multi-type templates show the values accepted by `--article-type`; single-type templates show their purpose. The flat output of `scripts/latex-paper.sh --list-templates` is unchanged, and an explicit `--group-by none` matches it. Queries never read the current paper and need neither network nor TeX.

```bash
scripts/latex-templates.sh --show advanced-science
scripts/latex-templates.sh --show advanced-science --json
scripts/latex-templates.sh --validate
python3.13 scripts/sync-template-docs.py --check
```

The detail JSON carries its own interface version, with paths relative to the repository. It describes the template ID, publisher, article types, language and engine policy, initial document roles, sources, guide path, and whether article type selection and local official package import are supported. Document roles describe the starting point of a new project and do not replace an existing project's actual build entry.

The offline `--validate` checks the explicit definitions, the resources of every article type, path boundaries, shared styles, upstream licences and hashes, and guide links, without modifying files. It does not certify word counts, proposal eligibility, current journal policy or final submission compliance.

## Adding or maintaining a template

1. Declare the identity, build profile, language policy, resources, sources and document roles in the shared implementation's explicit, immutable catalog. Keep short aliases stable; don't register templates by scanning directories, and don't add external configuration dependencies.
2. Maintain original skeletons and resources with verified licences in `skills/paper-latex/assets/`; shared build profiles reuse dependencies and isolation policies. Third-party files keep their original bytes, licence, source and hash. Add `docs/templates/<alias>.md` for the new template, with its sources, the scope of the draft and manual submission notes, plus a Simplified Chinese translation in `docs/templates/<alias>.zh-CN.md`.
3. Run initialization and the contract tests for every article type and language, and strictly build synthetic main text, supplement and examples. Inspect the first page, dense figures and tables, citations and representative page breaks at normal reading size. Verify special citation rules and upstream compatibility separately.
4. Run `python3.13 scripts/sync-template-docs.py --write`, which only updates the template count in the READMEs and the marked blocks in the template catalogs, then use `--check` to detect drift. Hand-written submission notes are not generated by this tool.
5. Review the new files and update `VERSION` and the CHANGELOG. Research manuscripts, private reports and verification output stay out of the repository.

The workflow implementation is concentrated in `scripts/lib/prism_latex/`; there are no Python files under `skills/`, and the three root entry points start through `scripts/lib/prism_run.py`. Catalog definitions, project parsing and initialization, build execution and result publishing are maintained separately, and each of the three workflows handles its own input semantics. When changing the shared layer, regression-test note dates with a full TeX build, confidential separation and dual publishing of reviews, multi-file papers and reading of legacy metadata.

## Implementation boundaries

All paths below are relative to `scripts/lib/prism_latex/`:

| Module | Responsibility |
| --- | --- |
| `catalog_models.py`, `catalog.py` | Immutable data models, explicit template definitions, reusable build profiles and queries |
| `catalog_validation.py` | Offline checks of all declarations, resources, licence hashes and guide links |
| `project.py` | Reads the project record once and normalizes defaults for legacy fields, without rewriting the project |
| `template_assets.py`, `initialization.py` | Verify sources, produce an explicit file plan, stage files and replace safely |
| `markdown.py` | The one Markdown renderer for notes and reviews: inline markup, lists, tables, fences, headings and images |
| `runtime.py` | Manages the work directory, runs a `BuildJob` and returns a `BuildResult`; publishes through an explicit list of `Artifact`s and rolls back on failure |
| `notes.py`, `reviewer.py`, `paper.py` | Note, review and paper semantics respectively: choose the jobs and delivery paths |
| `build_support.py`, `build_script.py` | Fonts, dependencies, strict checks and the portable rebuild script (a single implementation, no compatibility shims) |
| `provenance.py` | Build provenance: engine, source file hashes and hashes of the fonts found in the PDF, written to `*.build-info.json` |

Build jobs neither choose the delivery directory nor publish files. The review adapter finishes building both the author and editor versions before publishing exactly those two files; it never scans or copies the whole temporary directory. Multiple outputs are rolled back when an ordinary file operation fails, but this is not an atomic cross-file transaction in case of power loss. The input parsers of the different workflows stay independent; `note_parser.py` handles dates and titles and `review_parser.py` handles audiences and metadata before either one renders.
