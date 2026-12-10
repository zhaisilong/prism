from __future__ import annotations

import hashlib
from dataclasses import replace
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from prism_latex import build_support
from support import templates_api as templates




class TemplateFixture:
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.asset_dir = self.root / "assets"
        for name in ("paper-template", "nature-template", "nature-official-template", "nature-communications-template", "bib-template", "ddt-template", "jcim-template", "science-advances-template", "jacs-template", "bioinformatics-template", "jcheminformatics-template", "chemical-reviews-template"):
            asset = self.asset_dir / name
            asset.mkdir(parents=True)
            (asset / "main.tex").write_text(f"% {name}\n", encoding="utf-8")
        for name in templates.TEMPLATES["prism"].required_assets:
            path = self.asset_dir / "paper-template" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("% synthetic Prism dependency\n")
        (self.asset_dir / "paper-template" / "examples.tex").write_text("% shared standalone examples\n")
        nar = self.asset_dir / "nar-template"
        (nar / "common").mkdir(parents=True)
        for name in ("supplementary.tex", "graphical_abstract.tex", "references.bib", "prism-nar.bst"):
            (nar / "common" / name).write_text(f"% NAR fixture {name}\n")
        for article_type in ("research", "database", "web-server"):
            (nar / article_type).mkdir()
            (nar / article_type / "main.tex").write_text(f"% NAR {article_type}\n")
        angew = self.asset_dir / "angew-template"
        (angew / "common").mkdir(parents=True)
        for name in ("supplementary.tex", "references.bib", "prism-angew.bst", "NOTICE.md"):
            (angew / "common" / name).write_text(f"% Angew fixture {name}\n")
        for article_type in ("research", "communication", "review", "minireview"):
            (angew / article_type).mkdir()
            (angew / article_type / "main.tex").write_text(f"% Angew {article_type}\n")
        (self.asset_dir / "prism-wiley-article.cls").write_text("% maintained Wiley fixture\n")
        advanced = self.asset_dir / "advanced-science-template"
        (advanced / "common").mkdir(parents=True)
        for name in ("supplementary.tex", "references.bib", "NOTICE.md"):
            (advanced / "common" / name).write_text(f"% Advanced Science fixture {name}\n")
        for article_type in ("research", "review", "perspective"):
            (advanced / article_type).mkdir()
            (advanced / article_type / "main.tex").write_text(f"% Advanced Science {article_type}\n")
        (self.asset_dir / "prism-wiley-numeric.bst").write_text("% shared Wiley numeric fixture\n")
        methods = self.asset_dir / "nature-methods-template"
        (methods / "common").mkdir(parents=True)
        for name in ("supplementary.tex", "extended_data.tex", "references.bib", "NOTICE.md"):
            (methods / "common" / name).write_text(f"% Nature Methods fixture {name}\n")
        for kind in ("article", "resource", "analysis"):
            (methods / kind).mkdir()
            (methods / kind / "main.tex").write_text(f"% Nature Methods {kind}\n")
        nmi = self.asset_dir / "nmi-template"
        (nmi / "common").mkdir(parents=True)
        for name in ("supplementary.tex", "references.bib", "NOTICE.md"):
            (nmi / "common" / name).write_text(f"% NMI fixture {name}\n")
        for kind in ("article", "analysis", "review"):
            (nmi / kind).mkdir()
            (nmi / kind / "main.tex").write_text(f"% NMI {kind}\n")
        for alias, kinds in (("jmc", ("research", "perspective")),
                             ("ejmc", ("research", "review")),
                             ("dyes", ("research", "review")),
                             ("rsc-advances", ("research", "review"))):
            medicinal = self.asset_dir / (alias + "-template")
            (medicinal / "common").mkdir(parents=True)
            resources = ["supplementary.tex", "references.bib", "NOTICE.md"]
            if alias in ("ejmc", "dyes"):
                resources.extend(("graphical_abstract.tex", "highlights.txt"))
            for name in resources:
                (medicinal / "common" / name).write_text(f"% {alias} synthetic fixture {name}\n")
            for kind in kinds:
                (medicinal / kind).mkdir()
                (medicinal / kind / "main.tex").write_text(f"% {alias} {kind}\n")
        shutil.copytree(ROOT / "skills/paper-latex/assets/upstream", self.asset_dir / "upstream")
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(templates, "ASSET_DIR", self.asset_dir).start()

    def package(self, *, template: str = "nature", missing: str | None = None, symlink: str | None = None) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            required = templates.NATURE_MEMBERS if template == "nature" else templates.BIB_MEMBERS
            for member in required:
                if member == missing:
                    continue
                if member == symlink:
                    info = zipfile.ZipInfo(member)
                    info.create_system = 3
                    info.external_attr = 0o120777 << 16
                    archive.writestr(info, "elsewhere")
                else:
                    archive.writestr(member, f"official fixture {member}")
            archive.writestr("../../not-extracted.txt", "unsafe path")
            archive.writestr("sn-article-template/install.sh", "exit 1")
        return buffer.getvalue()

    def pinned_source(self, archive: bytes, template: str = "nature") -> Path:
        source = self.root / "official package.zip"
        source.write_bytes(archive)
        mock.patch.object(templates, f"{template.upper()}_SIZE", len(archive)).start()
        mock.patch.object(templates, f"{template.upper()}_SHA256", hashlib.sha256(archive).hexdigest()).start()
        return source

    def science_fixture(self):
        """Use synthetic bytes to exercise local source validation independently."""
        files = {name: f"synthetic upstream {name}\n".encode() for name in templates.SCIENCE_MEMBERS}
        mock.patch.object(templates, "SCIENCE_SHA256", {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}).start()
        source = self.root / "官方 template source"
        source.mkdir()
        for name, content in files.items():
            (source / name).write_bytes(content)
        return source, files
