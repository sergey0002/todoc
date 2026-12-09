# tests/unit/test_tags_catalog.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задачи 5–6 (bug-no-tag-listing-or-record-filter): каталог тегов и план записи.
from types import SimpleNamespace

import pytest

from todoc.application.tags import (MirrorRecordError, normalize_tag, normalize_tags, plan_tags,
                                    resolve_tag_target, tag_catalog)
from todoc.application.validator import validate_tag_list
from todoc.errors import ValidationError


def _doc(path, tags, doc_id=None):
    return {"document_id": doc_id or f"doc:{path}", "path": path, "tags": tags}


def _rec(path, record_id, tags=None, source=None):
    data = {}
    if tags is not None:
        data["tags"] = tags
    if source is not None:
        data["source_path"] = source
    return {"record_id": record_id, "path": path, "data": data}


def _fixture():
    documents = [
        _doc("ideas/x.md", ["Security", "cli"]),
        _doc("notes/y.md", ["security", "  cli ", "cli"]),
        _doc("records/documents/x.json", ["security"]),        # индекс видит запись как документ
        _doc("records/tasks/t.json", []),
    ]
    records = [
        _rec("records/documents/x.json", "document:x", ["security"], source="ideas/x.md"),
        _rec("records/tasks/t.json", "task:t", ["ops"], source="ideas/missing.md"),
        _rec("records/tasks/u.json", "task:u"),
    ]
    folders = {"ideas": SimpleNamespace(tags=["security", "ideas"]), "notes": SimpleNamespace(tags=[])}
    return documents, records, folders


def test_normalize():
    assert normalize_tag("  Security ") == "security"
    assert normalize_tags(["A", "a", " ", 3, "b"]) == ["a", "b"]


def test_catalog_counts_entities_and_mirrors():
    rows = {row["tag"]: row for row in tag_catalog(*_fixture())}
    assert rows["security"] == {"tag": "security", "count": 3, "docs": 2, "records": 0,
                                "folders": 1, "mirrors": 1}
    assert rows["cli"] == {"tag": "cli", "count": 2, "docs": 2, "records": 0, "folders": 0, "mirrors": 0}
    # source_path на несуществующий файл — обычная запись, не зеркало
    assert rows["ops"] == {"tag": "ops", "count": 1, "docs": 0, "records": 1, "folders": 0, "mirrors": 0}
    assert rows["ideas"]["folders"] == 1


def test_catalog_sort_kind_within_match():
    documents, records, folders = _fixture()
    assert [row["tag"] for row in tag_catalog(documents, records, folders)] == ["security", "cli", "ideas", "ops"]
    assert [row["tag"] for row in tag_catalog(documents, records, folders, sort="tag")] == [
        "cli", "ideas", "ops", "security"]
    only_records = tag_catalog(documents, records, folders, kinds=("record",))
    assert [(row["tag"], row["count"], row["mirrors"]) for row in only_records] == [("ops", 1, 0), ("security", 0, 1)]
    scoped = tag_catalog(documents, records, folders, within="notes/")
    assert [row["tag"] for row in scoped] == ["cli", "security"]
    assert [row["tag"] for row in tag_catalog(documents, records, folders, match="SEC")] == ["security"]
    assert tag_catalog([], [], {}) == []


def test_plan_tags_modes():
    assert plan_tags(["a", "B"], ["c", "C", "a"], "replace") == ["c", "a"]
    assert plan_tags(["a", "B"], ["c", "b"], "add") == ["a", "b", "c"]
    assert plan_tags(["a", "B", "c"], ["b"], "remove") == ["a", "c"]
    with pytest.raises(ValidationError) as exc:
        plan_tags([], [], "merge")
    assert exc.value.code == "usage.unknown_value"


@pytest.mark.parametrize(("tags", "ok"), [
    ([], True), (["cli", "теги", "a1-b2"], True), (["x" * 32], True),
    (["a"], False), (["x" * 33], False), (["Bad"], False), (["a_b"], False),
    ([f"t{n}" for n in range(9)], False), ("cli", False), ([1], False),
])
def test_validate_tag_list(tags, ok):
    assert (validate_tag_list(tags) is None) is ok


def test_resolve_targets():
    documents, records, folders = _fixture()
    doc = resolve_tag_target("doc:ideas/x.md", documents, records, folders)
    assert (doc.kind, doc.path, doc.tags) == ("document", "ideas/x.md", ["Security", "cli"])
    by_path = resolve_tag_target("doc:notes/y.md", [_doc("notes/y.md", ["a"], "doc:custom")], [], {})
    assert by_path.entry["document_id"] == "doc:custom"
    folder = resolve_tag_target("folder:ideas/", documents, records, folders)
    assert (folder.kind, folder.path, folder.tags) == ("folder", "ideas/.config.json", ["security", "ideas"])
    root = resolve_tag_target("folder:", [], [], {"": SimpleNamespace(tags=None)})
    assert (root.path, root.tags) == (".config.json", [])
    record = resolve_tag_target("task:t", documents, records, folders)
    assert (record.kind, record.path, record.tags) == ("record", "records/tasks/t.json", ["ops"])
    via_doc = resolve_tag_target("doc:records/tasks/u.json", documents + [_doc("records/tasks/u.json", [])],
                                 records, folders)
    assert (via_doc.kind, via_doc.tags) == ("record", [])
    with pytest.raises(MirrorRecordError) as mirror:
        resolve_tag_target("document:x", documents, records, folders)
    assert mirror.value.code == "tags.mirror_record" and mirror.value.source_id == "doc:ideas/x.md"
    with pytest.raises(MirrorRecordError):
        resolve_tag_target("doc:records/documents/x.json", documents, records, folders)
    for missing in ("doc:nope.md", "task:nope", "folder:nope"):
        with pytest.raises(ValidationError) as exc:
            resolve_tag_target(missing, documents, records, folders)
        assert exc.value.code == "tags.target_not_found"
