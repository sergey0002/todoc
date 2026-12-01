"""``project``: copy / shim / dispatch mounts, visibility, config merge, lock, local edits, CAS."""

import json
import os
from pathlib import Path

import pytest

from skill_manager.errors import SkillError
from skill_manager.lock import read_mounts, write_mounts
from skill_manager.profile import Profile, TargetProfile
from skill_manager.project import SHIM_MARKER, apply_project, plan_project


def _skill(vault: Path, rel: str, name: str, desc: str = "Does a thing. Use when needed.", body: str = "Body.\n",
           head: str = "") -> Path:
    folder = vault / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n{head}---\n{body}", encoding="utf-8")
    return folder


def _setup(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "project"
    vault = root / "skills"
    review = _skill(vault, "coding/review", "review")
    (review / "references").mkdir()
    (review / "references" / "checklist.md").write_text("- check\n", encoding="utf-8")
    (review / "evals").mkdir()
    (review / "evals" / "evals.json").write_text("{}", encoding="utf-8")
    _skill(vault, "coding/debug", "debug", desc="Debugs. Use on failures.")
    _skill(vault, "kb/notes", "notes")
    _skill(vault, "kb/!legacy", "legacy")
    return root, vault


def _profile(vault: Path, data: dict) -> None:
    folder = vault / ".skill-manager"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "profile.json").write_text(json.dumps({"schema_version": 1, **data}), encoding="utf-8")


def _files(root: Path, rel: str) -> list[str]:
    base = root / rel
    return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()) if base.exists() else []


def _codes(plan) -> list[str]:
    return [d["code"] for d in plan.diagnostics]


def test_copy_shim_dispatch_idempotent(tmp_path):
    root, vault = _setup(tmp_path)
    _profile(vault, {"visibility": {"debug": "off", "notes": "name-only"},
                     "targets": {"claude": {"mount": {"review": "copy", "debug": "shim", "notes": "shim",
                                                      "legacy": "copy", "ghost": "copy", "other": "dispatch"}}}})
    before = sorted(p.as_posix() for p in root.rglob("*"))
    plan = plan_project(vault, root, ["claude", "claude"])
    assert sorted(p.as_posix() for p in root.rglob("*")) == before  # the plan writes nothing
    assert len(plan.targets) == 1 and not plan.empty and plan.lock_changed
    target = plan.targets[0]
    assert target.mounts == {"debug": "shim", "notes": "shim", "review": "copy"}
    assert {op.op for op in target.ops} == {"add"}
    assert sorted(_codes(plan)) == ["skills.mount_muted", "skills.mount_unknown_skill"]
    assert target.config is not None and target.config.expected_hash is None
    assert target.budget == {"skills": 3, "chars": len("review") + len("Does a thing. Use when needed.") + len("notes"),
                             "budget_chars": 8000, "entry_max": 1536, "over": False, "long": []}
    apply_project(plan)
    assert _files(root, ".claude/skills") == ["debug/SKILL.md", "notes/SKILL.md", "review/SKILL.md",
                                              "review/references/checklist.md"]
    shim = (root / ".claude/skills/debug/SKILL.md").read_text(encoding="utf-8")
    assert shim.startswith('---\nname: debug\ndescription: "Debugs. Use on failures."\n---\n')
    assert SHIM_MARKER in shim and "skill-manager read --vault skills --path coding/debug" in shim
    assert (root / ".claude/skills/review/SKILL.md").read_bytes() == (vault / "coding/review/SKILL.md").read_bytes()
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings == {"skillOverrides": {"debug": "off", "notes": "name-only"}}
    mounts = read_mounts(vault)
    assert set(mounts["claude"]["skills"]) == {"debug", "notes", "review"}
    assert mounts["claude"]["config"] == {"path": ".claude/settings.json",
                                          "values": {"debug": "off", "notes": "name-only"}}
    again = plan_project(vault, root, ["claude"])
    assert again.empty and again.plan_hash == plan_project(vault, root, ["claude"]).plan_hash


