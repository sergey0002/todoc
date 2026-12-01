"""Roles: ROLE.md scan, masks, checks, agent files in every target, CLI filters."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from skill_manager.cli import main
from skill_manager.errors import SkillError
from skill_manager.lock import read_mounts, write_mounts
from skill_manager.project import apply_project, plan_project
from skill_manager.roles import Role, ensure_allowed, filter_for_role, find_role, role_allows, role_checks, scan_roles
from skill_manager.scan import scan_vault
from skill_manager.targets import AgentSpec, get_target
from skill_manager.validate import validate_vault


def _skill(vault: Path, rel: str, name: str) -> None:
    folder = vault / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {name} skill. Use when needed.\n---\nBody.\n",
                                     encoding="utf-8")


def _role(vault: Path, name: str, head: str, body: str = "Do the role.\n", folder: str | None = None) -> None:
    path = vault / "roles" / (folder or name)
    path.mkdir(parents=True, exist_ok=True)
    (path / "ROLE.md").write_text(f"---\n{head}---\n{body}", encoding="utf-8")


def _vault(tmp_path: Path) -> Path:
    vault = tmp_path / "project" / "skills"
    for rel in ("coding/review/adr", "coding/review/code-review", "coding/review/security-review",
                "coding/git/commit-message", "kb/jira-fetch", "kb/!old-notes"):
        _skill(vault, rel, rel.rsplit("/", 1)[1].lstrip("!"))
    _role(vault, "reviewer", 'name: reviewer\ndescription: Reviews changes.\nmodel: sonnet\n'
                             'skills: ["coding/review/*"]\ndeny: [adr]\ntools: [Read, Grep]\n')
    return vault


def _run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_scan_and_masks(tmp_path):
    vault = _vault(tmp_path)
    _role(vault, "coder", "name: coder\ndescription: Writes code.\nmode: primary\nskills: commit-message\n"
                          "rules: style\ntargets: [kilo]\n")
    roles, diags = scan_roles(vault)
    assert diags == [] and [r.name for r in roles] == ["coder", "reviewer"]
    coder, reviewer = roles
    assert coder.mode == "primary" and coder.skills == ("commit-message",) and coder.rules == ("style",)
    assert coder.targets == ("kilo",) and coder.model is None and coder.tools is None
    assert reviewer.mode == "subagent" and reviewer.deny == ("adr",) and reviewer.tools == ["Read", "Grep"]
    assert reviewer.role_md == "roles/reviewer/ROLE.md" and reviewer.body == "Do the role."
    skills, _ = scan_vault(vault)
    assert sorted(s.name for s in filter_for_role(skills, reviewer)) == ["code-review", "security-review"]
    everyone = Role("all", "roles/all/ROLE.md", "d", "subagent", None, None, (), (), None, None, "")
    assert len(filter_for_role(skills, everyone)) == len(skills)
    jira = next(s for s in skills if s.name == "jira-fetch")
    assert not role_allows(reviewer, jira)
    with pytest.raises(SkillError) as err:
        ensure_allowed(reviewer, jira)
    assert err.value.code == "roles.skill_not_allowed" and err.value.exit_code == 4
    ensure_allowed(everyone, jira)


def test_broken_roles_are_reported_and_skipped(tmp_path):
    vault = tmp_path / "v"
    _role(vault, "nofront", "", folder="nofront")
    (vault / "roles/nofront/ROLE.md").write_text("plain text\n", encoding="utf-8")
    _role(vault, "binary", "name: binary\ndescription: d\n")
    (vault / "roles/binary/ROLE.md").write_bytes(b"---\nname: binary\n---\n\xff")
    _role(vault, "x", "name: other\ndescription: d\n", folder="wrong")
    _role(vault, "nodesc", "name: nodesc\n")
    _role(vault, "badmode", "name: badmode\ndescription: d\nmode: boss\n")
    _role(vault, "badlist", "name: badlist\ndescription: d\nskills:\n  a: b\n")
    _role(vault, "badmodel", "name: badmodel\ndescription: d\nmodel: [a]\n")
    roles, diags = scan_roles(vault)
    assert roles == []
    assert sorted((d["path"].split("/")[1], d["code"]) for d in diags) == [
        ("badlist", "roles.bad_list"), ("badmode", "roles.bad_mode"), ("badmodel", "roles.bad_list"),
        ("binary", "roles.missing_front_matter"), ("nodesc", "roles.missing_description"),
        ("nofront", "roles.missing_front_matter"), ("wrong", "roles.bad_name")]
    assert scan_roles(tmp_path / "missing") == ([], [])
    with pytest.raises(SkillError) as err:
        find_role(roles, diags, "badmode")
    assert err.value.code == "roles.bad_mode" and err.value.exit_code == 3
    with pytest.raises(SkillError) as err:
        find_role(roles, diags, "ghost")
    assert err.value.code == "roles.not_found"


def test_role_checks_and_validate(tmp_path):
    vault = _vault(tmp_path)
    _role(vault, "lost", 'name: lost\ndescription: d\nskills: ["nowhere/*"]\ndeny: [ghost]\ntargets: [claude, cursor]\n')
    roles, _ = scan_roles(vault)
    skills, _ = scan_vault(vault)
    codes = [(d["path"], d["code"]) for d in role_checks(roles, skills, ("claude",))]
    assert codes == [("roles/lost/ROLE.md", "roles.empty_mask")] * 2 + [("roles/lost/ROLE.md", "roles.unknown_target")]
    assert {d["code"] for d in validate_vault(vault)} == {"roles.empty_mask", "roles.unknown_target"}


def test_agent_renderers():
    role = Role("rev", "roles/rev/ROLE.md", "Reviews.", "subagent", "sonnet", None, (), (), "Read, Grep", None,
                "Prompt.\n")
    claude = get_target("claude").render_agent(AgentSpec(role=role, preload=["a"], allowed=["a", "b"], hint="Hint."))
    assert claude == ('---\nname: rev\ndescription: "Reviews."\nmodel: "sonnet"\ntools: "Read, Grep"\nskills:\n'
                      "  - a\n---\n\nPrompt.\n\nHint.\n")
    bare = Role("rev", "roles/rev/ROLE.md", "Reviews.", "primary", None, None, (), (), None, None, "")
    assert get_target("claude").render_agent(AgentSpec(role=bare, preload=[], allowed=[], hint="")) == (
        '---\nname: rev\ndescription: "Reviews."\n---\n\n\n')
    kilo = get_target("kilo").render_agent(AgentSpec(role=role, preload=[], allowed=["a"], hint=""))
    assert 'tools: "Read, Grep"\npermission:\n  skill:\n    "*": deny\n    "a": allow\n---' in kilo
    assert "mode: subagent" in kilo
    opencode = get_target("opencode").render_agent(AgentSpec(role=bare, preload=[], allowed=["a"], hint=""))
    assert "tools" not in opencode and "mode: primary" in opencode
    assert '  - action: skill\n    resource: "*"\n    effect: deny\n  - action: skill\n    resource: "a"\n' in opencode


def test_project_generates_agents_and_tracks_them(tmp_path):
    vault = _vault(tmp_path)
    root = vault.parent
    _role(vault, "coder", "name: coder\ndescription: Writes code.\nskills: [commit-message]\ntargets: [kilo]\n")
    (vault / ".skill-manager").mkdir()
    (vault / ".skill-manager/profile.json").write_text(json.dumps(
        {"dispatcher": "todoc", "targets": {"claude": {"mount": {"code-review": "copy", "security-review": "shim"}},
                                            "opencode": {"mount": {"code-review": "shim"}}}}), encoding="utf-8")
    plan = plan_project(vault, root, ["claude", "opencode", "kilo"])
    claude, opencode, kilo = plan.targets
    assert claude.agents == {"reviewer": ".claude/agents/reviewer.md"}
    assert opencode.agents == {"reviewer": ".opencode/agents/reviewer.md"}
    assert kilo.agents == {"coder": ".kilo/agent/coder.md", "reviewer": ".kilo/agent/reviewer.md"}
    assert [d["code"] for d in plan.diagnostics] == ["roles.tools_not_projected"]
    apply_project(plan)
    text = (root / ".claude/agents/reviewer.md").read_text(encoding="utf-8")
    assert "skills:\n  - code-review\n  - security-review\n" in text and "Skills of this role" not in text
    oc = (root / ".opencode/agents/reviewer.md").read_text(encoding="utf-8")
    assert '"todoc"' in oc and "Skills of this role" in oc and '"jira-fetch"' not in oc
    assert read_mounts(vault)["kilo"]["roles"].keys() == {"coder", "reviewer"}
    assert plan_project(vault, root, ["claude", "opencode", "kilo"]).empty

    agent = root / ".claude/agents/reviewer.md"
    agent.write_text(text + "local\n", encoding="utf-8")
    edited = plan_project(vault, root, ["claude"])
    assert edited.targets[0].skipped == [{"role": "reviewer", "path": ".claude/agents/reviewer.md",
                                          "reason": "local_edit"}]
    agent.write_text(text, encoding="utf-8")

    (vault / "roles/coder/ROLE.md").unlink()
    (vault / "roles/coder").rmdir()
    plan = plan_project(vault, root, ["kilo"])
    assert [(op.op, op.path, op.kind) for op in plan.targets[0].ops] == [("delete", ".kilo/agent/coder.md", "role")]
    apply_project(plan)
    assert not (root / ".kilo/agent/coder.md").exists() and (root / ".kilo/agent/reviewer.md").exists()


def test_large_role_uses_dispatcher_and_foreign_agent_is_left_alone(tmp_path):
    vault = _vault(tmp_path)
    root = vault.parent
    for index in range(9):
        _skill(vault, f"coding/review/extra-{index}", f"extra-{index}")
    (root / ".claude/agents").mkdir(parents=True)
    (root / ".claude/agents/reviewer.md").write_text("someone else's\n", encoding="utf-8")
    profile = {"targets": {"claude": {"agents_dir": "agents", "mount": {f"extra-{i}": "shim" for i in range(9)}}}}
    (vault / ".skill-manager").mkdir()
    (vault / ".skill-manager/profile.json").write_text(json.dumps(profile), encoding="utf-8")
    plan = plan_project(vault, root, ["claude"])
    apply_project(plan)
    text = (root / "agents/reviewer.md").read_text(encoding="utf-8")
    assert "skills:" not in text and "Skills of this role" in text
    profile["targets"]["claude"].pop("agents_dir")
    (vault / ".skill-manager/profile.json").write_text(json.dumps(profile), encoding="utf-8")
    plan = plan_project(vault, root, ["claude"])
    assert plan.targets[0].skipped == [{"role": "reviewer", "path": ".claude/agents/reviewer.md",
                                        "reason": "unmanaged"}]
    assert ("delete", "agents/reviewer.md") in [(op.op, op.path) for op in plan.targets[0].ops]
    apply_project(plan)
    assert not (root / "agents/reviewer.md").exists()
    assert (root / ".claude/agents/reviewer.md").read_text(encoding="utf-8") == "someone else's\n"
    write_mounts(vault, {"claude": {"dir": ".claude/skills", "skills": {}, "roles": {"x": []}}})
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, ["claude"])
    assert err.value.code == "skills.lock_invalid"


def test_cli_role_filters(tmp_path):
    vault = _vault(tmp_path)
    v = ("--vault", str(vault))
    listed = _run("role", "list", *v)
    assert listed["result"] == [{"name": "reviewer", "description": "Reviews changes.", "mode": "subagent",
                                 "path": "roles/reviewer/ROLE.md", "skills": 2, "disabled": False}]
    shown = _run("role", "show", *v, "--name", "reviewer")["result"]
    assert shown["allowed"] == ["coding/review/code-review", "coding/review/security-review"]
    assert shown["allow"] == ["coding/review/*"] and shown["deny"] == ["adr"] and shown["body"] == "Do the role."
    tree = _run("tree", *v, "--role", "reviewer")["result"]
    assert [s["name"] for s in tree["skills"]] == ["code-review", "security-review"]
    router = _run("router", *v, "--role", "reviewer", "--parent", "coding")["result"]
    assert [(row["kind"], row["path"], row.get("count")) for row in router] == [("section", "coding/review", 2)]
    assert _run("read", *v, "--role", "reviewer", "--path", "coding/review/code-review")["ok"] is True
    denied = _run("read", *v, "--role", "reviewer", "--path", "kb/jira-fetch", code=4)
    assert denied["error"]["code"] == "roles.skill_not_allowed"
    assert _run("tree", *v, "--role", "ghost", code=1)["error"]["code"] == "roles.not_found"
    assert _run("role", "show", *v, "--name", "ghost", code=1)["error"]["code"] == "roles.not_found"
