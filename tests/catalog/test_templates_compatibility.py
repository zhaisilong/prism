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
from prism_latex import build_support, templates




from support.template_test_support import TemplateFixture


class TemplateTestsAdditional(TemplateFixture, unittest.TestCase):
    def test_missing_corrupt_or_linked_bundled_resources_never_replace_targets(self):
        resources = (("bib", "oup/1.5/oup-authoring-template.cls"),
                     ("bioinformatics", "oup/1.5/oup-abbrvnat.bst"),
                     ("science-advances", "science/1.0/scicite.sty"))
        for name, relative in resources:
            path = self.asset_dir / "upstream" / relative
            content = path.read_bytes()
            for state in ("missing", "corrupt", "symlink"):
                with self.subTest(template=name, state=state):
                    target = self.root / f"existing-{name}-{state}"
                    target.mkdir()
                    original = target / "research.tex"
                    original.write_bytes(b"private research fixture")
                    path.unlink()
                    if state == "corrupt":
                        path.write_bytes(content + b"changed")
                    elif state == "symlink":
                        path.symlink_to(original)
                    try:
                        with self.assertRaises(SystemExit):
                            templates.initialize(target, True, name, language="english")
                        self.assertEqual(original.read_bytes(), b"private research fixture")
                        self.assertFalse(target.with_name(target.name + ".backup").exists())
                        fresh = self.root / f"new-{name}-{state}" / "paper"
                        with self.assertRaises(SystemExit):
                            templates.initialize(fresh, False, name, language="english")
                        self.assertFalse(fresh.parent.exists())
                    finally:
                        if path.exists() or path.is_symlink():
                            path.unlink()
                        path.write_bytes(content)
        self.assertEqual(list(self.root.glob(".*.prism-init-*")), [])

    def test_explicit_official_sources_inside_targets_are_never_retired_by_force(self):
        for name in ("nature", "bib", "bioinformatics"):
            with self.subTest(template=name):
                target = self.root / f"existing-{name}-source"
                target.mkdir()
                source = target / "official source.zip"
                source.write_bytes(b"source archive fixture")
                original = target / "research.tex"
                original.write_bytes(b"private research fixture")
                with self.assertRaisesRegex(SystemExit, "(must not overlap|不得重叠)"):
                    templates.initialize(target, True, name, source, language="english")
                self.assertEqual(source.read_bytes(), b"source archive fixture")
                self.assertEqual(original.read_bytes(), b"private research fixture")
                self.assertFalse(target.with_name(target.name + ".backup").exists())

    def test_bad_bib_archives_preserve_existing_project_before_force_backup(self):
        destination = self.root / "existing BIB paper"
        destination.mkdir()
        original = destination / "research.tex"
        original.write_bytes(b"private research")
        source = self.root / "wrong.zip"
        source.write_bytes(b"untrusted bytes")
        with self.assertRaisesRegex(SystemExit, "checksum mismatch"):
            templates.initialize(destination, True, "bib", source, language="english")
        member = next(iter(templates.BIB_MEMBERS))
        for archive in (b"not a zip", self.package(template="bib", missing=member), self.package(template="bib", symlink=member)):
            with self.subTest(archive=archive[:20]):
                source = self.pinned_source(archive, "bib")
                with self.assertRaisesRegex(SystemExit, "Invalid BIB template ZIP"):
                    templates.initialize(destination, True, "bib", source, language="english")
                self.assertEqual(original.read_bytes(), b"private research")
                self.assertFalse(destination.with_name("existing BIB paper.backup").exists())
        self.assertEqual(list(self.root.glob(".*.prism-init-*")), [])

    def test_invalid_bib_package_does_not_create_target_parent(self):
        source = self.root / "wrong.zip"
        source.write_bytes(b"untrusted bytes")
        destination = self.root / "new parent" / "new paper"
        with self.assertRaisesRegex(SystemExit, "checksum mismatch"):
            templates.initialize(destination, False, "bib", source, language="english")
        self.assertFalse(destination.parent.exists())

    def test_bad_hash_or_invalid_zip_leaves_force_target_and_backups_untouched(self):
        destination = self.root / "existing"
        destination.mkdir()
        original = destination / "research.tex"
        original.write_bytes(b"private research")
        source = self.root / "wrong.zip"
        source.write_bytes(b"untrusted bytes")
        with self.assertRaisesRegex(SystemExit, "checksum mismatch"):
            templates.initialize(destination, True, "nature", source, language="english")
        self.assertEqual(original.read_bytes(), b"private research")
        self.assertFalse(destination.with_name("existing.backup").exists())
        for archive in (b"not a zip", self.package(missing=next(iter(templates.NATURE_MEMBERS))), self.package(symlink=next(iter(templates.NATURE_MEMBERS)))):
            with self.subTest(archive=archive[:20]):
                source = self.pinned_source(archive)
                with self.assertRaisesRegex(SystemExit, "Invalid Nature template ZIP"):
                    templates.initialize(destination, True, "nature", source, language="english")
                self.assertEqual(original.read_bytes(), b"private research")
                self.assertFalse(destination.with_name("existing.backup").exists())
        self.assertEqual(list(self.root.glob(".*.prism-init-*")), [])

    def test_nonempty_file_and_symlink_targets_are_protected(self):
        destination = self.root / "existing"
        destination.mkdir()
        (destination / "original").write_text("keep")
        with self.assertRaisesRegex(SystemExit, "(not empty|不为空)"):
            templates.initialize(destination, False, language="english")
        regular_file = self.root / "file"
        regular_file.write_text("keep")
        link = self.root / "link"
        link.symlink_to(destination, target_is_directory=True)
        for target in (regular_file, link):
            with self.subTest(target=target), self.assertRaises(SystemExit):
                templates.initialize(target, True, language="english")
        self.assertEqual((destination / "original").read_text(), "keep")
        self.assertEqual(regular_file.read_text(), "keep")
        self.assertTrue(link.is_symlink())

    def test_force_backup_preserves_files_links_and_existing_backup(self):
        destination = self.root / "existing"
        destination.mkdir()
        (destination / "original").write_bytes(b"research")
        (destination / "attachment").symlink_to("original")
        destination.with_name("existing.backup").write_text("older backup")
        templates.initialize(destination, True, language="english")
        backup = destination.with_name("existing.backup-1")
        self.assertEqual((backup / "original").read_bytes(), b"research")
        self.assertEqual(os.readlink(backup / "attachment"), "original")
        self.assertEqual(destination.with_name("existing.backup").read_text(), "older backup")
        self.assertTrue((destination / "main.tex").is_file())

    def test_staging_and_publication_failures_restore_existing_target(self):
        destination = self.root / "existing"
        destination.mkdir()
        (destination / "original").write_text("keep")
        for operation in ("write_bytes", "replace"):
            module = Path if operation == "write_bytes" else templates.os
            with self.subTest(operation=operation), mock.patch.object(module, operation, side_effect=OSError("deliberate failure")):
                with self.assertRaisesRegex(SystemExit, "(Could not initialize|无法初始化论文)"):
                    templates.initialize(destination, True, language="english")
            self.assertEqual((destination / "original").read_text(), "keep")
            self.assertFalse(destination.with_name("existing.backup").exists())
            self.assertEqual(list(self.root.glob(".*.prism-init-*")), [])

    def test_changed_target_is_not_backed_up_or_replaced(self):
        destination = self.root / "existing"
        destination.mkdir()
        original = destination / "original"
        original.write_text("before")
        def changed_source(source):
            original.write_text("changed while preparing source")
            return b"archive", {"sn-jnl.cls": b"class", "sn-nature.bst": b"bst"}
        with mock.patch.object(templates, "nature_package", side_effect=changed_source):
            with self.assertRaisesRegex(SystemExit, "(changed during preparation|在准备期间发生变化)"):
                templates.initialize(destination, True, "nature", self.root / "explicit source.zip", language="english")
        self.assertEqual(original.read_text(), "changed while preparing source")
        self.assertFalse(destination.with_name("existing.backup").exists())

    def test_template_metadata_rejects_unknown_or_broken_content(self):
        self.assertIsNone(templates.template_for_project(self.root))
        for content in ('{"template":"unknown"}', '{"template":[]}', "[]", "not json"):
            with self.subTest(content=content):
                (self.root / templates.METADATA_NAME).write_text(content)
                with self.assertRaisesRegex(SystemExit, "(Invalid Prism template metadata|Prism 模板元数据无效)"):
                    templates.template_for_project(self.root)

    def test_canonical_ids_resolve_to_existing_aliases(self):
        names = {
            "generic/prism": "prism", "family/nature-nmi": "nature", "journal/nature": "nature",
            "journal/nature-machine-intelligence": "nmi",
            "journal/nature-communications": "nature-communications",
            "journal/science-advances": "science-advances",
            "journal/briefings-in-bioinformatics": "bib",
            "journal/drug-discovery-today": "ddt", "journal/jcim": "jcim",
            "journal/jacs": "jacs", "journal/bioinformatics": "bioinformatics",
            "journal/journal-of-cheminformatics": "jcheminformatics",
            "journal/nucleic-acids-research": "nar",
            "journal/angewandte-chemie-international-edition": "angew",
            "journal/advanced-science": "advanced-science",
            "journal/dyes-and-pigments": "dyes",
            "journal/nature-methods": "nature-methods",
            "journal/rsc-advances": "rsc-advances",
        }
        for canonical, alias in names.items():
            with self.subTest(canonical=canonical):
                self.assertEqual(templates.resolve_template(canonical), alias)
                self.assertEqual(templates.resolve_template(alias), alias)
                self.assertEqual(templates.template_engine(canonical, "auto"),
                                 templates.template_engine(alias, "auto"))
        for unsupported in ("journal/unknown", "conference/icml/2026", "journal/plos"):
            with self.subTest(unsupported=unsupported), self.assertRaises(ValueError):
                templates.resolve_template(unsupported)

    def test_registry_rejects_alias_and_canonical_collisions(self):
        records = dict(templates.CATALOG.templates)
        records["duplicate"] = replace(records["jcim"], alias="duplicate")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            templates.TemplateCatalog(records, templates.CATALOG.profiles)
        # Canonical IDs contain a slash and cannot masquerade as short aliases.
        with self.assertRaisesRegex(ValueError, "alias"):
            replace(records["jacs"], alias="journal/jcim")

    def test_legacy_and_versioned_metadata_resolve_without_rewriting(self):
        path = self.root / templates.METADATA_NAME
        cases = [
            ({"template": "jcim", "engine": "pdflatex"}, "jcim"),
            ({"template": "bib", "prism_version": "2026.10.24"}, "bib"),
            ({"schema_version": 1, "template": "jcim", "template_id": "journal/jcim"}, "jcim"),
            ({"schema_version": 1, "template": "nature", "template_id": "family/nature-nmi"}, "nature"),
            ({"schema_version": 1, "template": "nature", "template_id": "journal/nature", "variant": "prism-article"}, "nature"),
            ({"schema_version": 1, "template": "family/nature-nmi", "template_id": "family/nature-nmi", "variant": "sn-jnl"}, "nature"),
            ({"schema_version": 1, "template": "bioinformatics", "template_id": "journal/bioinformatics"}, "bioinformatics"),
        ]
        for metadata, expected in cases:
            with self.subTest(metadata=metadata):
                original = json.dumps(metadata).encode()
                path.write_bytes(original)
                self.assertEqual(templates.template_for_project(self.root), expected)
                self.assertEqual(path.read_bytes(), original)
        for metadata in (
            {"schema_version": 1, "template": "jcim", "template_id": "journal/jacs"},
            {"schema_version": 1, "template": "nmi", "template_id": "family/nature-nmi"},
            {"schema_version": 1, "template": "nature", "template_id": "journal/nature-machine-intelligence"},
            {"schema_version": 1, "template": "jcim", "template_id": "journal/unknown"},
            {"schema_version": 99, "template": "jcim", "template_id": "journal/jcim"},
            {"schema_version": True, "template": "jcim", "template_id": "journal/jcim"},
            {"template": "jcim", "template_id": "journal/jcim"},
            {"schema_version": 1, "template": "jcim"},
        ):
            with self.subTest(metadata=metadata):
                original = json.dumps(metadata).encode()
                path.write_bytes(original)
                with self.assertRaisesRegex(SystemExit, "(Invalid Prism template metadata|Prism 模板元数据无效)"):
                    templates.template_for_project(self.root)
                self.assertEqual(path.read_bytes(), original)

    def test_new_jacs_metadata_contains_canonical_and_compatible_alias(self):
        destination = self.root / "论文 with spaces" / "JACS"
        templates.initialize(destination, False, "journal/jacs", language="english")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["schema_version"], 1)
        self.assertEqual(metadata["template"], "jacs")
        self.assertEqual(metadata["template_id"], "journal/jacs")
        self.assertEqual(templates.template_for_project(destination), "jacs")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")

    def test_bioinformatics_canonical_zip_import_preserves_user_target_on_failure(self):
        archive = self.package(template="bib")
        buffer = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(archive)) as existing, zipfile.ZipFile(buffer, "w") as updated:
            for info in existing.infolist():
                updated.writestr(info, existing.read(info))
            updated.writestr("oup-authoring-template/oup-abbrvnat.bst", "author-year fixture")
        source = self.pinned_source(buffer.getvalue(), "bib")
        destination = self.root / "论文 with spaces" / "Bioinformatics"
        templates.initialize(destination, False, "journal/bioinformatics", source, language="english")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "bioinformatics")
        self.assertEqual(metadata["template_id"], "journal/bioinformatics")
        self.assertEqual((destination / "oup-abbrvnat.bst").read_text(), "author-year fixture")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        self.assertEqual(templates.template_for_project(destination), "bioinformatics")
        self.assertIn("oup-abbrvnat.bst", templates.template_resources("bioinformatics"))
        bad_source = self.root / "incorrect.zip"
        bad_source.write_bytes(b"wrong version")
        before = {p: p.read_bytes() for p in destination.rglob("*") if p.is_file()}
        with self.assertRaises(SystemExit):
            templates.initialize(destination, True, "journal/bioinformatics", bad_source, language="english")
        self.assertEqual({p: p.read_bytes() for p in destination.rglob("*") if p.is_file()}, before)
        self.assertFalse(destination.with_name(destination.name + ".backup").exists())

    def test_pdflatex_dependencies_do_not_require_unicode_fonts_or_cjk(self):
        def kpsewhich(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, f"/tex/{command[-1]}\n", "")
        with mock.patch.object(build_support.shutil, "which", side_effect=lambda command: f"/bin/{command}"), mock.patch.object(build_support.subprocess, "run", side_effect=kpsewhich):
            ok, rows = build_support.dependency_report("pdflatex", templates.NATURE_PACKAGES)
        self.assertTrue(ok)
        report = "\n".join(rows)
        self.assertIn("engine: pdflatex", report)
        for excluded in ("fontspec", "Fandol", "texgyre", "xeCJK", "luatexja"):
            self.assertNotIn(excluded, report)
        self.assertIn("-pdf", build_support.latexmk_command("pdflatex", "main.tex"))
        with mock.patch.object(build_support.shutil, "which", side_effect=lambda command: "/bin/pdflatex" if command == "pdflatex" else None):
            self.assertEqual(build_support.choose_engine("pdflatex"), "pdflatex")
            with self.assertRaises(SystemExit):
                build_support.choose_engine("auto")

    def test_registered_profiles_reject_incompatible_engines(self):
        self.assertEqual(templates.template_engine("prism", "auto"), "auto")
        self.assertEqual(templates.template_engine("nature", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("nature", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine("nature-communications", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("nature-communications", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine("bib", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("bib", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine("ddt", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("ddt", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine("jcim", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("jcim", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine("science-advances", "auto"), "pdflatex")
        self.assertEqual(templates.template_engine("science-advances", "pdflatex"), "pdflatex")
        self.assertEqual(templates.template_engine(None, "pdflatex"), "pdflatex")
        with self.assertRaisesRegex(SystemExit, "(requires|需要)"):
            templates.template_engine("prism", "pdflatex")
        for template in ("nature", "nature-communications", "bib", "ddt", "jcim", "science-advances"):
            with self.subTest(template=template):
                self.assertEqual(templates.template_engine(template, "xelatex"), "xelatex")
                with self.assertRaisesRegex(SystemExit, "engine"):
                    templates.template_engine(template, "lualatex")
                with self.assertRaisesRegex(SystemExit, "(requires|需要)"):
                    templates.template_engine(template, "pdflatex", "bilingual")
                with self.assertRaisesRegex(SystemExit, "(requires|需要)"):
                    templates.template_packages(template, "pdflatex", language="bilingual")

    def test_bib_dependency_profile_has_oup_packages_and_local_resources(self):
        packages = templates.template_packages("bib", "auto")
        for package in ("flushend.sty", "totcount.sty", "algorithm.sty", "tikz.sty", "subcaption.sty", "unsrt.bst"):
            self.assertIn(package, packages)
        for excluded in ("fontspec.sty", "unicode-math.sty", "xeCJK.sty"):
            self.assertNotIn(excluded, packages)
        self.assertEqual(templates.template_resources("bib"), ("oup-authoring-template.cls", "oup-plain.bst"))

    def test_nature_communications_dependencies_use_distribution_resources(self):
        packages = templates.template_packages("nature-communications", "auto")
        for package in ("article.cls", "natbib.sty", "unsrt.bst", "graphicx.sty", "longtable.sty"):
            self.assertIn(package, packages)
        for excluded in ("sn-jnl.cls", "fontspec.sty", "unicode-math.sty", "xeCJK.sty"):
            self.assertNotIn(excluded, packages)
        self.assertEqual(templates.template_resources("nature-communications"), ())

    def test_ddt_dependency_profile_uses_tex_distribution_resources(self):
        packages = templates.template_packages("ddt", "auto")
        for package in ("elsarticle.cls", "elsarticle-num.bst", "natbib.sty", "graphicx.sty", "longtable.sty", "subcaption.sty"):
            self.assertIn(package, packages)
        for excluded in ("fontspec.sty", "unicode-math.sty", "xeCJK.sty"):
            self.assertNotIn(excluded, packages)
        self.assertEqual(templates.template_resources("ddt"), ())

    def test_jcim_dependency_profile_uses_acs_package_and_style(self):
        packages = templates.template_packages("jcim", "auto")
        for package in ("achemso.sty", "achemso.bst", "natbib.sty", "natmove.sty", "xkeyval.sty", "graphicx.sty"):
            self.assertIn(package, packages)
        for excluded in ("fontspec.sty", "unicode-math.sty", "xeCJK.sty", "mciteplus.sty"):
            self.assertNotIn(excluded, packages)
        self.assertEqual(templates.template_resources("jcim"), ())

    def test_science_dependencies_use_local_upstream_resources(self):
        packages = templates.template_packages("science-advances", "auto")
        self.assertIn("article.cls", packages)
        self.assertNotIn("fontspec.sty", packages)
        self.assertNotIn("scicite.sty", packages)
        self.assertNotIn("sciencemag.bst", packages)
        self.assertIn("scicite.sty", templates.template_resources("science-advances"))
        self.assertIn("sciencemag.bst", templates.template_resources("science-advances"))
