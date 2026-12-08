"""Acceptance of skill-manager Task 14 on a copy of the demo vault (plan/skill-manager.md).

``project --target claude`` is idempotent on the demo, and a hand edit of a
mounted copy is reported as ``local_edit`` instead of being overwritten. The
demo itself is never written: the vault is copied into a temporary project.
"""

import json
import shutil
from pathlib import Path

from skill_manager import apply_project, plan_project

DEMO_SKILLS = Path(__file__).resolve().parents[2] / "demo" / "projects" / "core" / "harness" / "skills"


def _project(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "project"
    vault = root / "skills"
    shutil.copytree(DEMO_SKILLS, vault)
    (vault / ".skill-manager").mkdir(exist_ok=True)
    (vault / ".skill-manager" / "profile.json").write_text(json.dumps({
        "schema_version": 1,
        "visibility": {"brainstorming": "user-only", "writing-skills": "off"},
        "targets": {"claude": {"mount": {"systematic-debugging": "copy", "brainstorming": "shim",
                                         "writing-skills": "shim", "jira-fetch": "dispatch",
                                         "legacy-deploy": "copy"}}},
    }), encoding="utf-8")
    return root, vault


def test_project_claude_on_demo_is_idempotent_and_keeps_local_edits(tmp_path):
    root, vault = _project(tmp_path)
    first = plan_project(vault, root, ["claude"])
    target = first.targets[0]
    assert target.mounts == {"brainstorming": "shim", "systematic-debugging": "copy", "writing-skills": "shim"}
    assert [d["code"] for d in first.diagnostics] == ["skills.mount_muted"]
    assert target.budget["over"] is False and target.budget["budget_chars"] == 8000
    apply_project(first)
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings == {"skillOverrides": {"brainstorming": "user-invocable-only", "writing-skills": "off"}}
    assert not (root / ".claude/skills/jira-fetch").exists()

    repeat = plan_project(vault, root, ["claude"])
    assert repeat.empty and repeat.targets[0].ops == [] and repeat.targets[0].skipped == []

    mounted = root / ".claude/skills/systematic-debugging/SKILL.md"
    mounted.write_text(mounted.read_text(encoding="utf-8") + "\nLocal note.\n", encoding="utf-8")
    edited = plan_project(vault, root, ["claude"])
    assert edited.empty
    assert edited.targets[0].skipped == [{"skill": "systematic-debugging",
                                          "path": ".claude/skills/systematic-debugging/SKILL.md",
                                          "reason": "local_edit"}]
    apply_project(edited)
    assert mounted.read_text(encoding="utf-8").endswith("Local note.\n")


def test_reviewer_role_on_demo(tmp_path):
    """Task 15: the reviewer role sees the 3 skills of coding/review and nothing else."""
    from fnmatch import fnmatchcase

    from click.testing import CliRunner
    from skill_manager.cli import main

    root, vault = _project(tmp_path)
    role = vault / "roles" / "reviewer"
    role.mkdir(parents=True)
    (role / "ROLE.md").write_text('---\nname: reviewer\ndescription: Reviews changes.\nskills: ["coding/review/*"]\n'
                                  "---\nReview the current changes.\n", encoding="utf-8")

    def run(*args: str, code: int = 0) -> dict:
        result = CliRunner().invoke(main, [*args, "--vault", str(vault)])
        assert result.exit_code == code, result.output
        return json.loads(result.stdout)

    tree = run("tree", "--role", "reviewer")["result"]
    assert [s["path"] for s in tree["skills"]] == ["coding/review/adr", "coding/review/code-review",
                                                   "coding/review/security-review"]
    refused = run("read", "--role", "reviewer", "--path", "docs/jira-fetch", code=4)
    assert refused["error"]["code"] == "roles.skill_not_allowed"

    apply_project(plan_project(vault, root, ["opencode"]))
    agent = (root / ".opencode/agents/reviewer.md").read_text(encoding="utf-8")
    rules = []
    for block in agent.split("  - action: skill\n")[1:]:
        resource, effect = (line.split(": ", 1)[1] for line in block.splitlines()[:2])
        rules.append((json.loads(resource), effect))
    assert rules[0] == ("*", "deny")

    def effect(name: str) -> str:
        return [e for resource, e in rules if fnmatchcase(name, resource)][-1]  # the last matching rule wins

    names = {s["name"]: s["path"] for s in run("tree", "--all", "--max-depth", "9")["result"]["skills"]}
    assert len(names) == len(list(DEMO_SKILLS.rglob("SKILL.md"))) >= 32  # grows with the BMAD skills
    for name, path in names.items():
        assert effect(name) == ("allow" if path.startswith("coding/review/") else "deny"), name
