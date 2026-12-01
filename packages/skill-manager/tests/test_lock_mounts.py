"""The lock keeps the ``skills`` and ``mounts`` sections independent."""

import json

import pytest

from skill_manager.errors import SkillError
from skill_manager.lock import LockEntry, lock_path, read_lock, read_mounts, write_lock, write_mounts


def test_sections_survive_each_other(tmp_path):
    entry = LockEntry("a", {"kind": "local", "uri": "/src", "subpath": "a"}, {"SKILL.md": "sha256:1"})
    write_mounts(tmp_path, {"claude": {"dir": ".claude/skills", "skills": {}}})
    write_lock(tmp_path, {"a": entry})
    assert read_mounts(tmp_path) == {"claude": {"dir": ".claude/skills", "skills": {}}}
    write_mounts(tmp_path, {})
    assert read_lock(tmp_path) == {"a": entry} and read_mounts(tmp_path) == {}
    assert "mounts" not in json.loads(lock_path(tmp_path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("text", ["{", "[]", json.dumps({"schema_version": 1, "skills": {}, "mounts": []})])
def test_invalid_lock_for_mounts(tmp_path, text):
    lock_path(tmp_path).parent.mkdir(parents=True)
    lock_path(tmp_path).write_text(text, encoding="utf-8")
    with pytest.raises(SkillError) as err:
        read_mounts(tmp_path)
    assert err.value.code == "skills.lock_invalid"


@pytest.mark.parametrize("text", ["{", "[]"])
def test_writers_refuse_a_broken_lock(tmp_path, text):
    lock_path(tmp_path).parent.mkdir(parents=True)
    lock_path(tmp_path).write_text(text, encoding="utf-8")
    with pytest.raises(SkillError):
        write_mounts(tmp_path, {})
