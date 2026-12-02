"""Observable contracts for full and compiler-independent test selection."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prism_test_runner", ROOT / "scripts/test_runner.py")
test_runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(test_runner)
from support.quick_suite import FULL_ONLY_MODULES, QUICK_MODULES


def test_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from test_ids(item)
        else:
            yield item.id()


class TestSelectionTests(unittest.TestCase):
    def test_quick_selection_is_unique_and_included_in_full_discovery(self):
        self.assertEqual(len(QUICK_MODULES), len(set(QUICK_MODULES)))
        quick = list(test_ids(test_runner.load_suite(quick=True)))
        full = list(test_ids(test_runner.load_suite(quick=False)))
        self.assertTrue(quick)
        self.assertEqual(len(quick), len(set(quick)))
        self.assertTrue(set(quick).issubset(full), sorted(set(quick) - set(full)))
        self.assertTrue(any("test_public_export_safety" in name for name in quick))
        self.assertTrue(any("test_public_export" in name for name in quick))

    def test_every_test_module_has_an_explicit_suite_classification(self):
        quick, full_only = set(QUICK_MODULES), set(FULL_ONLY_MODULES)
        self.assertFalse(quick & full_only)
        self.assertEqual(len(full_only), len(FULL_ONLY_MODULES))
        discovered = {".".join(path.relative_to(ROOT / "tests").with_suffix("").parts)
                      for path in (ROOT / "tests").rglob("test_*.py")}
        self.assertEqual(quick | full_only, discovered)

    def test_loader_failures_are_not_silently_accepted(self):
        self.assertFalse(any("_FailedTest" in name for name in test_ids(test_runner.load_suite(quick=True))))
