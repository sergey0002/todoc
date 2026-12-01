"""Import skills: preview first, no overwrite, adopt, lock file, three-way update and check."""

import json
import os
from pathlib import Path

import pytest

from skill_manager.errors import SkillError
from skill_manager.install import apply_install, check_updates, plan_install
from skill_manager.lock import read_lock


def _repo(base: Path) -> Path:
    src = base / "src-repo"
    for name in ("alpha", "beta"):
        d = src / "skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Скил {name}.\n---\n\n# {name}\n",
                                    encoding="utf-8")
    (src / "skills" / "beta" / "references").mkdir()
    (src / "skills" / "beta" / "references" / "notes.md").write_text("notes\n", encoding="utf-8")
    (src / "hooks").mkdir()
    (src / "hooks" / "x.sh").write_text("echo hook\n", encoding="utf-8")
    return src


def _snapshot(*roots: Path) -> list[tuple[str, bytes]]:
    return [(p.as_posix(), p.read_bytes() if p.is_file() else b"")
            for root in roots for p in sorted(root.rglob("*"))]


@pytest.fixture
def env(tmp_path):
    src = _repo(tmp_path)
    vault = tmp_path / "vault"
    section = vault / "imported"
    section.mkdir(parents=True)
    return src, vault, section


def _install(env):
    src, vault, section = env
    plan = plan_install(src, section, vault_root=vault)
    apply_install(plan)
    return plan


def test_preview_does_not_touch_files(env):
    src, vault, section = env
    before = _snapshot(src, vault)
    plan = plan_install(src, section, vault_root=vault)
    assert [i["name"] for i in plan.imported] == ["alpha", "beta"]
    assert _snapshot(src, vault) == before


def test_apply_copies_skills_without_package_wrapping_and_writes_lock(env):
    src, vault, section = env
    plan = _install(env)
    assert sorted(p.relative_to(section).as_posix() for p in section.rglob("*") if p.is_file()) == [
        "alpha/SKILL.md", "beta/SKILL.md", "beta/references/notes.md"]
    assert not (vault / "hooks").exists()
    lock = read_lock(vault)
    assert sorted(lock) == ["imported/alpha", "imported/beta"]
    assert lock["imported/beta"].source == {"kind": "local", "uri": str(src.resolve()), "subpath": "skills/beta"}
    assert sorted(lock["imported/beta"].files) == ["SKILL.md", "references/notes.md"]
    assert [m["path"] for m in plan.manifest] == ["imported/alpha", "imported/beta"]
    with pytest.raises(SkillError) as err:
        plan_install(src, section, vault_root=vault)
    assert err.value.code == "skills.path_exists" and err.value.exit_code == 5


def test_update_modifies_only_changed_upstream_file(env):
    src, vault, section = env
    _install(env)
    (src / "skills/beta/SKILL.md").write_text("---\nname: beta\ndescription: Новое.\n---\n", encoding="utf-8")
    plan = plan_install(src, section, vault_root=vault, update=True)
    assert {name: [(op.op, op.path) for op in ops] for name, ops in plan.updates.items()} == {
        "beta": [("modify", "SKILL.md")]}
    alpha_before = (section / "alpha/SKILL.md").read_bytes()
    apply_install(plan)
    assert "Новое" in (section / "beta/SKILL.md").read_text(encoding="utf-8")
    assert (section / "alpha/SKILL.md").read_bytes() == alpha_before
    assert plan_install(src, section, vault_root=vault, update=True).updates == {}


def test_local_edit_is_kept(env):
    src, vault, section = env
    _install(env)
    (section / "alpha/SKILL.md").write_text("---\nname: alpha\ndescription: Моя правка.\n---\n", encoding="utf-8")
    plan = plan_install(src, section, vault_root=vault, update=True)
    assert plan.updates == {}
    assert {"name": "alpha", "path": "imported/alpha", "reason": "local_edit", "file": "SKILL.md"} in plan.skipped
    apply_install(plan)
    assert "Моя правка" in (section / "alpha/SKILL.md").read_text(encoding="utf-8")


def test_conflict_blocks_apply(env):
    src, vault, section = env
    _install(env)
    (section / "alpha/SKILL.md").write_text("local\n", encoding="utf-8")
    (src / "skills/alpha/SKILL.md").write_text("upstream\n", encoding="utf-8")
    plan = plan_install(src, section, vault_root=vault, update=True)
    assert plan.conflicts == {"alpha": ["SKILL.md"]}
    before = _snapshot(vault)
    with pytest.raises(SkillError) as err:
        apply_install(plan)
    assert err.value.code == "skills.update_conflict" and err.value.exit_code == 5
    assert _snapshot(vault) == before


def test_extra_file_stays_without_prune(env):
    src, vault, section = env
    _install(env)
    (src / "skills/beta/references/notes.md").unlink()
    plan = plan_install(src, section, vault_root=vault, update=True)
    assert plan.updates == {}
    assert {"name": "beta", "path": "imported/beta", "reason": "extra_file",
            "file": "references/notes.md"} in plan.skipped
    apply_install(plan)
    assert (section / "beta/references/notes.md").is_file()
    pruned = plan_install(src, section, vault_root=vault, update=True, prune=True)
    assert [(op.op, op.path) for op in pruned.updates["beta"]] == [("delete", "references/notes.md")]
    apply_install(pruned)
    assert not (section / "beta/references/notes.md").exists()
    assert sorted(read_lock(vault)["imported/beta"].files) == ["SKILL.md"]


def test_target_changed_between_plan_and_apply(env):
    src, vault, section = env
    _install(env)
    (src / "skills/beta/SKILL.md").write_text("upstream v2\n", encoding="utf-8")
    plan = plan_install(src, section, vault_root=vault, update=True)
    (section / "beta/SKILL.md").write_text("raced\n", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        apply_install(plan)
    assert err.value.code == "write.hash_mismatch" and err.value.exit_code == 5
    assert (section / "beta/SKILL.md").read_text(encoding="utf-8") == "raced\n"


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_symlink_in_source_is_refused(env):
    src, vault, section = env
    (src / "skills/alpha/link.md").symlink_to(src / "hooks/x.sh")
    with pytest.raises(SkillError) as err:
        plan_install(src, section, vault_root=vault)
    assert err.value.code == "access.outside_data_root" and err.value.exit_code == 4


def test_check_updates_reports_without_writing(env, tmp_path):
    src, vault, section = env
    _install(env)
    (src / "skills/beta/SKILL.md").write_text("upstream v2\n", encoding="utf-8")
    (section / "alpha/SKILL.md").write_text("local edit\n", encoding="utf-8")
    before = _snapshot(src, vault)
    report = {row["skill"]: row for row in check_updates(vault)}
    assert report["beta"]["status"] == "update_available" and report["beta"]["files"] == ["SKILL.md"]
    assert report["alpha"]["status"] == "local_edit" and report["alpha"]["files"] == ["SKILL.md"]
    assert _snapshot(src, vault) == before
    moved = tmp_path / "moved"
    src.rename(moved)
    assert {row["status"] for row in check_updates(vault)} == {"source_missing"}
    assert json.loads((vault / ".skill-manager/lock.json").read_text(encoding="utf-8"))["schema_version"] == 1
