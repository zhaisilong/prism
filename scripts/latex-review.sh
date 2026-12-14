#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$ROOT_DIR/.venv/bin/python3.13"
[[ -x "$PYTHON" ]] || PYTHON=python3.13
exec "$PYTHON" -B "$ROOT_DIR/scripts/lib/prism_run.py" review "$@"
