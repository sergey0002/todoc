import json

import pytest

from todoc.adapters.filesystem.scanner import file_hash
from todoc.application.search import search_documents, tokenize
from todoc.application.validator import validate_dataset
from todoc.application.write import (apply_edit_ops, apply_fix, apply_write_plan, create_record_plan,
                                     load_input_record, portable_name)
from todoc.errors import ConflictError, ValidationError


def test_tokenize():
    assert tokenize("Refresh TOKEN") == ["refresh", "token"]


def test_search_finds(root, sample_md):
    documents = [{"document_id": "doc:notes/design.md", "path": "notes/design.md", "format": "markdown",
                  "doc_type": "note", "title": "Design", "status": "ok"}]
    hits, total, truncated = search_documents(root, documents, "refresh token", limit=10)
    assert total == 1
    assert list(hits[0].matched_terms) == ["refresh", "token"]
    assert hits[0].heading_path
    assert hits[0].snippet_text


def test_search_no_match(root, sample_md):
    documents = [{"document_id": "doc:notes/design.md", "path": "notes/design.md", "format": "markdown",
                  "doc_type": "note", "title": "Design", "status": "ok"}]
    hits, total, _ = search_documents(root, documents, "nonexistentterm")
    assert total == 0
    assert hits == []


def test_search_empty_query(root, sample_md):
    hits, total, _ = search_documents(root, [], "   ")
    assert hits == []
    assert total == 0


def test_search_type_filter(root, sample_md):
    documents = [{"document_id": "doc:notes/design.md", "path": "notes/design.md", "format": "markdown",
                  "doc_type": "note", "title": "Design", "status": "ok"}]
    hits, total, _ = search_documents(root, documents, "refresh", doc_type="adr")
    assert total == 0


def test_search_within(root, sample_md):
    documents = [{"document_id": "doc:notes/design.md", "path": "notes/design.md", "format": "markdown",
                  "doc_type": "note", "title": "Design", "status": "ok"}]
    hits, total, _ = search_documents(root, documents, "refresh", within="other")
    assert total == 0
    hits2, total2, _ = search_documents(root, documents, "refresh", within="notes")
    assert total2 == 1


def test_search_budget(root, sample_md):
    documents = [{"document_id": "doc:notes/design.md", "path": "notes/design.md", "format": "markdown",
                  "doc_type": "note", "title": "Design", "status": "ok"}]
    hits, total, truncated = search_documents(root, documents, "refresh", limit=10, budget=10)
    assert total == 1
    assert len(hits) == 1


def test_create_record_plan(root):
    dataset = {"dataset_id": "ds"}
    entity_types = {"workout": {"required_fields": ["date"], "path_template": "records/workouts/{slug}.json"}}
    record = {"record_id": "workout:2026-11-24-01", "entity_type": "workout", "date": "2026-11-24"}
    plan = create_record_plan(dataset, entity_types, record, set(), set())
    assert plan.target_path == "records/workouts/2026-11-24-01.json"
    assert plan.expected_hash is None


def test_create_record_plan_rejects_schema_violation():
    schema = {"type": "object", "properties": {"mood": {"enum": ["calm", "focused"]}}}
    record = {"record_id": "note:1", "entity_type": "note", "mood": "angry"}
    with pytest.raises(ValidationError) as exc:
        create_record_plan({"dataset_id": "ds"}, {"note": {}}, record, set(), set(), schema)
    assert exc.value.code == "record.schema_violation"
    assert "/mood" in exc.value.message


def test_create_record_plan_accepts_schema_conformant_record():
    schema = {"type": "object", "properties": {"mood": {"enum": ["calm", "focused"]}}}
    record = {"record_id": "note:2", "entity_type": "note", "mood": "calm"}
    plan = create_record_plan({"dataset_id": "ds"}, {"note": {}}, record, set(), set(), schema)
    # A colon cannot appear in a Windows file name, so the id is sanitized into
    # the path while staying the record's identity.
    assert plan.target_path == "records/note/note-2.json"


def _graph_record(entity_type, nodes, edges):
    return {"record_id": f"{entity_type}:g", "entity_type": entity_type, "tree": {"nodes": nodes, "edges": edges}}


@pytest.mark.parametrize("entity_type", ["flow", "agent_flow"])
def test_create_record_plan_refuses_graph_errors(entity_type):
    """Аудит process-skills-limits, находки 5–6: граф проверяется до записи, не только в validate."""
    nodes = [{"id": "q", "type": "question", "prompt": "?", "props": {"default_branch": "zz"}},
             {"id": "end", "type": "terminal", "prompt": "конец"}]
    with pytest.raises(ValidationError) as exc:
        create_record_plan({"dataset_id": "ds"}, {entity_type: {}}, _graph_record(entity_type, nodes, [
            {"from": "q", "to": "end"}, {"from": "q", "to": "ghost"}]), set(), set())
    assert exc.value.code == "agent_flow.edge_dangling"
    assert "/tree/nodes/0/props/default_branch: default_branch 'zz'" in exc.value.message


