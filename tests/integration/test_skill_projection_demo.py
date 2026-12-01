"""Acceptance of skill-manager Task 14 on a copy of the demo vault (plan/skill-manager.md).

``project --target claude`` is idempotent on the demo, and a hand edit of a
mounted copy is reported as ``local_edit`` instead of being overwritten. The
demo itself is never written: the vault is copied into a temporary project.
"""

import json
import shutil
from pathlib import Path

from skill_manager import apply_project, plan_project

DEMO_SKILLS = Path(__file__).resolve().parents[2] / "demo" / "skills"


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
