"""Test-only facade over the catalog, project, and initialization layers.

Tests patch ASSET_DIR and the pinned Nature size and hash here to initialize
projects from synthetic assets.
"""
from __future__ import annotations

from pathlib import Path
from prism_latex.paths import ASSET_DIR, METADATA_NAME  # noqa: F401
from prism_latex.catalog import (  # noqa: F401
    CATALOG, NATURE_PACKAGES, TEMPLATES, TemplateCatalog, format_template_catalog, resolve_template,
    template_engine, template_packages,
)
from prism_latex.project import load_project_config
from prism_latex.initialization import template_resources  # noqa: F401
from prism_latex.template_assets import (
    AssetContext, NATURE_SIZE, NATURE_SHA256, NATURE_ARCHIVE, NATURE_MEMBERS,  # noqa: F401
)
from prism_latex import initialization


def initialize(target: Path, force: bool, template: str = "prism", source: Path | None = None,
               language: str = "bilingual", article_type: str | None = None) -> int:
    return initialization.initialize(
        target, force, template, source, language, article_type,
        context=AssetContext(ASSET_DIR, NATURE_SIZE, NATURE_SHA256),
    )


def template_for_project(project):
    return load_project_config(project).template


def template_variant_for_project(project):
    return load_project_config(project).variant


def template_language_for_project(project):
    return load_project_config(project).language


def template_article_type_for_project(project):
    return load_project_config(project).article_type
