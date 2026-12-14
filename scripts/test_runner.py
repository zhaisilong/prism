#!/usr/bin/env python3.13
"""Run the full regression suite or a compiler-independent maintenance subset."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def load_suite(*, quick: bool) -> unittest.TestSuite:
    """Load the selected suite without changing the behavior of unittest discovery."""
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    loader = unittest.TestLoader()
    if quick:
        from support.quick_suite import QUICK_MODULES

        return loader.loadTestsFromNames(QUICK_MODULES)
    return loader.discover(str(TESTS))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="Run compiler-independent checks")
    mode.add_argument("--full", action="store_true", help="Run all tests (default)")
    args = parser.parse_args(argv)
    start = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2).run(load_suite(quick=args.quick))
    label = "quick" if args.quick else "full"
    print(f"Prism test mode: {label}; {time.monotonic() - start:.1f}s", file=sys.stderr)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
