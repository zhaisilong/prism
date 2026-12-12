"""Explicit immutable venue definitions and reusable build policies.

No directory discovery or TeX installation is needed to query this catalog.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType
from .paths import PROJECT_DIR, ASSET_DIR
from .catalog_models import (BuildProfile, DocumentRole, SourceReference, TemplateDefinition, relative_path)

LEGACY_NATURE_ID = 'family/nature-nmi'

@dataclass(frozen=True)
class TemplateCatalog:
    templates: Mapping[str, TemplateDefinition]
    profiles: Mapping[str, BuildProfile]

    def __post_init__(self):
        object.__setattr__(self, "templates", MappingProxyType(dict(self.templates)))
        object.__setattr__(self, "profiles", MappingProxyType(dict(self.profiles)))
        self.choices()

    def choices(self):
        for name, profile in self.profiles.items():
            if not isinstance(name, str) or not name or not isinstance(profile, BuildProfile):
                raise ValueError("Invalid build profile registration")
        names = []
        for alias, record in self.templates.items():
            if not isinstance(record, TemplateDefinition) or record.alias != alias:
                raise ValueError("Invalid template registration")
            if alias in names or record.id in names or alias == record.id:
                raise ValueError("Duplicate Prism template name")
            if record.backend not in self.profiles or not isinstance(self.profiles[record.backend], BuildProfile):
                raise ValueError("Unknown build profile")
            names.extend((alias, record.id))
        if self.templates.get('nature') and self.templates['nature'].id == 'journal/nature':
            if LEGACY_NATURE_ID in names:
                raise ValueError("Duplicate Prism template name")
            names.append(LEGACY_NATURE_ID)
        return tuple(names)

    def resolve(self, name):
        for alias, record in self.templates.items():
            if name == alias or name == record.id:
                return alias
        if name == LEGACY_NATURE_ID and self.templates.get('nature') and self.templates['nature'].id == 'journal/nature':
            return 'nature'
        raise ValueError(f"unknown template: {name}")

    def article_type(self, name, requested=None):
        record = self.templates[self.resolve(name)]
        if requested is None:
            return record.article_type
        if not isinstance(requested, str) or requested not in record.article_types:
            raise ValueError(f"Unsupported article type for {name}: use a type listed by --list-templates")
        return requested

    def profile(self, name, variant=None):
        alias = self.resolve(name)
        if alias == "nature":
            if variant not in (None, "prism-article", "sn-jnl"):
                raise ValueError("unknown Nature template variant")
            if variant == "sn-jnl":
                return replace(self.profiles["nature"], packages=NATURE_PACKAGES)
        elif variant is not None:
            raise ValueError("template variant is only supported for Nature")
        return self.profiles[self.templates[alias].backend]

    def detail(self, name):
        alias = self.resolve(name)
        record = self.templates[alias]
        profile = self.profile(alias)
        return {
            "schema_version": 1, "alias": alias, "id": record.id, "kind": record.kind,
            "venue": record.venue, "publisher": record.publisher,
            "article_types": list(record.article_types or (record.article_type,)),
            "default_article_type": record.article_type,
            "languages": {"bilingual": {"engines": ["xelatex", "lualatex"] if record.engine == "auto" else ["xelatex"], "default_engine": "auto" if record.engine == "auto" else "xelatex"},
                          "english": {"engines": ["xelatex", "lualatex"] if record.engine == "auto" else ["pdflatex", "xelatex"], "default_engine": record.engine}},
            "bibliography": "bibtex", "description": record.description,
            "required_assets": list(record.required_assets),
            "documents": [{"role": role.role, "path": role.path, "standalone": role.standalone} for role in record.documents],
            "guide_path": record.guide_path, "asset_path": "skills/paper-latex/assets/" + record.directory,
            "capabilities": {"article_type_selection": record.supports_article_type, "official_package_import": profile.source is not None and profile.bundled is None},
            "sources": [{"label": source.label, "url": source.url} for source in record.sources],
        }

    def validate(self, repo_dir=PROJECT_DIR, asset_dir=ASSET_DIR):
        from .catalog_validation import validate_catalog
        return validate_catalog(self, Path(repo_dir), Path(asset_dir))

from .catalog_definitions import (
    PRISM_PACKAGES, NATURE_PACKAGES, NATURE_COMMUNICATIONS_PACKAGES, SCIENCE_PACKAGES,
    BIB_PACKAGES, DDT_PACKAGES, JCIM_PACKAGES, WILEY_PACKAGES, ADVANCED_SCIENCE_PACKAGES,
    BUILD_PROFILES, TEMPLATES,
)

CATALOG = TemplateCatalog(TEMPLATES, BUILD_PROFILES)

def template_choices() -> tuple[str, ...]:
    return CATALOG.choices()

def resolve_template(name: str) -> str:
    return CATALOG.resolve(name)

def article_type_choices() -> tuple[str, ...]:
    """CLI choices come only from templates that expose content selection."""
    template_choices()
    return tuple(dict.fromkeys(value for record in TEMPLATES.values()
                               for value in record.get("article_types", ())))

def format_template_catalog(group_by: str = "none") -> str:
    """Render the one registry; retain the original flat command's output."""
    template_choices()
    if group_by == "none":
        rows = []
        for alias, record in TEMPLATES.items():
            publisher = record["publisher"] or "Prism"
            articles = f"; article types: {', '.join(record['article_types'])}" if record.get("article_types") else ""
            legacy = f"; legacy ID: {LEGACY_NATURE_ID}" if alias == 'nature' and record.id == 'journal/nature' else ""
            rows.append(f"{alias}: {record['description']} [ID: {record['id']}; type: {record['kind']}; publisher: {publisher}{articles}{legacy}]")
        return "\n".join(rows)
    if group_by != "publisher":
        raise ValueError("Unsupported template grouping; use none or publisher")
    groups: dict[str, list[tuple[str, TemplateDefinition]]] = {}
    for alias, record in TEMPLATES.items():
        label = "Prism / Generic" if record["kind"] == "generic" else record["publisher"] or "Unspecified publisher"
        groups.setdefault(label, []).append((alias, record))
    rows = []
    for label in sorted(groups, key=lambda value: (value != "Prism / Generic", value.casefold())):
        if rows:
            rows.append("")
        rows.append(label)
        for alias, record in sorted(groups[label], key=lambda item: (item[1]["venue"].casefold(), item[0])):
            rows.append(f"  {alias}: {record['venue']} [ID: {record['id']}]")
            if record.get("article_types"):
                options = ", ".join(record["article_types"])
                rows.append(f"    --article-type: {options} (default: {record['article_type']})")
            else:
                rows.append(f"    Purpose: {record['description']}")
    return "\n".join(rows)

