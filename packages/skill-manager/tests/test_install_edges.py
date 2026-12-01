"""Edge cases of install, adopt, lock and check."""

import json
import os
from pathlib import Path

import pytest

from skill_manager.errors import SkillError
from skill_manager.install import FileOp, apply_install, check_updates, plan_install
from skill_manager.lock import LockEntry, lock_path, read_lock, write_lock


def _skill(root: Path, rel: str, name: str, desc: str = "Описание.") -> Path:
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n", encoding="utf-8")
    return folder


def _code(call) -> str:
    with pytest.raises(SkillError) as err:
        call()
    return err.value.code


def test_source_errors(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    assert _code(lambda: plan_install(tmp_path / "absent", vault)) == "skills.not_found"
    (tmp_path / "empty").mkdir()
    assert _code(lambda: plan_install(tmp_path / "empty", vault)) == "skills.not_found"
    _skill(tmp_path / "src", "one", "one")
    with pytest.raises(SkillError, match="фильтр --skill two"):
        plan_install(tmp_path / "src", vault, skill="two")


def test_single_skill_source_filter_and_default_vault(tmp_path):
    single = _skill(tmp_path, "single", "single")
    vault = tmp_path / "vault"
    vault.mkdir()
    plan = plan_install(single, vault)
    assert plan.vault_root == vault and plan.imported == [{"name": "single", "path": "single"}]
    assert plan.lock_entries["single"].source["subpath"] == "."
    _skill(tmp_path / "multi", "a/!muted", "muted")
    _skill(tmp_path / "multi", "b/other", "other")
    plan = plan_install(tmp_path / "multi", vault, skill="muted")
    assert plan.imported == [{"name": "muted", "path": "!muted"}]
    apply_install(plan, record_lock=False)
    assert (vault / "!muted" / "SKILL.md").is_file() and not lock_path(vault).exists()


@pytest.mark.skipif(os.name == "nt", reason="FIFOs and symlinks are POSIX only")
def test_unsupported_source_and_symlinked_target(tmp_path):
    src = _skill(tmp_path, "src/fifo", "fifo")
    os.mkfifo(src / "pipe")
    vault = tmp_path / "vault"
    vault.mkdir()
    assert _code(lambda: plan_install(tmp_path / "src", vault)) == "skills.unsupported_source"
    (src / "pipe").unlink()
    (vault / "fifo").symlink_to(tmp_path, target_is_directory=True)
    assert _code(lambda: plan_install(tmp_path / "src", vault)) == "access.outside_data_root"


def test_adopt_records_current_state(tmp_path):
    vault = tmp_path / "vault"
    section = vault / "sec"
    _skill(section, "mine", "mine")
    src = _skill(tmp_path / "src", "pkg/mine", "mine").parents[1]
    plan = plan_install(src, section, vault_root=vault, adopt=True)
    assert plan.adopted == ["mine"] and plan.targets == []
    apply_install(plan)
    entry = read_lock(vault)["sec/mine"]
    assert entry.source["subpath"] == "pkg/mine" and list(entry.files) == ["SKILL.md"]
    # adopt by filter when the source does not have the skill: the vault copy is adopted
    fallback = plan_install(tmp_path / "src", section, vault_root=vault, adopt=True, skill="mine")
    assert fallback.adopted == ["mine"]
    assert _code(lambda: plan_install(tmp_path / "src", section, vault_root=vault, adopt=True,
                                      skill="ghost")) == "skills.not_found"
    assert _code(lambda: plan_install(_skill(tmp_path / "s2", "absent", "absent"), section, vault_root=vault,
                                      adopt=True)) == "skills.not_found"
    assert _code(lambda: plan_install(tmp_path / "src", section, vault_root=vault, adopt=True, skill="..")) \
        == "access.outside_data_root"


def test_update_edges(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    _skill(src, "b", "b")
    vault = tmp_path / "vault"
    _skill(vault, "manual", "manual")                                     # no lock entry, no source
    apply_install(plan_install(src, vault, skill="a"))
    _skill(src, "manual", "manual", "upstream")
    (vault / "b").mkdir()                                                 # empty dir: treated as new install
    (src / "a" / "new.md").write_text("new\n", encoding="utf-8")         # add
    (vault / "a" / "both.md").write_text("same\n", encoding="utf-8")     # converged addition
    (src / "a" / "both.md").write_text("same\n", encoding="utf-8")
    plan = plan_install(src, vault, update=True)
    assert [(op.op, op.path) for op in plan.updates["a"]] == [("add", "new.md")]
    assert {"name": "manual", "path": "manual", "reason": "no_lock_entry"} in plan.skipped
    assert plan.imported == [{"name": "b", "path": "b"}]
    assert plan.lock_entries["a"].files.keys() == {"SKILL.md", "both.md", "new.md"}
    with pytest.raises(SkillError) as err:
        apply_install(plan)
    assert err.value.code == "skills.path_exists"                        # copytree into the existing dir
    (vault / "b").rmdir()
    plan = plan_install(src, vault, update=True)
    apply_install(plan)
    assert (vault / "a" / "new.md").is_file() and (vault / "b" / "SKILL.md").is_file()
    again = plan_install(src, vault, update=True)
    assert again.updates == {} and again.update_dirs == {} and again.lock_entries == {}


def test_converged_deletion_and_lock_refresh(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    (src / "a" / "gone.md").write_text("x\n", encoding="utf-8")
    vault = tmp_path / "vault"
    apply_install(plan_install(src, vault))
    (src / "a" / "gone.md").unlink()
    (vault / "a" / "gone.md").unlink()
    plan = plan_install(src, vault, update=True)
    assert plan.updates == {} and plan.lock_entries["a"].files.keys() == {"SKILL.md"}


def test_force_conflicts_and_source_race(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    (src / "a" / "x.md").write_text("v1\n", encoding="utf-8")
    vault = tmp_path / "vault"
    apply_install(plan_install(src, vault))
    (src / "a" / "SKILL.md").write_text("---\nname: a\ndescription: up\n---\n", encoding="utf-8")
    (vault / "a" / "SKILL.md").write_text("---\nname: a\ndescription: local\n---\n", encoding="utf-8")
    (src / "a" / "x.md").write_text("v2\n", encoding="utf-8")
    plan = plan_install(src, vault, update=True)
    assert plan.conflicts == {"a": ["SKILL.md"]}
    apply_install(plan, force_conflicts=True)
    assert (vault / "a" / "x.md").read_text(encoding="utf-8") == "v2\n"
    assert "local" in (vault / "a" / "SKILL.md").read_text(encoding="utf-8")
    assert {r["status"] for r in check_updates(vault)} == {"conflict"}
    (src / "a" / "x.md").write_text("v3\n", encoding="utf-8")
    raced = plan_install(src, vault, update=True)
    (src / "a" / "x.md").write_text("v4\n", encoding="utf-8")
    with pytest.raises(SkillError, match="Source changed"):
        apply_install(raced, force_conflicts=True)


def test_findings_only_for_installed_skills(tmp_path):
    src = tmp_path / "src"
    _skill(src, "bad", "Bad_Name")
    vault = tmp_path / "vault"
    _skill(vault, "old", "Old_Name")
    diags = apply_install(plan_install(src, vault))
    assert {(d["path"], d["code"]) for d in diags} == {("bad/SKILL.md", "skills.bad_name"),
                                                        ("bad/SKILL.md", "skills.name_mismatch")}


def test_check_updates_up_to_date_and_overrides(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    vault = tmp_path / "vault"
    apply_install(plan_install(src, vault))
    assert check_updates(vault) == [{"skill": "a", "path": "a", "version": None, "rev": None, "status": "up_to_date",
                                     "files": []}]
    copy = tmp_path / "copy"
    _skill(copy, "a", "a", "changed")
    assert check_updates(vault, {"a": copy})[0]["status"] == "update_available"
    (src / "a" / "extra.md").write_text("x\n", encoding="utf-8")
    apply_install(plan_install(src, vault, update=True))
    (src / "a" / "extra.md").unlink()
    assert check_updates(vault)[0] == {"skill": "a", "path": "a", "version": None, "rev": None, "status": "update_available",
                                       "files": ["extra.md"]}
    import shutil
    shutil.rmtree(vault / "a")
    assert check_updates(vault)[0]["status"] == "source_missing"
    assert check_updates(tmp_path / "no-vault") == []


def test_lock_roundtrip_and_invalid(tmp_path):
    entries = {"x": LockEntry("x", {"kind": "local", "uri": "/s", "subpath": "x"}, {"SKILL.md": "sha256:1"})}
    write_lock(tmp_path, entries)
    assert read_lock(tmp_path) == entries
    path = lock_path(tmp_path)
    for bad in ("{", "[]", json.dumps({"schema_version": 2, "skills": {}}), json.dumps({"schema_version": 1}),
                json.dumps({"schema_version": 1, "skills": {"x": []}}),
                json.dumps({"schema_version": 1, "skills": {"x": {"source": {"k": 1}, "files": {}}}})):
        path.write_text(bad, encoding="utf-8")
        assert _code(lambda: read_lock(tmp_path)) == "skills.lock_invalid"
    path.write_bytes(b"\xff")
    assert _code(lambda: read_lock(tmp_path)) == "skills.lock_invalid"


def test_plan_hash_is_stable_and_sensitive(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    vault = tmp_path / "vault"
    vault.mkdir()
    first, second = plan_install(src, vault), plan_install(src, vault)
    assert first.plan_hash == second.plan_hash and len(first.plan_hash) == 64
    (src / "a" / "SKILL.md").write_text("---\nname: a\ndescription: other\n---\n", encoding="utf-8")
    assert plan_install(src, vault).plan_hash != first.plan_hash
    assert FileOp("add", "x", "sha256:1", None).op == "add"


def test_partial_skip_reports_vault_relative_path(tmp_path):
    src = tmp_path / "src"
    _skill(src, "a", "a")
    _skill(src, "b", "b")
    vault = tmp_path / "vault"
    _skill(vault / "sec", "a", "a")
    plan = plan_install(src, vault / "sec", vault_root=vault)
    assert plan.skipped == [{"name": "a", "path": "sec/a"}]
    assert plan.imported == [{"name": "b", "path": "sec/b"}]
