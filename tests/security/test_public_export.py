from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest import mock

from support.public_export_test_support import EXPORT, ROOT, PublicExportSupport


class PublicExportTests(PublicExportSupport, unittest.TestCase):
    def test_export_uses_allowlist_without_git_and_preserves_text_and_execution(self):
        self.write(".gitattributes", "skills/paper-latex/assets/upstream/** -text -whitespace\n")
        self.write("VERSION", "1.0.0\n")
        runner = self.write("scripts/run.sh", "#!/bin/sh\nexit 0\n")
        runner.chmod(0o755)
        self.write("skills/paper/assets/references.bib", "@misc{sample, title={Demonstration}}\n")
        self.write("docs/中文 guide.md", "# 使用指南\n")
        self.write("tests/fixtures/review.md", "Journal: Example Journal\nReview ID: MS-EXAMPLE\n")
        self.write("projects/Notes/private.md", "local research\n")
        self.write("archives/snapshot/README.md", "historical material\n")
        self.write("references.bib", "private collection\n")
        self.write("latex-templates/template.tex", "retired material\n")
        self.write(".git/config", "remote and identity\n")
        self.write(".env", "local configuration\n")
        result = self.run_cli("--out", self.output, "--manifest", self.manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = {
            ".gitattributes", "README.md", "LICENSE", "VERSION", "projects/.gitkeep", "scripts/run.sh", EXPORT.PUBLIC_FILE_LIST,
            "skills/paper/assets/references.bib", "docs/中文 guide.md", "tests/fixtures/review.md",
        }
        self.assertEqual({path.relative_to(self.output).as_posix() for path in self.output.rglob("*") if path.is_file()}, expected)
        self.assertEqual((self.output / "scripts/run.sh").stat().st_mode & 0o777, 0o755)
        self.assertEqual((self.output / "docs/中文 guide.md").read_text(), "# 使用指南\n")
        data = json.loads(self.manifest.read_text())
        self.assertEqual(data["file_count"], len(expected))
        self.assertEqual({entry["path"] for entry in data["files"]}, expected)
        self.assertNotIn(str(self.source), self.manifest.read_text())
        self.assertFalse((self.output / "inventory.json").exists())
        self.assertFalse(list(self.root.glob(".prism-export-*")))

    def test_empty_codex_config_and_example_are_public_but_local_authors_are_excluded(self):
        config = self.write(".codex_rc", "")
        self.write("authors.example.csv", "name,email,affiliation,orcid,notes\nExample,person@example.org,Example Institute,,\n")
        self.write("authors.csv", "private local content\n")
        result = self.run_cli("--out", self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.output / "authors.csv").exists())
        self.assertTrue((self.output / "authors.example.csv").exists())
        config.write_text("local configuration\n")
        result = self.run_cli("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("expected-empty-file", result.stderr)
        self.assertNotIn("local configuration", result.stderr)

    def test_audit_checks_untracked_maintained_files_and_never_prints_values(self):
        examples = {
            "home": "/" + "Users" + "/" + "private-person" + "/" + "draft.tex",
            "linux_home": "/" + "home" + "/" + "private-person" + "/" + "draft.tex",
            "unicode_home": "/" + "Users" + "/" + "研究者" + "/" + "draft.tex",
            "windows_home": "C:" + chr(92) + "Users" + chr(92) + "private-person" + chr(92) + "draft.tex",
            "email": "researcher" + chr(64) + "institution.edu",
            "github": "gh" + "p_" + "a" * 36,
            "aws": "AK" + "IA" + "A" * 16,
            "openai": "sk" + "-" + "a" * 40,
            "private_key": "-----BEGIN " + "RSA " + "PRIVATE " + "KEY-----",
        }
        for name, private_value in examples.items():
            with self.subTest(name=name):
                candidate = self.write("docs/new.md", "Private value: " + private_value + "\n")
                result = self.run_cli("--check")
                self.assertEqual(result.returncode, 1)
                self.assertIn("docs/new.md:", result.stderr)
                self.assertNotIn(private_value, result.stdout + result.stderr)
                candidate.unlink()
        self.assertFalse(self.output.exists())

    def test_example_contacts_regex_source_and_synthetic_fixture_are_allowed(self):
        self.write("skills/paper/main.tex", "Contact: author@example.org\n")
        self.write("tests/pattern.py", "PATTERN = r'[A-Z0-9._%+-]+@([A-Z0-9.-]+\\.[A-Z]{2,})'\n")
        self.write("tests/fixtures/review.md", "Journal: Example Journal\nReview ID: MS-EXAMPLE\nConfidential Comments to Editor\nSynthetic fixture only.\n")
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Audit passed", result.stdout)
        self.assertEqual(sorted(self.root.iterdir()), [self.source])

    def test_symlinks_are_blocked_without_traversing_external_or_excluded_roots(self):
        outside = self.root / "private"
        outside.mkdir()
        (outside / "document.md").write_text("private content\n")
        link = self.source / "docs"
        link.symlink_to(outside, target_is_directory=True)
        result = self.run_cli("--out", self.output)
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs: symlink", result.stderr)
        self.assertNotIn("private content", result.stderr)
        self.assertFalse(self.output.exists())
        link.unlink()
        (self.source / "External").symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.run_cli("--check").returncode, 0)
        self.write("docs/safe.md", "safe\n")
        (self.source / "docs" / "linked.md").symlink_to(outside / "document.md")
        self.assertEqual(self.run_cli("--check").returncode, 1)

    def test_directory_swaps_during_enumeration_never_follow_external_links(self):
        self.write("docs/guide.md", "Public synthetic guide.\n")
        outside = self.root / "external"
        outside.mkdir()
        (outside / "docs").mkdir()
        private_name = "SYNTHETIC-PRIVATE-RESEARCH-TITLE.txt"
        (outside / private_name).write_text("Synthetic private text.\n")
        (outside / "docs" / private_name).write_text("Synthetic private text.\n")
        identity = lambda info: (info.st_dev, info.st_ino)
        outside_identities = {identity(outside.stat()), identity((outside / "docs").stat())}
        original_listdir = os.listdir

        for victim in (self.source, self.source / "docs"):
            with self.subTest(boundary=victim.name):
                victim_identity = identity(victim.stat())
                saved = self.root / "moved-directory"
                swapped = False
                enumerated_outside = False

                def swapping_listdir(path):
                    nonlocal swapped, enumerated_outside
                    info = os.fstat(path) if isinstance(path, int) else os.stat(path)
                    if identity(info) == victim_identity and not swapped:
                        victim.rename(saved)
                        victim.symlink_to(outside, target_is_directory=True)
                        swapped = True
                    enumerated = os.fstat(path) if isinstance(path, int) else os.stat(path)
                    enumerated_outside |= identity(enumerated) in outside_identities
                    return original_listdir(path)

                try:
                    with mock.patch.object(EXPORT.os, "listdir", side_effect=swapping_listdir):
                        with self.assertRaises(EXPORT.ExportError) as caught:
                            EXPORT.export(self.source, self.output, self.manifest)
                    self.assertTrue(swapped)
                    self.assertFalse(enumerated_outside)
                    self.assertNotIn(private_name, str(caught.exception))
                    self.assertFalse(self.output.exists())
                    self.assertFalse(self.manifest.exists())
                finally:
                    if swapped:
                        victim.unlink()
                        saved.rename(victim)

    def test_project_swap_before_placeholder_lookup_never_stats_external_content(self):
        outside = self.root / "external"
        outside.mkdir()
        outside_placeholder = outside / ".gitkeep"
        outside_placeholder.write_text("Synthetic private text.\n")
        victim = self.source / "projects"
        saved = self.root / "moved-projects"
        identity = lambda info: (info.st_dev, info.st_ino)
        victim_identity = identity(victim.stat())
        private_identity = identity(outside_placeholder.stat())
        original_stat = os.stat
        swapped = False
        inspected_outside = False

        def swapping_stat(path, *args, **kwargs):
            nonlocal swapped, inspected_outside
            parent_fd = kwargs.get("dir_fd")
            placeholder_lookup = (
                path == ".gitkeep" and parent_fd is not None
                and identity(os.fstat(parent_fd)) == victim_identity
            ) or (parent_fd is None and Path(path) == victim / ".gitkeep")
            if placeholder_lookup and not swapped:
                victim.rename(saved)
                victim.symlink_to(outside, target_is_directory=True)
                swapped = True
            result = original_stat(path, *args, **kwargs)
            if placeholder_lookup:
                inspected_outside |= identity(result) == private_identity
            return result

        try:
            with mock.patch.object(EXPORT.os, "stat", side_effect=swapping_stat):
                with self.assertRaises(EXPORT.ExportError) as caught:
                    EXPORT.export(self.source, self.output, self.manifest)
            self.assertTrue(swapped)
            self.assertFalse(inspected_outside)
            self.assertNotIn("Synthetic private text", str(caught.exception))
            self.assertFalse(self.output.exists())
            self.assertFalse(self.manifest.exists())
        finally:
            if swapped:
                victim.unlink()
                saved.rename(victim)

    def test_reviewed_upstream_notices_keep_attribution_only_at_exact_paths(self):
        for relative in EXPORT.UPSTREAM_NOTICE_SHA256:
            target = self.source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
            self.approve(relative)
        result = self.run_cli("--out", self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        for relative in EXPORT.UPSTREAM_NOTICE_SHA256:
            self.assertEqual((self.output / relative).read_bytes(), (ROOT / relative).read_bytes())
        unrelated = self.source / "docs/copied-notice.txt"
        unrelated.parent.mkdir(exist_ok=True)
        unrelated.write_bytes((ROOT / next(iter(EXPORT.UPSTREAM_NOTICE_SHA256))).read_bytes())
        self.approve("docs/copied-notice.txt")
        rejected = self.run_cli("--check")
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("docs/copied-notice.txt: non-example-email", rejected.stderr)

    def test_changed_upstream_notice_cannot_hide_personal_data(self):
        relative = next(iter(EXPORT.UPSTREAM_NOTICE_SHA256))
        original = (ROOT / relative).read_bytes()
        target = self.source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        private = "private-person" + chr(64) + "private-domain.invalid"
        target.write_bytes(original + ("\n" + private).encode())
        self.approve(relative)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("upstream-notice-changed", result.stderr)
        self.assertIn("non-example-email", result.stderr)
        self.assertNotIn(private, result.stdout + result.stderr)
        target.write_bytes(original + b"\n")
        self.assertEqual(self.run_cli("--check").returncode, 1)

    def test_attribution_exception_never_disables_credentials_or_path_checks(self):
        relative = next(iter(EXPORT.UPSTREAM_NOTICE_SHA256))
        fixtures = {
            "github-token": "gh" + "p_" + "A" * 36,
            "absolute-home-path": "/" + "Users" + "/" + "private-person" + "/draft.tex",
        }
        for rule, private in fixtures.items():
            with self.subTest(rule=rule):
                target = self.source / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                content = ("Copyright contact: " + private + "\n").encode()
                target.write_bytes(content)
                self.approve(relative)
                approved = {relative: hashlib.sha256(content).hexdigest()}
                with mock.patch.object(EXPORT, "UPSTREAM_NOTICE_SHA256", approved):
                    with self.assertRaisesRegex(EXPORT.ExportError, rule) as caught:
                        EXPORT.inventory(self.source)
                self.assertNotIn(private, str(caught.exception))
