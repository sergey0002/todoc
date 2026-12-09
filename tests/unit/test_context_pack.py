"""Context package draft builder (wave 19, task 18 step 4): helpers and edge cases of ``build_pack``."""
from __future__ import annotations

import json
from pathlib import Path

from todoc.application import context_pack as cp


def test_template_hints_first_comment_per_section():
    text = "# {title}\n\n<!-- intro -->\n\n## A\n\n<!-- ЗАПОЛНИ: a -->\n<!-- second -->\n\n## B\n\nтекст\n"
    assert cp.template_hints(text) == {"A": "<!-- ЗАПОЛНИ: a -->"}
    assert cp.template_hints(None) == {}


def test_first_paragraph_rules():
    assert cp.first_paragraph(["> callout", "", "**Файлы:**", "- x", "", "Суть", "дела", "", "ещё"]) == "Суть дела"
    assert cp.first_paragraph(["intro", "**Цель:** сделать x", "**Стек:** y"]) == "**Цель:** сделать x"
    assert cp.first_paragraph(["| a | b |", "<!-- c -->", "# h"]) == ""
    long = cp.first_paragraph(["я" * (cp.QUOTE_MAX + 50)])
    assert len(long) == cp.QUOTE_MAX and long.endswith("…")


def test_section_of_heading():
    assert cp.section_of_heading("2. Вне скоупа") == cp.LIMITS
    assert cp.section_of_heading("Задача 3: что-то") is None


def test_draft_deduplicates():
    draft = cp.Draft()
    draft.add(cp.FACTS, "- a", "x@sha256:1")
    draft.add(cp.FACTS, "- a", "y@sha256:2")
    assert draft.lines[cp.FACTS] == [("- a", "x@sha256:1")]


def test_inert_placeholders():
    assert cp.inert("код {title} и {other}") == "код {\u2060title} и {other}"


def test_slug_and_target():
    home = {"id": "doc:home", "kind": "document", "path": "projects/p/README.md", "doc_type": None}
    assert cp.subject_slug(home) == "p" and cp.target_path(home, "onboarding") == (
        "projects/p/contexts/p-onboarding.md", False)
    flat_plan = {"id": "doc:plan/a.md", "kind": "document", "path": "plan/a.md", "doc_type": "plan"}
    assert cp.target_path(flat_plan, "review") == ("contexts/a-review.md", False)
    record = {"id": "change:c-1", "kind": "record", "path": "changes/c-1/change.json"}
    assert cp.target_path(record, "handoff") == ("contexts/c-1-handoff.md", False)


def test_fit_stops_at_first_overflow():
    draft = cp.Draft()
    draft.add(cp.GOAL, "- " + "a" * 50, "g@sha256:1")
    draft.add(cp.FACTS, "- " + "b" * 400, "f@sha256:2")
    draft.add(cp.WHERE, "- c", "w@sha256:3")
    items = lambda text: text.count("\n- ") * 100  # noqa: E731 - a line costs 100
    fitted = cp.fit("T", "intro", draft, {}, budget=cp._OMITTED_RESERVE + 300, measure=items)
    assert fitted["omitted"] == 0 and fitted["derived_from"] == ["g@sha256:1", "f@sha256:2", "w@sha256:3"]
    tight = cp.fit("T", "intro", draft, {}, budget=cp._OMITTED_RESERVE + 150, measure=items)
    assert tight["lines"][cp.GOAL] and not tight["lines"][cp.FACTS] and not tight["lines"][cp.WHERE]
    assert tight["omitted"] == 2 and tight["derived_from"] == ["g@sha256:1"]


def _doc(path, title, doc_type=None, headings=(), fmt="markdown"):
    return {"document_id": f"doc:{path}", "path": path, "doc_type": doc_type, "title": title, "format": fmt,
            "headings": [dict(h) for h in headings], "attributes": {}, "tags": [], "archived": False}


def _payload(documents, records=(), mentions=()):
    return {"documents": list(documents), "records": list(records), "relations": [], "mentions": list(mentions)}


