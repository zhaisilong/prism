"""Shared implementation for Prism project-local LaTeX workflows."""

import sys

if sys.version_info[:2] != (3, 13):
    raise SystemExit("Prism requires Python 3.13.x.")
