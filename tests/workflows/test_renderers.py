from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str):
    """Import a workflow implementation from the shared library."""
    sys.path.insert(0, str(ROOT / "scripts/lib"))
    return importlib.import_module(f"prism_latex.{name}")


class RendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = load_module("notes")
        cls.reviewer = load_module("reviewer")

    def test_note_long_table_and_portable_fonts(self):
        source = ROOT / "tests/fixtures/note.md"
        rendered = self.notes.render_source(source, None, None, None, "xelatex")
        self.assertIn(r"\begin{longtable}", rendered)
        self.assertIn("texgyretermes-regular.otf", rendered)
        self.assertIn("FandolSong-Regular.otf", rendered)
        self.assertNotIn("Songti SC", rendered)

    def test_reviewer_confidential_notes_are_separate(self):
        text = (ROOT / "tests/fixtures/review.md").read_text(encoding="utf-8")
        report = self.reviewer.parse_report(text)
        author_tex = self.reviewer.render_report(report, "2026-08-04", "xelatex")
        editor_tex = self.reviewer.render_editor_notes(report, "2026-08-04", "xelatex")
        confidential = "This sentence is confidential"
        self.assertNotIn(confidential, author_tex)
        self.assertIsNotNone(editor_tex)
        self.assertIn(confidential, editor_tex)
        self.assertIn(r"\reviewpointheading{1}{Validation design}", author_tex)
        self.assertIn(r"\reviewpointheading{2}{Traceability}", author_tex)
        self.assertIn(r"\reviewplainpoint{3}", author_tex)

    def test_strict_check_rejects_final_layout_errors(self):
        from prism_latex.build_support import enforce_strict
        with self.assertRaises(SystemExit):
            enforce_strict("Overfull \\hbox (5.0pt too wide)")
        enforce_strict("Overfull \\hbox (5.0pt too wide)", overfull_limit=6.0)

    def test_reviewer_name_requires_an_explicit_identity(self):
        report = self.reviewer.parse_report("")
        with self.assertRaises(SystemExit):
            self.reviewer.review_name(Path("中文.md"), report)
        self.assertEqual(self.reviewer.review_name(Path("jcim-binding_model-r1.md"), report), "jcim-binding_model-r1")

    def test_workflows_share_build_and_font_helpers(self):
        paper = load_module("paper")
        self.assertEqual(self.notes.choose_engine.__module__, "prism_latex.build_support")
        self.assertIs(self.notes.choose_engine, self.reviewer.choose_engine)
        self.assertIs(self.notes.choose_engine, paper.choose_engine)
        self.assertIs(self.notes.portable_font_setup, self.reviewer.font_setup)
        self.assertIs(self.notes.write_build_script, paper.write_build_script)


if __name__ == "__main__":
    unittest.main()
