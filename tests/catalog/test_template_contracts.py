"""The one real compile of every registered template, article type and language.

Journal modules test initialization and bibliography details. Add a check on the
typeset starter itself to EXPECTED here instead of compiling the template again.
"""

from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path
import re
import sys
import unittest

from support.prism_test_support import ROOT, TemplateSupport, require_tex, inventory, pdf_text
sys.path.insert(0, str(ROOT / "scripts/lib"))
from prism_latex.catalog import CATALOG

# Patterns for the text of each PDF. Keys are (alias, document) or
# (alias, article type, document). Spaces are collapsed; page breaks stay as \f.
SUPPLEMENT_S = (r"Figure S1", r"Table S1")
LAST_PAGE = r"[^\f]*\Z"
EXPECTED = {
    ("prism", "supplementary.tex"): (
        r"\A[^\f]*Contents[^\f]*S1", r"\(S1\)", r"Figure S1(?!.*Figure S1).*Supplementary references",
        r"Table S1(?!.*Table S1).*Supplementary references", r"\A[^\f]*(?:\f[^\f]*){1,3}\Z"),
    ("science-advances", "main.tex"): (
        r"\A(?!.*References and Notes.*References and Notes)", r"Peng.*Sandve.*Supplementary Materials",
        r"supplement-only exam(?:ple|- ple) citation \(2\)", *SUPPLEMENT_S, r"Equation S1"),
    ("nature", "supplementary.tex"): (r"Wilkinson", *SUPPLEMENT_S, r"Table S2"),
    ("nature-communications", "supplementary.tex"): (
        r"(?i)FAIR guiding principles", r"Supplementary Fig\. 1", r"Supplementary Table 1", r"Supplementary Table 2"),
    ("nature-methods", "supplementary.tex"): (
        r"Supplementary Figure 1", r"Supplementary Table 1", r"Supplementary references"),
    ("nature-methods", "extended_data.tex"): (r"Extended Data Fig\. 1", r"Extended Data Table 1"),
    ("bioinformatics", "main.tex"): (
        r"Wilkinson et al\.?,? \(?2016\)?", r"Motivation", r"Results", r"Availability", r"Contact"),
    ("bioinformatics", "supplementary.tex"): SUPPLEMENT_S,
    ("jacs", "main.tex"): (r"Wilkinson", r"For Table of Contents Use Only", r"TOC graphic placeholder"),
    ("jacs", "supplementary.tex"): SUPPLEMENT_S,
    ("jcim", "supplementary.tex"): SUPPLEMENT_S,
    ("chemrev", "main.tex"): (r"Wilkinson", r"Contents"),
    ("chemrev", "supplementary.tex"): (r"\A[^\f]*Contents[^\f]* S1 ?\f", *SUPPLEMENT_S),
    ("nar", "graphical_abstract.tex"): (r"\A[^\f]*\Z",),
    # Wiley letter-spaces headings, so extracted words can contain spaces.
    ("angew", "main.tex"): (
        r"Wilkinson", r"(?i)Scheme 1", r"(?i)(?:t ?a ?b ?l ?e ?o ?f ?c ?o ?n ?t ?e ?n ?t ?s|toc)" + LAST_PAGE),
    ("angew", "review", "main.tex"): (r"(?i)s ?u ?m ?m ?a ?r ?y ?a ?n ?d ?o ?u ?t ?l ?o ?o ?k", r"First Author"),
    ("angew", "minireview", "main.tex"): (r"(?i)s ?u ?m ?m ?a ?r ?y ?a ?n ?d ?o ?u ?t ?l ?o ?o ?k", r"First Author"),
    ("angew", "supplementary.tex"): (r"(?i)contents", r"(?i)table s1"),
    ("advanced-science", "main.tex"): (r"Wilkinson", r"Scheme 1", r"Table of Contents" + LAST_PAGE),
    ("advanced-science", "research", "main.tex"): (r"Statistical Analysis",),
    ("advanced-science", "review", "main.tex"): (r"First Author", r"(?i)biograph"),
    ("advanced-science", "perspective", "main.tex"): (r"First Author", r"(?i)biograph"),
    ("advanced-science", "supplementary.tex"): (
        r"\A[^\f]*Contents[^\f]* S1 ?\f", *SUPPLEMENT_S, r"Scheme S1", r"\(S1\)"),
    ("ejmc", "supplementary.tex"): (r"S1",),
    ("dyes", "supplementary.tex"): (r"S1",),
}
FORBIDDEN = {
    # These supplements name their own reference list.
    ("prism", "supplementary.tex"): r"(?m)^\s*References\s*$",
    ("nature-methods", "supplementary.tex"): r"(?m)^\s*References\s*$",
}
CHINESE = ("中文正文", "中文图注", "中文表格", "中文表头", "中文公式")
CHINESE_BODY = (
    "\n中文正文 English text。\n"
    "\\begin{figure}[htbp]\\centering\\fbox{Example}\\caption{中文图注 Mixed caption}\\end{figure}\n"
    "\\begin{table}[htbp]\\centering\\caption{中文表格 Mixed table}"
    "\\begin{tabular}{ll}中文表头 & Value\\\\数据 & 1\\end{tabular}\\end{table}\n"
    "\\[x=\\text{中文公式}\\]\n"
)


