#!/usr/bin/env python3
"""Run the full regression suite or a compiler-independent maintenance subset."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
FAST_MODULES = (
    "test_catalog", "test_catalog_core", "test_template_docs", "test_template_details",
    "test_templates", "test_templates_compatibility", "test_refactor_compatibility", "test_public_export",
    "test_renderers", "test_runtime", "test_build_scripts", "test_skill_install",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="Run compiler-independent checks")
    mode.add_argument("--full", action="store_true", help="Run all tests (default)")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(TESTS))
    start = time.monotonic()
    if args.quick:
        suite = unittest.defaultTestLoader.loadTestsFromNames(FAST_MODULES)
    else:
        suite = unittest.defaultTestLoader.discover(str(TESTS))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(f"Prism test mode: {'quick' if args.quick else 'full'}; {time.monotonic() - start:.1f}s", file=sys.stderr)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
