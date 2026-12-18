"""Related-search graph core (plan related-search-implementation, task 1)."""

from __future__ import annotations

from typing import Any

import pytest

from todoc.application.related_search import (
    build_graph,
    build_tree,
    project_node,
    traverse,
    tree_outline,
)


def doc(path: str, doc_type: str = "note", **attributes: Any) -> dict[str, Any]:
    return {"document_id": f"doc:{path}", "path": path, "doc_type": doc_type, "title": path.rsplit("/", 1)[-1],
            "lifecycle_status": attributes.pop("status", None), "tags": attributes.pop("tags", []),
            "dir_type": "notes", "archived": False, "updated": None,
            "format": "json" if path.endswith(".json") else "markdown", "attributes": attributes}


DOCS = [
    doc("plan/p.md", "plan", status="active", covers=["doc:ideas/i.md"], related=["[[shared]]"]),
    doc("ideas/i.md", "idea", status="captured", related=["[[p]]", "[[plan/p|подпись#якорь]]"]),
    doc("ideas/shared.md", "idea"),
    doc("records/documents/shared.json", "record"),
    doc("tasks/t.json", "record"),
    doc("notes/n.md", related=["[[doc:plan/p.md]]", "[[nowhere]]", "[[dup]]"], covers="doc:missing.md"),
    doc("a/dup.md"),
    doc("b/dup.md"),
]
RECORDS = [
    {"record_id": "task:t", "entity_type": "task", "path": "tasks/t.json", "data": {"status": "open"}},
    {"record_id": "document:shared", "entity_type": "document", "path": "records/documents/shared.json",
     "data": {}},
    {"record_id": "term:orphan", "entity_type": "term", "path": "terms/orphan.json",
     "data": {"title": "Сирота", "status": "ok"}, "dir_type": "glossary"},
]
RELATIONS = [
    {"type_id": "implements", "source_id": "task:t", "target_id": "doc:plan/p.md",
     "source_path": "tasks/t.json", "source_pointer": "/relations/0"},
    {"type_id": "uses_term", "source_id": "task:t", "target_id": "term:ghost"},
]
MENTIONS = [
    {"source_file": "notes/n.md", "source_line": 3, "target": "plan/p.md", "target_kind": "doc"},
    {"source_file": "notes/n.md", "source_line": 4, "target": "tasks/t.json", "target_kind": "doc"},
]


@pytest.fixture
def graph():
    return build_graph(DOCS, RECORDS, RELATIONS, MENTIONS)


def edge_set(edges):
    return {(edge["type_id"], edge["from"], edge["to"]) for edge in edges}


def test_canonical_nodes(graph):
    assert graph.nodes["task:t"]["kind"] == "record" and graph.nodes["task:t"]["type"] == "task"
    assert graph.nodes["task:t"]["status"] == "open"
    assert graph.canonical("tasks/t.json") == graph.canonical("doc:tasks/t.json") == "task:t"
    assert graph.nodes["doc:plan/p.md"]["status"] == "active"
    orphan = graph.nodes["term:orphan"]
    assert orphan["kind"] == "record" and orphan["title"] == "Сирота" and orphan["path"] == "terms/orphan.json"
    assert graph.nodes["term:ghost"]["kind"] == "missing"


def test_edges_from_every_source_are_merged(graph):
    edges = edge_set(graph.edges)
    assert ("implements", "task:t", "doc:plan/p.md") in edges
    assert ("mention", "doc:notes/n.md", "doc:plan/p.md") in edges
    assert ("mention", "doc:notes/n.md", "task:t") in edges
    assert ("covers", "doc:plan/p.md", "doc:ideas/i.md") in edges
    assert ("related", "doc:plan/p.md", "doc:ideas/shared.md") in edges  # Markdown wins over the JSON mirror
    assert ("related", "doc:notes/n.md", "doc:plan/p.md") in edges
    related_from_idea = [edge for edge in graph.edges if edge["from"] == "doc:ideas/i.md"]
    assert len(related_from_idea) == 1  # [[p]] and [[plan/p|…#…]] are one edge
    implements = next(edge for edge in graph.edges if edge["type_id"] == "implements")
    assert implements["provenance"] == {"path": "tasks/t.json", "pointer": "/relations/0"}
    uses = next(edge for edge in graph.edges if edge["type_id"] == "uses_term")
    assert uses["provenance"] == {}


