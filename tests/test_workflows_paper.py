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


from prism_test_support import install_fake_compiler, intermediates

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ("notes-latex", "reviewer-latex", "paper-latex")


from workflow_test_support import WorkflowSupport


class WorkflowTestsAdditional(WorkflowSupport, unittest.TestCase):
    def test_real_science_unifies_main_and_supplement_references(self):
        source = ROOT / "skills/paper-latex/assets/upstream/science/1.0"
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real Science build needs {command}")
        for resource in ("newtxtext.sty", "newtxmath.sty"):
            check = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                self.skipTest(f"Real Science build needs {resource}")
        source_before = {name: (source / name).read_bytes() for name in ("scicite.sty", "sciencemag.bst", "readme.txt")}
        target = self.root / "论文 with spaces" / "Science Advances"
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        wrapper = str(ROOT / "scripts" / "latex-paper.sh")
        initialized = subprocess.run([wrapper, "--init", str(target), "--template", "science-advances"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(initialized.returncode, 0, initialized.stdout + initialized.stderr)
        before = {path: path.read_bytes() for path in target.rglob("*") if path.is_file()}
        built = subprocess.run([wrapper, str(target), "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        pdf = target / "main.pdf"
        rebuild = target / "prism-build.sh"
        self.assertTrue(rebuild.is_file())
        extracted = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(extracted.count("References and Notes"), 1)
        before_supplement, supplement = extracted.split("Supplementary Materials", 1)
        self.assertIn("Peng", before_supplement)
        self.assertIn("Sandve", before_supplement)
        self.assertLess(before_supplement.index("Peng"), before_supplement.index("Sandve"))
        self.assertRegex(supplement, re.compile(r"supplement-only exam(?:ple|-\s*ple)\s+citation\s*\(2\)", re.I))
        self.assertIn("Figure S1", extracted)
        self.assertIn("Table S1", extracted)
        self.assertIn("Equation S1", extracted)
        original_rebuild = rebuild.read_bytes()
        examples = subprocess.run([wrapper, str(target), "--main", "examples.tex", "--no-build-script", "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(examples.returncode, 0, examples.stdout + examples.stderr)
        self.assertTrue((target / "examples.pdf").is_file())
        self.assertEqual(rebuild.read_bytes(), original_rebuild)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        for name, content in source_before.items():
            self.assertEqual((source / name).read_bytes(), content)
        self.assert_no_intermediates(target)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

        archive_path = self.root / "official package.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            for path in source.iterdir():
                if path.is_file() and not path.is_symlink():
                    archive.write(path, f"science-family/{path.name}")
        zipped_target = self.root / "zip import"
        zipped = subprocess.run([wrapper, "--init", str(zipped_target), "--template", "science-advances", "--template-source", str(archive_path)], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(zipped.returncode, 0, zipped.stdout + zipped.stderr)
        self.assertEqual((zipped_target / "scicite.sty").read_bytes(), source_before["scicite.sty"])
        self.assertEqual((zipped_target / "sciencemag.bst").read_bytes(), source_before["sciencemag.bst"])

        previous_pdf, previous_script = pdf.read_bytes(), rebuild.read_bytes()
        main_tex = target / "main.tex"
        main_tex.write_text(main_tex.read_text(encoding="utf-8").replace(r"\end{document}", r"Broken citation\cite{missing_fixture}." + "\n" + r"\end{document}"), encoding="utf-8")
        failed = subprocess.run([wrapper, str(target), "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertNotEqual(failed.returncode, 0, failed.stdout + failed.stderr)
        self.assertIn("missing_fixture", failed.stdout + failed.stderr)
        self.assertEqual(pdf.read_bytes(), previous_pdf)
        self.assertEqual(rebuild.read_bytes(), previous_script)
        self.assert_no_intermediates(target)

    def test_marked_nature_project_auto_builds_with_pdflatex_and_preserves_cleanliness(self):
        self.install_compiler()
        (self.bin / "pdflatex").write_text(f"#!{sys.executable}\n")
        (self.bin / "pdflatex").chmod(0o755)
        cli_input, source, destination = self.make_source("paper-latex")
        (cli_input / "prism-template.json").write_text(json.dumps({"template": "nature", "prism_version": "2026.10.24", "engine": "pdflatex"}))
        result = self.run_cli("paper-latex", [str(cli_input), "--strict", "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-pdf", self.compiler_calls()[0]["arguments"])
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(cli_input)
        result = self.run_cli("paper-latex", [str(cli_input), "--engine", "xelatex", "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-xelatex", self.compiler_calls()[1]["arguments"])
        self.assertEqual(len(self.compiler_calls()), 2)

    def test_real_default_nature_draft_and_independent_supplement(self):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real Nature draft build needs {command}")
        for resource in ("natbib.sty", "unsrt.bst", "siunitx.sty"):
            check = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                self.skipTest(f"Real Nature draft build needs {resource}")
        project = self.root / "论文 with spaces" / "Nature offline draft"
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        wrapper = str(ROOT / "scripts" / "latex-paper.sh")
        initialized = subprocess.run([wrapper, "--init", str(project), "--template", "nature"],
                                     capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(initialized.returncode, 0, initialized.stdout + initialized.stderr)
        before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
        for filename in ("main.tex", "supplementary.tex", "examples.tex"):
            with self.subTest(filename=filename):
                arguments = [wrapper, str(project), "--main", filename, "--strict"]
                if filename != "main.tex":
                    arguments.append("--no-build-script")
                built = subprocess.run(arguments, capture_output=True, text=True, check=False,
                                       env=env, timeout=120)
                self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        script = project / "prism-build.sh"
        self.assertTrue(script.is_file())
        self.assertIn("main.tex", script.read_text())
        main = subprocess.run(["pdftotext", "-raw", str(project / "main.pdf"), "-"],
                              capture_output=True, text=True, check=True).stdout
        supplement = subprocess.run(["pdftotext", "-raw", str(project / "supplementary.pdf"), "-"],
                                    capture_output=True, text=True, check=True).stdout
        self.assertIn("Wilkinson", main)
        self.assertIn("Wilkinson", supplement)
        self.assertIn("Figure S1", supplement)
        self.assertIn("Table S2", supplement)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

    def test_real_nature_communications_main_and_independent_supplement(self):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real Nature Communications build needs {command}")
        for resource in ("natbib.sty", "unsrt.bst", "siunitx.sty"):
            check = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                self.skipTest(f"Real Nature Communications build needs {resource}")
        project = self.root / "论文 with spaces" / "Nature Communications"
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        wrapper = str(ROOT / "scripts" / "latex-paper.sh")
        init = subprocess.run([wrapper, "--init", str(project), "--template", "nature-communications"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        before = {path: path.read_bytes() for path in project.rglob("*") if path.is_file()}
        main = subprocess.run([wrapper, str(project), "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(main.returncode, 0, main.stdout + main.stderr)
        script = project / "prism-build.sh"
        self.assertTrue(script.is_file())
        script_before = script.read_bytes()
        supplement = subprocess.run([wrapper, str(project), "--main", "supplementary.tex", "--no-build-script", "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(supplement.returncode, 0, supplement.stdout + supplement.stderr)
        self.assertEqual(script.read_bytes(), script_before)
        main_text = subprocess.run(["pdftotext", "-raw", str(project / "main.pdf"), "-"], capture_output=True, text=True, check=True).stdout
        supp_text = subprocess.run(["pdftotext", "-raw", str(project / "supplementary.pdf"), "-"], capture_output=True, text=True, check=True).stdout
        self.assertIn("fair guiding principles", main_text.lower())
        self.assertIn("fair guiding principles", supp_text.lower())
        self.assertIn("Supplementary Fig. 1", supp_text)
        self.assertIn("Supplementary Table 1", supp_text)
        self.assertIn("Supplementary Table 2", supp_text)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

        # An unresolved reference must fail strict mode without replacing the
        # previously published PDF or the main project's rebuild script.
        pdf_before = (project / "main.pdf").read_bytes()
        main_tex = project / "main.tex"
        main_tex.write_text(main_tex.read_text(encoding="utf-8").replace(r"\end{document}", r"Broken citation\cite{missing_fixture}." + "\n" + r"\end{document}"), encoding="utf-8")
        failed = subprocess.run([wrapper, str(project), "--strict"], capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertNotEqual(failed.returncode, 0, failed.stdout + failed.stderr)
        self.assertIn("missing_fixture", failed.stdout + failed.stderr)
        self.assertEqual((project / "main.pdf").read_bytes(), pdf_before)
        self.assertEqual(script.read_bytes(), script_before)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

    def test_real_bioinformatics_author_year_and_independent_supplement(self):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real Bioinformatics build needs {command}")
        project = self.root / "论文 with spaces" / "Bioinformatics"
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        wrapper = str(ROOT / "scripts" / "latex-paper.sh")
        init = subprocess.run([wrapper, "--init", str(project), "--template", "journal/bioinformatics"], capture_output=True, text=True,
                              check=False, env=env, timeout=120)
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
        main = subprocess.run([wrapper, str(project), "--strict"], capture_output=True, text=True,
                              check=False, env=env, timeout=120)
        self.assertEqual(main.returncode, 0, main.stdout + main.stderr)
        rebuild = project / "prism-build.sh"
        original_script = rebuild.read_bytes()
        for filename in ("supplementary.tex", "examples.tex"):
            with self.subTest(filename=filename):
                result = subprocess.run([wrapper, str(project), "--main", filename, "--no-build-script", "--strict"],
                                        capture_output=True, text=True, check=False, env=env, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(rebuild.read_bytes(), original_script)
        extracted = subprocess.run(["pdftotext", "-raw", str(project / "main.pdf"), "-"],
                                   capture_output=True, text=True, check=True).stdout
        self.assertRegex(extracted, re.compile(r"Wilkinson\s+et\s+al\.?,?\s*\(?2016\)?", re.I))
        for heading in ("Motivation", "Results", "Availability", "Contact"):
            self.assertIn(heading, extracted)
        supplement = subprocess.run(["pdftotext", "-raw", str(project / "supplementary.pdf"), "-"],
                                    capture_output=True, text=True, check=True).stdout
        self.assertIn("Figure S1", supplement)
        self.assertIn("Table S1", supplement)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

    def test_marked_bib_project_uses_pdflatex_and_preserves_source_on_failure(self):
        self.install_compiler()
        (self.bin / "pdflatex").write_text(f"#!{sys.executable}\n")
        (self.bin / "pdflatex").chmod(0o755)
        cli_input, source, destination = self.make_source("paper-latex")
        original_source = source.read_bytes()
        (cli_input / "prism-template.json").write_text(json.dumps({"template": "bib", "engine": "pdflatex"}))
        result = self.run_cli("paper-latex", [str(cli_input), "--strict", "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-pdf", self.compiler_calls()[0]["arguments"])
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        result = self.run_cli("paper-latex", [str(cli_input), "--no-build-script"], mode="failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        self.assertEqual(source.read_bytes(), original_source)
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(cli_input)

    def test_marked_ddt_project_uses_pdflatex_and_preserves_existing_output_on_failure(self):
        self.install_compiler()
        (self.bin / "pdflatex").write_text(f"#!{sys.executable}\n")
        (self.bin / "pdflatex").chmod(0o755)
        cli_input, source, destination = self.make_source("paper-latex")
        original_source = source.read_bytes()
        (cli_input / "prism-template.json").write_text(json.dumps({"template": "ddt", "engine": "pdflatex"}))
        result = self.run_cli("paper-latex", [str(cli_input), "--strict", "--no-build-script"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-pdf", self.compiler_calls()[0]["arguments"])
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        result = self.run_cli("paper-latex", [str(cli_input), "--no-build-script"], mode="failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(destination.read_bytes(), b"new PDF from stub")
        self.assertEqual(source.read_bytes(), original_source)
        self.assertEqual(list(self.work.iterdir()), [])
        self.assert_no_intermediates(cli_input)

    def test_real_ddt_citations_and_spl_stay_out_of_source(self):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real DDT build needs {command}")
        for resource in ("elsarticle.cls", "elsarticle-num.bst"):
            check = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                self.skipTest(f"Real DDT build needs {resource}")
        project = self.root / "real DDT citation test"
        project.mkdir()
        (project / "main.tex").write_text(
            r"""\documentclass[review,12pt]{elsarticle}
\setcitestyle{super,sort&compress}
\begin{document}
\begin{frontmatter}\title{Citation test}\author{Example Author}\end{frontmatter}
First citation\cite{zulu2025}; second citation\cite{alpha2025}.
\bibliographystyle{elsarticle-num}
\bibliography{references}
\end{document}
""", encoding="utf-8",
        )
        (project / "references.bib").write_text(
            "@article{zulu2025,author={Zulu, Zoe},title={Synthetic Zulu reference},journal={Example Journal},year={2025}}\n"
            "@article{alpha2025,author={Alpha, Aaron},title={Synthetic Alpha reference},journal={Example Journal},year={2025}}\n",
            encoding="utf-8",
        )
        (project / "prism-template.json").write_text('{"template":"ddt","engine":"pdflatex"}', encoding="utf-8")
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        result = subprocess.run(
            [str(ROOT / "scripts" / "latex-paper.sh"), str(project), "--strict", "--no-build-script"],
            capture_output=True, text=True, check=False, env=env, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        extracted = subprocess.run(["pdftotext", "-raw", str(project / "main.pdf"), "-"], capture_output=True, text=True, check=True).stdout
        self.assertRegex(extracted, re.compile(r"First citation\s*(?:1|\[1\])\s*;", re.S))
        self.assertRegex(extracted, re.compile(r"second citation\s*(?:2|\[2\])\s*\.", re.S))
        self.assertLess(extracted.index("Zulu"), extracted.index("Alpha"))
        # System tools may create unrelated caches under TMPDIR (e.g. xcrun_db).
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])
        self.assert_no_intermediates(project)

    def test_real_jcim_isolates_acs_control_bib_from_same_named_source(self):
        self._assert_real_acs_isolates_control_bib_from_same_named_source("jcim")

    def test_real_jacs_isolates_acs_control_bib_from_same_named_source(self):
        self._assert_real_acs_isolates_control_bib_from_same_named_source("jacs")

    def test_real_jacs_template_main_and_supplement(self):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real JACS build needs {command}")
        for resource in ("achemso.sty", "achemso.bst", "natmove.sty", "siunitx.sty"):
            result = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if result.returncode != 0 or not result.stdout.strip():
                self.skipTest(f"Real JACS build needs {resource}")
        project = self.root / "论文 with spaces" / "JACS"
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR", "PRISM_LATEX_SKILLS_DIR"):
            env.pop(key, None)
        wrapper = str(ROOT / "scripts" / "latex-paper.sh")
        init = subprocess.run([wrapper, "--init", str(project), "--template", "journal/jacs"],
                              capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
        main = subprocess.run([wrapper, str(project), "--strict"], capture_output=True, text=True,
                              check=False, env=env, timeout=120)
        self.assertEqual(main.returncode, 0, main.stdout + main.stderr)
        rebuild = project / "prism-build.sh"
        script_before = rebuild.read_bytes()
        for filename in ("supplementary.tex", "examples.tex"):
            with self.subTest(filename=filename):
                result = subprocess.run([wrapper, str(project), "--main", filename, "--no-build-script", "--strict"],
                                        capture_output=True, text=True, check=False, env=env, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(rebuild.read_bytes(), script_before)
        extracted = subprocess.run(["pdftotext", "-raw", str(project / "main.pdf"), "-"],
                                   capture_output=True, text=True, check=True).stdout
        self.assertIn("For Table of Contents Use Only", extracted)
        self.assertIn("TOC graphic placeholder", extracted)
        self.assertIn("Wilkinson", extracted)
        supplement = subprocess.run(["pdftotext", "-raw", str(project / "supplementary.pdf"), "-"],
                                    capture_output=True, text=True, check=True).stdout
        self.assertIn("Figure S1", supplement)
        self.assertIn("Table S1", supplement)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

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
        (self.bin / "python3").symlink_to(sys.executable)
        for command in ("pdflatex", "kpsewhich"):
            executable = self.bin / command
            executable.write_text(f"#!{sys.executable}\nprint('/tex/resource')\n")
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
