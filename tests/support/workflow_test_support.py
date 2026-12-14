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


class WorkflowSupport:
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.work = self.root / "build work"
        self.work.mkdir()
        self.bin = self.root / "commands"
        self.bin.mkdir()
        self.trace = self.root / "compiler calls.jsonl"
        self.env = os.environ.copy()
        self.env.update(
            PATH=str(self.bin),
            TMPDIR=str(self.work),
            PYTHONDONTWRITEBYTECODE="1",
            PRISM_TEST_LATEX_TRACE=str(self.trace),
        )
        for name in ("PRISM_PROJECT_DIR",):
            self.env.pop(name, None)

    def run_cli(self, workflow: str, arguments: list[str], *, mode: str = "success"):
        env = self.env.copy()
        env["PRISM_TEST_LATEX_MODE"] = mode
        runner = ROOT / "scripts/lib/prism_run.py"
        key = {"notes-latex": "note", "reviewer-latex": "review", "paper-latex": "paper"}[workflow]
        return subprocess.run(
            [sys.executable, str(runner), key, *arguments],
            capture_output=True,
            text=True,
            env=env,
            check=False,
            timeout=20,
        )

    def install_compiler(self):
        install_fake_compiler(self.bin)

    def make_source(self, workflow: str, *, suffix: str = ".md"):
        project = self.root / workflow
        project.mkdir(exist_ok=True)
        if workflow == "paper-latex":
            source = project / "main.tex"
            source.write_text(r"\documentclass{article}\begin{document}Test\end{document}", encoding="utf-8")
            return project, source, project / "main.pdf"
        source = project / f"draft{suffix}"
        fixture = ROOT / "tests/fixtures" / ("review.md" if workflow == "reviewer-latex" else "note.md")
        shutil.copy2(fixture, source)
        return source, source, project / ("exj-sample_study-r1-author.pdf" if workflow == "reviewer-latex" else "draft.pdf")

    def assert_no_intermediates(self, directory: Path):
        self.assertEqual(intermediates(directory), [])

    def compiler_calls(self):
        if not self.trace.exists():
            return []
        return [json.loads(line) for line in self.trace.read_text(encoding="utf-8").splitlines()]

    def _assert_real_acs_isolates_control_bib_from_same_named_source(self, profile):
        for command in ("pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"):
            if not shutil.which(command):
                self.skipTest(f"Real JCIM build needs {command}")
        for resource in ("achemso.sty", "achemso.bst", "xkeyval.sty", "natbib.sty", "natmove.sty"):
            check = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                self.skipTest(f"Real JCIM build needs {resource}")
        project = self.root / "JCIM citation test"
        (project / "sections").mkdir(parents=True)
        (project / "figures").mkdir()
        (project / "main.tex").write_text(
            r"""\documentclass[letterpaper]{article}
\usepackage[articletitle=true]{achemso}
\usepackage{graphicx}
\begin{document}
\input{sections/introduction}
\includegraphics[width=1cm]{figures/example.png}
\bibliography{references}
\end{document}
""", encoding="utf-8",
        )
        section = project / "sections" / "introduction.tex"
        section.write_text(r"First citation\cite{zulu2025}; second citation\cite{alpha2025}." + "\n", encoding="utf-8")
        (project / "references.bib").write_text(
            "@article{zulu2025,author={Zulu, Zoe},title={Synthetic Zulu reference},journal={Example Journal},year={2025}}\n"
            "@article{alpha2025,author={Alpha, Aaron},title={Synthetic Alpha reference},journal={Example Journal},year={2025}}\n",
            encoding="utf-8",
        )
        # Deliberately conflicting with the automatic package-generated file.
        # Preserving its bytes alone is not enough: BibTeX must not read it.
        sentinel = project / "acs-main.bib"
        sentinel.write_text(
            "@Control{achemso-control,ctrl-article-title={no}}\n"
            "@article{sentinel,author={Sentinel, Stella},title={Source-only sentinel},journal={Example},year={2025}}\n",
            encoding="utf-8",
        )
        metadata = {"template": profile, "engine": "pdflatex"}
        if profile == "jacs":
            metadata.update(schema_version=1, template_id="journal/jacs")
        (project / "prism-template.json").write_text(json.dumps(metadata), encoding="utf-8")
        # One-pixel RGB PNG, created without nonstandard Python dependencies.
        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(b"\0\xff\xff\xff")) + chunk(b"IEND", b""))
        (project / "figures" / "example.png").write_bytes(png)
        before = {path: path.read_bytes() for path in project.rglob("*") if path.is_file()}
        env = os.environ.copy()
        env.update(TMPDIR=str(self.work), PYTHONDONTWRITEBYTECODE="1")
        for key in ("PRISM_PROJECT_DIR",):
            env.pop(key, None)
        command = [str(ROOT / "scripts" / "latex-paper.sh"), str(project), "--strict", "--no-build-script"]
        result = subprocess.run(command, capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pdf = project / "main.pdf"
        extracted = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        # ACS natmove puts punctuation before the superscript citation.
        self.assertRegex(extracted, re.compile(r"First citation;\s*(?:1|\[1\])", re.S))
        self.assertRegex(extracted, re.compile(r"second citation\.\s*(?:2|\[2\])", re.S))
        self.assertLess(extracted.index("Zulu"), extracted.index("Alpha"))
        self.assertIn("Synthetic Zulu reference", extracted)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])

        # A source-only entry must remain unresolved and strict mode must retain
        # the previously published PDF, even when the conflicting file exists.
        previous_pdf = pdf.read_bytes()
        section.write_text(section.read_text(encoding="utf-8") + r"Unexpected \cite{sentinel}." + "\n", encoding="utf-8")
        result = subprocess.run(command, capture_output=True, text=True, check=False, env=env, timeout=120)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("sentinel", result.stdout + result.stderr)
        self.assertRegex(result.stdout + result.stderr, r"(?i)(?:undefined|didn't find a database entry)")
        self.assertEqual(pdf.read_bytes(), previous_pdf)
        self.assertEqual(sentinel.read_bytes(), before[sentinel])
        self.assert_no_intermediates(project)
        self.assertEqual(list(self.work.glob("prism-paper-latex.*")), [])
