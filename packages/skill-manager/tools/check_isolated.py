#!/usr/bin/env python3
"""Check that the package works outside its host repository (invariants I1 and I4).

Copies the package directory into a fresh temporary directory, creates a
virtual environment there, installs the package with its ``dev`` extra, runs
the test suite and verifies that the host application is not importable.
Standard library only. Exit code 0 means the package is extractable.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SKIP = shutil.ignore_patterns(".venv", "build", "dist", "*.egg-info", "__pycache__",
                              ".pytest_cache", ".mypy_cache", ".coverage")
HOST_MODULE = "todoc"  # the host application must not be importable in the copy


def _run(cmd: list[str], cwd: Path) -> None:
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="skill-manager-isolated-") as tmp:
        copy = Path(tmp) / "skill-manager"
        shutil.copytree(PACKAGE_ROOT, copy, ignore=SKIP)
        python = copy / ".venv" / "bin" / "python"
        try:
            _run([sys.executable, "-m", "venv", ".venv"], copy)
            _run([str(python), "-m", "pip", "install", "-q", "-e", ".[dev]"], copy)
            _run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider"], copy)
            probe = f"import importlib.util, sys; sys.exit(importlib.util.find_spec({HOST_MODULE!r}) is not None)"
            _run([str(python), "-c", probe], copy)
        except subprocess.CalledProcessError as exc:
            print(f"isolation check failed: {exc}", file=sys.stderr)
            return 1
    print("isolation check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