def test_unresolved_links_are_reported(graph):
    unresolved = {(item["field"], item["value"]): item["candidates"] for item in graph.unresolved}
    assert unresolved[("related", "[[nowhere]]")] == []
    assert unresolved[("related", "[[dup]]")] == ["a/dup.md", "b/dup.md"]
    assert unresolved[("covers", "doc:missing.md")] == []


def test_project_scoped_short_links():
    docs = [doc("projects/a/x.md", related=["[[dup]]"]), doc("projects/a/dup.md"), doc("projects/b/dup.md")]
    graph = build_graph(docs, [], [], [])
    assert edge_set(graph.edges) == {("related", "doc:projects/a/x.md", "doc:projects/a/dup.md")}


def test_traverse_depths_and_filters(graph):
    zero = traverse(graph, ["doc:plan/p.md"], depth=0)
    assert zero.edges == [] and zero.reached == ["doc:plan/p.md"]
    one = traverse(graph, ["doc:plan/p.md"], depth=1)
    assert {"doc:ideas/i.md", "task:t", "doc:notes/n.md", "doc:ideas/shared.md"} <= set(one.reached)
    assert all(edge["distance"] == 1 for edge in one.edges)
    two = traverse(graph, ["doc:plan/p.md"], depth=2)
    assert "term:ghost" in two.reached
    assert ("mention", "doc:notes/n.md", "task:t") in edge_set(two.edges)  # edge between reached nodes
    ideas = traverse(graph, ["doc:plan/p.md"], depth=2, related_types=["idea"])
    assert set(ideas.reached) == {"doc:plan/p.md", "doc:ideas/i.md", "doc:ideas/shared.md"}
    covers = traverse(graph, ["doc:plan/p.md"], depth=3, relation_types=["covers"])
    assert edge_set(covers.edges) == {("covers", "doc:plan/p.md", "doc:ideas/i.md")}


def test_traverse_visibility_boundary_and_cap(graph):
    hidden = traverse(graph, ["doc:plan/p.md"], depth=2, visible=lambda node: node != "task:t")
    assert "task:t" not in hidden.reached and "term:ghost" not in hidden.reached
    bounded = traverse(graph, ["doc:plan/p.md"], depth=3, boundary=lambda node: node == "task:t")
    assert "task:t" in bounded.reached and "term:ghost" not in bounded.reached
    capped = traverse(graph, ["doc:plan/p.md"], depth=3, max_nodes=2)
    assert len(capped.reached) == 2 and capped.nodes_truncated is True


def test_self_loop_is_walked_once():
    graph = build_graph([doc("a.md")], [], [{"type_id": "references", "source_id": "doc:a.md",
                                             "target_id": "doc:a.md"}], [])
    walk = traverse(graph, ["doc:a.md"], depth=1)
    assert len(walk.edges) == 1


def test_tree_projection_and_outline(graph):
    walk = traverse(graph, ["doc:plan/p.md"], depth=2)
    tree = build_tree("doc:plan/p.md", walk.discovery)
    assert tree["id"] == "doc:plan/p.md"
    by_id = {child["id"]: child for child in tree["children"]}
    assert by_id["doc:ideas/i.md"]["direction"] == "out" and by_id["task:t"]["direction"] == "in"
    assert by_id["task:t"]["children"][0]["id"] == "term:ghost"
    text = tree_outline([tree], graph.nodes)
    assert text.splitlines()[0] == "doc:plan/p.md — p.md"
    assert "  → covers: doc:ideas/i.md — i.md" in text
    assert "    → uses_term: term:ghost" in text
    assert "  ← implements: task:t — t.json" in text
    assert tree_outline([], graph.nodes) == "(empty)"


def test_project_node_details(graph):
    node = graph.nodes["task:t"]
    assert project_node(node, "minimal") == {"id": "task:t", "path": "tasks/t.json"}
    assert set(project_node(node, "brief")) == {"id", "path", "kind", "type", "title", "status"}
    assert set(project_node(node, "full")) == {"id", "path", "kind", "type", "title", "status", "tags",
                                                "dir_type", "archived", "updated", "format"}


def test_related_value_without_brackets_still_resolves():
    graph = build_graph([doc("a.md", related="b"), doc("b.md")], [], [], [])
    assert edge_set(graph.edges) == {("related", "doc:a.md", "doc:b.md")}


