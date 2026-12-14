#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$SCRIPT_DIR/../.venv/bin/python3.13"
[[ -x "$PYTHON" ]] || PYTHON=python3.13
exec "$PYTHON" -B "$SCRIPT_DIR/test_runner.py" "$@"
