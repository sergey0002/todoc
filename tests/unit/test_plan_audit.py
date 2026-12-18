"""Plan plan-audit-implementation, task 4: read-only plan audit core."""
from __future__ import annotations

import pytest

from todoc.application.plan_audit import build_plan_audit
from todoc.errors import ValidationError

DESCRIPTORS = {
    "plan": {"status_phases": {"active": "open", "done": "done"}},
    "idea": {"status_phases": {"planned": "open", "done": "done"}},
}


def _heading(title, line=1):
    return {"title": title, "level": 2, "line": line}


def test_plan_audit_collects_phases_roles_sections_and_done_collisions():
    docs = [
        {"document_id": "doc:plan/p.md", "path": "plan/p.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "active", "title": "План",
         "attributes": {"files_touched": ["src/x.py"], "covers": ["doc:ideas/i.md"], "related": ["[[old]]"]},
         "headings": [_heading("1. Критерии успеха", 20)]},
        {"document_id": "doc:ideas/i.md", "path": "ideas/i.md", "doc_type": "idea", "format": "markdown",
         "lifecycle_status": "done", "title": "Идея", "attributes": {}, "headings": []},
        {"document_id": "doc:plan/old.md", "path": "plan/old.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "done", "title": "Старый", "attributes": {"files_touched": ["src/x.py"]},
         "headings": []},
        {"document_id": "task:t", "path": "tasks/t.json", "doc_type": "task", "format": "json",
         "lifecycle_status": "done", "title": "Задача", "attributes": {}},
    ]
    records = [{"record_id": "task:t", "entity_type": "task", "path": "tasks/t.json", "data": {"status": "done"}}]
    relations = [{"type_id": "implements", "source_id": "task:t", "target_id": "doc:plan/p.md"}]
    texts = {"plan/p.md": "", "ideas/i.md": "", "plan/old.md": ""}
    report = build_plan_audit(docs, records, relations, [], DESCRIPTORS, texts, plan_id="doc:plan/p.md")
    roles = {item["id"]: item["role"] for item in report["related"]["items"]}
    assert roles["task:t"] == ["implementer"]
    assert roles["doc:ideas/i.md"] == ["covered_idea"]
    assert roles["doc:plan/old.md"] == ["sibling"]
    assert report["related"]["by_phase"]["done"] == 3
    assert report["sections"] == [{"doc": "doc:plan/p.md", "heading": "1. Критерии успеха", "line": 20}]
    assert report["collisions"]["done"] == [
        {"file": "src/x.py", "open": ["doc:plan/p.md"], "done": ["doc:plan/old.md"]}]