def test_create_record_plan_keeps_graph_warnings_for_validate():
    nodes = [{"id": "q", "type": "question", "prompt": "?", "props": {"mode": "ask-user"}},
             {"id": "end", "type": "terminal", "prompt": "конец"}]
    plan = create_record_plan({"dataset_id": "ds"}, {"flow": {}}, _graph_record("flow", nodes, [
        {"from": "q", "to": "end"}]), set(), set())  # квиз из одного варианта — warning, не отказ
    assert plan.target_path == "records/flow/flow-g.json"


def test_create_record_plan_dangling_target_suggests_project_prefix():
    """Аудит process-skills-limits, находка 1: подсказка id с префиксом проекта."""
    record = {"record_id": "rule:a-v1", "entity_type": "rule",
              "relations": [{"type_id": "belongs_to", "target": {"id": "flow:refund"}}]}
    with pytest.raises(ValidationError) as exc:
        create_record_plan({"dataset_id": "ds"}, {"rule": {}}, record, {"flow:shop-refund"}, set(),
                           project="shop", relation_types={"belongs_to"})
    assert exc.value.code == "relation.dangling_target"
    assert "did you mean flow:shop-refund?" in exc.value.message
    with pytest.raises(ValidationError) as exc:
        create_record_plan({"dataset_id": "ds"}, {"rule": {}}, record, set(), set(),
                           project="shop", relation_types={"belongs_to"})
    assert "a target must be an existing record_id" in exc.value.message


def test_create_record_plan_unknown_type():
    with pytest.raises(ValidationError):
        create_record_plan({"dataset_id": "ds"}, {}, {"record_id": "x:1", "entity_type": "ghost"}, set(), set())


WINDOWS_FORBIDDEN = set('<>:"/\\|?*')


@pytest.mark.parametrize("value,expected", [
    ("workout:2026-11-25", "workout-2026-11-25"),
    ("note:a/b", "note-a-b"),
    ('bad<>:"/\\|?*', "bad---------"),
    ("trailing...", "trailing"),
    ("  padded  ", "padded"),
    ("CON", "_CON"),
    ("nul.json", "_nul.json"),
    (":::", "---"),
    ("обычный-id", "обычный-id"),
])
def test_portable_name(value, expected):
    assert portable_name(value) == expected


def test_portable_name_never_leaves_windows_forbidden_chars():
    """No identifier may produce a file name Windows refuses to create."""
    for value in ["a:b", "a/b", "a\\b", "a<b>c", 'a"b', "a|b", "a?b", "a*b", "a\x00b", "a\x1fb"]:
        assert not (WINDOWS_FORBIDDEN & set(portable_name(value))), value


def test_create_record_plan_sanitizes_every_unsafe_char_in_default_template():
    record = {"record_id": 'note:a/b:c<d>e|f?g*h"i\\j', "entity_type": "note", "title": "T"}
    plan = create_record_plan({"dataset_id": "ds"}, {"note": {}}, record, set(), set())
    name = plan.target_path.rsplit("/", 1)[-1]
    assert not (WINDOWS_FORBIDDEN & set(name))
    assert plan.target_path == "records/note/note-a-b-c-d-e-f-g-h-i-j.json"


def test_create_record_plan_id_with_slash_cannot_create_a_subdirectory():
    """A slash in an id belongs to the value, not to the path: it must not nest."""
    record = {"record_id": "note:deep/nested", "entity_type": "note", "title": "T"}
    plan = create_record_plan({"dataset_id": "ds"}, {"note": {}}, record, set(), set())
    assert plan.target_path.count("/") == 2  # records/note/<file>.json


def test_create_record_plan_honours_slug_template_and_sanitizes_it():
    descriptor = {"path_template": "records/note/{slug}.json"}
    record = {"record_id": "note:2026:11:25", "entity_type": "note", "title": "T"}
    plan = create_record_plan({"dataset_id": "ds"}, {"note": descriptor}, record, set(), set())
    assert plan.target_path == "records/note/2026-11-25.json"


def test_create_record_plan_substitutes_in_a_single_pass():
    """A literal ``{slug}`` inside an id must not be expanded by the second pass."""
    descriptor = {"path_template": "records/note/{record_id}.json"}
    record = {"record_id": "note:{slug}", "entity_type": "note", "title": "T"}
    plan = create_record_plan({"dataset_id": "ds"}, {"note": descriptor}, record, set(), set())
    assert plan.target_path == "records/note/note-{slug}.json"


