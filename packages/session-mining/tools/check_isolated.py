#!/usr/bin/env python3
"""Check that the package works outside its host repository.

Copies this package — and its only non-PyPI dependency ``skill-manager``, a sibling folder or
``--skill-manager PATH`` — into a fresh temporary directory, creates a virtual environment,
installs both, runs the test suite with 100 % branch coverage and verifies that the host
application (``todoc``) is not importable. Standard library only. Exit code 0 = extractable.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SKIP = shutil.ignore_patterns(".venv", "build", "dist", "*.egg-info", "__pycache__",
                              ".pytest_cache", ".mypy_cache", ".coverage", "session-mining-out")
HOST_MODULE = "todoc"


def _run(cmd: list[str], cwd: Path) -> None:
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-manager", type=Path, default=PACKAGE_ROOT.parent / "skill-manager",
                        help="Source folder of the skill-manager package.")
    args = parser.parse_args(argv)
    if not (args.skill_manager / "pyproject.toml").is_file():
        print(f"skill-manager sources not found at {args.skill_manager}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="session-mining-isolated-") as tmp:
        root = Path(tmp)
        copy = root / "session-mining"
        shutil.copytree(PACKAGE_ROOT, copy, ignore=SKIP)
        shutil.copytree(args.skill_manager, root / "skill-manager", ignore=SKIP)
        python = root / ".venv" / "bin" / "python"
        try:
            _run([sys.executable, "-m", "venv", ".venv"], root)
            _run([str(python), "-m", "pip", "install", "-q", "./skill-manager", "-e", "./session-mining[dev]"], root)
            _run([str(python), "-m", "coverage", "run", "-m", "pytest", "-q", "-p", "no:cacheprovider"], copy)
            _run([str(python), "-m", "coverage", "report", "--fail-under=100"], copy)
            _run([str(python), "-m", "mypy", "--strict", "src"], copy)
            probe = f"import importlib.util, sys; sys.exit(importlib.util.find_spec({HOST_MODULE!r}) is not None)"
            _run([str(python), "-c", probe], copy)
        except subprocess.CalledProcessError as exc:
            print(f"isolation check failed: {exc}", file=sys.stderr)
            return 1
    print("isolation check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
