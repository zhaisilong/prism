"""Review drafts keep every sentence, whatever format or line width they arrive in."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib"))

from prism_latex import cli, reviewer  # noqa: E402
from prism_latex.review_parser import parse_report, read_text  # noqa: E402


def author(text: str) -> str:
    return reviewer.render_report(parse_report(text), "2026-12-24").split(r"\reportsection{Overall Comments}")[1]


class LineStructureTests(unittest.TestCase):
    def test_wrapped_prose_never_becomes_a_heading(self):
        for lines in (
            "AlphaFold and Boltz predictions are compared without any control for\ntemplate leakage.",
            "The assay used\n10 compounds were tested in duplicate and the reported\nerror is missing.",
        ):
            with self.subTest(lines=lines):
                rendered = author("## Overall\n" + lines)
                self.assertNotIn(r"\subsection*", rendered)
                self.assertIn(lines.replace("\n", " "), rendered)

    def test_explicit_and_isolated_headings_are_kept(self):
        for heading, title in (("### Validation design", "Validation design"), ("### 验证设计", "验证设计"),
                               ("###验证设计", "验证设计"), ("**Validation design**", "Validation design")):
            with self.subTest(heading=heading):
                self.assertIn(rf"\subsection*{{{title}}}" + "\n\nText", author(f"## Overall\n{heading}\nText"))
        self.assertIn(r"\subsection*{Validation design}", author("## Overall\n\nValidation design\n\nText"))
        self.assertIn(r"\#1 concern", author("## Overall\nText\n#1 concern"))
        self.assertIn(r"\textbf{IC50} was lower than \textbf{Kd}",
                      author("## Overall\n**IC50** was lower than **Kd**"))

    def test_code_comments_are_not_headings(self):
        rendered = author("## Overall\n```python\n# load data\n```\n## Major\n1. Code\n   ```\n1. literal\n   ```")
        self.assertIn("# load data", rendered)
        self.assertIn("\n1. literal\n", rendered)
        self.assertNotIn("{2}", rendered)

    def test_text_before_the_first_point_is_kept(self):
        rendered = author("## Major\nResolve these first.\n\n1. First\n2. Second\n## Minor\nSmaller points:\n1. Third")
        self.assertIn("Resolve these first.\n\n\\reviewplainpoint{1}{First}", rendered)
        self.assertIn("Smaller points:\n\n\\reviewplainpoint{3}{Third}", rendered)

    def test_wrapped_points_stay_whole(self):
        rendered = author("## Major\n1. The docking protocol is said to generalize to unseen\ntargets, but folds overlap.\n"
                          "\n   A second paragraph.\n2. Validation design\n   Explain the split.\n"
                          "3. 验证设计\n   请说明划分方法。\n### 4. Marked\nText\n5. Code\n   Share it.\n"
                          "6. A full sentence.\n\n   More.")
        self.assertIn(r"\reviewplainpoint{1}{The docking protocol is said to generalize to unseen targets, but folds overlap.}", rendered)
        self.assertIn("A second paragraph.", rendered)
        self.assertIn(r"\reviewpointheading{2}{Validation design}", rendered)
        self.assertIn(r"\reviewpointheading{3}{验证设计}", rendered)
        self.assertIn(r"\reviewpointheading{4}{Marked}", rendered)
        self.assertIn(r"\reviewpointheading{5}{Code}", rendered)
        self.assertIn(r"\reviewplainpoint{6}{A full sentence.}" + "\n\\begin{reviewpointbody}\nMore.", rendered)


class PrivateLabelTests(unittest.TestCase):
    def test_private_data_is_not_an_editor_label(self):
        for line in ("Private test set: 200 compounds", "- Performance on the private leaderboard: 0.87",
                     "Trained on a private compound library: this limits reuse.", "## Private validation set results",
                     "代码和数据不公开：无法复现", "不公开测试集：200 个化合物"):
            with self.subTest(line=line):
                self.assertFalse(cli.looks_like_review(line))
                self.assertIn(line.split(":")[-1].split("：")[-1].strip("# ")[:12], author("## Overall\n" + line))

    def test_labels_for_the_editor_still_stop_and_are_quoted(self):
        for line in ("Private test set (for the editor): Hidden", "Private comments on data: Hidden",
                     "Private concerns: Hidden", "Confidential data: Hidden", "This is private: Hidden",
                     "以下数据不公开：Hidden", "3. 给编辑的其他说明", "- 给编辑的其他说明：Hidden", "（三）给编辑的其他说明"):
            with self.subTest(line=line):
                self.assertTrue(cli.looks_like_review(line))
                with self.assertRaises(SystemExit) as caught:
                    parse_report("## Overall\nPublic\n" + line)
                self.assertIn(line[:12], str(caught.exception))


class DocxTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "draft.docx"
        self.doc = Document()

    def read(self) -> str:
        self.doc.save(self.path)
        return read_text(self.path)

    def append_xml(self, xml: str) -> None:
        self.doc.add_paragraph("Before ")._p.append(parse_xml(xml.replace(">", f" {nsdecls('w')}>", 1)))

    def test_unreadable_text_stops_instead_of_vanishing(self):
        run = "<w:r><w:t>Hidden sentence</w:t></w:r>"
        for xml, message in ((f'<w:ins w:id="1" w:author="a">{run}</w:ins>', "tracked"),
                             (f"<w:sdt><w:sdtContent>{run}</w:sdtContent></w:sdt>", "Hidden sentence"),
                             (f"<w:r><w:pict><w:txbxContent><w:p>{run}</w:p></w:txbxContent></w:pict></w:r>", "Hidden sentence"),
                             ('<w:r><w:footnoteReference w:id="2"/></w:r>', "footnote")):
            with self.subTest(xml=xml):
                self.doc = Document()
                self.append_xml(xml)
                with self.assertRaisesRegex(SystemExit, message):
                    self.read()

    def test_tracked_deletions_read_as_the_accepted_text(self):
        self.append_xml('<w:del w:id="1" w:author="a"><w:r><w:delText>Gone</w:delText></w:r></w:del>')
        self.assertEqual(self.read(), "Before")

    def test_merged_cells_are_read_once(self):
        table = self.doc.add_table(3, 3)
        table.cell(0, 0).merge(table.cell(0, 2)).text = "Across"
        table.cell(1, 0).merge(table.cell(2, 0)).text = "Down"
        table.cell(1, 1).text, table.cell(2, 2).text = "One", "Two"
        self.assertEqual(self.read().split(), ["Across", "Down", "One", "Two"])

    def test_merged_decision_label_keeps_every_row_private(self):
        table = self.doc.add_table(2, 2)
        table.cell(0, 0).merge(table.cell(1, 0)).text = "Decision"
        table.cell(0, 1).text, table.cell(1, 1).text = "Reject", "HiddenReason"
        self.doc.add_paragraph("## Overall")
        self.doc.add_paragraph("Public")
        report = parse_report(self.read())
        self.assertEqual(report.sections["overall"], ["Public"])
        self.assertIn("HiddenReason", " ".join(report.sections["notes"]))

    def test_automatic_numbers_and_bullets_are_kept(self):
        for text, style in (("Major Concerns", None), ("First point.", "List Number"), ("Detail", "List Bullet 2"),
                            ("Second point.", "List Number"), ("Follow-up paragraph.", None)):
            self.doc.add_paragraph(text, style=style)
        text = self.read()
        self.assertIn("1. First point.\n\n- Detail\n\n2. Second point.", text)
        rendered = author(text)
        self.assertIn(r"\reviewplainpoint{1}{First point.}", rendered)
        self.assertIn(r"\reviewplainpoint{2}{Second point.}", rendered)

    def test_numbering_formats_levels_and_restarts(self):
        numbering = self.doc.part.numbering_part.element
        levels = "".join(f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{text}"/></w:lvl>'
                         for i, (fmt, text) in enumerate((("decimal", "%1、"), ("lowerLetter", "(%2)"), ("decimal", "%1.%3"),
                                                          ("chineseCounting", "%4、"), ("lowerRoman", "%5)"))))
        numbering.insert(0, parse_xml(f'<w:abstractNum w:abstractNumId="90" {nsdecls("w")}>{levels}</w:abstractNum>'))
        for num, extra in ((90, ""), (91, '<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride>')):
            numbering.append(parse_xml(f'<w:num w:numId="{num}" {nsdecls("w")}><w:abstractNumId w:val="90"/>{extra}</w:num>'))
        for text, num, level in (("A", 90, 0), ("B", 90, 1), ("C", 90, 1), ("D", 90, 0), ("E", 90, 1), ("F", 90, 2),
                                 ("G", 90, 3), ("H", 90, 4), ("I", 91, 0), ("J", 0, 0)):
            p = self.doc.add_paragraph(text)._p.get_or_add_pPr().get_or_add_numPr()
            p.get_or_add_ilvl().val, p.get_or_add_numId().val = level, num
        self.assertEqual(self.read().split("\n\n"),
                         ["1. A", "(a) B", "(b) C", "2. D", "(a) E", "2.1 F", "一、 G", "i) H", "1. I", "J"])

    def test_numbered_labels_keep_their_meaning(self):
        for text in ("Overall", "Public", "给编辑的其他说明"):
            self.doc.add_paragraph(text, style="List Number")
        self.assertEqual(self.read(), "Overall\n\n2. Public\n\n给编辑的其他说明")
        with self.assertRaises(SystemExit):
            parse_report(self.read())


if __name__ == "__main__":
    unittest.main()
