#!/usr/bin/env bash
# Bootstrap launcher for `todoc`: locate a Python with the project's deps and
# run the CLI in one command, without manual environment setup.
#
# Usage: tools/bootstrap.sh <todoc args...>
#
# Exit code mirrors the todoc process exit code.
set -euo pipefail

# Resolve the repository root (this script lives in <root>/tools).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Pick a Python interpreter: prefer the project virtualenv, fall back to python3.
PYTHON=""
if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON="$ROOT_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "todoc: no python3 interpreter found" >&2
  exit 127
fi

# Ensure the package is importable from src/ (works with or without install).
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

exec "$PYTHON" -m todoc "$@"
