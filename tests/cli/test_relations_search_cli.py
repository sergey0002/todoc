"""Plan related-search-implementation, tasks 2–3: ``todoc relations search`` and ``--from doc:<id>``."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def md(title, doc_type, body="", **fields):
    lines = [f"title: {title}", f"doc_type: {doc_type}", *(f"{key}: {json.dumps(value, ensure_ascii=False)}"
                                                          for key, value in fields.items())]
    return "---\n" + "\n".join(lines) + f"\n---\n\n# {title}\n\n{body}\n"


def record(record_id, entity_type, title, relations=(), status="open"):
    return json.dumps({"schema_version": 1, "record_id": record_id, "entity_type": entity_type, "title": title,
                       "status": status, "relations": list(relations)}, ensure_ascii=False)


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-rel")
    write(root, "work/p.md", md("План П", "state_doc", status="active", tags=["core"],
                                covers=["doc:work/i.md"], related=["[[shared]]", "[[ghost]]"]))
    write(root, "work/q.md", md("План К", "state_doc", status="done"))
    write(root, "work/i.md", md("Идея И", "note", "См. [план](p.md)."))
    write(root, "work/shared.md", md("Общая", "note"))
    write(root, "work/deep.md", md("Глубже", "adr", "Ссылка на [идею](i.md)."))
    write(root, "records/plan/r.json", record("plan:r", "plan", "Запись-план"))
    write(root, "records/product/x.json", record("product:x", "product", "Продукт",
                                                 [{"type_id": "supports", "target": {"kind": "record",
                                                                                     "id": "plan:r"}}]))
    write(root, "archive/old.md", md("Старое", "note", "[план](../work/p.md)"))
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)["data"]


def code(result):
    assert result.exit_code != 0, result.output
    return json.loads(result.stdout)["diagnostics"][0]["code"]


def ids(nodes):
    return {node["id"] for node in nodes}


def edges(result):
    return {(edge["type_id"], edge["from"], edge["to"]) for edge in result["edges"]}


def test_collection_with_related_ideas(root):
    data = body(run(root, "relations", "search", "--doc-type", "state_doc", "--status", "active",
                    "--related-type", "note"))
    meta, result = data["meta"], data["result"]
    assert meta["command"] == "relations search" and meta["total"] == 1 and meta["nodes_truncated"] is False
    assert meta["scope"] == {"dataset_id": "dataset-rel", "depth": 1, "detail": "brief"}
    assert result["seeds"] == ["doc:work/p.md"]
    assert ids(result["nodes"]) == {"doc:work/p.md", "doc:work/i.md", "doc:work/shared.md"}
    assert {("covers", "doc:work/p.md", "doc:work/i.md"), ("mention", "doc:work/i.md", "doc:work/p.md"),
            ("related", "doc:work/p.md", "doc:work/shared.md")} <= edges(result)
    node = next(node for node in result["nodes"] if node["id"] == "doc:work/p.md")
    assert node == {"id": "doc:work/p.md", "path": "work/p.md", "kind": "document", "type": "state_doc",
                    "title": "План П", "status": "active"}
    assert result["unresolved"] == [{"source": "doc:work/p.md", "field": "related", "value": "[[ghost]]",
                                     "candidates": []}]


def test_from_ids_paths_records_detail_and_depth(root):
    data = body(run(root, "relations", "search", "--from", "plan:r|work/p.md", "--detail", "minimal",
                    "--depth", "0"))
    assert data["result"]["seeds"] == ["plan:r", "doc:work/p.md"]
    assert data["result"]["edges"] == []
    assert data["result"]["nodes"] == [{"id": "plan:r", "path": "records/plan/r.json"},
                                       {"id": "doc:work/p.md", "path": "work/p.md"}]
    full = body(run(root, "relations", "search", "--from", "records/plan/r.json", "--detail", "full"))["result"]
    assert ("supports", "product:x", "plan:r") in edges(full)
    product = next(node for node in full["nodes"] if node["id"] == "product:x")
    assert product["kind"] == "record" and product["type"] == "product" and product["format"] == "json"
    assert {"tags", "dir_type", "archived", "updated"} <= set(product)
    two = body(run(root, "relations", "search", "--from", "doc:work/p.md", "--depth", "2"))["result"]
    assert "doc:work/deep.md" in ids(two["nodes"])
    only = body(run(root, "relations", "search", "--from", "work/p.md", "--relation-type", "covers"))["result"]
    assert edges(only) == {("covers", "doc:work/p.md", "doc:work/i.md")}


def test_collection_filters(root):
    def seeds(*args):
        return body(run(root, "relations", "search", "--depth", "0", *args))["result"]["seeds"]

    assert seeds("--entity-type", "plan|product") == ["plan:r", "product:x"]
    assert seeds("--tag-in", "core") == ["doc:work/p.md"]
    assert seeds("--query", "план к") == ["doc:work/q.md"]
    assert seeds("--within", "records") == ["plan:r", "product:x"]
    assert "doc:archive/old.md" not in seeds()
    assert "doc:archive/old.md" in seeds("--scope", "all")


def test_archive_neighbors_are_hidden_by_default(root):
    active = body(run(root, "relations", "search", "--from", "work/p.md"))["result"]
    assert "doc:archive/old.md" not in ids(active["nodes"])
    every = body(run(root, "relations", "search", "--from", "work/p.md", "--scope", "all"))["result"]
    assert "doc:archive/old.md" in ids(every["nodes"])


def test_tree_view_and_human_outputs(root):
    data = body(run(root, "relations", "search", "--from", "work/p.md", "--view", "tree", "--depth", "2"))
    [tree] = data["result"]["trees"]
    assert tree["id"] == "doc:work/p.md" and "tree_outline" not in data["result"]
    idea = next(child for child in tree["children"] if child["id"] == "doc:work/i.md")
    assert idea["children"][0]["id"] == "doc:work/deep.md"
    text = run(root, "relations", "search", "--from", "work/p.md", "--view", "tree", "--output", "markdown").output
    assert "doc:work/p.md — План П" in text and "trees:" not in text and "nodes:" not in text
    graph = run(root, "relations", "search", "--from", "work/p.md", "--output", "markdown").output
    assert "```mermaid" in graph


def test_pages_of_the_collection(root):
    first = body(run(root, "relations", "search", "--depth", "0", "--limit", "2"))
    assert first["meta"]["truncated"] is True and len(first["result"]["seeds"]) == 2
    second = body(run(root, "relations", "search", "--depth", "0", "--limit", "2",
                      "--cursor", first["meta"]["next_cursor"]))
    assert not set(second["result"]["seeds"]) & set(first["result"]["seeds"])


@pytest.mark.parametrize("args, expected", [
    (("--from", "work/p.md", "--doc-type", "note"), "usage.error"),
    (("--from", "nope.md"), "relations.unknown_node"),
    (("--relation-type", "all"), "usage.unknown_value"),
    (("--related-type", "nope"), "usage.unknown_value"),
    (("--doc-type", "nope"), "usage.unknown_value"),
    (("--entity-type", "nope"), "usage.unknown_value"),
    (("--relation-type", "|"), "usage.empty_filter"),
    (("--within", "missing"), "usage.path_not_found"),
    (("--within", "archive"), "usage.scope_conflict"),
])
def test_refusals(root, args, expected):
    assert code(run(root, "relations", "search", *args)) == expected


@pytest.fixture
def projects_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing", "crm"):
        write(root, f"projects/{slug}/.config.json", json.dumps({"schema_version": 1, "title": slug.title()}))
    write(root, "projects/billing/a.md", md("А", "note", "[б](../crm/b.md)"))
    write(root, "projects/crm/b.md", md("Б", "note", "[в](c.md)"))
    write(root, "projects/crm/c.md", md("В", "note"))
    return root


def test_closed_projects_are_a_boundary(projects_root):
    envelope = json.loads(run(projects_root, "relations", "search", "--from", "projects/billing/a.md",
                              "--depth", "3", "--project", "billing", "--no-core").stdout)
    result = envelope["data"]["result"]
    assert ids(result["nodes"]) == {"doc:projects/billing/a.md", "doc:projects/crm/b.md"}
    assert result["boundary"] == [{"id": "doc:projects/crm/b.md", "project": "crm", "in_active_scope": False}]
    assert envelope["next_actions"]
    seeds = body(run(projects_root, "relations", "search", "--depth", "0", "--within", "projects/billing",
                     "--project", "billing", "--no-core"))["result"]["seeds"]
    assert seeds == ["doc:projects/billing/a.md"]
    assert code(run(projects_root, "relations", "search", "--from", "projects/crm/c.md", "--project", "billing",
                    "--no-core")) == "project.out_of_scope"


def test_relations_graph_and_tree_accept_a_document_id(root):
    write(root, "records/product/y.json", record("product:y", "product", "Ссылается на документ",
                                                 [{"type_id": "supports", "target": {"kind": "document",
                                                                                     "id": "doc:work/p.md"}}]))
    by_id = body(run(root, "relations", "graph", "--from", "doc:work/p.md"))
    by_path = body(run(root, "relations", "graph", "--from", "work/p.md"))
    assert by_id["meta"]["scope"]["from_resolved"] == "work/p.md"
    pairs = {(edge["type_id"], edge["from"], edge["to"]) for edge in by_id["result"]["edges"]}
    assert ("mention", "work/i.md", "work/p.md") in pairs
    assert ("supports", "product:y", "work/p.md") in pairs  # a relation naming the id follows the path
    assert {edge["type_id"] for edge in by_path["result"]["edges"]} == {"mention"}
    tree = body(run(root, "relations", "tree", "--from", "doc:work/p.md"))
    assert tree["meta"]["scope"]["from_resolved"] == "work/p.md"
    assert {group["type_id"] for group in tree["result"]["tree"]["groups"]} == {"mention", "supports"}
    record_tree = body(run(root, "relations", "tree", "--from", "plan:r"))
    assert "from_resolved" not in record_tree["meta"]["scope"]
