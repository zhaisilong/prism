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


class VersionTests(unittest.TestCase):
    def test_version_tag_and_release_date(self):
        for version in ("v0.1.0 2026-10-24", "v0.1.1 2026-10-24", "v10.20.30 2024-02-29"):
            with self.subTest(version=version), mock.patch.object(Path, "read_text", return_value=version + "\n"):
                self.assertEqual(build_support.project_version(), version)
        for version in (
            "2026.10.24", "2026.10.24.1", "1.0.0 2026-10-24", "v1.0.0",
            "v1.0 2026-10-24", "v01.0.0 2026-10-24", "v1.0.0 2026-02-29",
            "v1.0.0 2026-1-1", "v1.0.0 2026.10.24", "v1.0.0  2026-10-24",
            "v1.0.0 2026-10-24\nextra",
        ):
            with self.subTest(version=version), mock.patch.object(Path, "read_text", return_value=version):
                with self.assertRaises(SystemExit):
                    build_support.project_version()

    def test_all_clis_report_root_version_without_a_compiler(self):
        with tempfile.TemporaryDirectory() as temporary:
            env = os.environ.copy()
            env.update(PATH=temporary, PYTHONDONTWRITEBYTECODE="1")
            env.pop("PRISM_PROJECT_DIR", None)
            Path(temporary, "python3.13").symlink_to(sys.executable)
            Path(temporary, "dirname").symlink_to(shutil.which("dirname"))
            expected = f"Prism {ROOT.joinpath('VERSION').read_text().strip()}\n"
            for wrapper in ("latex-note.sh", "latex-review.sh", "latex-paper.sh", "latex-templates.sh"):
                with self.subTest(wrapper=wrapper):
                    result = subprocess.run(["/bin/bash", str(ROOT / "scripts" / wrapper), "--version"], env=env, capture_output=True, text=True, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, expected)




from support.template_test_support import TemplateFixture


