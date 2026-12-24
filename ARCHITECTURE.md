# Prism workspace and build architecture

## Workspace

Check out the `prism/` repository inside a Prism workspace. The command entry points for the three workflows are in `scripts/`, the Python implementation is in `scripts/lib/prism_latex/`, and skill instructions and templates are in `skills/`. Research projects live next to the repository in `projects/Notes`, `projects/Papers` and `projects/Reviews`; the author list is `informations/authors.csv`, and a shared bibliography can go in `informations/references.bib`. Existing projects keep their own bibliographies and attachments, and a clean checkout also accepts project paths outside the workspace.

```bash
mkdir -p projects/{Notes,Papers,Reviews} informations
ln -s ../projects prism/projects
```

## Build pipeline

`scripts/prism` dispatches `init`, `build`, `templates` and `doctor` through `prism_latex.cli` on Python 3.13.x. The installed skills point at the same checkout. The read-only doctor follows local source references. `prism.toml` records the pinned template, editable document paths, build settings and local bibliography. `prism-template.json` retains the source and asset history.

Existing integrations use `scripts/latex-{note,review,paper}.sh` → `scripts/lib/prism_run.py` (shared launcher) → `scripts/lib/prism_latex/`.

1. The workflow adapter parses the input and decides the output paths (`notes.py`, `reviewer.py`, `paper.py`).
2. `runtime.py` runs a `BuildJob` in a temporary directory (latexmk with `-norc`, and `-no-shell-escape` by default) and checks the log and the strict-mode rules.
3. Only after every build succeeds are the PDF, `*.build-info.json` and the optional `prism-build.sh` published, from an explicit list of `Artifact`s; a failed publish is rolled back. A failed build keeps the previous PDF and writes the full log to `~/.cache/prism/failures/`.

Review publication uses a private `.prism/` record tied to source, round and output hashes. A failed publication restores the previous files. Project backups, replaced scripts, previous skills and retired editor copies stay in the ignored checkout-local `trash/` directory. Keep this directory private.

Module responsibilities and template registration are described in [template registry and compatibility](docs/template-registry.md); the reasons behind these choices are in [DECISIONS](DECISIONS.md).
