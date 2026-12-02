from __future__ import annotations

import hashlib
import json
import os
import unittest
from unittest import mock

from support.public_export_test_support import EXPORT, PublicExportSupport


class PublicExportSafetyTests(PublicExportSupport, unittest.TestCase):
    def test_caches_and_compiler_outputs_are_excluded_even_if_force_tracked(self):
        self.write("scripts/__pycache__/cached.pyc", "cached\n")
        self.write("skills/paper/main.aux", "intermediate\n")
        self.write("skills/paper/main.spl", "intermediate\n")
        self.write("skills/paper/main.synctex.gz", "intermediate\n")
        self.write("skills/paper/.DS_Store", "desktop metadata\n")
        self.write("scripts/run.py", "print('safe')\n")
        # The exporter never consults an index, including a force-tracked one.
        self.write(".git/index", "tracked cache names would not change the allowlist\n")
        result = self.run_cli("--out", self.output, "--manifest", self.manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.output / "scripts/__pycache__").exists())
        self.assertFalse((self.output / "skills/paper/main.aux").exists())
        self.assertFalse((self.output / "skills/paper/main.spl").exists())
        counts = json.loads(self.manifest.read_text())["exclusions"]
        self.assertEqual(counts["generated-directories"], 1)
        self.assertEqual(counts["generated-files"], 4)

    def test_nested_repository_binary_and_unrecognized_files_are_blocked(self):
        for relative, data in [
            ("skills/example/.git/config", b"metadata"),
            ("docs/preview.pdf", b"%PDF-1.7"),
            ("docs/payload.md", b"hello\0binary"),
            ("docs/raw.txt", bytes([255, 254])),
        ]:
            with self.subTest(relative=relative):
                path = self.source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                self.assertEqual(self.run_cli("--check").returncode, 1)
                path.unlink()
                while path.parent != self.source and not any(path.parent.iterdir()):
                    path = path.parent
                    path.rmdir()

    def test_source_change_aborts_without_partial_snapshot_or_manifest(self):
        original_read = EXPORT._read_regular
        calls = 0

        def changing_read(source, relative):
            nonlocal calls
            result = original_read(source, relative)
            calls += 1
            if calls == 4:
                self.write("README.md", "changed after initial inventory\n")
            return result

        with mock.patch.object(EXPORT, "_read_regular", side_effect=changing_read):
            with self.assertRaisesRegex(EXPORT.ExportError, "source-changed|Source changed"):
                EXPORT.export(self.source, self.output, self.manifest)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.manifest.exists())
        self.assertFalse(list(self.root.glob(".prism-export-*")))

    def test_new_source_file_during_copy_aborts(self):
        original_read = EXPORT._read_regular
        calls = 0

        def adding_read(source, relative):
            nonlocal calls
            result = original_read(source, relative)
            calls += 1
            if calls == 4:
                self.write("docs/added.md", "new source\n", reviewed=False)
            return result

        with mock.patch.object(EXPORT, "_read_regular", side_effect=adding_read):
            with self.assertRaisesRegex(EXPORT.ExportError, "source-changed|Source changed|unreviewed-public-path"):
                EXPORT.export(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_outputs_and_source_boundaries_are_preserved(self):
        self.output.mkdir()
        sentinel = self.output / "keep.txt"
        sentinel.write_text("preserve\n")
        self.assertEqual(self.run_cli("--out", self.output).returncode, 1)
        self.assertEqual(sentinel.read_text(), "preserve\n")
        (self.source / "docs").mkdir()
        self.assertEqual(self.run_cli("--out", self.source / "docs" / "snapshot").returncode, 1)
        self.assertEqual(self.run_cli("--out", self.root / "new", "--manifest", self.source / "docs" / "manifest.json").returncode, 1)
        self.manifest.write_text("preserve manifest\n")
        self.assertEqual(self.run_cli("--out", self.root / "new", "--manifest", self.manifest).returncode, 1)
        self.assertEqual(self.manifest.read_text(), "preserve manifest\n")
        (self.source / ".git").mkdir()
        self.assertEqual(self.run_cli("--out", self.source / ".git" / "snapshot").returncode, 1)
        self.assertEqual(self.run_cli("--out", self.root / "new", "--manifest", self.source / ".git" / "manifest.json").returncode, 1)

    def test_concurrent_output_collision_rolls_back_local_manifest(self):
        def collide(staged, destination):
            destination.mkdir()
            (destination / "keep.txt").write_text("competing output\n")
            raise EXPORT.ExportError("Output already exists; choose a new directory.")

        with mock.patch.object(EXPORT, "_publish_directory", side_effect=collide):
            with self.assertRaisesRegex(EXPORT.ExportError, "already exists"):
                EXPORT.export(self.source, self.output, self.manifest)
        self.assertEqual((self.output / "keep.txt").read_text(), "competing output\n")
        self.assertFalse(self.manifest.exists())

    def test_atomic_publish_refuses_an_existing_empty_directory(self):
        staged = self.root / "staged"
        staged.mkdir()
        (staged / "README.md").write_text("staged source\n")
        self.output.mkdir()
        with self.assertRaisesRegex(EXPORT.ExportError, "already exists"):
            EXPORT._publish_directory(staged, self.output)
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertTrue((staged / "README.md").is_file())

    def test_export_can_live_under_local_archive_without_traversing_it(self):
        archives = self.source / "archives"
        archives.mkdir()
        output = archives / "public"
        result = self.run_cli("--out", output, "--manifest", archives / "manifest.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((output / "archives").exists())

    def test_exact_file_list_is_required_and_must_include_itself(self):
        listing = self.source / EXPORT.PUBLIC_FILE_LIST
        listing.unlink()
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unsafe-or-unreadable-file-list", result.stderr)
        listing.write_text("README.md\nLICENSE\nprojects/.gitkeep\n")
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("file-list-must-include-itself", result.stderr)

    def test_unreviewed_research_text_files_are_rejected_without_scanning_contents(self):
        for relative, content in {
            "docs/report.json": '{"values":[17,23],"status":"synthetic"}\n',
            "tests/manuscript.tex": "Synthetic unpublished paragraph.\n",
            "docs/references.bib": "@misc{synthetic, title={Private example}}\n",
            "docs/table.tsv": "item\tvalue\nA\t17\n",
        }.items():
            with self.subTest(relative=relative):
                path = self.write(relative, content, reviewed=False)
                result = self.run_cli("--out", self.output)
                self.assertEqual(result.returncode, 1)
                self.assertIn(relative + ": unreviewed-public-path", result.stderr)
                self.assertNotIn(content.strip(), result.stdout + result.stderr)
                self.assertFalse(self.output.exists())
                path.unlink()

    def test_approved_template_metadata_and_demo_sources_remain_exportable(self):
        self.write("skills/paper/assets/demo/main.tex", "\\documentclass{article}\n")
        self.write("skills/paper/assets/demo/references.bib", "@misc{demo, title={Example}}\n")
        self.write("skills/paper/assets/upstream/manifest.json", '{"version":"1","source":"example"}\n')
        result = self.run_cli("--out", self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.output / "skills/paper/assets/upstream/manifest.json").read_text())["version"], "1")

    def test_invalid_public_paths_and_duplicates_do_not_echo_rows(self):
        invalid = [
            "/private/hidden/source.tex", "../outside.md", "scripts/../outside.md",
            "docs//file.md", "docs/./file.md", "docs/*.tex", "docs/file?.md",
            "docs/[ab].md", "docs/{one,two}.md", "C:\\hidden\\source.tex", "docs/trailing.md ",
            "scripts", "archives/private.md", "projects/private.tex", "unknown.txt",
        ]
        listing = self.source / EXPORT.PUBLIC_FILE_LIST
        original = listing.read_text()
        for row in invalid:
            with self.subTest(row=row):
                listing.write_text(original + row + "\n")
                result = self.run_cli("--check")
                self.assertEqual(result.returncode, 1)
                self.assertIn("invalid-public-file-path", result.stderr)
                self.assertRegex(result.stderr, r"^scripts/public-export-files\.txt:\d+: invalid-public-file-path\n$")
        listing.write_text(original + "README.md\n")
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate-public-file-path", result.stderr)

    def test_missing_and_directory_entries_are_rejected(self):
        self.approve("docs/missing.md", "docs/directory")
        (self.source / "docs/directory").mkdir(parents=True)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs/missing.md: reviewed-file-missing", result.stderr)
        self.assertIn("docs/directory: reviewed-file-missing", result.stderr)

    def test_protected_copy_renaming_and_hardlinks_are_blocked_at_approved_paths(self):
        secret = self.root / "private-authored.tex"
        content = "Synthetic protected manuscript: sample Z, value 4729.\n"
        secret.write_text(content)
        candidate = self.write("docs/approved.txt", "Public explanation.\n")
        for method in ("copy", "hardlink"):
            with self.subTest(method=method):
                candidate.unlink()
                if method == "copy":
                    candidate.write_bytes(secret.read_bytes())
                else:
                    os.link(secret, candidate)
                result = self.run_cli("--out", self.output, "--manifest", self.manifest,
                                      "--protect-file", secret)
                self.assertEqual(result.returncode, 1)
                self.assertIn("docs/approved.txt: protected-content-match", result.stderr)
                self.assertNotIn(str(secret), result.stdout + result.stderr)
                self.assertNotIn(content.strip(), result.stdout + result.stderr)
                self.assertNotIn(hashlib.sha256(secret.read_bytes()).hexdigest(), result.stdout + result.stderr)
                self.assertFalse(self.output.exists())
                self.assertFalse(self.manifest.exists())

    def test_multiple_protected_files_are_supported_and_never_recorded(self):
        first = self.root / "private-one.tex"
        second = self.root / "private-two.bib"
        first.write_text("Synthetic private source one.\n")
        second.write_text("Synthetic private source two.\n")
        candidate = self.write("docs/approved.md", second.read_text())
        result = self.run_cli("--check", "--protect-file", first, "--protect-file", second)
        self.assertEqual(result.returncode, 1)
        self.assertIn("protected-content-match", result.stderr)
        candidate.write_text("Public synthetic explanation.\n")
        result = self.run_cli("--out", self.output, "--manifest", self.manifest,
                              "--protect-file", first, "--protect-file", second)
        self.assertEqual(result.returncode, 0, result.stderr)
        public = self.manifest.read_text() + (self.output / EXPORT.PUBLIC_FILE_LIST).read_text() + result.stdout
        for protected in (first, second):
            self.assertNotIn(str(protected), public)
            self.assertNotIn(protected.name, public)
            self.assertNotIn(hashlib.sha256(protected.read_bytes()).hexdigest(), public)
        self.assertEqual({path.name for path in self.output.iterdir()}, {"README.md", "LICENSE", "projects", "scripts", "docs"})

    def test_protected_symlinks_directories_and_missing_files_have_private_errors(self):
        private = self.root / "private-dir"
        private.mkdir()
        original = private / "private-source.tex"
        original.write_text("Synthetic protected source.\n")
        linked_file = self.root / "private-link.tex"
        linked_file.symlink_to(original)
        linked_parent = self.root / "private-parent-link"
        linked_parent.symlink_to(private, target_is_directory=True)
        for protected in (linked_file, linked_parent / original.name, private, private / "absent.tex"):
            with self.subTest(protected=protected.name):
                result = self.run_cli("--check", "--protect-file", protected)
                self.assertEqual(result.returncode, 1)
                self.assertIn("protected-file-", result.stderr)
                self.assertNotIn(str(protected), result.stdout + result.stderr)
                self.assertNotIn(protected.name, result.stdout + result.stderr)

    def test_protected_file_changes_abort_audit_and_preserve_outputs(self):
        private = self.root / "private-source.tex"
        private.write_text("Synthetic protected original.\n")
        original = EXPORT._read_protected
        calls = 0

        def changing_protected(path):
            nonlocal calls
            result = original(path)
            calls += 1
            if calls == 1:
                private.write_text("Synthetic protected replacement.\n")
            return result

        with mock.patch.object(EXPORT, "_read_protected", side_effect=changing_protected):
            with self.assertRaisesRegex(EXPORT.ExportError, "protected-file-changed") as caught:
                EXPORT.inventory(self.source, [private])
        self.assertNotIn(str(private), str(caught.exception))
        self.assertFalse(self.output.exists())

    def test_protected_file_change_before_publication_rolls_back_manifest(self):
        private = self.root / "private-source.tex"
        private.write_text("Synthetic protected original.\n")
        original = EXPORT._verify_protected
        calls = 0

        def changing_verification(protected):
            nonlocal calls
            calls += 1
            if calls == 3:
                private.write_text("Synthetic protected changed before publication.\n")
            return original(protected)

        with mock.patch.object(EXPORT, "_verify_protected", side_effect=changing_verification):
            with self.assertRaisesRegex(EXPORT.ExportError, "protected-file-changed"):
                EXPORT.export(self.source, self.output, self.manifest, [private])
        self.assertFalse(self.output.exists())
        self.assertFalse(self.manifest.exists())
        self.assertFalse(list(self.root.glob(".prism-export-*")))

    def test_file_list_change_during_audit_cannot_expand_reviewed_paths(self):
        original = EXPORT._read_regular
        calls = 0

        def changing_listing(source, relative):
            nonlocal calls
            result = original(source, relative)
            calls += 1
            if calls == 1:
                self.write("docs/new.md", "Newly added unreviewed content.\n")
            return result

        with mock.patch.object(EXPORT, "_read_regular", side_effect=changing_listing):
            with self.assertRaisesRegex(EXPORT.ExportError, "source-changed"):
                EXPORT.inventory(self.source)

    def test_large_protected_files_are_hashed_without_public_text_size_limit(self):
        private = self.root / "private-payload.bin"
        private.write_bytes(b"synthetic" * (EXPORT.MAX_TEXT_BYTES // 9 + 1))
        self.assertGreater(private.stat().st_size, EXPORT.MAX_TEXT_BYTES)
        result = self.run_cli("--check", "--protect-file", private)
        self.assertEqual(result.returncode, 0, result.stderr)
