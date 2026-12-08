"""Demo kinds of team work (wave 18, task 4): ``task_context``, ``agent_role`` and ``task`` v2."""
from __future__ import annotations

import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[2]
TODOC = REPO_ROOT / "demo" / ".todoc"
PROMPT_OPS = {"create", "read", "edit", "delete"}


def _json(rel: str) -> dict:
    return json.loads((TODOC / rel).read_text(encoding="utf-8"))


def _doc_rule(doc_type: str) -> dict:
    rules = _json("rules/document-rules.json")["rules"]
    return next(rule for rule in rules if rule["assign"] == {"doc_type": doc_type})


def _template_sections(type_id: str) -> list[str]:
    text = (TODOC / "doc_types" / type_id / "template.md").read_text(encoding="utf-8")
    return re.findall(r"^## .+$", text, re.M)


def test_task_context_type() -> None:
    descriptor = _json("doc_types/task_context/type.json")
    sections = ["## Цель", "## Ограничения", "## Принятые решения", "## Факты и ссылки", "## Термины",
                "## Чего не делать", "## Открытые вопросы"]
    assert descriptor["required_sections"] == sections and _template_sections("task_context") == sections
    assert descriptor["allowed_statuses"] == ["active", "superseded"] and "НЕ применять" in descriptor["description"]
    assert set(descriptor["prompts"]) == PROMPT_OPS
    schema = _json("doc_types/task_context/schema.json")
    validator = Draft202012Validator(schema)
    assert validator.is_valid({"plan": "doc:projects/p/plan/a/a.md", "derived_from": ["r.md#x@sha256:1"]})
    assert not validator.is_valid({"derived_from": []})
    assert not validator.is_valid({"plan": "plan/a/a.md"})
    rule = _doc_rule("task_context")
    assert rule["id"] == "fm-task-context" and rule["priority"] == 200


def test_agent_role_type() -> None:
    descriptor = _json("doc_types/agent_role/type.json")
    sections = ["## Роль", "## Что получаешь", "## Что отдаёшь", "## Скилы", "## Запреты"]
    assert descriptor["required_sections"] == sections and _template_sections("agent_role") == sections
    assert descriptor["allowed_statuses"] == ["active", "deprecated"] and set(descriptor["prompts"]) == PROMPT_OPS
    schema = _json("doc_types/agent_role/schema.json")
    props = schema["properties"]
    assert props["mode"]["enum"] == ["primary", "subagent", "all"]
    assert props["model_class"]["enum"] == ["smart", "cheap", "free"]
    assert props["permission_edit"]["enum"] == props["permission_bash"]["enum"] == ["allow", "ask", "deny"]
    validator = Draft202012Validator(schema)
    good = {"description": "Пишет код.", "mode": "subagent", "model_class": "cheap", "temperature": 0.2, "steps": 40,
            "permission_edit": "allow", "permission_task": ["tester"], "flow_steps": ["agent_flow:team-task#implement"]}
    assert validator.is_valid(good)
    for bad in ({**good, "mode": "boss"}, {**good, "model_class": "huge"}, {**good, "permission_bash": "maybe"},
                {**good, "steps": 0}, {k: v for k, v in good.items() if k != "description"}):
        assert not validator.is_valid(bad), bad
    assert _doc_rule("agent_role")["id"] == "fm-agent-role"


def _task_validator() -> Draft202012Validator:
    return Draft202012Validator(_json("entity_types/task/schema.json"))


def test_task_v2_dependent_required() -> None:
    validator = _task_validator()
    tracker = {"schema_version": 1, "record_id": "task:t1", "entity_type": "task", "title": "Снимок трекера"}
    plan_task = {**tracker, "plan": "doc:p/plan/a/a.md", "context": "doc:p/plan/a/context.md",
                 "plan_section": "Задача 1", "agent": "coder", "files": {"modify": ["src/x.py"]},
                 "steps": [{"text": "Сделать", "verify": "pytest", "expected": "PASS", "done": False}]}
    assert validator.is_valid(tracker) and validator.is_valid(plan_task)
    assert not validator.is_valid({k: v for k, v in plan_task.items() if k != "steps"})
    assert not validator.is_valid({**plan_task, "steps": [{"text": "Сделать", "verify": "pytest"}]})
    assert not validator.is_valid({**plan_task, "files": {"other": []}})
    assert not validator.is_valid({**plan_task, "agent": "Coder"})
    views = _json("entity_types/task/type.json")["views"]["summary"]
    assert views[-2:] == ["plan", "agent"]


def test_old_tasks_still_valid() -> None:
    validator = _task_validator()
    tasks = [path for path in (REPO_ROOT / "demo").rglob("*.json")
             if ".todoc" not in path.parts and '"entity_type": "task"' in path.read_text(encoding="utf-8")]
    assert tasks
    for path in tasks:
        errors = [error.message for error in validator.iter_errors(json.loads(path.read_text(encoding="utf-8")))]
        assert errors == [], (path, errors)
