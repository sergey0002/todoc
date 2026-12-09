"""Flow ``team-task`` and roles on flow steps (wave 18, task 8)."""
from __future__ import annotations

import json
from pathlib import Path

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.agent_flows import graph_findings

REPO_ROOT = Path(__file__).resolve().parents[2]
FLOWS = REPO_ROOT / "demo/projects/todoc/records/agent_flows"
AGENTS = REPO_ROOT / "demo/projects/core/harness/agents"
#: A flow used by one package of skills lives in the package folder (spec §4.16): context-pack, doc-intake.
SKILL_FLOWS = REPO_ROOT / "demo/projects/core/harness/skills"
TEAM_NODES = {"research": "researcher", "context": "context-manager", "plan": "planner", "split": "planner",
              "audit": "auditor", "q-audit": "orchestrator", "implement": "coder", "review": "reviewer",
              "test": "tester", "accept": "orchestrator"}
TASK_EXEC_ROLES = {"entry-audit": "coder", "implement": "coder", "verify": "coder", "fix": "coder",
                   "report": "coder", "q-adjust": "orchestrator", "adjust": "planner"}


def flow(name: str) -> dict:
    path = FLOWS / f"{name}.json"
    if not path.is_file():
        path = next(SKILL_FLOWS.glob(f"**/{name}.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def nodes(value: dict) -> dict[str, dict]:
    return {node["id"]: node for node in value["tree"]["nodes"]}


def test_team_task_nodes_and_roles():
    value = flow("team-task")
    assert value["record_id"] == "agent_flow:team-task" and graph_findings(value) == []
    found = nodes(value)
    workers = {node_id: node for node_id, node in found.items() if node["type"] != "terminal"}
    assert {node_id: node["props"]["agent"] for node_id, node in workers.items()} == TEAM_NODES
    assert {node_id for node_id, node in found.items() if node["type"] == "terminal"} == {"done", "stopped"}
    assert found["research"]["props"]["flow_id"] == "agent_flow:deep-research"
    assert found["implement"]["props"]["flow_id"] == "agent_flow:task-exec"
    assert found["context"]["props"]["flow_id"] == "agent_flow:context-pack"
    assert found["audit"]["props"]["skill"] == "process/task-audit"


def test_only_orchestrator_asks_the_human():
    value = flow("team-task")
    asking = [node["id"] for node in value["tree"]["nodes"] if node.get("props", {}).get("mode") == "ask-user"]
    assert asking == ["q-audit"] and nodes(value)["q-audit"]["props"]["agent"] == "orchestrator"
    targets = {edge["to"] for edge in value["tree"]["edges"] if edge["from"] == "q-audit"}
    assert targets == {"implement", "plan", "split", "stopped"}


def test_task_exec_roles():
    found = nodes(flow("task-exec"))
    assert {node_id: node["props"]["agent"] for node_id, node in found.items()
            if "agent" in node.get("props", {})} == TASK_EXEC_ROLES


def test_role_flow_steps_resolve():
    for path in sorted(AGENTS.glob("*.md")):
        steps = parse_markdown(path.read_text(encoding="utf-8")).front_matter.get("flow_steps") or []
        assert steps, path.name
        for step in steps:
            flow_id, _, node_id = step.partition("#")
            value = flow(flow_id.split(":", 1)[1])
            assert node_id in nodes(value), step
            assert nodes(value)[node_id]["props"]["agent"] == path.stem, step
