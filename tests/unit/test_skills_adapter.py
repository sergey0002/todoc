"""Phase C of the skill-manager plan: todoc keeps one copy of skill logic — the package."""

import json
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


def test_profile_disabled_skill_dirs_global_only_and_broken_warning(tmp_path):
    from todoc.application.skills import profile_disabled_skill_dirs

    for rel, name in (("a/one", "one"), ("b/two", "two"), ("!muted/three", "three")):
        folder = tmp_path / "skills" / rel
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Описание {name}.\n---\n\n# {name}\n", encoding="utf-8")
    profile = tmp_path / "skills/.skill-manager/profile.json"
    profile.parent.mkdir(parents=True)
    profile.write_text('{"schema_version": 1, "disabled": ['
                       '{"kind": "skill", "name": "one"},'
                       '{"kind": "skill", "name": "two", "role": "dev"},'
                       '{"kind": "skill", "name": "two", "target": "kilo"},'
                       '{"kind": "rule", "name": "three"}]}', encoding="utf-8")
    paths, warnings = profile_disabled_skill_dirs(tmp_path, ["skills"])
    assert paths == {"skills/a/one"} and warnings == []
    # preloaded pairs avoid the extra scan and keep DATA_ROOT-relative paths per vault
    paths, warnings = profile_disabled_skill_dirs(
        tmp_path, ["projects/core/harness/skills"],
        skills_by_vault={"projects/core/harness/skills": [("one", "projects/core/harness/skills/a/one")]})
    assert paths == set() and warnings == []
    profile.write_text(json.dumps({"schema_version": 1, "disabled": [
        {"kind": "skill", "name": "two", "role": "dev"}]}), encoding="utf-8")
    assert profile_disabled_skill_dirs(tmp_path, ["skills"]) == (set(), [])
    profile.write_text("{broken", encoding="utf-8")
    paths, warnings = profile_disabled_skill_dirs(tmp_path, ["skills", "missing-vault"])
    assert paths == set()
    assert [(w["code"], w["severity"], w["path"]) for w in warnings] == [
        ("skills.profile_invalid", "warning", "skills/.skill-manager/profile.json")]
    # root vault (".") keeps paths without prefix; preloaded project pairs honour the per-vault profile
    root_profile = tmp_path / ".skill-manager/profile.json"
    root_profile.parent.mkdir()
    root_profile.write_text('{"schema_version": 1, "disabled": [{"kind": "skill", "name": "root-skill"}]}',
                            encoding="utf-8")
    paths, warnings = profile_disabled_skill_dirs(
        tmp_path, ["."], skills_by_vault={".": [("root-skill", "root-skill"), ("other", "other")]})
    assert paths == {"root-skill"} and warnings == []
    root_profile.write_text("{broken", encoding="utf-8")
    paths, warnings = profile_disabled_skill_dirs(tmp_path, ["."])
    assert paths == set()
    assert [(w["code"], w["path"]) for w in warnings] == [
        ("skills.profile_invalid", ".skill-manager/profile.json")]
    app_vault = tmp_path / "projects/app/harness/skills"
    (app_vault / "group/visible").mkdir(parents=True)
    (app_vault / "group/visible/SKILL.md").write_text(
        "---\nname: visible\ndescription: Описание visible.\n---\n", encoding="utf-8")
    app_profile = app_vault / ".skill-manager/profile.json"
    app_profile.parent.mkdir(parents=True)
    app_profile.write_text('{"schema_version": 1, "disabled": [{"kind": "skill", "name": "visible"}]}',
                           encoding="utf-8")
    paths, warnings = profile_disabled_skill_dirs(
        tmp_path, ["projects/app/harness/skills"],
        skills_by_vault={"projects/app/harness/skills": [
            ("visible", "projects/app/harness/skills/group/visible"), ("other", "projects/app/harness/skills/other")]})
    assert paths == {"projects/app/harness/skills/group/visible"} and warnings == []