def test_local_edit_is_kept_and_upstream_change_flows(tmp_path):
    root, vault = _setup(tmp_path)
    _profile(vault, {"targets": {"claude": {"mount": {"review": "copy"}}}})
    (vault / "coding/review/references/gone.md").write_text("old\n", encoding="utf-8")
    apply_project(plan_project(vault, root, ["claude"]))
    (vault / "coding/review/references/gone.md").unlink()
    mounted = root / ".claude/skills/review"
    (mounted / "SKILL.md").write_text("hand edit\n", encoding="utf-8")
    (mounted / "mine.md").write_text("user file\n", encoding="utf-8")
    (vault / "coding/review/references/checklist.md").write_text("- check twice\n", encoding="utf-8")
    (vault / "coding/review/references/new.md").write_text("new\n", encoding="utf-8")
    (mounted / "references/new.md").write_text("different\n", encoding="utf-8")
    plan = plan_project(vault, root, ["claude"])
    target = plan.targets[0]
    assert [(op.op, op.path) for op in target.ops] == [("modify", ".claude/skills/review/references/checklist.md"),
                                                        ("delete", ".claude/skills/review/references/gone.md")]
    assert target.skipped == [
        {"skill": "review", "path": ".claude/skills/review/SKILL.md", "reason": "local_edit"},
        {"skill": "review", "path": ".claude/skills/review/references/new.md", "reason": "local_edit"}]
    apply_project(plan)
    assert (mounted / "SKILL.md").read_text(encoding="utf-8") == "hand edit\n"
    assert (mounted / "mine.md").exists()
    assert (mounted / "references/checklist.md").read_text(encoding="utf-8") == "- check twice\n"
    assert not (mounted / "references/gone.md").exists() and (mounted / "references").is_dir()
    repeat = plan_project(vault, root, ["claude"])
    assert repeat.empty and len(repeat.targets[0].skipped) == 2


def test_switch_to_dispatch_unmounts_and_releases_config(tmp_path):
    root, vault = _setup(tmp_path)
    (root / ".claude").mkdir(parents=True)
    (root / ".claude/settings.json").write_text(json.dumps({"skillOverrides": {"mine": "off"}}), encoding="utf-8")
    _profile(vault, {"visibility": {"review": "user-only", "debug": "off"},
                     "targets": {"claude": {"mount": {"review": "copy", "debug": "copy"}}}})
    apply_project(plan_project(vault, root, ["claude"]))
    (root / ".claude/skills/debug/extra.md").write_text("mine\n", encoding="utf-8")
    (root / ".claude/skills/review/references/checklist.md").unlink()
    _profile(vault, {"targets": {"claude": {"mount": {"debug": "copy"}}}})
    plan = plan_project(vault, root, ["claude"])
    assert sorted((op.op, op.path) for op in plan.targets[0].ops) == [
        ("delete", ".claude/skills/review/SKILL.md")]
    apply_project(plan)
    assert not (root / ".claude/skills/review").exists() and (root / ".claude/skills").is_dir()
    assert json.loads((root / ".claude/settings.json").read_text(encoding="utf-8")) == {
        "skillOverrides": {"mine": "off"}}
    assert "config" not in read_mounts(vault)["claude"]
    _profile(vault, {})
    apply_project(plan_project(vault, root, ["claude"]))
    assert _files(root, ".claude/skills") == ["debug/extra.md"]
    assert read_mounts(vault) == {}
    assert plan_project(vault, root, ["claude"]).empty


def test_unmanaged_folder_is_left_alone_and_identical_one_adopted(tmp_path):
    root, vault = _setup(tmp_path)
    _skill(root, ".claude/skills/debug", "debug", body="Someone else's.\n")
    _skill(root, ".claude/skills/notes", "notes")
    _profile(vault, {"targets": {"claude": {"mount": {"debug": "copy", "notes": "copy"}}}})
    plan = plan_project(vault, root, ["claude"])
    target = plan.targets[0]
    assert target.ops == [] and target.mounts == {"notes": "copy"}
    assert target.skipped == [{"skill": "debug", "path": ".claude/skills/debug", "reason": "unmanaged"}]
    assert _codes(plan) == ["skills.mount_unmanaged"] and plan.lock_changed
    apply_project(plan)
    assert read_mounts(vault)["claude"]["skills"]["notes"]["mode"] == "copy"


