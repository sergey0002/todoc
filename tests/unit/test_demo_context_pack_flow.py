"""Flow ``context-pack`` and its skills (wave 19, task 18 step 5, spec §4.20, AD-27)."""
from __future__ import annotations

import json
from pathlib import Path

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.agent_flows import graph_findings

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILLS = REPO_ROOT / "demo/projects/core/harness/skills"
PACKAGE = SKILLS / "process/context"
TEAM_TASK = REPO_ROOT / "demo/projects/todoc/records/agent_flows/team-task.json"
ROLE = REPO_ROOT / "demo/projects/core/harness/agents/context-manager.md"
STEP_SKILLS = {"gather": "process/context/context-gather", "write": "process/context/context-write",
               "refresh": "process/context/context-write", "verify": "process/context/context-verify"}
SECTIONS = ["When to Use", "Procedure", "Pitfalls", "Example", "Verification"]


def flow() -> dict:
    return json.loads((PACKAGE / "context-pack.json").read_text(encoding="utf-8"))


def test_flow_lives_with_its_skills_and_is_sound():
    value = flow()
    assert value["record_id"] == "agent_flow:context-pack" and graph_findings(value) == []
    nodes = {node["id"]: node for node in value["tree"]["nodes"]}
    assert {node_id: node["props"]["skill"] for node_id, node in nodes.items() if "skill" in node["props"]} \
        == STEP_SKILLS
    assert {node["props"].get("agent") for node in nodes.values() if node["type"] != "terminal"} \
        == {"context-manager"}
    assert all(node["props"].get("mode") != "ask-user" for node in nodes.values())
    loops = {(edge["from"], edge["to"]) for edge in value["tree"]["edges"]}
    assert ("q-pass", "refresh") in loops and ("q-exists", "refresh") in loops


def test_skills_follow_writing_skills():
    for name in ("context-gather", "context-write", "context-verify"):
        doc = parse_markdown((PACKAGE / name / "SKILL.md").read_text(encoding="utf-8"))
        fm = doc.front_matter
        assert fm["name"] == name and fm["doc_type"] == "agent_skill", name
        assert str(fm["description"]).startswith("Use when"), name
        assert [h.title for h in doc.headings if h.level == 2] == SECTIONS, name
    assert not (SKILLS / "process/task-context").exists()


def test_team_task_context_is_the_subflow():
    nodes = {node["id"]: node for node in json.loads(TEAM_TASK.read_text(encoding="utf-8"))["tree"]["nodes"]}
    context = nodes["context"]
    assert context["type"] == "subflow" and context["props"]["flow_id"] == "agent_flow:context-pack"
    assert context["props"]["agent"] == "context-manager" and "skill" not in context["props"]


def test_context_manager_role_uses_the_package():
    fm = parse_markdown(ROLE.read_text(encoding="utf-8")).front_matter
    assert set(fm["skills"]) >= {"process/context/context-gather", "process/context/context-write",
                                 "process/context/context-verify"}
    assert "process/task-context" not in fm["skills"]
    assert {"agent_flow:context-pack#gather", "agent_flow:team-task#context"} <= set(fm["flow_steps"])
