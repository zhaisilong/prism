"""Public command, project and confidentiality contracts."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from support.prism_test_support import ROOT

sys.path.insert(0, str(ROOT / "scripts/lib"))
from prism_latex import cli, doctor, paths, reviewer
from prism_latex.names import TEMPLATES, template_drift, valid_note
from prism_latex.project import load_project_config
from prism_latex.provenance import recorded_inputs, collect_build_info


class PrismTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.paper = self.root / "binding_model"
        self.source = self.root / "jcim-binding_model-r1.md"
        self.author = self.root / "jcim-binding_model-r1-author.tex"
        self.editor = self.root / "jcim-binding_model-r1-editor.tex"
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        stack.enter_context(patch.object(paths, "PROJECT_DIR", self.root))

    def export(self):
        self.assertEqual(cli.main(["build", str(self.source), "--no-compile"]), 0)

    def test_all_public_templates_init_with_clean_static_checks(self):
        for name in TEMPLATES:
            with self.subTest(name=name):
                folder = self.root / name.replace("-", "_")
                self.assertEqual(cli.main(["init", str(folder), "--template", name.rsplit("-", 1)[0]]), 0)
                self.assertEqual(load_project_config(folder).pinned, name)
                errors, warnings = [], []
                doctor.check(folder, "paper", errors, warnings)
                self.assertEqual((errors, warnings), ([], []))

    def test_names_and_versions(self):
        self.assertIn("nature_methods-resource-v20261214", TEMPLATES)
        self.assertIn("nar-web_server-v20261214", TEMPLATES)
        self.assertFalse(valid_note("binding_analysis-20260229"))
        self.assertTrue(valid_note("binding_analysis-20261214"))
        for invalid in ["nature-methods-resource", "jacs-research-v1", "jacs-research-v20260229"]:
            with self.assertRaises(SystemExit):
                cli.main(["init", str(self.paper), "--template", invalid])
            self.assertFalse(self.paper.exists())
        with self.assertRaises(SystemExit):
            cli.main(["init", str(self.root / "bad-name")])

    def test_project_validation_and_all(self):
        cli.main(["init", str(self.paper), "--template", "nature_methods-resource"])
        config = self.paper / "prism.toml"
        text = config.read_text()
        for old, new in [("main.tex", "../main.tex"), ("resource", "analysis"), ("strict = true", 'strict = "true"'),
                         ("bilingual", "english"), ("[build]", "[unknown]"), ("-v20261214", "")]:
            config.write_text(text.replace(old, new))
            with self.assertRaises(SystemExit):
                load_project_config(self.paper)
        config.write_text(text.replace("strict = true", "strict = false"))
        self.assertFalse(load_project_config(self.paper).strict)
        with patch.object(cli.paper, "main", return_value=0) as run:
            cli.main(["build", str(self.paper), "--all", "--strict"])
            self.assertEqual(run.call_count, 2)
            self.assertIn("--no-build-script", run.call_args.args[0])
            self.assertIn("supplementary.tex", run.call_args.args[0])

    def test_older_template_pin_warns_and_still_loads(self):
        cli.main(["init", str(self.paper), "--template", "nature_methods-resource"])
        for name in ("prism.toml", "prism-template.json"):
            path = self.paper / name
            path.write_text(path.read_text().replace("-v20261214", "-v20250101"))
        config = load_project_config(self.paper)
        self.assertEqual(config.pinned, "nature_methods-resource-v20250101")
        self.assertIn("nature_methods-resource-v20261214", template_drift(config.pinned))
        errors, warnings = [], []
        doctor.check(self.paper, "paper", errors, warnings)
        self.assertEqual(errors, [])
        self.assertTrue(any("v20250101" in item for item in warnings))
        for invalid in ("nature_methods-resource-v20250230", "nature_methods-analysis-v20250101"):
            (self.paper / "prism.toml").write_text((self.paper / "prism.toml").read_text().replace(config.pinned, invalid))
            with self.assertRaises(SystemExit):
                load_project_config(self.paper)
            (self.paper / "prism.toml").write_text((self.paper / "prism.toml").read_text().replace(invalid, config.pinned))

    def test_notes_are_not_detected_as_reviews(self):
        note = self.root / "binding_analysis.md"
        for text in ("Note: check the docking pose\nBody", "# Reading\n## Notes\nBody", "## Summary\n## Notes\nBody",
                     "Intro\nRound: 2 of screening", "Major: a sentence that is not a heading",
                     "## Overall / Major\nAmbiguous heading"):
            with self.subTest(text=text):
                note.write_text(text)
                self.assertEqual(cli.workflow(note), "note")
        for text in ("## Major comments\nA\n## Minor comments\nB", "# Report\nReview Round: 1\n## Overall\nText",
                     "**Overall**\nA\n**Major concerns**\nB"):
            with self.subTest(text=text):
                note.write_text(text)
                self.assertEqual(cli.workflow(note), "review")

    def test_private_labels_route_unstructured_drafts_to_review(self):
        samples = (
            "Decision: Reject", "**Recommendation:** Decline", "# Decision\nDecline",
            "## Comments to Authors\nPublic\n## Confidential Comments to Editor\nPrivate",
            "Public paragraph.\nComments to Editor: Private", "## Editor Notes\nPrivate",
            "## 给编辑的保密意见\nPrivate", "審稿決定：Private", "审稿建议：Private",
            "## Overall / Confidential Comments to Editor\nPrivate",
            "## Private guidance for the editor\nPrivate", "Title / Decision: Private",
        )
        for suffix in (".md", ".txt"):
            source = self.root / ("draft" + suffix)
            for sample in samples:
                with self.subTest(sample=sample, suffix=suffix):
                    source.write_text(sample)
                    self.assertEqual(cli.workflow(source), "review")
                    self.assertEqual(cli.workflow(source, "note"), "note")
        for line in ("## Notes", "Note: Check the figures", "The editor discussed confidentiality.",
                     "Our decision is based on the results.", "## Decision trees"):
            self.assertFalse(cli.looks_like_review(line))

    def test_advice_in_notes_is_not_a_review_verdict(self):
        note = self.root / "lab_meeting-20261222.md"
        for text in ["建议：下周复测", "Recommendation: use the new assay.", "## Recommendation\n\nRepeat the assay.",
                     "## 建议\n增加对照", "**Recommendation (建议):** buy a new column"]:
            with self.subTest(text=text):
                note.write_text("# Lab meeting\n\n" + text)
                self.assertEqual(cli.workflow(note), "note")
        for text in ["建议：小修后接收", "## Recommendation\n\nMajor revision", "Title / Recommendation: Private"]:
            with self.subTest(text=text):
                note.write_text("# Lab meeting\n\n" + text)
                self.assertEqual(cli.workflow(note), "review")
        for command in (["build", "--no-compile"], ["doctor"]):
            with self.subTest(command=command), contextlib.redirect_stderr(io.StringIO()) as stderr:
                try:
                    cli.main([*command, str(note)])
                except SystemExit as exc:
                    stderr.write(str(exc))
                self.assertIn("add --as note", stderr.getvalue())

    def test_sensitive_draft_without_identity_stops_before_rendering(self):
        source = self.root / "draft.md"
        source.write_text("Decision: Decline\n## Comments to Authors\nPublic\n"
                          "## Confidential Comments to Editor\nEditorOnly")
        previous = source.with_suffix(".pdf")
        previous.write_bytes(b"previous output")
        with patch.object(cli.notes, "main", side_effect=AssertionError("note workflow")), \
                patch.object(reviewer, "choose_engine", side_effect=AssertionError("TeX lookup")):
            with self.assertRaisesRegex(SystemExit, "--journal-short"):
                cli.main(["build", str(source)])
            self.assertEqual(cli.main(["doctor", str(source)]), 1)
        self.assertEqual(previous.read_bytes(), b"previous output")
        self.assertEqual(set(self.root.iterdir()), {source, previous})

    def test_conflict_recovery_keeps_outputs_and_record_together(self):
        self.source.write_text("## Overall\nPublic\n## Comments to Editor\nPrivate")
        self.export()
        manifest = self.root / ".prism" / (self.author.name + ".json")
        original = {p: p.read_bytes() for p in (self.author, self.editor, manifest)}
        other = self.root / "draft.md"
        other.write_text("Journal Short: JCIM\nShort Title: binding_model\nReview Round: 1\n"
                         "## Overall\nDifferent")
        args = ["build", str(other), "--no-compile"]
        with self.assertRaisesRegex(SystemExit, "--outdir") as error:
            cli.main(args)
        self.assertNotIn("delete", str(error.exception).lower())
        self.assertIn(str(manifest), str(error.exception))
        fresh = self.root / "fresh"
        self.assertEqual(cli.main([*args, "--outdir", str(fresh)]), 0)
        self.assertIn("Different", (fresh / self.author.name).read_text())
        self.assertEqual({p: p.read_bytes() for p in original}, original)
        manifest.write_text("invalid")
        with self.assertRaisesRegex(SystemExit, "--outdir"):
            self.export()
        manifest.unlink()
        with self.assertRaisesRegex(SystemExit, "--outdir"):
            self.export()
        self.assertEqual(self.author.read_bytes(), original[self.author])
        self.assertEqual(self.editor.read_bytes(), original[self.editor])

    def test_moved_review_keeps_ownership(self):
        folder = self.root / "round_one"
        folder.mkdir()
        source = folder / self.source.name
        source.write_text("## Overall\nPublic")
        self.assertEqual(cli.main(["build", str(source), "--no-compile"]), 0)
        moved = self.root / "moved"
        folder.rename(moved)
        source = moved / self.source.name
        self.assertEqual(cli.main(["build", str(source), "--no-compile"]), 0)
        manifest = moved / ".prism" / (self.author.name + ".json")
        state = json.loads(manifest.read_text())
        state["owner"] = hashlib.sha256(str(source).encode()).hexdigest()
        manifest.write_text(json.dumps(state))
        self.assertEqual(cli.main(["build", str(source), "--no-compile"]), 0)
        self.assertNotEqual(json.loads(manifest.read_text())["owner"], state["owner"])

    def test_doctor_references_paths_and_syntax_are_read_only(self):
        main = self.root / "main.tex"
        main.write_text(r"""\begin{document}