def test_opencode_and_kilo_visibility(tmp_path):
    root, vault = _setup(tmp_path)
    (root / ".kilo").mkdir(parents=True)
    (root / ".kilo/kilo.jsonc").write_text('{\n  // keep\n  "snapshot": false,\n}\n', encoding="utf-8")
    _skill(vault, "kb/flagged", "flagged", head="disable-model-invocation: false\n")
    _profile(vault, {"visibility": {"review": "user-only", "debug": "off", "notes": "name-only",
                                    "flagged": "user-only"},
                     "targets": {"kilo": {"mount": {"review": "copy", "debug": "shim", "notes": "shim",
                                                    "flagged": "copy"}},
                                 "opencode": {"mount": {"review": "shim"}}}})
    plan = plan_project(vault, root, ["kilo", "opencode"])
    assert sorted(_codes(plan)) == ["skills.config_comments", "skills.visibility_unsupported",
                                    "skills.visibility_unsupported"]
    kilo, oc = plan.targets
    assert kilo.budget["chars"] == len("notes") + len("Does a thing. Use when needed.")
    assert oc.config is None and oc.budget["skills"] == 1
    apply_project(plan)
    review = (root / ".kilo/skills/review/SKILL.md").read_text(encoding="utf-8")
    assert review.startswith("---\nname: review\ndescription: Does a thing. Use when needed.\n"
                             "disable-model-invocation: true\n---\n")
    flagged = (root / ".kilo/skills/flagged/SKILL.md").read_text(encoding="utf-8")
    assert flagged.count("disable-model-invocation") == 1
    assert "disable-model-invocation: true" in (root / ".opencode/skills/review/SKILL.md").read_text(encoding="utf-8")
    assert json.loads((root / ".kilo/kilo.jsonc").read_text(encoding="utf-8")) == {
        "snapshot": False, "permission": {"skill": {"debug": "deny"}}}
    assert not (root / "opencode.json").exists()
    assert plan_project(vault, root, ["kilo", "opencode"]).empty


def test_config_ownership_and_unmergeable(tmp_path):
    root, vault = _setup(tmp_path)
    settings = root / ".claude/settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(json.dumps({"skillOverrides": {"notes": "off", "debug": "off"}}), encoding="utf-8")
    _profile(vault, {"visibility": {"review": "off", "notes": "name-only", "debug": "off"},
                     "targets": {"claude": {"mount": {"review": "shim", "notes": "shim", "debug": "shim"}}}})
    plan = plan_project(vault, root, ["claude"])
    assert plan.targets[0].skipped == [{"skill": "notes", "path": ".claude/settings.json", "reason": "local_edit"}]
    apply_project(plan)
    assert read_mounts(vault)["claude"]["config"]["values"] == {"debug": "off", "review": "off"}
    settings.write_text(json.dumps({"skillOverrides": {"notes": "off", "debug": "off", "review": "on"}}),
                        encoding="utf-8")
    plan = plan_project(vault, root, ["claude"])
    assert plan.targets[0].config is None
    assert {"skill": "review", "path": ".claude/settings.json", "reason": "local_edit"} in plan.targets[0].skipped
    assert read_mounts(vault)["claude"]["config"]["values"] == {"debug": "off", "review": "off"}
    apply_project(plan)
    assert read_mounts(vault)["claude"]["config"]["values"] == {"debug": "off"}
    for broken in ("{", "[]", json.dumps({"skillOverrides": []}), "\udcff"):
        settings.write_bytes(broken.encode("utf-8", "surrogateescape"))
        plan = plan_project(vault, root, ["claude"])
        assert _codes(plan) == ["skills.config_unmergeable"] and plan.targets[0].config is None


def test_budget_and_long_descriptions(tmp_path):
    root, vault = _setup(tmp_path)
    _skill(vault, "kb/long", "long", desc="x" * 1600)
    _profile(vault, {"visibility": {"debug": "user-only"},
                     "targets": {"claude": {"context_tokens": 10000,
                                            "mount": {"long": "shim", "debug": "shim", "notes": "shim"}}}})
    plan = plan_project(vault, root, ["claude"])
    budget = plan.targets[0].budget
    assert budget["budget_chars"] == 400 and budget["over"] is True and budget["long"] == ["long"]
    assert budget["chars"] == len("long") + 1600 + len("notes") + len("Does a thing. Use when needed.")
    assert sorted(_codes(plan)) == ["skills.budget_exceeded", "skills.description_truncated"]


def test_custom_dirs_command_and_vault_outside_root(tmp_path):
    root, vault = _setup(tmp_path)
    outside = tmp_path / "elsewhere"
    _skill(outside, "a", "alpha", desc="Alpha.")
    profile = Profile(read_command="tool read {path} --name {name} --vault {vault}",
                      targets={"claude": TargetProfile(dir="agents/skills/", config="agents/cfg.json",
                                                       mount={"alpha": "shim"})})
    plan = plan_project(outside, root, ["claude"], profile=profile)
    apply_project(plan)
    shim = (root / "agents/skills/alpha/SKILL.md").read_text(encoding="utf-8")
    assert f"tool read a --name alpha --vault {outside.resolve().as_posix()}" in shim
    moved = Profile(targets={"claude": TargetProfile(dir="other", mount={"alpha": "shim"})})
    plan = plan_project(outside, root, ["claude"], profile=moved)
    assert sorted((op.op, op.path) for op in plan.targets[0].ops) == [("add", "other/alpha/SKILL.md"),
                                                                      ("delete", "agents/skills/alpha/SKILL.md")]
    apply_project(plan)
    assert not (root / "agents/skills/alpha").exists() and (root / "other/alpha/SKILL.md").is_file()