class TemplateTests(TemplateFixture, unittest.TestCase):
    def test_english_initialization_is_portable_and_preserves_assets(self):
        destination = self.root / "论文 with spaces" / "new paper"
        templates.initialize(destination, False, language="english")
        self.assertEqual((destination / "main.tex").read_text(), "% paper-template\n")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "prism")
        self.assertEqual(metadata["prism_version"], build_support.project_version())
        self.assertEqual(templates.template_for_project(destination), "prism")
        self.assertEqual(list(destination.parent.glob(".*.prism-init-*")), [])

    def test_ddt_initialization_is_offline_and_copies_shared_examples(self):
        destination = self.root / "论文 with spaces" / "DDT review"
        with mock.patch.object(templates, "nature_package", side_effect=AssertionError("unexpected network package")), mock.patch.object(templates, "bib_package", side_effect=AssertionError("unexpected network package")):
            templates.initialize(destination, False, "ddt", language="english")
        self.assertEqual((destination / "main.tex").read_text(), "% ddt-template\n")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "ddt")
        self.assertEqual(metadata["engine"], "pdflatex")
        self.assertNotIn("upstream", metadata)
        self.assertEqual(templates.template_for_project(destination), "ddt")
        self.assertFalse(list(destination.glob("*.zip")))

    def test_nature_communications_initialization_is_offline(self):
        destination = self.root / "论文 with spaces" / "Nature Communications"
        with mock.patch.object(templates, "nature_package", side_effect=AssertionError("unexpected network package")), mock.patch.object(templates, "bib_package", side_effect=AssertionError("unexpected network package")):
            templates.initialize(destination, False, "nature-communications", language="english")
        self.assertEqual((destination / "main.tex").read_text(), "% nature-communications-template\n")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "nature-communications")
        self.assertEqual(metadata["engine"], "pdflatex")
        self.assertNotIn("upstream", metadata)
        self.assertEqual(templates.template_for_project(destination), "nature-communications")
        self.assertFalse(list(destination.glob("*.zip")))

    def test_jcim_initialization_is_offline_and_copies_shared_examples(self):
        destination = self.root / "论文 with spaces" / "JCIM manuscript"
        with mock.patch.object(templates, "nature_package", side_effect=AssertionError("unexpected network package")), mock.patch.object(templates, "bib_package", side_effect=AssertionError("unexpected network package")):
            templates.initialize(destination, False, "jcim", language="english")
        self.assertEqual((destination / "main.tex").read_text(), "% jcim-template\n")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "jcim")
        self.assertEqual(metadata["engine"], "pdflatex")
        self.assertNotIn("upstream", metadata)
        self.assertEqual(templates.template_for_project(destination), "jcim")
        self.assertFalse(list(destination.glob("*.zip")))

    def test_science_initialization_accepts_directory_and_zip_with_local_metadata(self):
        source, files = self.science_fixture()
        archive_path = self.root / "science package.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            for name, content in files.items():
                archive.writestr(f"official/{name}", content)
        for label, origin in (("directory", source), ("zip", archive_path)):
            with self.subTest(source=label):
                target = self.root / "论文 with spaces" / label
                templates.initialize(target, False, "science-advances", origin, language="english")
                self.assertEqual((target / "main.tex").read_text(), "% science-advances-template\n")
                self.assertEqual((target / "examples.tex").read_text(), "% shared standalone examples\n")
                for source_name, destination_name in templates.SCIENCE_MEMBERS.items():
                    self.assertEqual((target / destination_name).read_bytes(), files[source_name])
                metadata = json.loads((target / templates.METADATA_NAME).read_text())
                self.assertEqual(metadata["template"], "science-advances")
                self.assertEqual(metadata["engine"], "pdflatex")
                self.assertNotIn(str(self.root), json.dumps(metadata))
                self.assertEqual(templates.template_for_project(target), "science-advances")

    def test_science_bad_sources_do_not_modify_target_or_create_backup(self):
        source, files = self.science_fixture()
        target = self.root / "existing science manuscript"
        target.mkdir()
        original = target / "research.tex"
        original.write_bytes(b"private research")
        def check_rejected(origin):
            with self.assertRaises(SystemExit):
                templates.initialize(target, True, "science-advances", origin, language="english")
            self.assertEqual(original.read_bytes(), b"private research")
            self.assertFalse(target.with_name(target.name + ".backup").exists())
            self.assertEqual(list(self.root.glob(".*.prism-init-*")), [])
        (source / "scicite.sty").write_bytes(b"wrong file")
        check_rejected(source)
        (source / "scicite.sty").write_bytes(files["scicite.sty"])
        (source / "sciencemag.bst").unlink()
        check_rejected(source)
        (source / "sciencemag.bst").symlink_to(source / "scicite.sty")
        check_rejected(source)

        bad_zip = self.root / "bad science.zip"
        for unsafe in ("duplicate", "traversal", "symlink", "checksum", "missing"):
            with self.subTest(unsafe=unsafe), zipfile.ZipFile(bad_zip, "w") as archive:
                for name, content in files.items():
                    if unsafe == "missing" and name == "sciencemag.bst":
                        continue
                    if unsafe == "symlink" and name == "scicite.sty":
                        info = zipfile.ZipInfo(name)
                        info.create_system = 3
                        info.external_attr = 0o120777 << 16
                        archive.writestr(info, "somewhere")
                    elif unsafe == "checksum" and name == "scicite.sty":
                        archive.writestr(f"folder/{name}", b"tampered")
                    else:
                        archive.writestr(f"folder/{name}", content)
                if unsafe == "duplicate":
                    archive.writestr("other/scicite.sty", files["scicite.sty"])
                elif unsafe == "traversal":
                    archive.writestr("../escape.txt", "bad")
            check_rejected(bad_zip)
        self.assertFalse((self.root / "escape.txt").exists())
        missing_parent = self.root / "new parent" / "paper"
        with self.assertRaises(SystemExit):
            templates.initialize(missing_parent, False, "science-advances", bad_zip, language="english")
        self.assertFalse(missing_parent.parent.exists())

    def test_science_force_backs_up_existing_project_only_after_validation(self):
        source, files = self.science_fixture()
        target = self.root / "existing science project"
        target.mkdir()
        (target / "research.tex").write_bytes(b"private research")
        templates.initialize(target, True, "science-advances", source, language="english")
        from support.prism_test_support import saved_backup
        self.assertEqual((saved_backup(target) / "research.tex").read_bytes(), b"private research")
        self.assertEqual((target / "scicite.sty").read_bytes(), files["scicite.sty"])
        for name, content in files.items():
            self.assertEqual((source / name).read_bytes(), content)

    def test_science_refuses_source_and_target_overlap(self):
        source, files = self.science_fixture()
        for target in (source, source / "new project", source.parent):
            with self.subTest(target=target), self.assertRaises(SystemExit):
                templates.initialize(target, True, "science-advances", source, language="english")
            for name, content in files.items():
                self.assertEqual((source / name).read_bytes(), content)
            self.assertFalse(source.with_name(source.name + ".backup").exists())
            self.assertFalse((source / "new project").exists())

    def test_offline_nature_keeps_original_zip_and_copies_only_named_members(self):
        archive = self.package()
        source = self.pinned_source(archive)
        destination = self.root / "nature paper"
        templates.initialize(destination, False, "nature", source, language="english")
        self.assertEqual((destination / "main.tex").read_text(), "% nature-official-template\n")
        self.assertEqual((destination / templates.NATURE_ARCHIVE).read_bytes(), archive)
        self.assertTrue((destination / "sn-jnl.cls").is_file())
        self.assertTrue((destination / "sn-nature.bst").is_file())
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        self.assertFalse((destination / "install.sh").exists())
        self.assertFalse((self.root / "not-extracted.txt").exists())
        self.assertEqual(templates.template_for_project(destination), "nature")
        self.assertEqual(templates.template_engine("nature", "auto"), "pdflatex")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["variant"], "sn-jnl")
        self.assertEqual(metadata["upstream"]["sha256"], hashlib.sha256(archive).hexdigest())

    def test_official_nature_requires_explicit_local_source_without_network(self):
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("unexpected network access")) as fetch:
            with self.assertRaises(SystemExit):
                templates.nature_package(None)
        fetch.assert_not_called()

    def test_offline_bib_keeps_official_archive_and_only_required_resources(self):
        archive = self.package(template="bib")
        source = self.pinned_source(archive, "bib")
        destination = self.root / "论文 with spaces" / "BIB manuscript"
        templates.initialize(destination, False, "bib", source, language="english")
        self.assertEqual((destination / templates.BIB_ARCHIVE).read_bytes(), archive)
        self.assertEqual((destination / "main.tex").read_text(), "% bib-template\n")
        for member, filename in templates.BIB_MEMBERS.items():
            self.assertEqual((destination / filename).read_text(), f"official fixture {member}")
        self.assertEqual((destination / "examples.tex").read_text(), "% shared standalone examples\n")
        self.assertFalse((destination / "install.sh").exists())
        self.assertFalse((self.root / "not-extracted.txt").exists())
        self.assertEqual(templates.template_for_project(destination), "bib")
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["engine"], "pdflatex")
        self.assertEqual(metadata["upstream"], {
            "url": templates.BIB_URL,
            "sha256": hashlib.sha256(archive).hexdigest(),
            "archive": templates.BIB_ARCHIVE,
        })
        self.assertEqual(list(destination.parent.glob(".*.prism-init-*")), [])

    def test_bundled_bib_initialization_never_downloads_or_stores_archive(self):
        destination = self.root / "bundled BIB"
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("unexpected network access")) as fetch:
            templates.initialize(destination, False, "bib", language="english")
        fetch.assert_not_called()
        for filename in templates.BIB_MEMBERS.values():
            expected = self.asset_dir / "upstream/oup/1.5" / filename
            self.assertEqual((destination / filename).read_bytes(), expected.read_bytes())
        self.assertFalse(list(destination.glob("*.zip")))
        metadata = json.loads((destination / templates.METADATA_NAME).read_text())
        self.assertNotIn(str(self.root), json.dumps(metadata))

    def test_every_english_template_initializes_without_network_in_chinese_paths(self):
        before = {path.relative_to(self.asset_dir): path.read_bytes()
                  for path in self.asset_dir.rglob("*") if path.is_file()}
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("unexpected network access")) as fetch:
            for name, details in templates.TEMPLATES.items():
                with self.subTest(template=name):
                    target = self.root / "离线论文 with spaces" / name
                    templates.initialize(target, False, details["id"], language="english")
                    metadata = json.loads((target / templates.METADATA_NAME).read_text())
                    self.assertEqual(metadata["template"], name)
                    self.assertEqual(metadata["template_id"], details["id"])
                    self.assertEqual(templates.template_for_project(target), name)
                    self.assertFalse(list(target.glob("*.zip")))
                    self.assertNotIn(str(self.root), json.dumps(metadata))
                    variant = templates.template_variant_for_project(target)
                    for filename in templates.template_resources(name, variant):
                        self.assertTrue((target / filename).is_file(), filename)
        fetch.assert_not_called()
        self.assertEqual({path.relative_to(self.asset_dir): path.read_bytes()
                          for path in self.asset_dir.rglob("*") if path.is_file()}, before)

    def test_nature_default_and_legacy_variants_keep_distinct_dependencies(self):
        target = self.root / "Nature 离线初稿"
        templates.initialize(target, False, "nature", language="english")
        self.assertEqual((target / "main.tex").read_text(), "% nature-template\n")
        metadata_path = target / templates.METADATA_NAME
        metadata = json.loads(metadata_path.read_text())
        self.assertEqual(metadata["variant"], "prism-article")
        self.assertEqual(templates.template_variant_for_project(target), "prism-article")
        self.assertEqual(templates.template_resources("nature", "prism-article"), ())
        self.assertIn("article.cls", templates.template_packages("nature", "auto", "prism-article"))
        self.assertNotIn("upstream", metadata)
        self.assertFalse((target / "sn-jnl.cls").exists())
        for legacy in ({"template": "nature"},
                       {"schema_version": 1, "template": "nature", "template_id": "family/nature-nmi"}):
            with self.subTest(legacy=legacy):
                original = json.dumps(legacy).encode()
                metadata_path.write_bytes(original)
                self.assertEqual(templates.template_for_project(target), "nature")
                self.assertEqual(templates.template_variant_for_project(target), "sn-jnl")
                self.assertEqual(metadata_path.read_bytes(), original)
        self.assertEqual(templates.template_resources("nature", "sn-jnl"),
                         ("sn-jnl.cls", "sn-nature.bst"))

    def test_legacy_nature_cli_id_initializes_current_nature_without_network(self):
        from prism_latex import paper
        args = paper.parser().parse_args(["--init", str(self.root / "legacy"),
                                          "--template", "family/nature-nmi"])
        self.assertEqual(args.template, "family/nature-nmi")
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("network")) as fetch:
            templates.initialize(self.root / "legacy", False, args.template, language="english")
        metadata = json.loads((self.root / "legacy" / templates.METADATA_NAME).read_text())
        self.assertEqual(metadata["template"], "nature")
        self.assertEqual(metadata["template_id"], "journal/nature")
        self.assertEqual(metadata["variant"], "prism-article")
        fetch.assert_not_called()

    def test_invalid_metadata_variants_are_rejected_without_rewriting(self):
        metadata_path = self.root / templates.METADATA_NAME
        for metadata in ({"template": "nature", "variant": "unknown"},
                         {"template": "nature", "variant": []},
                         {"template": "nature", "variant": None},
                         {"template": "jcim", "variant": "sn-jnl"}):
            with self.subTest(metadata=metadata):
                original = json.dumps(metadata).encode()
                metadata_path.write_bytes(original)
                with self.assertRaisesRegex(SystemExit, "Invalid Prism template metadata"):
                    templates.template_for_project(self.root)
                self.assertEqual(metadata_path.read_bytes(), original)
