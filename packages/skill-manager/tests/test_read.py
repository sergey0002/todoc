"""Verified bounded read of one skill (progressive disclosure)."""

import hashlib
import json
from pathlib import Path

import pytest

from skill_manager import fsio
from skill_manager.errors import SkillError
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.read import read_skill, resolve_skill
from skill_manager.scan import scan_vault

BODY = "".join(f"line {i}\n" for i in range(1, 11))


def _skill(root: Path, rel: str, name: str, desc: str = "Описание скила", body: str = BODY) -> Path:
    folder = root / rel
    folder.mkdir(parents=True)
    md = folder / "SKILL.md"
    md.write_text(f"---\nname: {name}\ndescription: {desc}\n---\n{body}", encoding="utf-8")
    return md


def _resolve(vault: Path, scope: str):
    skills, findings = scan_vault(vault)
    return resolve_skill(skills, findings, scope)


def test_budget_truncates(tmp_path):
    _skill(tmp_path, "coding/deploy", "deploy")
    got = read_skill(tmp_path, _resolve(tmp_path, "coding/deploy"), budget=20)
    assert got.truncated is True and len(got.content) == 20
    assert got.source_len > 20 and got.hash == file_hash(tmp_path / "coding/deploy/SKILL.md")


def test_line_range_returns_lines(tmp_path):
    _skill(tmp_path, "coding/deploy", "deploy")
    got = read_skill(tmp_path, _resolve(tmp_path, "coding/deploy"), line_range=(1, 3))
    assert got.content.splitlines() == ["---", "name: deploy", "description: Описание скила"]
    assert got.truncated is False


def test_change_between_hash_and_read(tmp_path, monkeypatch):
    _skill(tmp_path, "coding/deploy", "deploy")
    skill = _resolve(tmp_path, "coding/deploy")

    def changed(root, rel, expected):
        raise SkillError(f"Source changed while reading: {rel}", "read.changed", "incomplete")

    monkeypatch.setattr(fsio, "read_verified", changed)
    with pytest.raises(SkillError) as err:
        read_skill(tmp_path, skill)
    assert err.value.code == "read.changed" and err.value.exit_code == 6


def test_muted_skill_found_by_path_without_mark(tmp_path):
    _skill(tmp_path, "!legacy", "legacy")
    skill = _resolve(tmp_path, "legacy")
    assert skill.path == "!legacy" and skill.muted
    assert read_skill(tmp_path, skill).name == "legacy"


def test_nested_mute_mark_is_optional_on_every_segment(tmp_path):
    """``coding/legacy`` finds ``coding/!legacy`` and ``!old/one``; an exact path wins over a muted one."""
    _skill(tmp_path, "coding/!legacy", "legacy")
    _skill(tmp_path, "!old/one", "one")
    assert _resolve(tmp_path, "coding/!legacy/SKILL.md").path == "coding/!legacy"
    assert _resolve(tmp_path, "coding/legacy").path == "coding/!legacy"
    assert _resolve(tmp_path, "old/one/SKILL.md").path == "!old/one"
    _skill(tmp_path, "coding/legacy", "legacy")
    assert _resolve(tmp_path, "coding/legacy").path == "coding/legacy"
    with pytest.raises(SkillError) as err:
        _resolve(tmp_path, "coding/ghost")
    assert err.value.code == "skills.not_found" and err.value.exit_code == 1


def test_canonical_hash_formula():
    assert canonical_hash([1, "a"]) == hashlib.sha256(json.dumps([1, "a"], sort_keys=True).encode()).hexdigest()


def test_scanner_finding_becomes_the_error(tmp_path):
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "SKILL.md").write_text("# no front matter\n", encoding="utf-8")
    (tmp_path / "SKILL.md").write_text("# root skill without front matter\n", encoding="utf-8")
    for scope in ("broken", "."):
        with pytest.raises(SkillError) as err:
            _resolve(tmp_path, scope)
        assert err.value.code == "skills.missing_front_matter" and err.value.kind == "incomplete"


def test_metadata_changed_and_custom_parser(tmp_path):
    _skill(tmp_path, "deploy", "deploy")
    skill = _resolve(tmp_path, "deploy")
    with pytest.raises(SkillError) as err:
        read_skill(tmp_path, skill, parse_front_matter=lambda _t: {"name": "deploy", "description": "other"})
    assert err.value.code == "read.changed"
    same = read_skill(tmp_path, skill, parse_front_matter=lambda _t: {"name": "deploy", "description": "Описание скила"})
    assert same.truncated is False and same.content.endswith("line 10\n")