def test_create_record_plan_missing_id():
    with pytest.raises(ValidationError):
        create_record_plan({"dataset_id": "ds"}, {"workout": {}}, {"entity_type": "workout"}, set(), set())


def test_create_record_plan_duplicate_id():
    with pytest.raises(ConflictError):
        create_record_plan({"dataset_id": "ds"}, {"workout": {}}, {"record_id": "w:1", "entity_type": "workout"}, {"w:1"}, set())


def test_create_record_plan_missing_field():
    with pytest.raises(ValidationError):
        create_record_plan({"dataset_id": "ds"}, {"workout": {"required_fields": ["date"]}},
                           {"record_id": "w:1", "entity_type": "workout"}, set(), set())


def test_create_record_plan_target_exists():
    with pytest.raises(ConflictError):
        create_record_plan({"dataset_id": "ds"}, {"workout": {"path_template": "records/{slug}.json"}},
                           {"record_id": "w:1", "entity_type": "workout"}, set(), {"records/1.json"})


def test_create_record_plan_unsafe_path():
    with pytest.raises(ValidationError):
        create_record_plan({"dataset_id": "ds"}, {"workout": {"path_template": "../{slug}.json"}},
                           {"record_id": "w:1", "entity_type": "workout"}, set(), set())


def test_apply_write_plan_new(root):
    from todoc.domain.models import WritePlan
    plan = WritePlan("ds", "records/x.json", '{"a": 1}\n', None, "sha256:x", "test")
    new_hash = apply_write_plan(root, plan)
    assert new_hash == "sha256:x"
    assert (root / "records" / "x.json").exists()


def test_apply_write_plan_overwrite_conflict(root):
    from todoc.domain.models import WritePlan
    (root / "records").mkdir(exist_ok=True)
    (root / "records" / "x.json").write_text("old")
    plan = WritePlan("ds", "records/x.json", "new", None, "sha256:x", "test")
    with pytest.raises(ConflictError):
        apply_write_plan(root, plan)


def test_apply_write_plan_hash_mismatch(root):
    from todoc.domain.models import WritePlan
    (root / "records").mkdir(exist_ok=True)
    (root / "records" / "x.json").write_text("old")
    plan = WritePlan("ds", "records/x.json", "new", "sha256:wrong", "sha256:x", "test")
    with pytest.raises(ConflictError):
        apply_write_plan(root, plan)


def test_apply_write_plan_update_ok(root):
    from todoc.domain.models import WritePlan
    (root / "records").mkdir(exist_ok=True)
    target = root / "records" / "x.json"
    target.write_text("old")
    plan = WritePlan("ds", "records/x.json", "new", file_hash(target), "sha256:x", "test")
    assert apply_write_plan(root, plan) == "sha256:x"
    assert target.read_text() == "new"


def test_apply_write_plan_missing_target(root):
    from todoc.domain.models import WritePlan
    plan = WritePlan("ds", "records/missing.json", "new", "sha256:x", "sha256:y", "test")
    with pytest.raises(ConflictError):
        apply_write_plan(root, plan)


def test_apply_fix(root, sample_md):
    new_hash = apply_fix(root, "notes/design.md", "../ops/runbook.md", "../ops/runbook.md")
    assert new_hash.startswith("sha256:")


def test_apply_fix_hash_mismatch(root, sample_md):
    with pytest.raises(ConflictError):
        apply_fix(root, "notes/design.md", "../ops/runbook.md", "x.md", expected_hash="sha256:wrong")


def test_apply_fix_target_not_found(root, sample_md):
    with pytest.raises(ValidationError):
        apply_fix(root, "notes/design.md", "missing.md", "x.md")


def test_apply_fix_file_missing(root):
    with pytest.raises(ValidationError):
        apply_fix(root, "missing.md", "a", "b")


def test_apply_edit_ops(root, sample_md):
    # план doc-tags З3: apply_edit_ops возвращает (new_hash, updated_bumped)
    new_hash, _bumped = apply_edit_ops(root, "notes/design.md", [{"line": 1, "text": "# Changed"}])
    assert new_hash.startswith("sha256:")
    assert (root / "notes" / "design.md").read_text().splitlines()[0] == "# Changed"


def test_apply_edit_ops_out_of_range(root, sample_md):
    with pytest.raises(ValidationError):
        apply_edit_ops(root, "notes/design.md", [{"line": 9999, "text": "x"}])


def test_apply_edit_ops_hash_mismatch(root, sample_md):
    with pytest.raises(ConflictError):
        apply_edit_ops(root, "notes/design.md", [{"line": 1, "text": "x"}], expected_hash="sha256:wrong")


