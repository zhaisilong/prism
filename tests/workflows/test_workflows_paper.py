from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
from support.prism_test_support import require_tex
from support.workflow_test_support import WorkflowSupport


class PaperCompilationTests(WorkflowSupport, unittest.TestCase):
    def test_project_latexmkrc_is_reported_and_never_run(self):
        require_tex(self)
        project = self.root / "downloaded_project"
        project.mkdir()
        (project / "main.tex").write_text(r"\documentclass{article}\begin{document}Text\end{document}")
        marker = project / "executed.txt"
        for name in (".latexmkrc", "latexmkrc"):
            with self.subTest(name=name):
                rc = project / name
                rc.write_text(f"open(my $file, '>', '{marker}'); print $file 'run'; close $file;\n")
                env = {**os.environ, "TMPDIR": str(self.work), "PYTHONDONTWRITEBYTECODE": "1"}
                result = subprocess.run([str(ROOT / "scripts/latex-paper.sh"), str(project), "--no-build-script"],
                                        capture_output=True, text=True, check=False, env=env, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertFalse(marker.exists())
                self.assertIn(f"{name} is ignored", result.stderr)
                rc.unlink()

    def test_strict_builds_reject_undefined_citations_with_long_keys(self):
        require_tex(self, ("natbib.sty", "unsrtnat.bst"))
        project = self.root / "long citation key"
        project.mkdir()
        (project / "references.bib").write_text(
            "@article{known2026,author={Known, Ann},title={Synthetic},journal={Example},year={2026}}\n")
        env = {**os.environ, "TMPDIR": str(self.work), "PYTHONDONTWRITEBYTECODE": "1"}
        for engine in ("xelatex", "pdflatex"):
            for key, expected in (("known2026", 0), ("zhang2026structurebaseddesign", 1)):
                with self.subTest(engine=engine, key=key):
                    (project / "main.tex").write_text(
                        "\\documentclass{article}\\usepackage[numbers]{natbib}\\begin{document}\n"
                        f"Text \\cite{{known2026}} and \\cite{{{key}}}.\n"
                        "\\bibliographystyle{unsrtnat}\\bibliography{references}\\end{document}\n")
                    result = subprocess.run(
                        [str(ROOT / "scripts/latex-paper.sh"), str(project), "--engine", engine, "--strict", "--no-build-script"],
                        capture_output=True, text=True, check=False, env=env, timeout=120)
                    self.assertEqual(bool(result.returncode), bool(expected), result.stdout + result.stderr)
                    if expected:
                        self.assertIn(f"Citation `{key}' on page 1 undefined", result.stderr)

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
        for key in ("PRISM_PROJECT_DIR",):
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
