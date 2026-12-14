"""Resolve local TOML settings and preserve schema-1 project metadata."""
from __future__ import annotations
import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from .catalog import CATALOG, LEGACY_NATURE_ID, TemplateCatalog
from .names import FIELD, parse_pinned
from .paths import METADATA_NAME


@dataclass(frozen=True)
class ProjectConfig:
    template: str | None = None
    variant: str | None = None
    language: str | None = None
    article_type: str | None = None
    main: str = "main.tex"
    supplementary: str | None = None
    engine: str = "auto"
    strict: bool = False
    bibliography: str | None = None
    pinned: str | None = None


def project_toml(name, template, language, supplementary):
    name = re.sub("[^a-z0-9]+", "_", name.lower()).strip("_") or "paper"
    lines = ["[project]", f'name = "{name}"', f'template = "{template}"', f'language = "{language}"',
             "", "[documents]", 'main = "main.tex"']
    if supplementary:
        lines.append('supplementary = "supplementary.tex"')
    lines.extend(["", "[build]", 'engine = "auto"', "strict = true",
                  "", "[bibliography]", 'file = "references.bib"', ""])
    return "\n".join(lines)


def _metadata(project: Path, *, catalog: TemplateCatalog = CATALOG) -> ProjectConfig:
    path = project / METADATA_NAME
    if not path.exists():
        return ProjectConfig()
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
        template = catalog.resolve(metadata["template"])
        if "schema_version" in metadata or "template_id" in metadata:
            if type(metadata.get("schema_version")) is not int or metadata["schema_version"] != 1:
                raise ValueError("unsupported template metadata schema version")
            expected_id = catalog.templates[template].id
            accepted_ids = {expected_id}
            if template == "nature" and expected_id == "journal/nature":
                accepted_ids.add(LEGACY_NATURE_ID)
            if metadata.get("template_id") not in accepted_ids:
                raise ValueError("template and template_id do not match")
        if "variant" in metadata:
            variant = metadata["variant"]
            if template != "nature" or not isinstance(variant, str) or variant not in ("prism-article", "sn-jnl"):
                raise ValueError("invalid template variant")
        else:
            # Nature projects created before offline starters use sn-jnl.
            variant = "sn-jnl" if template == "nature" else None
        language = metadata.get("language")
        if "language" in metadata and language not in ("bilingual", "english"):
            raise ValueError("invalid template language")
        if "article_type" in metadata and metadata["article_type"] is None:
            raise ValueError("invalid article type")
        article_type = catalog.article_type(template, metadata.get("article_type"))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"Invalid Prism template metadata: {path}: {exc}") from exc
    pinned = metadata.get("template_name")
    if pinned is not None:
        # Accept older dates: the project carries its own template files.
        try:
            same = parse_pinned(pinned)[:2] == (template, article_type)
        except ValueError:
            same = False
        if not same:
            raise SystemExit(f"Invalid template name in {path}")
    return ProjectConfig(template, variant, language, article_type, pinned=pinned)


def local_path(root, value):
    if not isinstance(value, str) or not value or Path(value).is_absolute() or ".." in Path(value).parts:
        raise ValueError(f"Expected a relative project path: {value!r}")
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes the project: {value}")
    return path


def load_project_config(project: Path, *, catalog: TemplateCatalog = CATALOG) -> ProjectConfig:
    base = _metadata(project, catalog=catalog)
    path = project / "prism.toml"
    if not path.exists():
        return base
    try:
        data = tomllib.loads(local_path(project, path.name).read_text(encoding="utf-8"))
        schema = {"project": {"name", "template", "language"}, "documents": {"main", "supplementary"},
                  "build": {"strict", "engine"}, "bibliography": {"file"}}
        for key, section in data.items():
            if key not in schema or not isinstance(section, dict) or section.keys() - schema[key]:
                raise ValueError(f"Unknown section or option in [{key}]")
        identity = data["project"]
        if not re.fullmatch(FIELD, identity["name"]):
            raise ValueError("Use lowercase English words separated by underscores for project.name")
        pinned = identity["template"]
        alias, kind, _ = parse_pinned(pinned)
        language = identity.get("language", base.language or "bilingual")
        if language not in ("english", "bilingual"):
            raise ValueError("Invalid project.language")
        if base.template and ((base.template, base.article_type) != (alias, kind)
                              or base.language and base.language != language or base.pinned and base.pinned != pinned):
            raise ValueError("Project settings disagree with prism-template.json")
        build = data.get("build", {})
        engine, strict = build.get("engine", "auto"), build.get("strict", True)
        if engine not in ("auto", "xelatex", "lualatex", "pdflatex") or type(strict) is not bool:
            raise ValueError("Invalid build.engine or build.strict")
        docs = data.get("documents", {})
        main, supp = docs.get("main", "main.tex"), docs.get("supplementary")
        bib = data.get("bibliography", {}).get("file", "references.bib")
        for item, suffix in [(main, ".tex"), (bib, ".bib")] + ([(supp, ".tex")] if supp is not None else []):
            if local_path(project, item).suffix != suffix:
                raise ValueError(f"Expected a {suffix} path")
        if supp and Path(main).stem == Path(supp).stem:
            raise ValueError("Document outputs must have different names")
        return ProjectConfig(alias, base.variant, language, kind, main, supp, engine, strict, bib, pinned)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        raise SystemExit(f"Invalid {path}: {exc}") from exc
