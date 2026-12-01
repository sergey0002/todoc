"""Task 17: enable/disable in the profile, versions in the lock, skill variants."""

import json
import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from skill_manager.cli import main
from skill_manager.errors import SkillError
from skill_manager.install import apply_install, check_updates, git_rev, plan_install
from skill_manager.lock import read_lock
from skill_manager.profile import (
    Disabled,
    Profile,
    apply_profile_change,
    load_profile,
    parse_profile,
    plan_profile_change,
)
from skill_manager.project import apply_project, plan_project
from skill_manager.scan import scan_vault
from skill_manager.variants import (
    apply_variant_add,
    check_label,
    list_variants,
    plan_variant_add,
    resolve_variant_path,
    variant_info,
)


def _skill(root: Path, rel: str, name: str, body: str = "Body.\n", meta: str = "") -> Path:
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {name} skill. Use when needed.\n{meta}---\n"
                                     f"{body}", encoding="utf-8")
    return folder


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_profile_state_parsing_and_scope():
    profile = parse_profile({"disabled": [{"kind": "skill", "name": "a"},
                                          {"kind": "skill", "name": "b", "role": "rev"},
                                          {"kind": "role", "name": "rev", "target": "kilo"}],
                             "variants": {"a": "b"}})
    assert profile.disabled[1] == Disabled("skill", "b", role="rev")
    assert profile.disabled[2].as_dict() == {"kind": "role", "name": "rev", "target": "kilo"}
    assert profile.is_disabled("skill", "a") and profile.is_disabled("skill", "a", role="x", target="claude")
    assert not profile.is_disabled("skill", "b") and profile.is_disabled("skill", "b", role="rev")
    assert profile.is_disabled("role", "rev", target="kilo") and not profile.is_disabled("role", "rev")
    assert profile.variants == {"a": "b"} and Profile().variants == {}
    for bad, why in (({"disabled": {}}, "disabled must be a list"), ({"disabled": [{"kind": "x"}]}, "needs kind"),
                     ({"disabled": [{"kind": "skill"}]}, "name is required"),
                     ({"variants": {"a": ""}}, "variants must map")):
        with pytest.raises(ValueError, match=why):
            parse_profile(bad)


def test_profile_change_preview_apply_and_cas(tmp_path):
    change = plan_profile_change(tmp_path, lambda data: None)
    assert change.changed is False and change.expected_hash is None
    apply_profile_change(change)
    assert not (tmp_path / ".skill-manager/profile.json").exists()
    change = plan_profile_change(tmp_path, lambda data: data.update(variants={"a": "b"}))
    assert change.changed and change.profile.variants == {"a": "b"}
    apply_profile_change(change)
    assert load_profile(tmp_path).variants == {"a": "b"}
    stale = plan_profile_change(tmp_path, lambda data: data.pop("variants"))
    (tmp_path / ".skill-manager/profile.json").write_text('{"schema_version": 1, "keep": 1}', encoding="utf-8")
    with pytest.raises(SkillError) as err:
        apply_profile_change(stale)
    assert err.value.code == "write.hash_mismatch"
    with pytest.raises(SkillError) as err:
        plan_profile_change(tmp_path, lambda data: data.update(variants=[]))
    assert err.value.code == "skills.profile_invalid"
    kept = plan_profile_change(tmp_path, lambda data: data.update(variants={"x": "y"}))
    assert json.loads(kept.content) == {"schema_version": 1, "keep": 1, "variants": {"x": "y"}}


