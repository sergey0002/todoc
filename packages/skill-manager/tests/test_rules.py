"""Task 16: rules with activation, role rules and native projection."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from skill_manager.cli import main
from skill_manager.errors import SkillError
from skill_manager.lock import read_mounts, write_mounts
from skill_manager.project import apply_project, plan_project
from skill_manager.roles import scan_roles
from skill_manager.rules import (
    BLOCK_BEGIN,
    BLOCK_END,
    block_body,
    find_rule,
    render_rules,
    rule_checks,
    rules_for_role,
    scan_rules,
    splice_rules,
)
from skill_manager.validate import validate_vault


def _rule(vault: Path, name: str, front: str, body: str = "Rule text.\n") -> None:
    folder = vault / "rules" / name
    folder.mkdir(parents=True)
    (folder / "RULE.md").write_text(f"---\nname: {name}\n{front}---\n{body}", encoding="utf-8")


def _role(vault: Path, name: str, extra: str = "") -> None:
    folder = vault / "roles" / name
    folder.mkdir(parents=True)
    (folder / "ROLE.md").write_text(f"---\nname: {name}\ndescription: Role {name}.\n{extra}---\nPrompt.\n",
                                    encoding="utf-8")


def _vault(root: Path) -> Path:
    vault = root / "skills"
    _rule(vault, "style", "description: Code style.\n", "Use four spaces.\n")
    _rule(vault, "py-tests", "description: Tests.\nactivation: globs\nglobs: [\"tests/**/*.py\"]\npriority: should\n",
          "Every test has one assert theme.\n")
    _rule(vault, "release", "description: How to release.\nactivation: description\n")
    _rule(vault, "legacy", "description: Old API.\nactivation: manual\n")
    _rule(vault, "review-checklist", "description: Review checklist.\nroles: [reviewer]\n", "Check tests.\n")
    _rule(vault, "security", "description: Security notes.\nactivation: description\n")
    _role(vault, "reviewer", "rules: [security]\n")
    _role(vault, "writer")
    return vault


def run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_scan_and_validation(tmp_path):
    vault = _vault(tmp_path)
    rules, diags = scan_rules(vault)
    assert diags == [] and [r.name for r in rules] == ["legacy", "py-tests", "release", "review-checklist",
                                                       "security", "style"]
    tests = rules[1]
    assert tests.globs == ("tests/**/*.py",) and tests.priority == "should" and tests.roles is None
    assert rules[3].roles == ("reviewer",) and rules[5].activation == "always"
    assert validate_vault(vault) == []
    assert scan_rules(tmp_path / "none") == ([], [])


@pytest.mark.parametrize(("front", "code"), [
    ("name: other\ndescription: d\n", "rules.bad_name"),
    ("name: bad\n", "rules.missing_description"),
    ("name: bad\ndescription: d\nactivation: sometimes\n", "rules.bad_activation"),
    ("name: bad\ndescription: d\npriority: may\n", "rules.bad_priority"),
    ("name: bad\ndescription: d\nroles:\n  a: b\n", "rules.bad_list"),
    ("name: bad\ndescription: d\nactivation: globs\n", "rules.missing_globs"),
])
def test_broken_rules(tmp_path, front, code):
    folder = tmp_path / "rules/bad"
    folder.mkdir(parents=True)
    (folder / "RULE.md").write_text(f"---\n{front}---\nx\n", encoding="utf-8")
    rules, diags = scan_rules(tmp_path)
    assert rules == [] and [d["code"] for d in diags] == [code]
    with pytest.raises(SkillError) as err:
        find_rule(rules, diags, "bad")
    assert err.value.code == code
    assert code in [d["code"] for d in validate_vault(tmp_path)]


def test_unreadable_rule_and_cross_checks(tmp_path):
    (tmp_path / "rules/raw").mkdir(parents=True)
    (tmp_path / "rules/raw/RULE.md").write_bytes(b"\xff")
    _rule(tmp_path, "solo", "description: d\nroles: [ghost]\n")
    _role(tmp_path, "writer", "rules: [nothing]\n")
    rules, diags = scan_rules(tmp_path)
    assert [d["code"] for d in diags] == ["rules.missing_front_matter"]
    roles, _ = scan_roles(tmp_path)
    assert [(d["code"], d["severity"]) for d in rule_checks(rules, roles)] == [
        ("rules.unknown_role", "warning"), ("roles.unknown_rule", "warning")]
    with pytest.raises(SkillError) as err:
        find_rule(rules, diags, "ghost")
    assert err.value.code == "rules.not_found"


def test_rule_list_by_role(tmp_path):
    """Acceptance: ``rule list --role R`` = the ``always`` rules plus the rules of the role."""
    vault = _vault(tmp_path)
    v = ("--vault", str(vault))
    names = [r["name"] for r in run("rule", "list", *v, "--role", "reviewer")["result"]]
    assert names == ["review-checklist", "security", "style"]
    assert [r["name"] for r in run("rule", "list", *v, "--role", "writer")["result"]] == ["style"]
    conditional = [r["name"] for r in run("rule", "list", *v, "--role", "writer", "--conditional")["result"]]
    assert conditional == ["legacy", "py-tests", "release", "security", "style"]
    assert len(run("rule", "list", *v)["result"]) == 6
    run("disable", "rule", "style", *v, "--role", "writer", "--apply")
    assert run("rule", "list", *v, "--role", "writer")["result"] == []
    assert run("rule", "list", *v, "--role", "writer", "--all")["result"][0]["disabled"] is True
    assert len(run("rule", "list", *v, "--role", "reviewer")["result"]) == 3
    read = run("rule", "read", *v, "--name", "py-tests")["result"]
    assert read["content"].strip() == "Every test has one assert theme." and read["globs"] == ["tests/**/*.py"]
    assert run("rule", "read", *v, "--name", "ghost", code=1)["error"]["code"] == "rules.not_found"
    roles, _ = scan_roles(vault)
    rules, _ = scan_rules(vault)
    assert [r.name for r in rules_for_role(rules, roles[1])] == ["style"]


def test_render_and_splice(tmp_path):
    assert render_rules([], "cmd") == ""
    _rule(tmp_path, "empty", "description: Only a heading.\n", "")
    assert render_rules(scan_rules(tmp_path)[0], "cmd") == "## empty"
    text = "# Project\n\nIntro.\n"
    spliced = splice_rules(text, "A")
    assert spliced == f"# Project\n\nIntro.\n\n{BLOCK_BEGIN}\nA\n{BLOCK_END}\n" and block_body(spliced) == "A"
    assert splice_rules(spliced, "B").count("B") == 1 and block_body(splice_rules(spliced, "B")) == "B"
    assert splice_rules(spliced, "") == text
    assert splice_rules("", "A") == f"{BLOCK_BEGIN}\nA\n{BLOCK_END}\n"
    assert splice_rules(f"{BLOCK_BEGIN}\nA\n{BLOCK_END}\n", "") == ""
    middle = f"Top.\n\n{BLOCK_BEGIN}\nA\n{BLOCK_END}\n\nBottom.\n"
    assert splice_rules(middle, "") == "Top.\n\nBottom.\n"
    assert splice_rules(f"{BLOCK_BEGIN}\nA\n{BLOCK_END}\nTail.\n", "") == "Tail.\n"
    assert splice_rules("plain", "") == "plain" and block_body(f"{BLOCK_BEGIN} no end") is None


def test_projection_per_target(tmp_path):
    """Acceptance: a ``globs`` rule is masked in Claude Code and carries a scope note elsewhere."""
    root = tmp_path
    vault = _vault(root)
    (root / "AGENTS.md").write_text("# Project notes\n", encoding="utf-8")
    plan = plan_project(vault, root, ["claude", "opencode", "kilo"])
    claude, opencode, kilo = plan.targets
    assert claude.rules == {"legacy": ".claude/rules/_catalog.md", "py-tests": ".claude/rules/py-tests.md",
                            "release": ".claude/rules/_catalog.md", "security": ".claude/rules/_catalog.md",
                            "style": ".claude/rules/style.md"}
    assert set(opencode.rules) == set(claude.rules) and set(opencode.rules.values()) == {"AGENTS.md"}
    assert [op.op for op in opencode.ops if op.kind == "rules"] == ["modify"]
    assert not [op for op in kilo.ops if op.kind == "rules"] and kilo.rules == opencode.rules
    apply_project(plan)
    masked = (root / ".claude/rules/py-tests.md").read_text(encoding="utf-8")
    assert masked.startswith('---\npaths:\n  - "tests/**/*.py"\n---\n# py-tests (should)\n')
    assert "Applies to files" not in masked
    assert (root / ".claude/rules/style.md").read_text(encoding="utf-8") == "# style\n\nUse four spaces.\n"
    catalog = (root / ".claude/rules/_catalog.md").read_text(encoding="utf-8")
    assert "`release` (description): How to release." in catalog and "rule read --vault skills --name legacy" in catalog
    assert "review-checklist" not in catalog
    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.startswith("# Project notes\n\n" + BLOCK_BEGIN)
    assert "## py-tests (should)\n\nApplies to files matching `tests/**/*.py`." in agents
    assert "## style\n\nUse four spaces." in agents and "review-checklist" not in agents
    reviewer = (root / ".claude/agents/reviewer.md").read_text(encoding="utf-8")
    assert "## Rules\n\n### review-checklist\n\nCheck tests." in reviewer
    assert "`security` (description)" in reviewer and "### style" not in reviewer
    assert "## Rules" not in (root / ".opencode/agents/writer.md").read_text(encoding="utf-8")
    lock = read_mounts(vault)
    assert lock["claude"]["rules_dir"] == ".claude/rules" and set(lock["claude"]["rules"]) == {
        "_catalog", "py-tests", "style"}
    assert lock["opencode"]["rules_block"]["path"] == "AGENTS.md"
    assert lock["kilo"]["rules_block"] == lock["opencode"]["rules_block"]
    assert plan_project(vault, root, ["claude", "opencode", "kilo"]).empty


def test_rule_changes_edits_and_removal(tmp_path):
    root = tmp_path
    vault = root / "skills"
    _rule(vault, "style", "description: Code style.\n")
    apply_project(plan_project(vault, root, ["claude", "kilo"]))
    assert (root / "AGENTS.md").read_text(encoding="utf-8").startswith(BLOCK_BEGIN)
    v = ("--vault", str(vault))
    run("disable", "rule", "style", *v, "--target", "kilo", "--apply")
    plan = plan_project(vault, root, ["claude", "kilo"])
    assert [(op.op, op.path) for op in plan.targets[1].ops] == [("delete", "AGENTS.md")]
    assert plan.targets[0].ops == []
    apply_project(plan)
    assert not (root / "AGENTS.md").exists() and "kilo" not in read_mounts(vault)
    run("enable", "rule", "style", *v, "--target", "kilo", "--apply")
    apply_project(plan_project(vault, root, ["kilo"]))
    agents = root / "AGENTS.md"
    agents.write_text(agents.read_text(encoding="utf-8").replace("# Rules", "# Mine").replace(
        "## style", "## style edited"), encoding="utf-8")
    plan = plan_project(vault, root, ["kilo"])
    assert plan.targets[0].skipped == [{"rules": "kilo", "path": "AGENTS.md", "reason": "local_edit"}]
    assert [d["code"] for d in plan.diagnostics] == ["rules.block_edited"]
    assert plan.lock_after["kilo"]["rules_block"] == read_mounts(vault)["kilo"]["rules_block"]
    (vault / "rules/style/RULE.md").unlink()
    (vault / "rules/style").rmdir()
    plan = plan_project(vault, root, ["claude"])
    assert [(op.op, op.path) for op in plan.targets[0].ops] == [("delete", ".claude/rules/style.md")]


def test_unmanaged_block_and_shared_conflict(tmp_path):
    root = tmp_path
    vault = root / "skills"
    _rule(vault, "style", "description: Code style.\n")
    (root / "AGENTS.md").write_text(f"{BLOCK_BEGIN}\nhand-written\n{BLOCK_END}\n", encoding="utf-8")
    plan = plan_project(vault, root, ["opencode"])
    assert plan.targets[0].skipped[0]["reason"] == "unmanaged" and "opencode" not in plan.lock_after
    run("disable", "rule", "style", "--vault", str(vault), "--target", "opencode", "--apply")
    assert plan_project(vault, root, ["opencode"]).empty  # nothing wanted: a hand-written block stays
    run("enable", "rule", "style", "--vault", str(vault), "--target", "opencode", "--apply")
    (root / "AGENTS.md").unlink()
    run("disable", "rule", "style", "--vault", str(vault), "--target", "kilo", "--apply")
    with pytest.raises(SkillError) as err:
        plan_project(vault, root, ["opencode", "kilo"])
    assert err.value.code == "rules.shared_block"
    run("disable", "rule", "style", "--vault", str(vault), "--target", "opencode", "--apply")
    assert plan_project(vault, root, ["opencode", "kilo"]).empty


def test_rules_lock_shape(tmp_path):
    root = tmp_path
    vault = root / "skills"
    vault.mkdir()
    for bad in ({"dir": "d", "rules": {"x": 1}}, {"dir": "d", "rules_dir": 1},
                {"dir": "d", "rules_block": {"path": "AGENTS.md"}}):
        write_mounts(vault, {"claude": bad})
        with pytest.raises(SkillError) as err:
            plan_project(vault, root, ["claude"])
        assert err.value.code == "skills.lock_invalid"