@pytest.mark.parametrize(("line_range", "message"), [
    ("x", "expected N or N-M)"), ("0", "N >= 1"), ("3-2", "M >= N"), ("99", "starts after the file end (14 lines)"),
    ((99, 99), "'99' starts after"), ((20, 30), "'20-30' starts after"),
])
def test_line_range_errors(tmp_path, line_range, message):
    _skill(tmp_path, "deploy", "deploy")
    with pytest.raises(SkillError) as err:
        read_skill(tmp_path, _resolve(tmp_path, "deploy"), line_range=line_range)
    assert err.value.code == "usage.invalid_line_range" and err.value.exit_code == 3
    assert message in err.value.message


def test_line_range_string_and_open_end(tmp_path):
    _skill(tmp_path, "deploy", "deploy")
    skill = _resolve(tmp_path, "deploy")
    assert read_skill(tmp_path, skill, line_range="5").content == "line 1\n"
    assert read_skill(tmp_path, skill, line_range="13-").content == "line 9\n"
    assert read_skill(tmp_path, skill, line_range="13-99").content == "line 9\nline 10\n"


def test_source_outside_vault_and_unreadable(tmp_path):
    outside = _skill(tmp_path / "outside", "x", "x")
    vault = tmp_path / "vault"
    (vault / "x").mkdir(parents=True)
    (vault / "x" / "SKILL.md").symlink_to(outside)
    skill = _resolve(tmp_path / "outside", "x")
    with pytest.raises(SkillError) as err:
        read_skill(vault, skill)
    assert err.value.code == "access.outside_data_root" and err.value.exit_code == 4
    (vault / "x" / "SKILL.md").unlink()
    with pytest.raises(SkillError) as err:
        read_skill(vault, skill)
    assert err.value.code == "file.unreadable"


def test_read_verified_and_atomic_write(tmp_path):
    target = tmp_path / "a" / "file.txt"
    fsio.atomic_write(target, b"one\r\ntwo\rthree\n")
    digest = file_hash(target)
    assert fsio.read_verified(tmp_path, "a/file.txt", digest) == "one\ntwo\nthree\n"
    with pytest.raises(SkillError) as err:
        fsio.read_verified(tmp_path, "a/file.txt", "sha256:0")
    assert err.value.code == "read.changed"
    with pytest.raises(SkillError) as err:
        fsio.read_verified(tmp_path / "a" / "missing-root", "../file.txt", digest)
    assert err.value.code == "read.changed" and "left" in err.value.message
    (tmp_path / "bad.txt").write_bytes(b"\xff\xfe")
    with pytest.raises(SkillError) as err:
        fsio.read_verified(tmp_path, "bad.txt", file_hash(tmp_path / "bad.txt"))
    assert err.value.code == "file.unreadable"
    fsio.atomic_write(target, b"replaced")
    assert target.read_bytes() == b"replaced"
    with pytest.raises(FileExistsError):
        fsio.atomic_write(target, b"again", exclusive=True)
    fsio.atomic_write(tmp_path / "new.txt", b"fresh", exclusive=True)
    assert (tmp_path / "new.txt").read_bytes() == b"fresh"
    assert sorted(p.name for p in tmp_path.rglob("*.tmp.*")) == []


def test_atomic_write_cleanup_tolerates_missing_temp(tmp_path, monkeypatch):
    def boom(_src, _dst):
        raise OSError("replace failed")

    real_unlink = fsio.os.unlink
    monkeypatch.setattr(fsio.os, "replace", boom)
    with pytest.raises(OSError, match="replace failed"):
        fsio.atomic_write(tmp_path / "x.txt", b"data")
    assert list(tmp_path.iterdir()) == []

    def unlink_twice(name):
        real_unlink(name)
        raise OSError("already gone")

    monkeypatch.setattr(fsio.os, "unlink", unlink_twice)
    with pytest.raises(OSError, match="replace failed"):
        fsio.atomic_write(tmp_path / "y.txt", b"data")
    assert list(tmp_path.iterdir()) == []
