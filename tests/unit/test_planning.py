"""Plan folder checks (wave 18, task 3): one task context, resolvable task refs, task placement (AD-26)."""
from __future__ import annotations

import pytest

from todoc.application import planning
from todoc.application.placement import blocking_errors

DS = "ds"
FOLDERS = [
    {"path": "projects/p/plan", "dir_type": "plan"},
    {"path": "projects/p/plan/a", "dir_type": "plan_folder"},
    {"path": "projects/p/plan/a/tasks", "dir_type": "tasks"},
    {"path": "projects/p/plan/b", "dir_type": "plan_folder"},
    {"path": "projects/p/plan/b/tasks", "dir_type": "tasks"},
    {"path": "projects/core/harness/agents", "dir_type": "agents"},
    {"path": "projects/p/harness/agents", "dir_type": "agents"},
    {"path": "projects/q/harness/agents", "dir_type": "agents"},
]


def doc(path, doc_type, doc_id=None, headings=()):
    return {"document_id": doc_id or f"doc:{path}", "path": path, "doc_type": doc_type, "format": "markdown",
            "headings": [{"title": title, "level": 2} for title in headings]}


def base_docs():
    return [
        doc("projects/p/plan/a/a.md", "plan", headings=("Задача 1: старт", "Цель")),
        doc("projects/p/plan/a/context.md", "task_context"),
        doc("projects/p/plan/b/b.md", "plan", headings=("Задача 1: другое",)),
        doc("projects/p/plan/a/notes.md", "note"),
        doc("projects/core/harness/agents/coder.md", "agent_role"),
        doc("projects/p/harness/agents/local.md", "agent_role"),
        doc("projects/q/harness/agents/stranger.md", "agent_role"),
    ]


def task(path="projects/p/plan/a/tasks/01-x.json", **overrides):
    data = {"record_id": "task:1", "entity_type": "task", "plan": "doc:projects/p/plan/a/a.md",
            "context": "doc:projects/p/plan/a/context.md", "plan_section": "Задача 1: старт", "agent": "coder"}
    data.update(overrides)
    data = {k: v for k, v in data.items() if v is not None}
    return {"record_id": data["record_id"], "entity_type": "task", "path": path, "data": data}


def run(documents=None, records=(), body_chars=None):
    return planning.planning_diagnostics(DS, base_docs() if documents is None else documents, FOLDERS,
                                         list(records), body_chars or {})


def codes(diags):
    return [d["code"] for d in diags]


def test_single_context_ok():
    assert run() == []


def test_context_duplicate_both_reported():
    docs = base_docs() + [doc("projects/p/plan/a/research/context-2.md", "task_context")]
    diags = run(docs)
    assert codes(diags) == ["planning.context_duplicate"] * 2
    assert {d["path"] for d in diags} == {"projects/p/plan/a/context.md", "projects/p/plan/a/research/context-2.md"}
    first = next(d for d in diags if d["path"] == "projects/p/plan/a/context.md")
    assert first["severity"] == "error" and first["location"]["others"] == ["projects/p/plan/a/research/context-2.md"]


def test_context_outside_plan_folder_not_grouped():
    docs = base_docs() + [doc("projects/p/notes/c1.md", "task_context"), doc("projects/p/notes/c2.md", "task_context")]
    assert run(docs) == []


def test_context_too_long_warning():
    path = "projects/p/plan/a/context.md"
    assert run(body_chars={path: planning.CONTEXT_MAX_CHARS}) == []
    diags = run(body_chars={path: planning.CONTEXT_MAX_CHARS + 1})
    assert codes(diags) == ["planning.context_too_long"] and diags[0]["severity"] == "warning"
    assert diags[0]["location"] == {"chars": 8001, "max": 8000}


def test_task_without_plan_not_checked():
    record = task(path="projects/p/tasks/jira-1.json", plan=None, context="doc:nowhere", agent="nobody")
    assert run(records=[record]) == []
    assert run(records=[{"record_id": "x", "entity_type": "idea", "path": "x.json", "data": {"plan": "doc:z"}}]) == []


def test_task_refs_resolved_ok():
    assert run(records=[task(), task(plan_section="## Задача 1: старт ", agent="local")]) == []


@pytest.mark.parametrize("field, value", [
    ("plan", "doc:projects/p/plan/zzz/zzz.md"),
    ("context", "doc:projects/p/plan/a/missing.md"),
    ("context", "doc:projects/p/plan/a/notes.md"),
    ("plan_section", "Задача 9: нет такой"),
    ("agent", "stranger"),
])
def test_task_ref_unresolved_each_field(field, value):
    diags = [d for d in run(records=[task(**{field: value})]) if d["code"] == "planning.task_ref_unresolved"]
    assert len(diags) == 1 and diags[0]["severity"] == "error"
    assert diags[0]["location"] == {"field": field, "value": value}


def test_task_ref_non_string_fields_ignored():
    assert run(records=[task(context=5, plan_section=["x"], agent=None)]) == []


def test_task_misplaced_fix():
    record = task(path="projects/p/plan/a/tasks/01-x.json", plan="doc:projects/p/plan/b/b.md",
                  plan_section="Задача 1: другое")
    diags = run(records=[record])
    assert codes(diags) == ["planning.task_misplaced"]
    fix = diags[0]["suggested_fixes"][0]
    assert fix["replacement"].startswith("mv projects/p/plan/a/tasks/01-x.json projects/p/plan/b/tasks/01-x.json")
    assert fix["autofixable"] is False and diags[0]["location"]["expected_folder"] == "projects/p/plan/b/tasks"


def test_task_in_plan_folder_root_misplaced():
    diags = run(records=[task(path="projects/p/plan/a/01-x.json")])
    assert codes(diags) == ["planning.task_misplaced"]


def test_task_of_unfolded_plan_suggests_folderize():
    docs = base_docs() + [doc("projects/p/plan/flat.md", "plan", headings=("Цель",))]
    diags = run(docs, records=[task(path="projects/p/plan/a/tasks/02.json", plan="doc:projects/p/plan/flat.md",
                                    plan_section="Цель")])
    assert codes(diags) == ["planning.task_misplaced"]
    assert diags[0]["location"]["expected_folder"] == "projects/p/plan/flat/tasks"
    assert "folderize" in diags[0]["message"]


def test_plan_folder_of():
    types = {f["path"]: f["dir_type"] for f in FOLDERS}
    assert planning.plan_folder_of("projects/p/plan/a/tasks/01.json", types) == "projects/p/plan/a"
    assert planning.plan_folder_of("projects/p/plan/x.md", types) is None
    assert planning.plan_folder_of("top.md", types) is None


def test_role_names_project_override():
    docs = base_docs()
    assert planning.role_names(docs, "p") == {"coder", "local"}
    assert planning.role_names(docs, "q") == {"coder", "stranger"}
    assert planning.role_names(docs, None) == {"coder"}
    flat = [doc("harness/agents/solo.md", "agent_role"), doc("harness/agents/x.md", "note")]
    assert planning.role_names(flat, None) == {"solo"}


def test_planning_codes_non_blocking():
    assert set(planning.CODES) - planning.NON_BLOCKING == {"planning.context_too_long"}  # a warning anyway
    diags = [{"code": code, "severity": "error"} for code in sorted(planning.NON_BLOCKING)]
    diags.append({"code": "other", "severity": "error"})
    assert [d["code"] for d in blocking_errors(diags)] == ["other"]
