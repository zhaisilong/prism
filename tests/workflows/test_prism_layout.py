"""Observable contracts for the generic Prism manuscript starter."""

import unittest

from support.prism_test_support import TemplateSupport, inventory, pdf_text, require_tex


class PrismLayoutTests(TemplateSupport, unittest.TestCase):
    def test_initialization_refuses_existing_manuscript_without_changes(self):
        project = self.root / "已有稿件 with spaces"
        project.mkdir()
        (project / "main.tex").write_text("% Existing manuscript 中文\n", encoding="utf-8")
        (project / "prism-paper.sty").write_text("% User's previous style\n", encoding="utf-8")
        (project / "references.bib").write_text("% User bibliography\n", encoding="utf-8")
        before = inventory(project)
        result = self.cli("--init", project, "--template", "prism")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(inventory(project), before)

    def test_lualatex_builds_every_document_with_chinese(self):
        """Template contracts cover XeLaTeX; LuaLaTeX is the other engine this template supports."""
        require_tex(self, ("luatexja-fontspec.sty", "FandolSong-Regular.otf"),
                    commands=("lualatex", "latexmk", "bibtex", "kpsewhich", "pdftotext"))
        cache = self.root / "font cache"
        cache.mkdir()
        self.env.update(TEXMFCACHE=str(cache), TEXMFVAR=str(cache), XDG_CACHE_HOME=str(cache))
        project = self.root / "补充材料 lualatex"
        self.assert_success(self.cli("--init", project, "--template", "prism"))
        rebuild = None
        for name in ("main.tex", "supplementary.tex", "examples.tex"):
            source = project / name
            text = source.read_text(encoding="utf-8")
            source.write_text(text.replace(r"\end{document}", "中文补充材料。\n" + r"\end{document}"), encoding="utf-8")
            self.assert_success(self.cli(project, "--engine", "lualatex", "--main", name, "--strict",
                                         *(["--no-build-script"] if rebuild else []), timeout=300))
            rebuild = rebuild or (project / "prism-build.sh").read_bytes()
            self.assertIn("中文补充材料", pdf_text(source.with_suffix(".pdf")))
            self.assertEqual((project / "prism-build.sh").read_bytes(), rebuild)
        content = pdf_text(project / "supplementary.pdf")
        self.assertRegex(content, r"Figure\s+S1")
        self.assertGreater(content.rfind("Supplementary references"), content.rfind("Table S1"))
        self.assert_clean(project)


if __name__ == "__main__":
    unittest.main()