def add_chinese(path: Path) -> tuple[str, ...]:
    """Mix synthetic Chinese into a bilingual starter and return the text its PDF must show."""
    text, expected = path.read_text(encoding="utf-8"), list(CHINESE)
    for pattern, label in ((r"(\\title(?:\[[^\]]*\])?\{|\\newcommand\{\\papertitle\}\{)(?!\\papertitle)", "中文标题"),
                           (r"()(?=First Author)", "中文作者")):
        text, count = re.subn(pattern, lambda match: f"{match[1]}{label} ", text, count=1)
        if count and path.name == "main.tex":
            expected.append(label)
    # Stay ahead of the references, because some starters end with a contents graphic.
    position = text.find("\\bibliographystyle")
    if position < 0:
        position = text.index("\\end{document}")
    path.write_text(text[:position] + CHINESE_BODY + text[position:], encoding="utf-8")
    return tuple(expected)


class TemplateContractTests(TemplateSupport, unittest.TestCase):
    def assert_starter_text(self, record, kind, name, pdf, chinese):
        text = pdf_text(pdf)
        self.assertTrue(text.strip(), str(pdf))
        # Layout order keeps headings on one line; raw order keeps columns together.
        collapsed = [re.sub(r"[^\S\f]+", " ", version).rstrip("\f ") for version in (text, pdf_text(pdf, "-raw"))]
        default = (r"Wilkinson",) if name == "main.tex" else ()
        for pattern in (*EXPECTED.get((record.alias, name), default), *EXPECTED.get((record.alias, kind, name), ())):
            self.assertTrue(any(re.search(pattern, version, re.S) for version in collapsed),
                            f"{record.alias}/{kind}/{name}: {pattern}")
        if forbidden := FORBIDDEN.get((record.alias, name)):
            self.assertNotRegex(text, forbidden)
        for expected in chinese:
            self.assertIn(expected, collapsed[0], f"{record.alias}/{kind}/{name}")

    def test_every_registered_content_profile_and_language_builds_cleanly(self):
        require_tex(self, ("xeCJK.sty", "FandolSong-Regular.otf", "achemso.sty", "elsarticle.cls"))
        jobs = [(record, kind, language)
                for record in CATALOG.templates.values()
                for kind in record.article_types or (None,)
                for language in ("bilingual", "english")]

        def check(job):
            record, kind, language = job
            project = self.root / "模板 contracts" / record.alias / (kind or "default") / language
            self.initialize(project, template=record.id, article_type=kind, language=language)
            metadata = json.loads((project / "prism-template.json").read_text())
            self.assertEqual(metadata["schema_version"], 1)
            self.assertEqual(metadata["template_id"], record.id)
            # Shared examples need one real build per venue/language, rather
            # than repeating them for every content skeleton of that venue.
            documents = {role.path for role in record.documents if role.standalone
                         and (role.role != "examples" or kind in (None, record.article_type))}
            self.assertIn("main.tex", documents)
            chinese = {name: add_chinese(project / name) for name in documents
                       if language == "bilingual" and name != "graphical_abstract.tex"}
            sources = inventory(project)
            self.assert_success(self.cli(project, "--strict"), f"{record.alias}/{kind}/{language}/main")
            script = project / "prism-build.sh"
            self.assertTrue(script.is_file())
            script_bytes = script.read_bytes()
            for name in sorted(documents):
                if name != "main.tex":
                    self.assert_success(self.cli(project, "--main", name, "--strict", "--no-build-script"),
                                        f"{record.alias}/{kind}/{language}/{name}")
                pdf = project / Path(name).with_suffix(".pdf")
                self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
                self.assert_starter_text(record, kind, name, pdf, chinese.get(name, ()))
            self.assertEqual(script.read_bytes(), script_bytes)
            after = inventory(project)
            for name, data in sources.items():
                self.assertEqual(after[name], data, name)
            self.assert_clean(project)
            if (record.alias, language) == ("nature-communications", "english"):
                self.assert_failed_rebuild_keeps_outputs(project)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            results = {pool.submit(check, job): (job[0].alias, job[1], job[2]) for job in jobs}
            for future in concurrent.futures.as_completed(results):
                with self.subTest(profile=results[future]):
                    future.result()

    def assert_failed_rebuild_keeps_outputs(self, project):
        """An unresolved citation fails strict mode without replacing published files."""
        main, before = project / "main.tex", inventory(project)
        main.write_text(main.read_text(encoding="utf-8").replace(
            r"\end{document}", "Broken citation\\cite{missing_fixture}.\n\\end{document}"), encoding="utf-8")
        failed = self.cli(project, "--strict")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("missing_fixture", failed.stdout + failed.stderr)
        for name in ("main.pdf", "main.build-info.json", "prism-build.sh"):
            self.assertEqual((project / name).read_bytes(), before[name], name)
        self.assert_clean(project)


if __name__ == "__main__":
    unittest.main()
