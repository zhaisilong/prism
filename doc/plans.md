# Planned reference management

Zotero integration is deferred. Current builds work offline from the local BibTeX files.

- Keep one project snapshot in `references.bib` for the main paper and its supplements. Keep provenance for the actual database and style files used by each build.
- Offer an explicit, on-demand import from Zotero or Better BibTeX. Preview additions, conflicts and field changes before applying approved changes. Preserve manual edits and never refresh during a build.
- Keep keys stable once cited. For new entries prefer the existing Zotero or Better BibTeX key. When absent, combine the first author's family name, year and a meaningful title keyword, such as `smith2026binding`. Disambiguate collisions with stable letter suffixes. Ask for missing metadata.
- Keep library access local and optional. Do not write back to the library or upload manuscript data.
