from __future__ import annotations

import json
import sys
import unittest


from support.workflow_test_support import WorkflowSupport


class PaperDependencyTests(WorkflowSupport, unittest.TestCase):
    def test_paper_output_rejects_source_suffixes_and_symlink_aliases_before_compilation(self):
        self.install_compiler()
        cli_input, source, _ = self.make_source("paper-latex")
        originals = {source: source.read_bytes()}
        for name in ("sections/introduction.tex", "references.bib", "journal.bst", "prism-paper.sty", "journal.cls", "figure.png", "metadata.json", "README.md", "notes.txt", "analysis.py", "build.sh", "plain-text"):
            path = cli_input / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"original {name}".encode())
            originals[path] = path.read_bytes()
        for path in originals:
            with self.subTest(output=path):
                result = self.run_cli("paper-latex", [str(cli_input), "--out", str(path), "--no-build-script"])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(".pdf suffix", result.stderr)
                self.assertEqual(path.read_bytes(), originals[path])
                self.assertEqual(self.compiler_calls(), [])
        alias = cli_input / "out.pdf"
        alias.symlink_to("sections/introduction.tex")
        result = self.run_cli("paper-latex", [str(cli_input), "--out", str(alias), "--no-build-script"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("resolved output path", result.stderr)
        self.assertTrue(alias.is_symlink())
        for path, content in originals.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(self.compiler_calls(), [])
        self.assertEqual(list(self.work.iterdir()), [])
        default_output = cli_input / "main.pdf"
        default_output.symlink_to("main.tex")
        result = self.run_cli("paper-latex", [str(cli_input), "--no-build-script"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("resolved output path", result.stderr)
        self.assertTrue(default_output.is_symlink())
        self.assertEqual(source.read_bytes(), originals[source])
        self.assertEqual(self.compiler_calls(), [])
        accepted = cli_input / "OUTPUT.PDF"
        result = self.run_cli("paper-latex", [str(cli_input), "--out", str(accepted), "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(accepted.read_bytes(), b"new PDF from stub")

    def test_registered_paper_profiles_reject_incompatible_engines_for_builds_and_checks(self):
        self.install_compiler()
        cli_input, _, destination = self.make_source("paper-latex")
        destination.write_bytes(b"previous PDF")
        profiles = [("prism", "pdflatex"), *((name, "lualatex") for name in ("nature", "nature-communications", "bib", "ddt", "jcim", "science-advances"))]
        for template, engine in profiles:
            with self.subTest(template=template, engine=engine):
                (cli_input / "prism-template.json").write_text(json.dumps({"template": template}))
                result = self.run_cli("paper-latex", [str(cli_input), "--engine", engine])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("engine", result.stderr)
                result = self.run_cli("paper-latex", ["--check-deps", "--template", template, "--engine", engine])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("engine", result.stderr)

        self.assertEqual(self.compiler_calls(), [])
        self.assertEqual(destination.read_bytes(), b"previous PDF")

    def test_unmarked_external_paper_retains_explicit_pdflatex_support(self):
        self.install_compiler()
        pdflatex = self.bin / "pdflatex"
        pdflatex.write_text(f"#!{sys.executable}\n")
        pdflatex.chmod(0o755)
        cli_input, _, destination = self.make_source("paper-latex")
        result = self.run_cli("paper-latex", [str(cli_input), "--engine", "pdflatex", "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-pdf", self.compiler_calls()[0]["arguments"])
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")

    def test_nature_dependency_profile_selects_pdflatex_and_checks_local_class(self):
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "nature", "--language", "english"])
        self.assertEqual(result.returncode, 1)
        self.assertIn("pdflatex: MISSING", result.stdout)
        self.assertNotIn("fontspec", result.stdout)
        cli_input, _, _ = self.make_source("paper-latex")
        (cli_input / "prism-template.json").write_text('{"template":"nature"}')
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        self.assertEqual(result.returncode, 1)
        self.assertIn("sn-jnl.cls: MISSING", result.stdout)
        self.assertIn("sn-nature.bst: MISSING", result.stdout)

    def test_nature_draft_dependency_check_avoids_official_class(self):
        cli_input, _, _ = self.make_source("paper-latex")
        metadata = cli_input / "prism-template.json"
        original = b'{"schema_version":1,"template":"nature","template_id":"family/nature-nmi","variant":"prism-article"}\n'
        metadata.write_bytes(original)
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("article.cls: MISSING", result.stdout)
        self.assertIn("unsrt.bst: MISSING", result.stdout)
        self.assertNotIn("sn-jnl", result.stdout + result.stderr)
        self.assertNotIn("sn-nature", result.stdout + result.stderr)
        self.assertEqual(metadata.read_bytes(), original)

    def test_bib_dependency_profile_checks_oup_packages_and_local_resources(self):
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "bib", "--language", "english"])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("pdflatex: MISSING", result.stdout)
        self.assertIn("totcount.sty: MISSING", result.stdout)
        self.assertIn("tikz.sty: MISSING", result.stdout)
        self.assertIn("unsrt.bst: MISSING", result.stdout)
        self.assertNotIn("fontspec", result.stdout)
        cli_input, _, _ = self.make_source("paper-latex")
        (cli_input / "prism-template.json").write_text('{"template":"bib"}')
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        self.assertEqual(result.returncode, 1, result.stderr)
        for resource in ("oup-authoring-template.cls", "oup-plain.bst"):
            self.assertIn(f"{resource}: MISSING", result.stdout)
            (cli_input / resource).write_text("local upstream resource")
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        for resource in ("oup-authoring-template.cls", "oup-plain.bst"):
            self.assertIn(f"{resource}: {cli_input / resource}", result.stdout)
            self.assertNotIn(f"{resource}: MISSING", result.stdout)

    def test_ddt_dependency_profile_reports_missing_official_class_and_style(self):
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "ddt", "--language", "english"])
        self.assertEqual(result.returncode, 1, result.stderr)
        for resource in ("pdflatex", "elsarticle.cls", "elsarticle-num.bst"):
            self.assertIn(f"{resource}: MISSING", result.stdout)
        self.assertNotIn("fontspec", result.stdout)

    def test_jcim_dependency_profile_reports_missing_acs_resources(self):
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "jcim", "--language", "english"])
        self.assertEqual(result.returncode, 1, result.stderr)
        for resource in ("pdflatex", "achemso.sty", "achemso.bst", "natbib.sty", "natmove.sty", "xkeyval.sty"):
            self.assertIn(f"{resource}: MISSING", result.stdout)
        self.assertNotIn("fontspec", result.stdout)

    def test_nature_communications_dependency_profile_reports_missing_resources(self):
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "nature-communications", "--language", "english"])
        self.assertEqual(result.returncode, 1, result.stderr)
        for resource in ("pdflatex", "article.cls", "natbib.sty", "unsrt.bst"):
            self.assertIn(f"{resource}: MISSING", result.stdout)
        self.assertNotIn("fontspec", result.stdout)

    def test_science_dependency_profile_checks_local_styles(self):
        cli_input, _, _ = self.make_source("paper-latex")
        (cli_input / "prism-template.json").write_text('{"template":"science-advances"}')
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        self.assertEqual(result.returncode, 1, result.stderr)
        for resource in ("scicite.sty", "sciencemag.bst"):
            self.assertIn(f"{resource}: MISSING", result.stdout)
            (cli_input / resource).write_text("local synthetic resource")
        result = self.run_cli("paper-latex", [str(cli_input), "--check-deps"])
        for resource in ("scicite.sty", "sciencemag.bst"):
            self.assertIn(f"{resource}: {cli_input / resource}", result.stdout)
            self.assertNotIn(f"{resource}: MISSING", result.stdout)

    def test_paper_dependencies_require_bibtex_even_when_other_tools_are_available(self):
        self.install_compiler()
        (self.bin / "python3.13").symlink_to(sys.executable)
        for command in ("pdflatex", "kpsewhich"):
            executable = self.bin / command
            executable.write_text(f"#!{sys.executable}\nimport sys\nfor name in sys.argv[1:]:\n    print('/tex/' + name)\n")
            executable.chmod(0o755)
        for template in ("prism", "nature", "nature-communications", "bib", "ddt", "jcim", "science-advances"):
            with self.subTest(template=template):
                result = self.run_cli("paper-latex", ["--check-deps", "--template", template])
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("bibtex: MISSING", result.stdout)
                self.assertEqual(result.stdout.count("MISSING"), 1)
        bibtex = self.bin / "bibtex"
        bibtex.write_text(f"#!{sys.executable}\n")
        bibtex.chmod(0o755)
        result = self.run_cli("paper-latex", ["--check-deps", "--template", "nature", "--language", "english"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
