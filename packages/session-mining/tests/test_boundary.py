"""Extraction contract: the package never reaches outside its directory and never imports the host."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTSIDE = re.compile(r"\bimport todoc\b|\bfrom todoc\b|src/todoc|\.\./|\b(demo|docs|tools)/|packages/")
# Package-internal paths that look like outside ones; each needs a reason.
ALLOWED = (
    "tools/check_isolated.py",  # the package's own isolation check
    "tools/mock_llm.py",  # scripted model for field runs
    "tools/mock_llm_script.json",
    "tools/kilo-mock.json",
)


def _text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    for allowed in ALLOWED:
        text = text.replace(allowed, "")
    return text


def test_package_does_not_reach_outside() -> None:
    files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".py", ".toml", ".md", ".json", ".sql"}
             and ".venv" not in p.parts and p.name != "test_boundary.py"]
    offenders = [p.relative_to(ROOT).as_posix() for p in files if OUTSIDE.search(_text(p))]
    assert offenders == []
