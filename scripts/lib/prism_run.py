#!/usr/bin/env python3.13
"""Shared launcher for the root wrappers: prism_run.py {note|review|paper} [ARGS...]."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

MODULES = {"note": "notes", "review": "reviewer", "paper": "paper"}


def main() -> int:
    if sys.argv[1:2] == ["prism"]:
        from prism_latex.cli import main as prism
        sys.argv[0] = "prism"
        return prism(sys.argv[2:])
    if len(sys.argv) < 2 or sys.argv[1] not in MODULES:
        raise SystemExit("usage: prism_run.py {note|review|paper} [ARGS...]")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.argv[0] = f"latex-{sys.argv[1]}.sh"  # nicer prog name in --help and errors
    module = importlib.import_module(f"prism_latex.{MODULES[sys.argv[1]]}")
    return module.main(sys.argv[2:]) or 0


if __name__ == "__main__":
    sys.exit(main())
