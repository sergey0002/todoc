#!/usr/bin/env bash
# Bootstrap launcher for `todoc`: provision deps in .venv (once) and run the CLI.
# Works in a clean clone: creates .venv and installs the project + dev deps.
#
# Usage: tools/bootstrap.sh [--setup] <todoc args...>
#   --setup   only provision (create venv, install deps) and print the version.
#
# Env: TODOC_NO_AUTO_SETUP=1 — do not auto-install; fail if deps are missing.
#
# Exit code mirrors the todoc process exit code.
set -euo pipefail

# Resolve the repository root (this script lives in <root>/tools).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV="$ROOT_DIR/.venv"
VENV_PY="$VENV/bin/python"

setup_only=0
if [[ "${1:-}" == "--setup" ]]; then
  setup_only=1
  shift
fi

pick_system_python() {
  if command -v python3 >/dev/null 2>&1; then
    command -v python3
  elif command -v python >/dev/null 2>&1; then
    command -v python
  else
    return 1
  fi
}

provision() {
  local sys_py
  sys_py="$(pick_system_python)" || {
    echo "todoc: no python3 interpreter found" >&2
    exit 127
  }

  if [[ ! -x "$VENV_PY" ]]; then
    # On Ubuntu without python3-venv, ensurepip is unavailable and venv creation
    # reports failure but still leaves a usable interpreter. Tolerate that; pip is
    # handled by the fallback below.
    "$sys_py" -m venv "$VENV" 2>/dev/null || true
  fi
  if [[ ! -x "$VENV_PY" ]]; then
    echo "todoc: could not create a virtualenv at $VENV" >&2
    exit 127
  fi

  local skill_pkg="$ROOT_DIR/packages/skill-manager"
  local project="$ROOT_DIR[dev]"
  if "$VENV_PY" -m pip --version >/dev/null 2>&1; then
    "$VENV_PY" -m pip install -e "$skill_pkg" -e "$project"
  else
    # venv has no pip (ensurepip missing): install with the system pip into it.
    "$sys_py" -m pip --python "$VENV_PY" install -e "$skill_pkg" -e "$project"
  fi
}

py_has_deps() {
  [[ -x "$VENV_PY" ]] && "$VENV_PY" -c 'import click, pathspec, jsonschema, markdown_it' 2>/dev/null
}

if [[ "$setup_only" -eq 1 ]]; then
  provision
  "$VENV_PY" -m todoc --version
  exit 0
fi

if ! py_has_deps; then
  if [[ "${TODOC_NO_AUTO_SETUP:-0}" == "1" ]]; then
    echo "todoc: dependencies missing; run: tools/bootstrap.sh --setup" >&2
    exit 127
  fi
  provision
fi

PYTHON="$VENV_PY"

# Ensure todoc and its skill-manager package are importable from the checkout
# (works with or without install).
export PYTHONPATH="$ROOT_DIR/src:$ROOT_DIR/packages/skill-manager/src${PYTHONPATH:+:$PYTHONPATH}"

exec "$PYTHON" -m todoc "$@"