def test_git_rev(tmp_path):
    assert git_rev(tmp_path) is None
    repo = tmp_path / "repo"
    (repo / ".git/refs/heads").mkdir(parents=True)
    (repo / ".git/HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (repo / ".git/refs/heads/main").write_text("aaa111\n", encoding="utf-8")
    (repo / "skills/x").mkdir(parents=True)
    assert git_rev(repo / "skills/x") == "aaa111"
    (repo / ".git/refs/heads/main").unlink()
    (repo / ".git/packed-refs").write_text("# pack-refs\nbbb222 refs/heads/main\nccc333 refs/heads/dev\n",
                                           encoding="utf-8")
    assert git_rev(repo) == "bbb222"
    (repo / ".git/HEAD").write_text("ref: refs/heads/gone\n", encoding="utf-8")
    assert git_rev(repo) is None
    (repo / ".git/packed-refs").unlink()
    assert git_rev(repo) is None
    (repo / ".git/HEAD").write_text("ddd444\n", encoding="utf-8")
    assert git_rev(repo) == "ddd444"
    (repo / ".git/HEAD").unlink()
    (repo / ".git/HEAD").mkdir()
    assert git_rev(repo) is None
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (tmp_path / "gitdir").mkdir()
    (tmp_path / "gitdir/HEAD").write_text("eee555\n", encoding="utf-8")
    (worktree / ".git").write_text("gitdir: ../gitdir\n", encoding="utf-8")
    assert git_rev(worktree) == "eee555"


def test_disable_keeps_files_and_update_still_works(tmp_path):
    """Acceptance: ``disable skill X`` changes no skill file and does not break ``install --update``."""
    src = tmp_path / "up"
    _skill(src, "review", "review", meta='metadata:\n  version: "1.2"\n')
    (src / ".git/refs/heads").mkdir(parents=True)
    (src / ".git/HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (src / ".git/refs/heads/main").write_text("abc\n", encoding="utf-8")
    vault = tmp_path / "vault"
    apply_install(plan_install(src, vault / "coding", vault_root=vault))
    assert read_lock(vault)["coding/review"].source["rev"] == "abc"
    before = _snapshot(vault / "coding/review")
    lock_before = (vault / ".skill-manager/lock.json").read_bytes()
    v = ("--vault", str(vault))
    preview = run("disable", "skill", "review", *v)
    assert preview["result"]["changed"] is True and preview["result"]["applied"] is False
    run("disable", "skill", "review", *v, "--apply", "--if-hash", preview["result"]["plan_hash"])
    assert _snapshot(vault / "coding/review") == before
    assert (vault / ".skill-manager/lock.json").read_bytes() == lock_before
    assert run("tree", *v)["result"]["skills"] == [] and len(run("tree", *v, "--all")["result"]["skills"]) == 1
    rows = check_updates(vault)
    assert rows[0]["version"] == "1.2" and rows[0]["rev"] == "abc" and rows[0]["status"] == "up_to_date"
    (src / "review/SKILL.md").write_text((src / "review/SKILL.md").read_text(encoding="utf-8") + "More.\n",
                                         encoding="utf-8")
    plan = plan_install(src, vault / "coding", vault_root=vault, update=True)
    assert plan.conflicts == {} and [op.op for op in plan.updates["review"]] == ["modify"]
    apply_install(plan)
    assert (vault / "coding/review/SKILL.md").read_text(encoding="utf-8").endswith("More.\n")
    assert run("enable", "skill", "review", *v, "--apply")["result"]["changed"] is True
    assert load_profile(vault).disabled == ()
    (vault / "coding/review/SKILL.md").unlink()
    assert check_updates(vault)[0]["version"] is None


def test_toggle_cli_scopes_and_errors(tmp_path):
    vault = tmp_path / "vault"
    _skill(vault, "coding/review", "review")
    _skill(vault, "coding/!old", "old")
    role = vault / "roles/rev"
    role.mkdir(parents=True)
    (role / "ROLE.md").write_text("---\nname: rev\ndescription: Reviews.\n---\nGo.\n", encoding="utf-8")
    (vault / "rules/style").mkdir(parents=True)
    (vault / "rules/style/RULE.md").write_text("---\nname: style\ndescription: Style.\n---\nBe neat.\n",
                                               encoding="utf-8")
    v = ("--vault", str(vault))
    assert run("disable", "rule", "ghost", *v, code=1)["error"]["code"] == "rules.not_found"
    run("disable", "skill", "coding/review", *v, "--role", "rev", "--target", "kilo", "--apply")
    assert load_profile(vault).disabled == (Disabled("skill", "review", role="rev", target="kilo"),)
    assert len(run("tree", *v)["result"]["skills"]) == 1
    run("disable", "skill", "review", *v, "--role", "rev", "--apply")
    assert run("tree", *v, "--role", "rev")["result"]["skills"] == []
    assert run("router", *v, "--role", "rev", "--parent", "coding")["result"] == []
    run("disable", "role", "rev", *v, "--apply")
    assert run("role", "list", *v)["result"][0]["disabled"] is True
    run("disable", "rule", "style", *v, "--apply")
    assert run("disable", "rule", "style", *v)["result"]["changed"] is False
    shown = run("profile", *v)["result"]
    assert {"kind": "skill", "name": "old", "source": "mute"} in shown["disabled"]
    assert {"kind": "rule", "name": "style", "source": "profile"} in shown["disabled"]
    assert run("enable", "skill", "old", *v, code=5)["error"]["code"] == "skills.muted"
    assert run("enable", "skill", "coding/old", *v, code=5)["error"]["code"] == "skills.muted"
    assert run("read", *v, "--path", "coding/old/SKILL.md")["result"]["muted"] is True
    assert run("disable", "skill", "old", *v)["result"]["changed"] is True
    assert run("disable", "skill", "ghost", *v, code=1)["error"]["code"] == "skills.not_found"
    assert run("disable", "role", "ghost", *v, code=1)["error"]["code"] == "roles.not_found"
    for entry in ("rule style", "role rev", "skill review --role rev", "skill review --role rev --target kilo"):
        kind, name, *rest = entry.split()
        run("enable", kind, name, *rest, *v, "--apply")
    assert not (vault / ".skill-manager/profile.json").read_text(encoding="utf-8").count("disabled")


def test_variants_api(tmp_path):
    vault = tmp_path / "vault"
    _skill(vault, "coding/review", "review", body="Main.\n")
    skills, _ = scan_vault(vault)
    review = skills[0]
    assert list_variants(vault) == {}
    for label in ("main", "B", "a_b"):
        with pytest.raises(SkillError) as err:
            check_label(label)
        assert err.value.code == "skills.variant_label"
    with pytest.raises(SkillError) as err:
        variant_info(vault, review, "b")
    assert err.value.code == "skills.variant_not_found"
    alt = _skill(tmp_path, "alt/review", "review", body="Alt.\n")
    plan = plan_variant_add(vault, review, "b", alt)
    assert plan.rel == ".skill-manager/variants/review@b" and [m["path"] for m in plan.manifest] == ["SKILL.md"]
    apply_variant_add(plan)
    assert list_variants(vault) == {"review": ["b"]}
    info = variant_info(vault, review, "b")
    assert info.path == plan.rel and info.skill_md == plan.rel + "/SKILL.md" and info.name == "review"
    with pytest.raises(SkillError) as err:
        plan_variant_add(vault, review, "b")
    assert err.value.code == "skills.path_exists"
    with pytest.raises(SkillError) as err:
        plan_variant_add(vault, review, "c", tmp_path / "nowhere")
    assert err.value.code == "skills.not_found"
    second = plan_variant_add(vault, review, "c")
    (vault / "coding/review/SKILL.md").write_text("changed\n", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        apply_variant_add(second)
    assert err.value.code == "write.hash_mismatch"
    third = plan_variant_add(vault, review, "d")
    (vault / ".skill-manager/variants/review@d").mkdir()
    with pytest.raises(SkillError) as err:
        apply_variant_add(third)
    assert err.value.code == "skills.path_exists"
    (vault / ".skill-manager/variants/review@e").mkdir()
    (vault / ".skill-manager/variants/review@e/SKILL.md").write_bytes(b"\xff")
    with pytest.raises(SkillError) as err:
        variant_info(vault, review, "e")
    assert err.value.code == "file.unreadable"
    (vault / ".skill-manager/variants/review@e/SKILL.md").write_text("no front matter\n", encoding="utf-8")
    assert variant_info(vault, review, "e").description == review.description
    assert resolve_variant_path(vault, "coding/review") is None
    assert resolve_variant_path(vault, ".skill-manager/variants/review@b/SKILL.md").path == plan.rel
    for bad in (".skill-manager/variants/review", ".skill-manager/variants/review@b/x"):
        with pytest.raises(SkillError) as err:
            resolve_variant_path(vault, bad)
        assert err.value.code == "skills.variant_not_found"


def test_variant_cli_and_projection(tmp_path):
    """Acceptance: ``variant activate X@b`` → ``project`` mounts b; ``X@main`` brings back the vault folder."""
    root = tmp_path / "project"
    vault = root / "skills"
    _skill(vault, "coding/review", "review", body="Main body.\n")
    _skill(vault, "coding/debug", "debug")
    (vault / ".skill-manager").mkdir()
    (vault / ".skill-manager/profile.json").write_text(json.dumps(
        {"targets": {"claude": {"mount": {"review": "copy"}}, "kilo": {"mount": {"review": "shim"}}}}),
        encoding="utf-8")
    v = ("--vault", str(vault))
    added = run("variant", "add", *v, "--skill", "review", "--label", "b")
    assert added["result"]["applied"] is False
    run("variant", "add", *v, "--skill", "review", "--label", "b", "--apply", "--if-hash", added["result"]["plan_hash"])
    variant_md = vault / ".skill-manager/variants/review@b/SKILL.md"
    variant_md.write_text(variant_md.read_text(encoding="utf-8").replace("Main body.", "Variant body.")
                          .replace("review skill.", "review variant."), encoding="utf-8")
    assert run("variant", "list", *v)["result"] == [{"skill": "review", "labels": ["main", "b"], "active": "main"}]
    assert run("variant", "list", *v, "--skill", "debug")["result"] == []
    apply_project(plan_project(vault, root, ["claude", "kilo"]))
    mounted = root / ".claude/skills/review/SKILL.md"
    assert mounted.read_text(encoding="utf-8").endswith("Main body.\n")
    run("variant", "activate", "review@b", *v, "--apply")
    plan = plan_project(vault, root, ["claude", "kilo"])
    assert plan.targets[0].budget["chars"] == len("review") + len("review variant. Use when needed.")
    apply_project(plan)
    assert mounted.read_text(encoding="utf-8").endswith("Variant body.\n")
    shim = (root / ".kilo/skills/review/SKILL.md").read_text(encoding="utf-8")
    assert "--path .skill-manager/variants/review@b" in shim
    read = run("read", *v, "--path", ".skill-manager/variants/review@b")["result"]
    assert read["content"].strip().endswith("Variant body.")
    run("variant", "activate", "review@main", *v, "--apply")
    apply_project(plan_project(vault, root, ["claude", "kilo"]))
    assert mounted.read_text(encoding="utf-8").endswith("Main body.\n")
    assert "variants" not in json.loads((vault / ".skill-manager/profile.json").read_text(encoding="utf-8"))
    assert run("variant", "activate", "review", *v, code=2)["error"]["code"] == "usage.error"
    assert run("variant", "activate", "review@zz", *v, code=1)["error"]["code"] == "skills.variant_not_found"
    assert run("variant", "activate", "review@B", *v, code=2)["error"]["code"] == "skills.variant_label"
    assert run("variant", "activate", "ghost@b", *v, code=1)["error"]["code"] == "skills.not_found"


def test_project_respects_disabled_items(tmp_path):
    root = tmp_path / "project"
    vault = root / "skills"
    _skill(vault, "coding/review", "review")
    _skill(vault, "coding/debug", "debug")
    for name in ("rev", "dbg"):
        role = vault / "roles" / name
        role.mkdir(parents=True)
        (role / "ROLE.md").write_text(f"---\nname: {name}\ndescription: Role.\n---\nGo.\n", encoding="utf-8")
    (vault / ".skill-manager").mkdir()
    (vault / ".skill-manager/profile.json").write_text(json.dumps({
        "disabled": [{"kind": "skill", "name": "debug", "target": "kilo"},
                     {"kind": "skill", "name": "review", "role": "rev"},
                     {"kind": "role", "name": "dbg", "target": "claude"}],
        "targets": {"claude": {"mount": {"review": "shim", "debug": "shim"}},
                    "kilo": {"mount": {"review": "shim", "debug": "shim"}}}}), encoding="utf-8")
    claude, kilo = plan_project(vault, root, ["claude", "kilo"]).targets
    assert claude.mounts == {"debug": "shim", "review": "shim"} and kilo.mounts == {"review": "shim"}
    assert claude.agents == {"rev": ".claude/agents/rev.md"}
    assert set(kilo.agents) == {"dbg", "rev"}
    apply_project(plan_project(vault, root, ["claude", "kilo"]))
    rev = (root / ".kilo/agent/rev.md").read_text(encoding="utf-8")
    assert '"review": allow' not in rev and '"debug": allow' not in rev  # role-scoped and target-scoped
    claude_rev = (root / ".claude/agents/rev.md").read_text(encoding="utf-8")
    assert "skills:\n  - debug\n---" in claude_rev
    assert not os.path.exists(root / ".claude/agents/dbg.md")

