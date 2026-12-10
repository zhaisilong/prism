"""Build provenance, shell-escape default, and failure logs."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib"))

from prism_latex import runtime
from prism_latex.build_support import latexmk_command
from prism_latex import provenance
from prism_latex.provenance import collect_build_info, recorded_inputs, summarize_warnings, write_build_info
from prism_latex.runtime import BuildJob, build_info_path, execute_build, failure_log_path


class ProvenanceTests(unittest.TestCase):
    def test_shell_escape_is_disabled_by_default(self):
        command = latexmk_command("xelatex", "main.tex")
        self.assertIn("-no-shell-escape", command)
        self.assertNotIn("-shell-escape", command)
        self.assertIn("-shell-escape", latexmk_command("xelatex", "main.tex", allow_shell_escape=True))

    def test_build_info_records_environment_and_source_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sections" / "main.tex"
            source.parent.mkdir()
            source.write_text("content", encoding="utf-8")
            info = collect_build_info(
                workflow="paper-latex", engine="xelatex", inputs=[source], root=root, strict=True,
            )
            self.assertEqual(info["schema_version"], 1)
            self.assertEqual(info["engine"]["name"], "xelatex")
            self.assertIn("sections/main.tex", info["sources"])
            self.assertEqual(len(info["sources"]["sections/main.tex"]), 64)
            for key in ("prism_version", "built_at", "latexmk", "fonts", "platform"):
                self.assertIn(key, info)
            written = write_build_info(root / "info.json", info)
            self.assertEqual(json.loads(written.read_text(encoding="utf-8"))["workflow"], "paper-latex")

    def test_fonts_record_names_only_and_warnings_are_scrubbed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            font = root / "texmf" / "fonts" / "FakeFont.otf"
            font.parent.mkdir(parents=True)
            font.write_bytes(b"font")
            fake = subprocess.CompletedProcess([], 0, stdout=str(font) + "\n", stderr="")
            with mock.patch.object(provenance, "LATIN_FONTS", ("FakeFont.otf",)), \
                    mock.patch.object(provenance, "CJK_FONTS", ()), \
                    mock.patch.object(provenance, "_first_line", return_value="tool 1"), \
                    mock.patch.object(provenance.shutil, "which", return_value="/usr/bin/kpsewhich"), \
                    mock.patch.object(provenance.subprocess, "run", return_value=fake):
                info = collect_build_info(
                    workflow="paper-latex", engine="xelatex", inputs=[], root=root,
                    warnings=[f"Overfull in {root}/sec/a.tex", "see /home/alice/texmf/x.sty line 3",
                              f"under {Path.home()}/cache"],
                )
            self.assertEqual(set(info["fonts"]["FakeFont.otf"]), {"sha256"})
            text = json.dumps(info)
            for leaked in (str(root), "alice", str(Path.home()) + "/"):
                self.assertNotIn(leaked, text)
            self.assertEqual(info["warnings"]["count"], 3)

    def test_warning_text_never_enters_build_info(self):
        secret = "/Volumes/Research Drive/Private Client/Manuscript/font.otf"
        warnings = [
            f"LaTeX Font Warning: Font shape not found: cannot find {secret}",
            "Overfull \\hbox (3.1pt too wide) in paragraph at lines 1--2",
            "Package hyperref Warning: Token not allowed in /mnt/data/C:\\Lab\\x",
            "LaTeX Warning: Reference `a' on page 1 undefined",
            "something else in D:/Private Lab/f.tex",
        ]
        summary = summarize_warnings(warnings)
        self.assertEqual(summary["count"], 5)
        self.assertEqual(sum(summary["categories"].values()), 5)
        self.assertEqual(summary["categories"]["overfull_hbox"], 1)
        with tempfile.TemporaryDirectory() as temporary:
            info = collect_build_info(workflow="paper-latex", engine="xelatex", inputs=[],
                                      root=Path(temporary), warnings=warnings)
        text = json.dumps(info)
        for leaked in ("Research Drive", "Private Client", "Manuscript", "Private Lab", "/mnt", "Volumes"):
            self.assertNotIn(leaked, text)

    def test_free_text_tool_versions_have_paths_removed(self):
        with mock.patch.object(provenance, "_first_line", return_value="xelatex 1 (/home/bob/texlive/bin)"):
            info = collect_build_info(workflow="paper-latex", engine="xelatex", inputs=[])
        self.assertNotIn("bob", json.dumps(info))

    def test_only_files_read_by_the_compiler_are_recorded(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "paper"
            (root / "sec").mkdir(parents=True)
            main, used, draft = root / "main.tex", root / "sec" / "a.tex", root / "internal-draft.tex"
            for item in (main, used, draft):
                item.write_text(item.name, encoding="utf-8")
            outside = Path(temporary) / "outside.sty"
            outside.write_text("x", encoding="utf-8")
            fls = Path(temporary) / "main.fls"
            fls.write_text(
                f"PWD {root}\nINPUT {main}\nINPUT sec/a.tex\nINPUT {outside}\nOUTPUT main.pdf\nINPUT {root}/missing.tex\n",
                encoding="utf-8")
            inputs = recorded_inputs(fls, root)
            info = collect_build_info(workflow="paper-latex", engine="xelatex", inputs=inputs, root=root)
            self.assertEqual(set(info["sources"]), {"main.tex", "sec/a.tex"})
            self.assertNotIn("internal-draft", json.dumps(info))
            self.assertEqual(recorded_inputs(Path(temporary) / "none.fls", root), [])

    def test_latexmk_records_inputs(self):
        self.assertIn("-recorder", latexmk_command("xelatex", "main.tex"))

    def test_artifact_names_are_beside_the_pdf(self):
        pdf = Path("/x/out/paper.pdf")
        self.assertEqual(build_info_path(pdf), Path("/x/out/paper.build-info.json"))
        with tempfile.TemporaryDirectory() as temporary, mock.patch.dict("os.environ", {"PRISM_FAILURE_LOG_DIR": temporary}):
            log = failure_log_path(pdf)
            self.assertEqual(log.parent, Path(temporary))
            self.assertTrue(log.name.startswith("paper-") and log.suffix == ".log")

    def test_failed_build_saves_complete_log_and_reports_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            failed = subprocess.CompletedProcess([], 1, stdout="\n".join(f"line {i}" for i in range(500)))
            job = BuildJob("xelatex", "main.tex", root, root, tail_lines=5, failure_log=root / "out" / "p.log")
            with mock.patch.object(runtime.subprocess, "run", return_value=failed):
                with self.assertRaises(SystemExit) as caught:
                    execute_build(job)
            self.assertIn("p.log", str(caught.exception))
            self.assertEqual(len((root / "out" / "p.log").read_text().splitlines()), 500)

    def test_latest_changelog_entry_matches_version(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        headings = [
            line for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("## ") and "Unreleased" not in line
        ]
        self.assertIn(version, headings[0])


if __name__ == "__main__":
    unittest.main()