% \input{unused}
\verb|\cite{ignored}|
\input{section}
\citep[p. 1]{good,missing}
\bibliography{references}
\includegraphics{absent}
\end{document}""")
        (self.root / "section.tex").write_text(r"\ref{unknown}\label{a}\label{a}{")
        (self.root / "references.bib").write_text("@book{good,title={A}}\n@book{good,title={B}}\n@book{broken,")
        def snapshot():
            return {p: p.read_bytes() for p in self.root.iterdir()}
        before = snapshot()
        errors = []
        doctor.check(self.root, "paper", errors, [])
        issues = " ".join(errors)
        for word in ["unclosed", "unknown", "missing", "duplicate citation", "duplicate label", "absent", "malformed"]:
            self.assertIn(word, issues)
        self.assertNotIn("unused", issues)
        self.assertNotIn("ignored", issues)
        self.assertEqual(snapshot(), before)

    def test_doctor_reports_ignored_latexmkrc(self):
        cli.main(["init", str(self.paper), "--template", "jacs-research"])
        (self.paper / ".latexmkrc").write_text("$pdf_mode = 1;\n")
        errors, warnings = [], []
        doctor.check(self.paper, "paper", errors, warnings)
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn(".latexmkrc is ignored", warnings[0])

    def test_private_metadata_and_section_boundaries(self):
        self.source.write_text("Manuscript ID: HiddenId\nRecommendation: HiddenDecision\n## Overall\nPublic\n"
                               "## Confidential Notes to Editor\nTitle: HiddenTitle\n## Major\nHiddenMajor\n"
                               "Decision: HiddenAgain\n## Comments to Authors\nResumed\n")
        self.export()
        self.assertNotIn("Hidden", self.author.read_text())
        self.assertIn("Resumed", self.author.read_text())
        self.assertNotIn("Decision", self.author.read_text())
        self.assertIn("Review Round", self.author.read_text())
        for word in ("HiddenTitle", "HiddenMajor", "HiddenDecision", "HiddenAgain"):
            self.assertIn(word, self.editor.read_text())
        self.assertNotIn("HiddenId", self.editor.read_text())
        with self.assertRaises(SystemExit):
            reviewer.parse_report("Title / Decision: Hidden")

    def test_inline_note_labels_stop_instead_of_hiding_public_comments(self):
        for line in ("Note: Table 2 is mislabeled.", "- **Notes:** Table 2 is mislabeled.", "1. Note: Table 2"):
            with self.subTest(line=line):
                self.source.write_text(f"## Major\n1. First\n{line}\n2. Second\n## Minor\n1. Third")
                with self.assertRaisesRegex(SystemExit, "Table 2.*Comments to Editor"):
                    self.export()
                self.assertFalse(self.author.exists())
        for heading in ("## Notes", "Notes:", "## Notes: Hidden", "Note to Editor: Hidden"):
            with self.subTest(heading=heading):
                report = reviewer.parse_report(f"## Major\nPublic\n{heading}\nHidden\nNote: Hidden")
                self.assertEqual(report.sections["major"], ["Public"])
                self.assertIn("Note: Hidden", report.sections["notes"])

    def test_legacy_encoding_cannot_leak_editor_comments(self):
        self.source.write_bytes("## Overall\nPublic\n## 给编辑的保密意见\nHidden".encode("gb18030"))
        with self.assertRaisesRegex(SystemExit, "UTF-8"):
            self.export()
        self.assertFalse(self.author.exists())
        self.assertEqual(cli.main(["doctor", str(self.source)]), 1)

    def test_decision_only_stale_copy_and_ownership(self):
        self.source.write_text("Decision: Private\n## Overall\nPublic")
        self.export()
        self.assertIn("Private", self.editor.read_text())
        self.assertNotIn("Private", self.author.read_text())
        self.source.write_text("## Overall\nUpdated")
        with patch("prism_latex.review_outputs.publish_artifacts", side_effect=OSError("failed")):
            self.assertEqual(cli.main(["build", str(self.source), "--no-compile"]), 1)
        self.assertIn("Private", self.editor.read_text())
        self.assertIn("Public", self.author.read_text())
        self.export()
        self.assertFalse(self.editor.exists())
        self.assertTrue(list((self.root / "trash").glob("*/" + self.editor.name)))
        self.author.write_text("manual edit")
        with self.assertRaises(SystemExit):
            self.export()
        self.assertEqual(self.author.read_text(), "manual edit")

    def test_conflicting_sources_rounds_and_unmanaged_files(self):
        for name in ("甲.md", "乙.md"):
            (self.root / name).write_text("Journal Short: JCIM\nShort Title: binding model\nReview Round: 1\n## Overall\nText")
        self.source = self.root / "甲.md"
        self.author.write_text("unmanaged")
        with self.assertRaises(SystemExit):
            self.export()
        self.author.unlink()
        self.export()
        with self.assertRaises(SystemExit):
            cli.main(["build", str(self.source), "--round", "2", "--out", str(self.author), "--no-compile"])
        self.source = self.root / "乙.md"
        with self.assertRaises(SystemExit):
            self.export()

    def test_docx_keeps_table_order(self):
        from docx import Document

        doc = Document()
        doc.add_paragraph("## Overall")
        doc.add_paragraph("Visible")
        doc.add_table(1, 1).cell(0, 0).text = "Confidential Comments to Editor"
        doc.add_paragraph("Title: PrivateSentinel")
        self.source = self.source.with_suffix(".docx")
        doc.save(self.source)
        self.export()
        self.assertNotIn("PrivateSentinel", self.author.read_text())
        self.assertIn("PrivateSentinel", self.editor.read_text())

    def test_bibtex_dependencies_and_sanitized_style(self):
        self.paper.mkdir()
        database = self.paper / "references.bib"
        database.write_text("synthetic")
        style = self.root / "private folder" / "style.bst"
        style.parent.mkdir()
        style.write_text("synthetic style")
        work = self.root / "work"
        work.mkdir()
        (work / "control.bib").write_text("generated")
        (work / "main.fdb_latexmk").write_text(f'  "{style}" 123\n  "{work / "control.bib"}" 123\n')
        (work / "main.blg").write_text("Database file #1: references.bib\n")
        inputs = recorded_inputs(work / "main.fls", self.paper)
        with patch("prism_latex.provenance._first_line", return_value=None):
            info = collect_build_info(workflow="paper-latex", engine="pdflatex", pdf=database, inputs=inputs, root=self.paper)
        self.assertEqual(set(info["sources"]), {"references.bib", "style.bst"})
        self.assertEqual(info["sources"]["references.bib"], hashlib.sha256(database.read_bytes()).hexdigest())
        self.assertNotIn(str(self.root), json.dumps(info))

    def test_markdown_checks_and_cli_option_order(self):
        self.source.write_text("## Overall\nPublic")
        cli.main(["build", "--engine", "xelatex", "--no-compile", "--as", "review", str(self.source)])
        self.assertIn("Public", self.author.read_text())
        note = self.root / "reading_notes.md"
        note.write_text("![diagram](absent.pdf)\n~~~tex\n![example](demo.pdf)")
        errors = []
        doctor.check(note, "note", errors, [])
        self.assertEqual(len(errors), 2)
        self.assertIn("missing image absent.pdf", errors[0])
        self.assertIn("absent.pdf", errors[0])
        self.assertIn("unclosed code fence", errors[1])

    def test_public_command_supports_template_lookup_and_refuses_missing_actions(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cli.main(["templates", "--show", "nature_methods-resource", "--json"])
        detail = json.loads(output.getvalue())
        self.assertEqual(detail["template"], "nature_methods-resource-v20261214")
        self.assertEqual(detail["article_type"], "resource")
        for cmd in ("bib", "migrate", "export"):
            with self.assertRaises(SystemExit):
                cli.main([cmd])

    def test_two_column_docx_metadata_and_confidential_decision(self):
        from docx import Document

        doc = Document()
        table = doc.add_table(rows=4, cols=2)
        for row, pair in zip(table.rows, [("Journal Short", "JCIM"), ("Short Title", "Binding Model"),
                                          ("Review Round", "1"), ("Decision", "SecretValue")]):
            row.cells[0].text, row.cells[1].text = pair
        doc.add_paragraph("## Overall")
        doc.add_paragraph("Public")
        self.source = self.root / "unstructured.docx"
        doc.save(self.source)
        self.export()
        self.assertIn("Public", self.author.read_text())
        self.assertNotIn("SecretValue", self.author.read_text())
        self.assertIn("SecretValue", self.editor.read_text())

    def test_override_stays_out_of_scripts_and_records(self):
        self.source.write_text("## Overall\nPublic")

        def compile_pdf(path, *args, **kwargs):
            pdf = path.with_suffix(".pdf")
            pdf.write_bytes(path.read_bytes())
            return pdf, ""

        with patch.object(reviewer, "compile_tex", side_effect=compile_pdf), \
                patch.object(reviewer, "choose_engine", return_value="xelatex"), \
                patch.object(reviewer, "collect_build_info", return_value={}):
            cli.main(["build", str(self.source), "--decision", "SecretValue"])
        self.assertFalse((self.root / "prism-build.sh").exists())
        for item in self.root.rglob("*"):
            if item.is_file() and not item.name.endswith("-editor.pdf"):
                self.assertNotIn(b"SecretValue", item.read_bytes())
