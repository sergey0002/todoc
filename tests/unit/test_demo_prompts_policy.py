from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_all_56_demo_types_have_edit_prompt_without_mandatory_patch_file() -> None:
    type_dirs = sorted((REPO_ROOT / "demo" / ".todoc" / "doc_types").iterdir()) + sorted(
        (REPO_ROOT / "demo" / ".todoc" / "entity_types").iterdir()
    )
    type_dirs = [d for d in type_dirs if d.is_dir()]
    assert len(type_dirs) == 77  # + agent_flow, agentflow_doc; + 12 code documentation types (plan code-documentation-sdd, wave 1); + change_proposal, change_tasks (bug-change-open-archive-schema-violating-files); − export (wave 1 of agent-friendly-product-spec); + explanation (wave 2); + task_context, agent_role (wave 18); + work_queue (queues types install, team-task rehearsal)

    offenders: list[str] = []
    for tdir in type_dirs:
        edit_md = tdir / "prompts" / "edit.md"
        assert edit_md.is_file(), f"Missing edit.md in {tdir}"
        text = edit_md.read_text(encoding="utf-8")
        if "--patch-file" in text:
            offenders.append(str(edit_md.relative_to(REPO_ROOT)))
        if tdir.name not in {"export", "flow_doc"}:
            assert "todoc sync" in text, f"{edit_md} must instruct running todoc sync"
    assert offenders == [], f"Prompts still mandating --patch-file: {offenders}"


def test_rules_contracts_and_skills_reference_todoc_sync_without_patch_file_mandate() -> None:
    for rel in (
        "AGENTS.md",
        "SKILL.md",
        "demo/projects/core/harness/skill/SKILL.md",
        "demo/projects/todoc/references/agent-contract.md",
        "demo/projects/core/harness/skills/docs/todoc-docs/SKILL.md",
        "demo/projects/core/harness/skills/process/todoc-capture/SKILL.md",
        "demo/projects/core/harness/skills/process/todoc-plan/SKILL.md",
        "demo/projects/core/harness/skills/process/todoc-execute/SKILL.md",
        "demo/projects/core/harness/skills/docs/software/doc-flow-capture/SKILL.md",
        "demo/projects/core/harness/skills/docs/software/doc-spec-write/SKILL.md",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "todoc sync" in text, f"{rel} must document todoc sync"


def test_agent_contract_mentions_project_start() -> None:
    """Plan multi-project task 18: the session starts with the project window."""
    text = (REPO_ROOT / "demo" / "projects" / "todoc" / "references" / "agent-contract.md").read_text(encoding="utf-8")
    assert "todoc project show" in text
    assert "result.groups" in text
    for needle in ("project.core_readonly", "migrate-flat", "note:billing-", "projects/core/"):
        assert needle in text, needle


def test_home_mentions_projects_layout() -> None:
    text = (REPO_ROOT / "demo" / "projects" / "todoc" / "HOME.md").read_text(encoding="utf-8")
    assert "projects/<slug>" in text
    assert "migrate-flat" in text


def test_readme_and_dispatcher_skill_describe_projects() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "projects/<slug>" in readme and "migrate-flat" in readme
    skill = (REPO_ROOT / "src" / "todoc" / "data" / "agent-skill" / "todoc" / "SKILL.md").read_text(encoding="utf-8")
    for needle in ("todoc project show", "migrate-flat", "--if-hash"):
        assert needle in skill, needle
