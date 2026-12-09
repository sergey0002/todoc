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


def doc(path, doc_type, doc_id=None, headings=(), **attributes):
    return {"document_id": doc_id or f"doc:{path}", "path": path, "doc_type": doc_type, "format": "markdown",
            "headings": [{"title": title, "level": 2} for title in headings], "attributes": attributes}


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


def run(documents=None, records=(), body_chars=None, placeholders=None):
    return planning.planning_diagnostics(DS, base_docs() if documents is None else documents, FOLDERS,
                                         list(records), body_chars or {}, placeholders or {})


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
    assert codes(diags) == ["context.too_long"] and diags[0]["severity"] == "warning"
    assert diags[0]["location"] == {"chars": 8001, "max": 8000, "synonym": "planning.context_too_long"}
    assert planning.SYNONYMS == {"planning.context_too_long": "context.too_long"}


@pytest.mark.parametrize("budget, limit", [("6000", 6000), (6000, 6000), ("много", 8000), (None, 8000), (True, 8000)])
def test_context_budget_sets_limit(budget, limit):
    path = "projects/p/contexts/c.md"
    docs = base_docs() + [doc(path, "task_context", budget=budget)]
    assert run(docs, body_chars={path: limit}) == []
    diags = run(docs, body_chars={path: limit + 1})
    assert codes(diags) == ["context.too_long"] and diags[0]["location"]["max"] == limit


def _subject_docs(*subject, plan=None):
    attrs = {"subject": list(subject)} if subject else {}
    if plan is not None:
        attrs["plan"] = plan
    return base_docs() + [doc("projects/p/contexts/c.md", "task_context", **attrs)]


QUEUE = {"record_id": "work_queue:q", "entity_type": "work_queue", "path": "projects/p/queues/q.json", "data": {}}


def test_context_subject_resolves():
    docs = _subject_docs("doc:projects/p/plan/a/a.md", "task:1", "work_queue:q#implement", "doc:projects/p/plan/a/a.md#Цель",
                         "doc:projects/p/plan/a/a.md#Задача 1: старт", plan="doc:projects/p/plan/a/a.md")
    assert run(docs, records=[task(), QUEUE]) == []


def test_context_subject_unresolved_each():
    missing = ["doc:projects/p/nope.md", "task:nope", "doc:projects/p/plan/a/a.md#Нет такого", "  "]
    docs = _subject_docs("task:1", *missing, plan="doc:projects/p/plan/zzz/zzz.md")
    diags = run(docs, records=[task()])
    assert codes(diags) == ["context.subject_unresolved"] * 5 and {d["severity"] for d in diags} == {"error"}
    assert [d["location"] for d in diags] == [{"field": "plan", "value": "doc:projects/p/plan/zzz/zzz.md"}] + [
        {"field": "subject", "value": value} for value in missing]
    assert "doc:" in diags[1]["message"] and len({d["id"] for d in diags}) == 5


def test_context_subject_string_and_junk():
    docs = base_docs() + [doc("projects/p/contexts/c.md", "task_context", subject="task:nope"),
                          doc("projects/p/contexts/d.md", "task_context", subject=5, plan=["x"])]
    diags = run(docs, records=[task()])
    assert [(d["path"], d["location"]["value"]) for d in diags] == [("projects/p/contexts/c.md", "task:nope")]


def test_context_placeholder_error():
    path = "projects/p/contexts/c.md"
    docs = base_docs() + [doc(path, "task_context")]
    assert run(docs, placeholders={path: []}) == []
    diags = run(docs, placeholders={path: [12, 16]})
    assert codes(diags) == ["context.placeholder"] and diags[0]["severity"] == "error"
    assert diags[0]["location"] == {"lines": [12, 16]} and "12" in diags[0]["message"]


def test_context_anchor_unhashed_warning():
    path = "projects/p/contexts/c.md"
    anchors = ["r.md#section:X", "r.md#section:Y@sha256:abc", "c.md@sha256:", 5, "r.md#/meta@md5:1"]
    diags = run(base_docs() + [doc(path, "task_context", derived_from=anchors)])
    assert codes(diags) == ["context.anchor_unhashed"] and diags[0]["severity"] == "warning"
    assert diags[0]["location"] == {"anchors": ["r.md#section:X", "c.md@sha256:", "r.md#/meta@md5:1"]}
    assert run(base_docs() + [doc(path, "task_context", derived_from="r.md#section:X")])[0]["location"] == {
        "anchors": ["r.md#section:X"]}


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
    assert set(planning.CODES) - planning.NON_BLOCKING == {"context.too_long", "context.anchor_unhashed",
                                                      "planning.wave_duplicate"}  # warnings
    assert {"context.subject_unresolved", "context.placeholder"} <= planning.NON_BLOCKING
    diags = [{"code": code, "severity": "error"} for code in sorted(planning.NON_BLOCKING)]
    diags.append({"code": "other", "severity": "error"})
    assert [d["code"] for d in blocking_errors(diags)] == ["other"]


def test_wave_duplicate_warns_each_plan_of_one_roadmap():
    """Plan slug-ids-instead-of-numbers, задача 9: the wave number is an attribute, two plans with one wave warn."""
    docs = [doc("projects/p/plan/x.md", "plan", wave=18, roadmap="doc:projects/p/plan/r.md"),
            doc("projects/p/archive/plan/y.md", "plan", wave="18", roadmap="doc:projects/p/plan/r.md"),
            doc("projects/p/plan/z.md", "plan", wave=18, roadmap="doc:projects/p/plan/other.md"),
            doc("projects/q/plan/w.md", "plan", wave=18),
            doc("projects/q/plan/v.md", "plan", wave=18),  # no roadmap: not a wave series
            doc("projects/p/plan/n.md", "plan", wave="не число"),
            doc("projects/p/plan/t.md", "plan", wave=True),
            doc("projects/p/ideas/i.md", "idea", wave=18, roadmap="doc:projects/p/plan/r.md")]
    found = [d for d in planning.planning_diagnostics(DS, docs, FOLDERS, [], {}) if d["code"] == planning.WAVE_DUPLICATE]
    assert [(d["path"], d["severity"], d["location"]["others"]) for d in found] == [
        ("projects/p/archive/plan/y.md", "warning", ["projects/p/plan/x.md"]),
        ("projects/p/plan/x.md", "warning", ["projects/p/archive/plan/y.md"]),
    ]
    assert planning.WAVE_DUPLICATE in planning.CODES
