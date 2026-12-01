"""Invariants I2-I4 of the extraction contract: the package never reaches outside its directory."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # package root
OUTSIDE = re.compile(r"\bimport todoc\b|\bfrom todoc\b|src/todoc|\.\./\.\./|\b(demo|docs|tools)/")
# Package-internal paths that look like outside ones. Every entry needs a reason:
ALLOWED = (
    "tools/check_isolated.py",  # the package's own isolation check (I1, I4)
)


def _text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    for allowed in ALLOWED:
        text = text.replace(allowed, "")
    return text


def test_package_does_not_reach_outside():
    files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".py", ".toml", ".md", ".json", ".yml"}
             and ".venv" not in p.parts and p.name != "test_boundary.py"]
    offenders = [p.relative_to(ROOT).as_posix() for p in files if OUTSIDE.search(_text(p))]
    assert offenders == []
