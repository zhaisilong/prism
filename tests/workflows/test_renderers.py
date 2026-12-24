from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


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
        cls.renderer = load_module("markdown").Renderer(("section", "subsection", "subsubsection"), citations=True)

    def test_inline_markup_and_literal_symbols(self):
        for source, expected in {
            "*in vitro* and _in vivo_": r"\emph{in vitro} and \emph{in vivo}",
            "**bold *nested* text**": r"\textbf{bold \emph{nested} text}",
            "***both***": r"\textbf{\emph{both}}",
            "中文*斜体*中文": r"中文\emph{斜体}中文",
            "HLA-A*02:01 and HLA-B*07:02": "HLA-A*02:01 and HLA-B*07:02",
            "* p < 0.05, ** p < 0.01": "* p < 0.05, ** p < 0.01",
            "snake_case_name": r"snake\_case\_name",
            "5 * 3 * 2": "5 * 3 * 2",
            r"\*literal\*": "*literal*",
            "CO₂ at 10⁻⁵ M": r"CO\textsubscript{2} at 10\textsuperscript{-5} M",
            "$a_1*b*c$": "$a_1*b*c$",
            "`a_b`": r"\codepath{a\_\allowbreak{}b}",
            "See https://example.org/a_b.": r"See \url{https://example.org/a_b}.",
            "**https://example.org/a%20b#c**": r"\textbf{\url{https://example.org/a\%20b\#c}}",
            "[a](https://example.org/中)": r"\href{https://example.org/\%E4\%B8\%AD}{a}",
            "<https://example.org/x>, [y](https://example.org/a#b)":
                r"\url{https://example.org/x}, \href{https://example.org/a\#b}{y}",
            "[*x*](https://example.org)": r"\href{https://example.org}{\emph{x}}",
            r"\cite{key}": r"\cite{key}",
        }.items():
            with self.subTest(source=source):
                self.assertEqual(self.renderer.inline(source), expected)

    def test_nested_lists_keep_their_structure(self):
        rendered = self.renderer.blocks(
            "- [ ] outer\n  - inner\n    1. deep\n\n  more\n- last\n\n1. one\n   ```sh\n   # code\n   ```\n2. two")
        self.assertEqual(rendered.split(), (
            r"\begin{itemize} \item {}[ ] outer \begin{itemize} \item inner \begin{enumerate} \item[1.] deep"
            r" \end{enumerate} \end{itemize} more \item last \end{itemize}"
            r" \begin{enumerate} \item[1.] one \begin{verbatim} # code \end{verbatim} \item[2.] two \end{enumerate}"
        ).split())
        deep = self.renderer.blocks("\n".join("  " * level + f"- level {level}" for level in range(8)))
        self.assertEqual(deep.count(r"\begin{itemize}"), 4)
        self.assertEqual(deep.count(r"\item"), 8)

    def test_fences_accept_backticks_and_tildes(self):
        for source in ("~~~text\n```\n# x\n~~~\n\nafter", "````\n```\n# x\n````\nafter"):
            with self.subTest(source=source):
                self.assertEqual(self.renderer.blocks(source), "\\begin{verbatim}\n```\n# x\n\\end{verbatim}\n\nafter")

    def test_note_images_are_copied_and_missing_ones_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            work = root / "work"
            work.mkdir()
            (root / "my figure.PNG").write_bytes(b"png")
            (root / "plot.svg").write_text("svg")
            source = root / "note.md"
            source.write_text(
                "# Title\n\n![Dose *response*](my%20figure.PNG)\n\nAgain ![](<my figure.PNG>) here.\n\n"
                "![Gone](absent.png) ![Vector](plot.svg) ![Remote](https://example.org/x.png)")
            images = self.notes.NoteImages(root, work)
            rendered = self.notes.render_source(source, None, None, None, "xelatex", images)
            self.assertEqual(rendered.count(r"\markdownimage{note-image-001.png}"), 2)
            self.assertIn(r"{\small Dose \emph{response}\par}", rendered)
            self.assertIn("[Image: Gone] [Image: Vector] [Image: Remote]", rendered)
            self.assertEqual((work / "note-image-001.png").read_bytes(), b"png")
            self.assertEqual(len(images.skipped), 3)
            with mock.patch.object(self.notes, "choose_engine", return_value="xelatex"), \
                    self.assertRaisesRegex(SystemExit, "absent.png"):
                self.notes.main([str(source), "--strict", "--no-build-script"])

    def test_note_title_ignores_code_comments(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "note.md"
            source.write_text("```sh\n# comment\n```\n\n# Real title\n\nBody")
            rendered = self.notes.render_source(source, None, None, None)
        self.assertIn(r"\notetitle{Real title}", rendered)
        self.assertIn("# comment", rendered)
        self.assertNotIn(r"\tightsection{Real title}", rendered)

    def test_only_leading_calendar_dates_become_note_metadata(self):
        extract = self.notes.extract_note_dates
        for text, created, updated, body in (
            ("# Title\n\nAuthor: A\nCreated: 2026-08-04 09:30\n- 更新日期：2026年8月5日\n\nBody",
             "2026-08-04", "2026年8月5日", "# Title\n\nAuthor: A\n\nBody"),
            ("---\ntitle: Docking\ncreated: Dec 14, 2026\n---\nBody", "Dec 14, 2026", "", "---\ntitle: Docking\n---\nBody"),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text), (created, updated, body))
        for text in (
            "Created: 12 analogues by scaffold hopping",
            "Updated: 2026-02-30",
            "Updated: 2026-12-01 docking with a larger box",
            "Body\n\n- Updated: docking box enlarged to 24 Å",
            "Body\n更新时间：第二轮对接改用 Glide SP",
            "Body\nUpdated: 2026-12-01",
            "## Log\nUpdated: 2026-12-01",
            "```yaml\ncreated: 2026-12-01\n```",
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text), ("", "", text))
        # A second date of the same kind is not printed in the header, so it stays in the body.
        self.assertEqual(extract("Updated: 2026-12-01\nUpdated: 2026-12-02"),
                         ("", "2026-12-01", "Updated: 2026-12-02"))

    def test_text_encodings_are_never_guessed(self):
        read_text = load_module("markdown").read_text
        text = "## 给编辑的保密意见\nPrivate"
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "draft.md"
            for encoding in ("utf-8", "utf-8-sig", "utf-16"):
                with self.subTest(encoding=encoding):
                    source.write_bytes(text.encode(encoding))
                    self.assertEqual(read_text(source), text)
            for encoding in ("gb18030", "big5"):
                with self.subTest(encoding=encoding):
                    source.write_bytes("## 給編輯的保密意見\nPrivate".encode(encoding))
                    with self.assertRaisesRegex(SystemExit, "UTF-8"):
                        read_text(source)

    def test_reviews_share_the_renderer(self):
        report = self.reviewer.parse_report(
            "## Overall\nSee ![panel](fig.png).\n\n## Major\n1. **Controls.** Add them.\n"
            "   - outer\n     - inner\n\n   | A | B |\n   |---|---|\n   | 1 | 2 |\n")
        rendered = self.reviewer.render_report(report, "2026-12-22")
        self.assertIn("See [Image: panel].", rendered)
        self.assertEqual(rendered.count(r"\begin{itemize}"), 2)
        self.assertIn(r"\begin{tabularx}{\linewidth}{@{}P{0.32\linewidth}Y@{}}", rendered)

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
        enforce_strict("Overfull \\hbox (2.611pt too wide)")  # elsarticle in TeX Live 2023
        # TeX wraps the citation warning itself when the log line is too long.
        with self.assertRaises(SystemExit):
            enforce_strict("Package natbib Warning: There were undefined citations.")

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