def test_load_input_record(tmp_path):
    path = tmp_path / "in.json"
    path.write_text('{"record_id": "w:1", "entity_type": "workout"}')
    assert load_input_record(path)["record_id"] == "w:1"


def test_load_input_record_invalid(tmp_path):
    path = tmp_path / "in.json"
    path.write_text("{bad")
    with pytest.raises(ValidationError):
        load_input_record(path)
    path.write_text("[1, 2]")
    with pytest.raises(ValidationError):
        load_input_record(path)


def test_write_invalidates_the_parse_cache(root):
    """Запись в файл сбрасывает его кэш парсинга (P1-3)."""
    from todoc.adapters.filesystem.scanner import scan_dataset
    from todoc.application.registry import parse_cache_key, parse_cache_path
    from todoc.application.write import apply_edit_ops
    from todoc.config import load_dataset, load_rules

    notes = root / "notes"
    notes.mkdir()
    (notes / "a.md").write_text('---\ntitle: "A"\n---\n\n# Заголовок\n', encoding="utf-8")

    dataset = load_dataset(root)
    dir_rules, doc_rules = load_rules(root, dataset)
    validate_dataset(root, dataset, scan_dataset(root)[1], dir_rules, doc_rules)

    cache_file = parse_cache_path(root, parse_cache_key("notes/a.md"))
    assert cache_file.is_file(), "после разбора запись кэша обязана появиться"

    apply_edit_ops(root, "notes/a.md", [{"line": 5, "text": "# Другой заголовок"}])
    assert not cache_file.exists(), "запись в файл обязана сбросить его кэш"


def test_snippet_picks_the_most_relevant_window_not_the_first_match():
    """Первое вхождение — в оглавлении; сниппет обязан показать содержательное место."""
    from todoc.application.search import _snippet

    filler = "абзац без единого нужного слова. " * 30
    text = (f"токен упоминается в оглавлении\n\n{filler}\n"
            f"Здесь токен разобран подробно: токен и ещё токен, рядом второй термин.\n")
    snippet, line_start, _line_end, _trunc = _snippet(text, ["токен", "термин"])
    assert "второй термин" in snippet, "выбрано окно без второго термина запроса"
    assert line_start > 1, "сниппет остался на первом вхождении из оглавления"


def test_snippet_without_any_match_falls_back_to_the_head():
    from todoc.application.search import _snippet
    snippet, line_start, line_end, truncated = _snippet("короткий текст", ["нет-такого"])
    assert snippet == "короткий текст"
    assert (line_start, line_end) == (1, 1)
    assert truncated is False


def test_snippet_is_deterministic_regardless_of_term_order():
    """Равенство очков разрешается самым ранним окном — порядок терминов не важен (P5)."""
    from todoc.application.search import _snippet
    text = "альфа и бета\n\n" + ("наполнитель. " * 40) + "\nбета и альфа снова\n"
    assert _snippet(text, ["альфа", "бета"]) == _snippet(text, ["бета", "альфа"])


@pytest.mark.parametrize(("relations", "code"), [
    ([{"type_id": "ghost", "target": {"kind": "record", "id": "w:0"}}], "relation.unknown_type"),
    ([{"target": {"kind": "record", "id": "w:0"}}], "relation.unknown_type"),
    ([{"type_id": "depends_on", "target": {"kind": "document", "id": "doc:a.md"}}], "relation.dangling_target"),
])
def test_create_record_plan_refuses_relations_validate_would_report(relations, code):
    """bug-records-create-skips-relation-targets: the declared ``relations`` validation runs before the write."""
    record = {"record_id": "w:1", "entity_type": "workout", "relations": relations}
    with pytest.raises(ValidationError) as caught:
        create_record_plan({"dataset_id": "ds"}, {"workout": {}}, record, {"w:0"}, set(),
                           relation_types={"depends_on"})
    assert caught.value.code == code
    assert "/relations/0/" in str(caught.value)


@pytest.mark.parametrize("relations", [
    None,
    "not-a-list",
    ["not-an-object", {"type_id": "depends_on"}, {"type_id": "depends_on", "target": "w:0"}],
    [{"type_id": "depends_on", "target": {"kind": "record", "id": "w:0"}},
     {"type_id": "depends_on", "target": {"kind": "record", "id": "w:1"}}],
])
def test_create_record_plan_leaves_malformed_relations_to_validate(relations):
    """Shapes are the schema's and validate's job; existing and self targets pass."""
    record = {"record_id": "w:1", "entity_type": "workout"}
    if relations is not None:
        record["relations"] = relations
    plan = create_record_plan({"dataset_id": "ds"}, {"workout": {}}, record, {"w:0"}, set(),
                              relation_types={"depends_on"})
    assert plan.target_path.endswith(".json")
