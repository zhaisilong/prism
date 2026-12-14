#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT_DIR/scripts/lib${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="$ROOT_DIR/.venv/bin/python3.13"
[[ -x "$PYTHON" ]] || PYTHON=python3.13
exec "$PYTHON" -B -m prism_latex.catalog_cli "$@"
