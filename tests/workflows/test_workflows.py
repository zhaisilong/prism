from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path


from support.prism_test_support import install_fake_compiler, intermediates

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ("notes-latex", "reviewer-latex", "paper-latex")


from support.workflow_test_support import WorkflowSupport


class WorkflowTests(WorkflowSupport, unittest.TestCase):
    def test_review_tex_export_persists_without_a_compiler(self):
        for layout in ("default", "outdir", "out-pdf", "out-tex"):
            with self.subTest(layout=layout):
                source_dir = self.root / layout
                source_dir.mkdir()
                source = source_dir / "review draft 中文.md"
                shutil.copy2(ROOT / "tests/fixtures/review.md", source)
                options = [str(source), "--no-compile", "--no-build-script"]
                if layout == "default":
                    author = source_dir / "exj-sample_study-r1-author.tex"
                elif layout == "outdir":
                    final_dir = self.root / "exported tex"
                    author = final_dir / "exj-sample_study-r1-author.tex"
                    options.extend(["--outdir", str(final_dir)])
                else:
                    requested = self.root / "explicit outputs" / layout / ("author.tex" if layout == "out-tex" else "author.pdf")
                    author = requested.with_suffix(".tex")
                    options.extend(["--out", str(requested), "--outdir", str(self.root / "unused outdir")])
                result = self.run_cli("reviewer-latex", options)
                self.assertEqual(result.returncode, 0, result.stderr)
                editor = author.with_name(f"{author.stem.removesuffix('-author')}-editor.tex")
                self.assertTrue(author.is_file(), result.stdout)
                self.assertTrue(editor.is_file(), result.stdout)
                self.assertNotIn("This sentence is confidential", author.read_text(encoding="utf-8"))
                self.assertIn("This sentence is confidential", editor.read_text(encoding="utf-8"))
                self.assertFalse(author.with_suffix(".pdf").exists())
                self.assertEqual(self.compiler_calls(), [])
                self.assertEqual(list(self.work.iterdir()), [])
                self.assert_no_intermediates(source_dir)

    def test_missing_engine_dependency_checks_report_all_missing_resources(self):
        for workflow in WORKFLOWS:
            for engine in ("auto", "xelatex"):
                with self.subTest(workflow=workflow, engine=engine):
                    result = self.run_cli(workflow, ["--check-deps", "--engine", engine])
                    self.assertEqual(result.returncode, 1, result.stderr)
                    for resource in ("latexmk", "kpsewhich", "xelatex", "geometry.sty", "texgyretermes-regular.otf", "FandolSong-Regular.otf"):
                        self.assertIn(f"{resource}: MISSING", result.stdout)
                    self.assertNotIn("Traceback", result.stderr)

    def test_compiler_failures_keep_existing_pdfs_and_clean_temporary_builds(self):
        self.install_compiler()
        for workflow in WORKFLOWS:
            with self.subTest(workflow=workflow):
                cli_input, source, destination = self.make_source(workflow)
                before = source.read_bytes()
                destination.write_bytes(b"previous published PDF")
                result = self.run_cli(workflow, [str(cli_input), "--no-build-script"], mode="failure")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("deliberate compiler failure", result.stderr)
                self.assertEqual(destination.read_bytes(), b"previous published PDF")
                self.assertEqual(source.read_bytes(), before)
                self.assertEqual(list(self.work.iterdir()), [])
                self.assert_no_intermediates(source.parent)

    def test_renderer_failures_do_not_leak_work_directories(self):
        self.install_compiler()
        for workflow in ("notes-latex", "reviewer-latex"):
            with self.subTest(workflow=workflow):
                cli_input, source, destination = self.make_source(workflow, suffix=".csv")
                destination.write_bytes(b"previous published PDF")
                result = self.run_cli(workflow, [str(cli_input), "--no-build-script"])
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr, "Unsupported")
                self.assertEqual(destination.read_bytes(), b"previous published PDF")
                self.assertEqual(list(self.work.iterdir()), [])
                self.assert_no_intermediates(source.parent)

    def test_editor_compilation_failure_preserves_both_published_pdfs(self):
        self.install_compiler()
        cli_input, source, destination = self.make_source("reviewer-latex")
        editor = destination.with_name("exj-sample_study-r1-editor.pdf")
        destination.write_bytes(b"previous author PDF")
        editor.write_bytes(b"previous confidential PDF")
        result = self.run_cli("reviewer-latex", [str(cli_input), "--no-build-script"], mode="editor-failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.compiler_calls()), 2)
        self.assertEqual(destination.read_bytes(), b"previous author PDF")
        self.assertEqual(editor.read_bytes(), b"previous confidential PDF")
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(source.parent)

    def test_review_outdir_contains_final_pdfs_and_out_takes_precedence(self):
        self.install_compiler()
        cli_input, source, _ = self.make_source("reviewer-latex")
        final_dir = self.root / "published output"
        result = self.run_cli("reviewer-latex", [str(cli_input), "--outdir", str(final_dir), "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({path.name for path in final_dir.iterdir()}, {".prism", "exj-sample_study-r1-author.pdf", "exj-sample_study-r1-editor.pdf", "exj-sample_study-r1-author.build-info.json"})
        explicit = self.root / "custom" / "report.pdf"
        unused = self.root / "unused final dir"
        result = self.run_cli("reviewer-latex", [str(cli_input), "--outdir", str(unused), "--out", str(explicit), "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(explicit.read_bytes(), b"new PDF from stub")
        self.assertEqual(explicit.with_name("report-editor.pdf").read_bytes(), b"new PDF from stub")
        self.assertFalse((unused / "draft.pdf").exists())
        for call in self.compiler_calls():
            self.assertTrue(Path(call["outdir"]).is_relative_to(self.work))
            self.assertFalse(Path(call["outdir"]).exists())
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(source.parent)

    def test_strict_layout_failure_does_not_replace_a_published_pdf(self):
        self.install_compiler()
        cli_input, source, destination = self.make_source("notes-latex")
        destination.write_bytes(b"previous PDF")
        result = self.run_cli("notes-latex", [str(cli_input), "--strict", "--no-build-script"], mode="strict-failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Strict LaTeX checks failed", result.stderr)
        self.assertEqual(destination.read_bytes(), b"previous PDF")
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(source.parent)

    def test_keep_work_preserves_failed_build_and_reports_its_location(self):
        self.install_compiler()
        cli_input, _, _ = self.make_source("notes-latex")
        result = self.run_cli("notes-latex", [str(cli_input), "--keep-work", "--no-build-script"], mode="failure")
        self.assertNotEqual(result.returncode, 0)
        kept = list(self.work.iterdir())
        self.assertEqual(len(kept), 1)
        self.assertIn(str(kept[0]), result.stderr)
        self.assertTrue((kept[0] / "compile.log").is_file())

    def test_template_listing_and_invalid_initialization_options_need_no_compiler(self):
        result = self.run_cli("paper-latex", ["--list-templates"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("prism:", result.stdout)
        self.assertIn("nature:", result.stdout)
        self.assertIn("nature-communications:", result.stdout)
        self.assertIn("bib: Briefings in Bioinformatics", result.stdout)
        self.assertIn("ddt: Drug Discovery Today", result.stdout)
        self.assertIn("jcim:", result.stdout)
        self.assertIn("science-advances:", result.stdout)
        for name in ("journal/jacs", "journal/bioinformatics", "journal/jcim", "family/nature-nmi"):
            self.assertIn(name, result.stdout)
        self.assertNotIn("conference/icml", result.stdout)
        self.assertNotIn("journal/plos", result.stdout)
        for arguments in (["--template", "nature"], ["--template-source", "offline.zip"], ["--init", str(self.root / "new"), "--template", "ddt", "--template-source", "offline.zip"], ["--init", str(self.root / "new"), "--template", "jcim", "--template-source", "offline.zip"], ["--force"], ["--list-templates", "--init", str(self.root / "new")], ["--init", str(self.root / "new"), "--check-deps"]):
            with self.subTest(arguments=arguments):
                result = self.run_cli("paper-latex", arguments)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.root / "new").exists())

    def test_canonical_jacs_initialization_and_unknown_venue_without_tex(self):
        target = self.root / "论文 with spaces" / "JACS"
        result = self.run_cli("paper-latex", ["--init", str(target), "--template", "journal/jacs"])
        self.assertEqual(result.returncode, 0, result.stderr)
        metadata = json.loads((target / "prism-template.json").read_text())
        self.assertEqual(metadata["template"], "jacs")
        self.assertEqual(metadata["template_id"], "journal/jacs")
        self.assertTrue((target / "supplementary.tex").is_file())
        unknown = self.root / "unknown conference"
        result = self.run_cli("paper-latex", ["--init", str(unknown), "--template", "conference/icml/2026"])
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(unknown.exists())
        self.assertNotIn("Traceback", result.stderr)

    def test_legacy_metadata_and_generated_rebuild_remain_usable(self):
        self.install_compiler()
        (self.bin / "pdflatex").write_text(f"#!{sys.executable}\n")
        (self.bin / "pdflatex").chmod(0o755)
        for name, executable in (("python3.13", sys.executable), ("bash", "/bin/bash"), ("dirname", shutil.which("dirname"))):
            (self.bin / name).symlink_to(executable)
        project, _, destination = self.make_source("paper-latex")
        metadata = project / "prism-template.json"
        original = b'{"template":"jcim","prism_version":"2026.10.24","engine":"pdflatex"}\n'
        metadata.write_bytes(original)
        result = self.run_cli("paper-latex", [str(project), "--strict"])
        self.assertEqual(result.returncode, 0, result.stderr)
        script = project / "prism-build.sh"
        self.assertTrue(script.is_file())
        env = self.env.copy()
        env["PRISM_PROJECT_DIR"] = str(ROOT)
        rebuilt = subprocess.run([str(script)], capture_output=True, text=True, check=False, env=env, timeout=20)
        self.assertEqual(rebuilt.returncode, 0, rebuilt.stdout + rebuilt.stderr)
        self.assertEqual(metadata.read_bytes(), original)
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        self.assertEqual(len(self.compiler_calls()), 2)

    def test_explicit_check_deps_override_keeps_existing_behavior(self):
        project, _, _ = self.make_source("paper-latex")
        (project / "prism-template.json").write_text('{"template":"unrecognized"}')
        result = self.run_cli("paper-latex", [str(project), "--check-deps", "--template", "journal/jacs"])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("achemso.sty: MISSING", result.stdout)
        self.assertNotIn("Invalid Prism template metadata", result.stderr)

    def test_science_default_initialization_needs_neither_source_nor_tex(self):
        target = self.root / "new science parent" / "paper"
        result = self.run_cli("paper-latex", ["--init", str(target), "--template", "science-advances"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("main.tex", "scicite.sty", "sciencemag.bst", "science-template-readme.txt"):
            self.assertTrue((target / name).is_file(), name)
        self.assertFalse((target / "main.pdf").exists())
        self.assertEqual(self.compiler_calls(), [])