def test_errors(tmp_path):
    root, vault = _setup(tmp_path)
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, [])
    assert err.value.code == "usage.error"
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, ["claude"], profile=Profile(targets={"claude": TargetProfile(dir="../x")}))
    assert err.value.code == "access.outside_data_root"
    for bad in ({"claude": []}, {"claude": {"dir": ".claude/skills", "skills": {"a": {"mode": "dispatch"}}}},
                {"claude": {"dir": ".claude/skills", "config": {"path": 1}}}):
        write_mounts(vault, bad)
        with pytest.raises(SkillError) as err:
            plan_project(vault, root, ["claude"])
        assert err.value.code == "skills.lock_invalid"
    write_mounts(vault, {})
    os.symlink(tmp_path, vault / "coding/review/link")
    _profile(vault, {"targets": {"claude": {"mount": {"review": "copy"}}}})
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, ["claude"])
    assert err.value.code == "access.outside_data_root"
    (vault / "coding/review/link").unlink()
    _profile(vault, {"targets": {"claude": {"mount": {"debug": "copy"}}}})
    (root / ".claude/skills/debug").mkdir(parents=True)
    os.symlink(tmp_path, root / ".claude/skills/debug/link")
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, ["claude"])
    assert err.value.code == "access.outside_data_root"


def test_front_matter_insertion_edges(tmp_path):
    root, vault = _setup(tmp_path)
    (vault / "coding/review/SKILL.md").write_bytes(b"---\nname: review\ndescription: d\n---\nlatin1 \xe9\n")
    _profile(vault, {"visibility": {"review": "user-only"}, "targets": {"kilo": {"mount": {"review": "copy"}}}})
    plan = plan_project(vault, root, ["kilo"])
    if plan.targets[0].mounts:  # a scanner that accepts the bytes: they are kept as they are
        assert plan.contents[".kilo/skills/review/SKILL.md"].endswith(b"latin1 \xe9\n")
    from skill_manager.project import _add_front_matter

    diags: list = []
    assert _add_front_matter("plain\n", {"k": "v"}, "x", diags) == "---\nk: v\n---\nplain\n" and diags == []


def test_apply_rechecks_every_hash(tmp_path):
    root, vault = _setup(tmp_path)
    _profile(vault, {"visibility": {"review": "off"}, "targets": {"claude": {"mount": {"review": "copy"}}}})
    plan = plan_project(vault, root, ["claude"])
    (root / ".claude/skills/review").mkdir(parents=True)
    (root / ".claude/skills/review/SKILL.md").write_text("raced\n", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        apply_project(plan)
    assert err.value.code == "write.hash_mismatch"
    (root / ".claude/skills/review/SKILL.md").unlink()
    (root / ".claude/settings.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        apply_project(plan)
    assert err.value.code == "write.hash_mismatch"
    (root / ".claude/settings.json").unlink()
    write_mounts(vault, {"kilo": {"dir": ".kilo/skills", "skills": {}}})
    with pytest.raises(SkillError) as err:
        apply_project(plan)
    assert err.value.code == "write.hash_mismatch"
    write_mounts(vault, {})
    plan = plan_project(vault, root, ["claude"])
    from skill_manager import project as module

    real = module.atomic_write

    def racing(path, content, *, exclusive=False):
        if exclusive and path.name == "SKILL.md":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("raced\n", encoding="utf-8")
        real(path, content, exclusive=exclusive)

    module.atomic_write = racing
    try:
        with pytest.raises(SkillError) as err:
            apply_project(plan)
    finally:
        module.atomic_write = real
    assert err.value.code == "write.hash_mismatch"


def test_apply_without_lock_change_keeps_lock_file(tmp_path):
    root, vault = _setup(tmp_path)
    plan = plan_project(vault, root, ["claude"])
    assert plan.empty
    apply_project(plan)
    assert not (vault / ".skill-manager/lock.json").exists()