def _put(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


def test_unknown_subject(tmp_path):
    assert cp.build_pack(tmp_path, _payload([]), "doc:nope") == {"error": "context.subject_unresolved",
                                                                  "subject": "doc:nope"}


def test_document_statement_heading_without_text(tmp_path):
    text = "# T\n\nВводный абзац.\n\n## Сводка\n\n<!-- пусто -->\n\n## Вопросы\n\nКто решает?\n"
    _put(tmp_path, "a.md", text)
    headings = [{"title": "T", "level": 1, "line": 1}, {"title": "Сводка", "level": 2, "line": 5},
                {"title": "Вопросы", "level": 2, "line": 9}]
    pack = cp.build_pack(tmp_path, _payload([_doc("a.md", "T", headings=headings)]), "a.md", purpose="research",
                         as_of=None)
    sections = pack["sections"]
    assert sections[cp.STATEMENT] == ["- «Сводка» — `a.md#Сводка`.", "> Вводный абзац.\n\n— `a.md`."]
    assert sections[cp.QUESTIONS] == ["- «Вопросы» — `a.md#Вопросы`."]
    assert "as_of" not in pack["attributes"] and pack["attributes"]["prepared_for"]["role"] == "researcher"


def test_document_without_text_and_json_document(tmp_path):
    _put(tmp_path, "empty.md", "# Пусто\n")
    _put(tmp_path, "data.json", "{}\n")
    docs = [_doc("empty.md", "Пусто", headings=[{"title": "Пусто", "level": 1, "line": 1}]),
            _doc("data.json", None, fmt="json")]
    assert cp.build_pack(tmp_path, _payload(docs), "empty.md")["sections"][cp.STATEMENT] == []
    pack = cp.build_pack(tmp_path, _payload(docs), "data.json")
    assert pack["sections"][cp.STATEMENT] == [] and pack["title"] == "doc:data.json: контекст (task)"


def test_record_fields_and_odd_shapes(tmp_path):
    plan_text = "# P\n\n## Задача 1\n\n**Файлы:**\n- x\n"
    _put(tmp_path, "plan.md", plan_text)
    data = {"record_id": "task:t", "entity_type": "task", "title": "  ", "description": "Описание\n\nвторое",
            "plan": "doc:plan.md", "plan_section": "## Задача 1", "context": "doc:missing.md",
            "files": {"modify": "src/x.py", "test": ["t.py"]}, "steps": ["text", {"verify": 5}, {"verify": "v"}]}
    _put(tmp_path, "t.json", json.dumps(data, ensure_ascii=False))
    docs = [_doc("plan.md", "P", "plan", [{"title": "P", "level": 1, "line": 1},
                                          {"title": "Задача 1", "level": 2, "line": 3}]),
            _doc("t.json", None, fmt="json")]
    records = [{"record_id": "task:t", "entity_type": "task", "path": "t.json", "data": data}]
    pack = cp.build_pack(tmp_path, _payload(docs, records), "task:t", recipient="tester")
    sections = pack["sections"]
    assert sections[cp.GOAL] == []
    assert sections[cp.STATEMENT][0].startswith("> Описание\n\n— `task:t`, поле `description`.")
    assert sections[cp.STATEMENT][1].startswith("> Задача 1\n\n— `plan.md`, «Задача 1».")  # no text: the title
    assert sections[cp.WHERE] == ["- `t.py` (test)."] and sections[cp.VERIFY] == ["- `v`."]
    assert sections[cp.FACTS] == ["- план: P — `doc:plan.md`."]
    assert pack["attributes"]["prepared_for"]["role"] == "tester"


def test_record_plan_section_missing_and_no_files(tmp_path):
    _put(tmp_path, "plan.md", "# P\n")
    data = {"record_id": "task:u", "entity_type": "task", "plan": "doc:plan.md", "plan_section": "Нет такой",
            "files": None, "steps": None}
    _put(tmp_path, "u.json", json.dumps(data))
    docs = [_doc("plan.md", "P", "plan"), _doc("u.json", None, fmt="json")]
    records = [{"record_id": "task:u", "entity_type": "task", "path": "u.json", "data": data}]
    sections = cp.build_pack(tmp_path, _payload(docs, records), "task:u")["sections"]
    assert sections[cp.STATEMENT] == [] and sections[cp.WHERE] == [] and sections[cp.VERIFY] == []
    change = {"record_id": "change:c", "entity_type": "change", "title": "Изменение"}
    _put(tmp_path, "c.json", json.dumps(change, ensure_ascii=False))
    pack = cp.build_pack(tmp_path, _payload([_doc("c.json", None, fmt="json")],
                                            [{"record_id": "change:c", "entity_type": "change", "path": "c.json",
                                              "data": change}]), "change:c")
    assert pack["sections"][cp.GOAL] == ["- Изменение — `change:c`."] and pack["sections"][cp.FACTS] == []


def test_neighbours_missing_file_and_suite_without_path(tmp_path):
    _put(tmp_path, "a.md", "# A\n\nТекст.\n")
    suite = {"record_id": "test_suite:s", "entity_type": "test_suite", "title": "s", "facts": "?"}
    _put(tmp_path, "s.json", json.dumps(suite))
    docs = [_doc("a.md", "A", headings=[{"title": "A", "level": 1, "line": 1}]), _doc("s.json", "s", fmt="json"),
            _doc("gone.md", "Gone", "note")]
    records = [{"record_id": "test_suite:s", "entity_type": "test_suite", "path": "s.json", "data": suite}]
    mentions = [{"source_file": "a.md", "target": "s.json"}, {"source_file": "a.md", "target": "gone.md"},
                {"source_file": "a.md", "target": "nowhere.md"}]
    pack = cp.build_pack(tmp_path, _payload(docs, records, mentions), "a.md")
    assert pack["sections"][cp.WHERE] == ["- s — `test_suite:s` (test_suite)."]
    assert pack["sections"][cp.VERIFY] == []
    assert any("Gone" in line for line in pack["sections"][cp.FACTS])
    assert all("gone.md" not in anchor for anchor in pack["attributes"]["derived_from"])


def test_hub_neighbours_skipped_and_fix_proposal_is_a_question(tmp_path):
    """Pilot (audits/context-pack-pilot.md): a map of content is not a fact, and its anchor would make every
    package stale on each regeneration; a bug's fix proposal is undecided — an open question."""
    _put(tmp_path, "bug.md", "# B\n\n## Предложение по исправлению\n\n1. Так.\n")
    _put(tmp_path, "HOME.md", "# Home\n\n[b](bug.md)\n")
    docs = [_doc("bug.md", "B", "bug_report", [{"title": "B", "level": 1, "line": 1},
                                               {"title": "Предложение по исправлению", "level": 2, "line": 3}]),
            _doc("HOME.md", "Home", "moc", [{"title": "Home", "level": 1, "line": 1}])]
    payload = _payload(docs, mentions=[{"source_file": "HOME.md", "target": "bug.md"}])
    pack = cp.build_pack(tmp_path, payload, "bug.md")
    assert pack["sections"][cp.FACTS] == [] and all("HOME" not in a for a in pack["attributes"]["derived_from"])
    assert pack["sections"][cp.QUESTIONS] == ["- «Предложение по исправлению» — `bug.md#Предложение по исправлению`."]
    home = cp.build_pack(tmp_path, payload, "HOME.md", purpose="onboarding")
    assert any("bug.md" in line for line in home["sections"][cp.FACTS])