def test_plan_audit_groups_business_and_flags_superseded_dependency():
    docs = [
        {"document_id": "doc:plan/p.md", "path": "plan/p.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "active", "title": "План", "headings": [],
         "attributes": {"related": ["[[rule:no-funds-v1]]", "[[term:operator]]", "[[rule:no-funds-v2]]"]}},
        {"document_id": "doc:glossary/operator.md", "path": "glossary/operator.md", "doc_type": "glossary_entry",
         "format": "markdown", "lifecycle_status": "active", "title": "operator", "attributes": {}, "headings": []},
        {"document_id": "doc:records/rules/no-funds-v1.json", "path": "records/rules/no-funds-v1.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "v1", "attributes": {}},
        {"document_id": "doc:records/rules/no-funds-v2.json", "path": "records/rules/no-funds-v2.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "v2", "attributes": {}},
        {"document_id": "doc:records/terms/operator.json", "path": "records/terms/operator.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "operator", "attributes": {}},
    ]
    records = [
        {"record_id": "rule:no-funds-v1", "entity_type": "rule", "path": "records/rules/no-funds-v1.json",
         "data": {"status": "superseded", "statement": "старое"}},
        {"record_id": "rule:no-funds-v2", "entity_type": "rule", "path": "records/rules/no-funds-v2.json",
         "data": {"status": "active", "statement": "новое"}},
        {"record_id": "term:operator", "entity_type": "term", "path": "records/terms/operator.json",
         "data": {"status": "active", "definition": "роль"}},
    ]
    relations = [{"type_id": "supersedes", "source_id": "rule:no-funds-v2", "target_id": "rule:no-funds-v1"}]
    docs[0]["attributes"]["related"].append("[[doc:glossary/operator.md]]")
    texts = {"plan/p.md": "", "glossary/operator.md": ""}
    report = build_plan_audit(docs, records, relations, [], {}, texts, plan_id="doc:plan/p.md",
                              depth=2, stale=[{"path": "plan/p.md", "code": "staleness.dependency_changed"},
                                              {"path": "records/rules/no-funds-v1.json", "code": "x"}])
    groups = {item["id"]: (item["group"], item["phase"], item["pointer"]) for item in report["business"]["items"]}
    assert groups["rule:no-funds-v1"] == ("rule", "dropped", "/statement")
    assert groups["term:operator"] == ("term", "open", "/definition")
    assert report["business"]["by_group"]["rule"] == 2
    assert report["business"]["history"] == [{"from": "rule:no-funds-v2", "to": "rule:no-funds-v1"}]
    assert report["business"]["warnings"] == [
        {"code": "plan.audit_superseded_dependency", "id": "rule:no-funds-v1", "status": "superseded"}]
    assert report["stale"] == [{"path": "plan/p.md", "code": "staleness.dependency_changed"}]
    glossary = next(item for item in report["business"]["items"] if item["id"] == "doc:glossary/operator.md")
    assert (glossary["group"], glossary["pointer"]) == ("term", None)


def test_plan_audit_rejects_unknown_and_non_plan():
    with pytest.raises(ValidationError) as exc:
        build_plan_audit([], [], [], [], {}, {}, plan_id="doc:plan/gone.md")
    assert exc.value.code == "plan.audit_unknown"
    docs = [{"document_id": "doc:notes/n.md", "path": "notes/n.md", "doc_type": "note",
             "format": "markdown", "lifecycle_status": None, "title": "N", "attributes": {}, "headings": []}]
    with pytest.raises(ValidationError) as exc:
        build_plan_audit(docs, [], [], [], {}, {}, plan_id="doc:notes/n.md")
    assert exc.value.code == "plan.audit_not_plan"


def test_plan_audit_uses_roadmap_and_unresolved_warning():
    docs = [
        {"document_id": "doc:plan/r.md", "path": "plan/r.md", "doc_type": "roadmap", "format": "markdown",
         "lifecycle_status": "active", "title": "R", "attributes": {"derived_from": ["ideas/gone.md"]}, "headings": []},
    ]
    report = build_plan_audit(docs, [], [], [], DESCRIPTORS, {}, plan_id="doc:plan/r.md")
    assert report["plan"]["doc_type"] == "roadmap"
    assert report["unresolved"][0]["field"] == "derived_from"


def test_plan_audit_roles_derived_from_and_ignored_headings():
    docs = [
        {"document_id": "doc:plan/p.md", "path": "plan/p.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "active", "title": "P", "attributes": {}, "headings": []},
        {"document_id": "doc:idea/s.md", "path": "idea/s.md", "doc_type": "idea", "format": "markdown",
         "lifecycle_status": "planned", "title": "S", "attributes": {}, "headings": []},
        {"document_id": "doc:idea/d.md", "path": "idea/d.md", "doc_type": "idea", "format": "markdown",
         "lifecycle_status": "planned", "title": "D", "attributes": {}, "headings": []},
    ]
    relations = [
        {"type_id": "derived_from", "source_id": "doc:plan/p.md", "target_id": "doc:idea/s.md"},
        {"type_id": "derived_from", "source_id": "doc:idea/d.md", "target_id": "doc:plan/p.md"},
        {"type_id": "implements", "source_id": "doc:plan/p.md", "target_id": "doc:idea/s.md"},
        {"type_id": "custom", "source_id": "doc:plan/p.md", "target_id": "doc:idea/s.md"},
    ]
    report = build_plan_audit(docs, [], relations, [], DESCRIPTORS, {}, plan_id="doc:plan/p.md", depth=1)
    roles = {item["id"]: (item["role"], item["relation_types"]) for item in report["related"]["items"]}
    assert roles["doc:idea/s.md"] == (["custom", "implemented", "source"], ["custom", "derived_from", "implements"])
    assert roles["doc:idea/d.md"] == (["dependent"], ["derived_from"])
