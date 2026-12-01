"""Phase C of the skill-manager plan: todoc keeps one copy of skill logic — the package."""

import re
from pathlib import Path

import pytest
from skill_manager import SkillError

from todoc.application.skills import to_todoc_error
from todoc.errors import (EXIT_ACCESS, EXIT_CONFLICT, EXIT_INCOMPLETE, EXIT_OPERATION, EXIT_USAGE,
                          EXIT_VALIDATION, AccessError, ConflictError, IncompleteError, TodocError,
                          ValidationError)

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"


def test_single_copy_of_skill_logic():
    offenders = [p for p in SRC.rglob("*.py")
                 if re.search(r'NAME_RE|rglob\("SKILL\.md"\)|copytree', p.read_text(encoding="utf-8"))]
    assert offenders == []
    importers = [p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
                 if "skill_manager" in p.read_text(encoding="utf-8")]
    assert importers == ["application/skills.py"]
    adapter = (SRC / "application" / "skills.py").read_text(encoding="utf-8")
    assert re.findall(r"skill_manager\.\w+", adapter) == []      # public API only (I6)


@pytest.mark.parametrize("kind,exit_code,cls", [
    ("operation", EXIT_OPERATION, TodocError), ("usage", EXIT_USAGE, TodocError),
    ("validation", EXIT_VALIDATION, ValidationError), ("access", EXIT_ACCESS, AccessError),
    ("conflict", EXIT_CONFLICT, ConflictError), ("incomplete", EXIT_INCOMPLETE, IncompleteError),
])
def test_error_mapping_keeps_code(kind, exit_code, cls):
    err = to_todoc_error(SkillError("m", "skills.path_exists", kind))
    assert type(err) is cls
    assert (err.exit_code, err.code, err.message) == (exit_code, "skills.path_exists", "m")
