from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest import mock
import urllib.request


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from support import templates_api as templates
from support.prism_test_support import TemplateSupport

PAPER = ROOT / "scripts" / "latex-paper.sh"
ARTICLE_TYPES = ("research", "communication", "review", "minireview")


class AngewSupport(TemplateSupport):
    default_template = "angew"


class AngewTests(AngewSupport, unittest.TestCase):
    def test_four_types_initialize_offline_in_both_languages_and_chinese_paths(self):
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("unexpected download")) as fetch:
            for language in ("bilingual", "english"):
                for kind in ARTICLE_TYPES:
                    with self.subTest(language=language, article_type=kind):
                        project = self.root / "中文 manuscript paths" / language / kind
                        self.initialize(project, article_type=kind, language=language)
                        metadata = json.loads((project / templates.METADATA_NAME).read_text())
                        self.assertEqual(metadata["schema_version"], 1)
                        self.assertEqual(metadata["template"], "angew")
                        self.assertEqual(metadata["template_id"], "journal/angewandte-chemie-international-edition")
                        self.assertEqual(metadata["article_type"], kind)
                        self.assertEqual(metadata["language"], language)
                        self.assertEqual(metadata["engine"], "xelatex" if language == "bilingual" else "pdflatex")
                        self.assertEqual(templates.template_article_type_for_project(project), kind)
                        self.assertNotIn(str(self.root), json.dumps(metadata))
                        self.assertTrue((project / "prism-wiley-article.cls").is_file())
                        self.assertTrue((project / "prism-angew.bst").is_file())
                        self.assertTrue((project / "wiley-template-NOTICE.md").is_file())
                        self.assertTrue((project / "wiley-template-LICENSE.txt").is_file())
                        self.assertFalse(any((project / other).exists() for other in ARTICLE_TYPES))
                        self.assertFalse((project / "common").exists())
                        self.assertFalse(list(project.glob("*.zip")))
                        for name in ("main.tex", "supplementary.tex", "examples.tex"):
                            self.assertEqual("\\usepackage{prism-cjk}" in (project / name).read_text(),
                                             language == "bilingual", name)
                        source = templates.ASSET_DIR / ("shared/angew-review-supplementary.tex" if "review" in kind
                                                        else "angew-template/common/supplementary.tex")
                        if language == "english":
                            self.assertEqual((project / "supplementary.tex").read_bytes(), source.read_bytes())
                        self.assert_clean(project)
        fetch.assert_not_called()

    def test_default_canonical_id_and_legacy_metadata_remain_read_only(self):
        project = self.root / "default project"
        self.initialize(project, template="journal/angewandte-chemie-international-edition")
        self.assertEqual(templates.template_for_project(project), "angew")
        self.assertEqual(templates.template_article_type_for_project(project), "research")
        path = project / templates.METADATA_NAME
        metadata = json.loads(path.read_text())
        metadata.pop("article_type")
        original = (json.dumps(metadata) + "\n").encode()
        path.write_bytes(original)
        self.assertEqual(templates.template_article_type_for_project(project), "research")
        self.assertEqual(path.read_bytes(), original)
        for value in ("unknown", [], {}, True, 1, None):
            with self.subTest(value=value):
                invalid = dict(metadata, article_type=value)
                original = json.dumps(invalid).encode()
                path.write_bytes(original)
                with self.assertRaisesRegex(SystemExit, "Invalid Prism template metadata"):
                    templates.template_for_project(project)
                self.assertEqual(path.read_bytes(), original)

    def test_cross_journal_types_and_ordinary_build_options_preserve_user_material(self):
        target = self.root / "existing author folder"
        target.mkdir()
        (target / "local.txt").write_bytes(b"synthetic user material")
        before = self.inventory(target)
        for args in (("--init", target, "--force", "--template", "nar", "--article-type", "review"),
                     ("--init", target, "--force", "--template", "angew", "--article-type", "database"),
                     ("--init", target, "--force", "--template", "angew", "--article-type", "web-server"),
                     ("--init", target, "--force", "--template", "bib", "--article-type", "minireview"),
                     (target, "--article-type", "review"),
                     ("--list-templates", "--article-type", "review")):
            with self.subTest(args=args):
                failed = self.cli(*args)
                self.assertNotEqual(failed.returncode, 0)
                self.assertEqual(self.inventory(target), before)
                self.assertEqual(list(target.parent.glob(target.name + ".backup*")), [])

    def test_nar_types_survive_generic_article_asset_selection(self):
        for kind in ("research", "database", "web-server"):
            with self.subTest(kind=kind):
                target = self.root / "NAR" / kind
                self.initialize(target, template="nar", article_type=kind, language="english")
                self.assertEqual(templates.template_article_type_for_project(target), kind)
                self.assertTrue((target / "graphical_abstract.tex").is_file())
                self.assertTrue((target / "prism-nar.bst").is_file())
                self.assertFalse((target / "prism-wiley-article.cls").exists())
                self.assertEqual((target / "main.tex").read_bytes(),
                                 (templates.ASSET_DIR / "nar-template" / kind / "main.tex").read_bytes())

    def test_dependency_preview_is_read_only_and_language_specific(self):
        target = self.root / "preview review"
        self.initialize(target, article_type="review")
        before = self.inventory(target)
        no_tools = self.root / "no TeX"
        no_tools.mkdir()
        env = dict(self.env, PATH=str(no_tools))
        mixed = self.cli(target, "--check-deps", "--article-type", "minireview", env=env)
        self.assertNotEqual(mixed.returncode, 0)
        self.assertIn("xelatex: MISSING", mixed.stdout)
        self.assertIn("prism-wiley-article.cls", mixed.stdout)
        self.assertIn("prism-angew.bst", mixed.stdout)
        self.assertEqual(self.inventory(target), before)
        english = self.cli("--check-deps", "--template", "angew", "--language", "english",
                           "--article-type", "communication", env=env)
        self.assertNotEqual(english.returncode, 0)
        self.assertIn("pdflatex: MISSING", english.stdout)
        self.assertNotIn("Fandol", english.stdout)
        self.assertNotIn("xeCJK", english.stdout)

    def test_force_backup_preserves_the_entire_original_project(self):
        target = self.root / "original project"
        self.initialize(target, article_type="communication", language="english")
        (target / "local.txt").write_bytes(b"synthetic local note")
        before = self.inventory(target)
        with self.assertRaisesRegex(SystemExit, "not empty"):
            self.initialize(target, article_type="review")
        self.assertEqual(self.inventory(target), before)
        self.initialize(target, article_type="review", force=True)
        from support.prism_test_support import saved_backup
        self.assertEqual(self.inventory(saved_backup(target)), before)
        self.assertEqual(templates.template_article_type_for_project(target), "review")

    def test_corrupt_or_missing_resources_do_not_move_targets(self):
        assets = self.root / "copied assets"
        shutil.copytree(templates.ASSET_DIR, assets)
        original_class = assets / "upstream/wiley-overleaf/2019/wiley-article.cls"
        content = original_class.read_bytes()
        original_class.write_bytes(content[:-1] + (b"!" if content[-1:] != b"!" else b"?"))
        target = self.root / "preserved project"
        target.mkdir()
        (target / "local.txt").write_bytes(b"synthetic author content")
        before = self.inventory(target)
        missing_parent = self.root / "uncreated parent" / "paper"
        with mock.patch.object(templates, "ASSET_DIR", assets):
            for path, force in ((target, True), (missing_parent, False)):
                with self.subTest(path=path):
                    with self.assertRaisesRegex(SystemExit, "checksum mismatch"):
                        self.initialize(path, article_type="review", force=force)
                    self.assertEqual(self.inventory(target), before)
                    self.assertFalse(missing_parent.parent.exists())
                    self.assertEqual(list(target.parent.glob(target.name + ".backup*")), [])
            original_class.write_bytes(content)
            (assets / "prism-wiley-numeric.bst").unlink()
            with self.assertRaisesRegex(SystemExit, "missing"):
                self.initialize(target, article_type="review", force=True)
            self.assertEqual(self.inventory(target), before)
            self.assertEqual(list(target.parent.glob(target.name + ".backup*")), [])


if __name__ == "__main__":
    unittest.main()