def template_profile(template: str, variant: str | None = None) -> BuildProfile:
    return CATALOG.profile(template, variant)

def template_isolated_build(template: str | None) -> bool:
    return bool(template and template_profile(template).get("isolate_cwd", False))

def template_article_type(template: str, requested: str | None = None) -> str:
    return CATALOG.article_type(template, requested)

def template_engine(template: str | None, requested: str, language: str | None = None) -> str:
    if language not in (None, "bilingual", "english"):
        raise SystemExit("Invalid template language; use bilingual or english.")
    alias = resolve_template(template) if template else None
    if alias and TEMPLATES[alias]["backend"] == "prism" and requested == "pdflatex":
        raise SystemExit("The prism template requires XeLaTeX or LuaLaTeX; use --engine auto, xelatex, or lualatex.")
    if alias and TEMPLATES[alias]["engine"] == "pdflatex":
        if language == "bilingual":
            if requested not in ("auto", "xelatex"):
                raise SystemExit(f"The bilingual {alias} template requires XeLaTeX; use --engine auto or xelatex.")
            return "xelatex"
        if requested in ("auto", "pdflatex"):
            return "pdflatex"
        if requested == "xelatex":
            return "xelatex"
        raise SystemExit(f"The {alias} template supports pdfLaTeX or XeLaTeX; use --engine auto, pdflatex, or xelatex.")
    return requested

def template_packages(
    template: str | None, engine: str, variant: str | None = None,
    language: str | None = None,
) -> tuple[str, ...]:
    engine = template_engine(template, engine, language)
    if template:
        profile = template_profile(template, variant)
        packages = profile["packages"]
        packages += profile.xelatex_packages if engine == "xelatex" else profile.pdftex_packages
        return packages
    # Existing, unmarked projects can explicitly request pdfLaTeX too.
    if engine == "pdflatex":
        return ("graphicx.sty", "amsmath.sty", "amssymb.sty", "natbib.sty")
    return PRISM_PACKAGES
