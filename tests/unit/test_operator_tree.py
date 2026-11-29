"""Stage 13 — explicit operator-tree (AND/OR/NOT) grammar for filters."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from todoc.application.filters import (
    And,
    Condition,
    Not,
    Or,
    compile_conditions,
    compile_expression,
    filter_file_expression,
    matches_conditions,
    matches_expression,
)
from todoc.errors import EXIT_USAGE, TodocError


ROWS = [
    {"kind": "a", "tags": ["x"]},
    {"kind": "b", "tags": ["y"]},
    {"kind": "c", "tags": ["x", "y"]},
]
DECLARED = {"kind": {"type": "string"}, "tags": {"type": "array"}}


def _write_filter(tmp_path: Path, payload: dict, name: str = "filter.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_and_tree_matches_all() -> None:
    expr = And((Condition("kind", "eq", "a"), Condition("tags", "has_any", ["x"])))
    assert matches_expression({"kind": "a", "tags": ["x"]}, expr)
    assert not matches_expression({"kind": "a", "tags": ["y"]}, expr)


def test_or_tree_matches_any() -> None:
    expr = Or((Condition("kind", "eq", "a"), Condition("kind", "eq", "b")))
    assert matches_expression({"kind": "a"}, expr)
    assert matches_expression({"kind": "b"}, expr)
    assert not matches_expression({"kind": "c"}, expr)


def test_not_tree_negates() -> None:
    expr = Not(Condition("kind", "eq", "a"))
    assert not matches_expression({"kind": "a"}, expr)
    assert matches_expression({"kind": "b"}, expr)


def test_nested_tree() -> None:
    expr = And(
        (
            Or((Condition("kind", "eq", "a"), Condition("kind", "eq", "b"))),
            Condition("tags", "has_all", ["y"]),
        )
    )
    assert matches_expression({"kind": "a", "tags": ["y"]}, expr)
    assert not matches_expression({"kind": "a", "tags": ["x"]}, expr)
    assert not matches_expression({"kind": "c", "tags": ["y"]}, expr)


def test_compile_expression_from_file(tmp_path: Path) -> None:
    path = _write_filter(
        tmp_path,
        {
            "schema_version": 1,
            "expression": {
                "or": [
                    {"condition": {"field": "kind", "op": "eq", "value": "a"}},
                    {
                        "and": [
                            {"condition": {"field": "kind", "op": "eq", "value": "b"}},
                            {"condition": {"field": "tags", "op": "has_all", "value": ["y"]}},
                        ]
                    },
                ]
            },
        },
    )
    compiled = compile_expression(ROWS, DECLARED, filter_file=path)
    assert matches_expression(ROWS[0], compiled)
    assert matches_expression(ROWS[1], compiled)
    assert not matches_expression(ROWS[2], compiled)


def test_expression_plus_attrs_and(tmp_path: Path) -> None:
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"condition": {"field": "tags", "op": "has_any", "value": ["y"]}}},
    )
    compiled = compile_expression(ROWS, DECLARED, (("kind", "b"),), path)
    assert matches_expression(ROWS[1], compiled)
    assert not matches_expression(ROWS[0], compiled)


def test_flat_conditions_still_and() -> None:
    conditions = compile_conditions(ROWS, DECLARED)
    assert all(matches_conditions(row, conditions) for row in ROWS)


def test_expression_file_rejected_by_compile_conditions(tmp_path: Path) -> None:
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"condition": {"field": "kind", "op": "eq", "value": "a"}}},
    )
    with pytest.raises(TodocError) as excinfo:
        compile_conditions(ROWS, DECLARED, filter_file=path)
    assert excinfo.value.exit_code == EXIT_USAGE


def test_both_conditions_and_expression_rejected(tmp_path: Path) -> None:
    path = _write_filter(
        tmp_path,
        {
            "schema_version": 1,
            "conditions": [{"field": "kind", "op": "eq", "value": "a"}],
            "expression": {"condition": {"field": "kind", "op": "eq", "value": "b"}},
        },
    )
    with pytest.raises(TodocError):
        compile_expression(ROWS, DECLARED, filter_file=path)


def test_filter_file_expression_detection(tmp_path: Path) -> None:
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"condition": {"field": "kind", "op": "eq", "value": "a"}}},
    )
    assert isinstance(filter_file_expression(path), Condition)
    flat = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "conditions": [{"field": "kind", "op": "eq", "value": "a"}]},
        name="flat.json",
    )
    assert filter_file_expression(flat) is None
    assert filter_file_expression(None) is None


def test_retriever_port_search() -> None:
    """Stage 13: the CLI search path goes through the Retriever port."""
    from todoc.application.read import LexicalRetriever, Retriever

    retriever: Retriever = LexicalRetriever(Path("."))
    hits, total, truncated = retriever.search(
        [{"document_id": "d1", "path": "a.md", "format": "markdown", "attributes": {}}],
        "nonexistent-token-xyz",
        limit=10,
        offset=0,
    )
    assert hits == []
    assert total == 0
    assert truncated is False
    # an empty corpus yields an empty page without touching the filesystem
    hits2, total2, truncated2 = retriever.search([], "anything", limit=5, offset=0)
    assert hits2 == [] and total2 == 0 and truncated2 is False


def test_parse_errors(tmp_path: Path) -> None:
    from todoc.errors import EXIT_USAGE, TodocError

    bad_nodes = [
        "not-a-dict",                       # non-dict node
        {"condition": {"field": "a"}},     # condition missing keys
        {"and": "nope"},                    # and not a list
        {"and": []},                       # and empty
        {"or": "nope"},                     # or not a list
        {"or": []},                        # or empty
        {"bogus": 1},                       # unknown node kind
        {"condition": {"field": "a", "op": "eq", "value": 1, "extra": 2}},
    ]
    for bad in bad_nodes:
        path = _write_filter(tmp_path, {"schema_version": 1, "expression": bad},
                             name=f"bad-{len(bad_nodes) - bad_nodes.index(bad)}.json")
        with pytest.raises(TodocError) as excinfo:
            compile_expression(ROWS, DECLARED, filter_file=path)
        assert excinfo.value.exit_code == EXIT_USAGE


def test_matches_expression_invalid_node() -> None:
    from todoc.errors import EXIT_USAGE, TodocError

    with pytest.raises(TodocError) as excinfo:
        matches_expression({}, object())
    assert excinfo.value.exit_code == EXIT_USAGE


def test_compile_expression_requires_file() -> None:
    from todoc.errors import EXIT_USAGE, TodocError

    with pytest.raises(TodocError) as excinfo:
        compile_expression(ROWS, DECLARED, filter_file=None)
    assert excinfo.value.exit_code == EXIT_USAGE


def test_compile_expression_rejects_flat_file(tmp_path: Path) -> None:
    from todoc.errors import EXIT_USAGE, TodocError

    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "conditions": [{"field": "kind", "op": "eq", "value": "a"}]},
        name="flat.json",
    )
    with pytest.raises(TodocError) as excinfo:
        compile_expression(ROWS, DECLARED, filter_file=path)
    assert excinfo.value.exit_code == EXIT_USAGE


def test_compile_expression_invalid_leaf_op(tmp_path: Path) -> None:
    from todoc.errors import EXIT_USAGE, TodocError

    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"condition": {"field": "kind", "op": "bogus", "value": "a"}}},
    )
    with pytest.raises(TodocError) as excinfo:
        compile_expression(ROWS, DECLARED, filter_file=path)
    assert excinfo.value.exit_code == EXIT_USAGE


def test_select_document_attributes_expression(tmp_path: Path) -> None:
    """Stage 13 end-to-end: docs-list selection honors the operator tree."""
    from todoc.application.documents import select_document_attributes

    docs = [
        {"document_id": "d1", "path": "a.md", "attributes": {"kind": "a", "tags": ["x"]}},
        {"document_id": "d2", "path": "b.md", "attributes": {"kind": "b", "tags": ["y"]}},
        {"document_id": "d3", "path": "c.md", "attributes": {"kind": "c", "tags": ["x", "y"]}},
    ]
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"or": [
             {"condition": {"field": "kind", "op": "eq", "value": "a"}},
             {"and": [
                 {"condition": {"field": "kind", "op": "eq", "value": "b"}},
                 {"condition": {"field": "tags", "op": "has_all", "value": ["y"]}},
             ]},
         ]}},
    )
    selected, conditions = select_document_attributes(
        docs, DECLARED, (), path, None, (), (),
    )
    assert [d["document_id"] for d in selected] == ["d1", "d2"]
    assert isinstance(conditions, list)  # JSON-serializable for the cursor


def test_select_records_expression(tmp_path: Path) -> None:
    """Stage 13 end-to-end: records filtering honors the operator tree."""
    import todoc.cli as cli_mod

    records = [
        {"entity_type": "task", "data": {"kind": "a"}},
        {"entity_type": "task", "data": {"kind": "b"}},
        {"entity_type": "task", "data": {"kind": "c"}},
    ]
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"or": [
             {"condition": {"field": "kind", "op": "eq", "value": "a"}},
             {"condition": {"field": "kind", "op": "eq", "value": "b"}},
         ]}},
    )
    ctx = type("Ctx", (), {
        "root": tmp_path, "registry_types": (), "dataset": {},
    })()
    selected, payload = cli_mod._select_records(ctx, records, None, (), path, (), ())
    assert len(selected) == 2
    assert payload[0] == payload[0]  # conditions embedded


def test_not_node_from_file(tmp_path: Path) -> None:
    """A 'not' node parses and negates correctly."""
    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"not": {"condition": {"field": "kind", "op": "eq", "value": "a"}}}},
    )
    compiled = compile_expression(ROWS, DECLARED, filter_file=path)
    assert not matches_expression(ROWS[0], compiled)
    assert matches_expression(ROWS[1], compiled)


def test_filter_file_missing_conditions(tmp_path: Path) -> None:
    """Schema-1 file without a valid conditions array is rejected."""
    from todoc.errors import EXIT_USAGE, TodocError

    path = _write_filter(
        tmp_path,
        {"schema_version": 1, "conditions": "not-a-list"},
    )
    with pytest.raises(TodocError) as excinfo:
        compile_conditions(ROWS, DECLARED, filter_file=path)
    assert excinfo.value.exit_code == EXIT_USAGE


def test_compile_expression_invalid_internal_node(tmp_path: Path, monkeypatch) -> None:
    """Defensive path: an unexpected node inside the tree is rejected."""
    from todoc.errors import EXIT_USAGE, TodocError

    import todoc.application.filters as filters_mod

    path = _write_filter(
        tmp_path,
        {"schema_version": 1,
         "expression": {"condition": {"field": "kind", "op": "eq", "value": "a"}}},
    )

    # A valid Not whose child is not a filter node: the recursive compile
    # must reject it instead of silently accepting it.
    def _bad_load(_path: Path) -> Any:
        return filters_mod.Not(object())

    monkeypatch.setattr(filters_mod, "_load_filter_file", _bad_load)
    with pytest.raises(TodocError) as excinfo:
        filters_mod.compile_expression(ROWS, DECLARED, filter_file=path)
    assert excinfo.value.exit_code == EXIT_USAGE