def test_record_owns_an_id_shared_with_a_markdown_card():
    card = {**doc("competitors/x.md", "competitor_card"), "document_id": "competitor:x"}
    records = [{"record_id": "competitor:x", "entity_type": "competitor", "path": "records/competitors/x.json",
                "data": {}}]
    mentions = [{"source_file": "notes/n.md", "target": "competitors/x.md", "target_kind": "doc"}]
    graph = build_graph([card, doc("records/competitors/x.json", "record"), doc("notes/n.md")], records, [],
                        mentions)
    assert graph.nodes["competitor:x"]["path"] == "records/competitors/x.json"
    assert graph.nodes["doc:competitors/x.md"]["type"] == "competitor_card"
    assert graph.canonical("competitor:x") == "competitor:x"
    assert edge_set(graph.edges) == {("mention", "doc:notes/n.md", "doc:competitors/x.md")}


def test_project_node_marks_only_disabled_nodes(graph):
    node = graph.nodes["task:t"]
    marked = project_node(node, "minimal", disabled_by="field")
    assert marked == {"id": "task:t", "path": "tasks/t.json", "disabled": True, "disabled_by": "field"}
    assert "disabled" not in project_node(node, "full")


# Plan plan-audit-implementation, tasks 1–2: document mirror and derived_from edges.

def test_document_mirror_merges_with_its_markdown_source():
    plan = doc("plan/p.md", "plan", status="active")
    mirror = doc("records/documents/plan-p.json", "plan", status="active")
    records = [{"record_id": "document:plan-p", "entity_type": "document",
                "path": "records/documents/plan-p.json",
                "data": {"source_path": "plan/p.md", "doc_type": "plan"}}]
    relations = [{"type_id": "implements", "source_id": "task:t",
                  "target_id": "document:plan-p", "source_path": "tasks/t.json",
                  "source_pointer": "/relations/0"}]
    graph = build_graph([plan, mirror, doc("tasks/t.json", "record")], records, relations, [])
    assert "doc:records/documents/plan-p.json" not in graph.nodes
    assert graph.canonical("document:plan-p") == "doc:plan/p.md"
    assert graph.canonical("records/documents/plan-p.json") == "doc:plan/p.md"
    assert ("implements", "task:t", "doc:plan/p.md") in edge_set(graph.edges)


def test_derived_from_edges_from_front_matter_and_records():
    docs = [doc("plan/p.md", "plan", derived_from=["ideas/i.md#section:Предложение@sha256:abc"]),
            doc("ideas/i.md", "idea"), doc("plan/r.md", "plan"),
            doc("records/documents/plan-r.json", "plan")]
    records = [{"record_id": "document:plan-r", "entity_type": "document",
                "path": "records/documents/plan-r.json",
                "data": {"source_path": "plan/r.md", "derived_from": [{"path": "ideas/i.md"}]}}]
    graph = build_graph(docs, records, [], [])
    assert ("derived_from", "doc:plan/p.md", "doc:ideas/i.md") in edge_set(graph.edges)
    assert ("derived_from", "doc:plan/r.md", "doc:ideas/i.md") in edge_set(graph.edges)


def test_derived_from_unresolved_target_is_reported():
    graph = build_graph([doc("plan/p.md", "plan",
                             derived_from=["ideas/gone.md#section:X@sha256:abc"])], [], [], [])
    assert graph.unresolved == [{"source": "doc:plan/p.md", "field": "derived_from",
                                 "value": "ideas/gone.md#section:X@sha256:abc", "candidates": []}]


def test_derived_from_string_invalid_and_unresolved_record_values():
    graph = build_graph([doc("plan/p.md", "plan", derived_from="ideas/i.md"), doc("ideas/i.md", "idea")], [], [], [])
    assert ("derived_from", "doc:plan/p.md", "doc:ideas/i.md") in edge_set(graph.edges)
    graph = build_graph([doc("plan/p.md", "plan", derived_from=[42])], [], [], [])
    assert graph.unresolved[0]["value"] == "42"
    graph = build_graph([doc("plan/p.md", "plan"), doc("records/rules/r.json", "record")],
                        [{"record_id": "rule:r", "entity_type": "rule", "path": "records/rules/r.json",
                          "data": {"derived_from": [{"path": "ideas/gone.md"}]}}], [], [])
    assert graph.unresolved == [{"source": "rule:r", "field": "derived_from", "value": "{'path': 'ideas/gone.md'}",
                                 "candidates": []}]
