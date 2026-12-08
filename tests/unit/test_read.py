"""Stage 10 — read-side use-cases (tree, explain, links, relations text)."""

from __future__ import annotations

from pathlib import Path

from todoc.application.read import (
    audit_links,
    ancestor_fields,
    build_tree_items,
    document_read_failures,
    explain_path_info,
    fit_search_items,
    relations_tree_text,
    search_items_bytes,
    trim_first_search_item,
)


def test_retriever_protocol_signature() -> None:
    """The Retriever port has a machine-checkable signature (stage 10)."""
    from todoc.application.read import Retriever
    assert callable(Retriever.search)


def test_document_read_failures_filters_by_code_and_scope() -> None:
    payload = {"diagnostics": [
        {"code": "file.unsupported", "path": "a/b.md", "message": "x"},
        {"code": "file.unsupported", "path": "other.md", "message": "x"},
        {"code": "markdown.front_matter.yaml_unsafe", "path": "a/b.md", "message": "x"},
        {"code": "unrelated", "path": "a/b.md", "message": "x"},
    ]}
    failures = document_read_failures(payload, "a")
    assert len(failures) == 2  # file.unsupported + yaml_unsafe in scope a
    assert all(f["severity"] == "error" for f in failures)


def test_ancestor_fields_nearest_config(tmp_path: Path) -> None:
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / ".config.json").write_text(
        '{"schema_version": 1, "title": "Notes", "description": "d", "order": 3}', encoding="utf-8")
    from todoc.application.folder_config import load_folder_configs
    cfgs, _ = load_folder_configs(tmp_path)
    fields = ancestor_fields("notes/a.md", cfgs)
    assert fields == {"title": "Notes", "description": "d", "order": 3}


def test_ancestor_fields_without_config() -> None:
    fields = ancestor_fields("a/b/c.md", {})
    assert fields == {"title": None, "description": None, "order": None}


def test_explain_path_folder() -> None:
    folders = [{"path": "notes", "folder_id": "f1", "dir_type": "input", "rule_source": "rule"}]
    documents = []
    info = explain_path_info("notes", folders, documents, {})
    assert info is not None and info["folder"] is True
    assert info["dir_type"] == "input"
    assert info["allowed_doc_types"] is None
    typed = explain_path_info("notes", folders, documents, {}, {"input": {"allowed_doc_types": ["note"]}})
    assert typed is not None and typed["allowed_doc_types"] == ["note"]


def test_explain_path_document() -> None:
    folders = []
    documents = [{"path": "notes/a.md", "document_id": "doc:notes/a.md", "doc_type": "note",
                  "format": "markdown", "rule_source": "rule"}]
    info = explain_path_info("notes/a.md", folders, documents, {})
    assert info is not None and "doc_type" in info and info["document_id"] == "doc:notes/a.md"


def test_explain_path_not_found() -> None:
    assert explain_path_info("ghost", [], [], {}) is None


def test_explain_path_skips_non_matching_documents() -> None:
    folders = []
    documents = [{"path": "other.md", "document_id": "doc:other.md", "doc_type": "note",
                  "format": "markdown", "rule_source": "rule"}]
    assert explain_path_info("ghost.md", folders, documents, {}) is None


def test_audit_links_wikilink_without_target(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "notes").mkdir()
    content = "[[ ]]\n"
    (tmp_path / "notes" / "a.md").write_text(content, encoding="utf-8")
    hash_value = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    documents = [{"path": "notes/a.md", "hash": hash_value, "format": "markdown", "status": "ok"}]
    broken, total = audit_links(tmp_path, documents, set(), ".")
    assert total == 0
    assert broken == []


def test_audit_links_unresolvable_target(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "notes").mkdir()
    content = "[x](#anchor-only)\n"
    (tmp_path / "notes" / "a.md").write_text(content, encoding="utf-8")
    hash_value = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    documents = [{"path": "notes/a.md", "hash": hash_value, "format": "markdown", "status": "ok"}]
    broken, total = audit_links(tmp_path, documents, set(), ".")
    assert total == 0


def test_fit_search_items_breaks_with_non_empty_kept() -> None:
    items = [{"id": "a"}, {"id": "b"}]
    kept, _used, exhausted = fit_search_items(items, 15)  # first fits, second does not
    assert kept == [{"id": "a"}]
    assert exhausted is True


def test_relations_tree_text() -> None:
    tree = {
        "root": "notes/a.md",
        "groups": [{
            "type_id": "rel",
            "edges": [{"id": "r1", "direction": "out", "fragment": "x", "via": "mention",
                       "cycle": False, "children": []}],
        }],
        "truncated": False,
    }
    text = relations_tree_text(tree)
    assert text.splitlines()[0] == "notes/a.md"
    assert "rel → r1#x [mention]" in text


def test_build_tree_items_projection() -> None:
    payload = {
        "folders": [{"folder_id": "f1", "path": "notes", "dir_type": "input"}],
        "documents": [{"document_id": "doc:notes/a.md", "path": "notes/a.md", "status": "ok"}],
        "diagnostics": [],
        "corpus_digest": "d1",
    }
    items, diags, digest = build_tree_items(payload, Path("."), ".", 3, None)
    assert digest == "d1"
    assert {item["kind"] for item in items} == {"folder", "document"}
    doc = next(item for item in items if item["kind"] == "document")
    assert doc["parse_status"] == "ok" and doc["id"] == "doc:notes/a.md"


def test_search_items_bytes() -> None:
    assert search_items_bytes([]) == 0
    assert search_items_bytes([{"id": "a"}]) > 0


def test_trim_first_search_item() -> None:
    item = {"id": "a", "snippet": {"text": "x" * 100, "snippet_truncated": False}}
    # budget that fits the metadata but not the full text
    trimmed = trim_first_search_item(item, search_items_bytes([{**item, "snippet": {**item["snippet"], "text": ""}}]) + 20)
    assert trimmed is not None and trimmed["snippet"]["snippet_truncated"] is True
    assert 0 < len(trimmed["snippet"]["text"]) < 100


def test_trim_first_search_item_without_snippet() -> None:
    assert trim_first_search_item({"id": "a"}, 100) is None


def test_trim_first_search_item_too_small_budget() -> None:
    item = {"id": "a", "snippet": {"text": "x" * 100}}
    assert trim_first_search_item(item, 1) is None


def test_fit_search_items_keeps_ranked_prefix() -> None:
    items = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    kept, used, exhausted = fit_search_items(items, 1000)
    assert len(kept) == 3 and exhausted is False


def test_fit_search_items_trims_first_when_alone_overflows() -> None:
    item = {"id": "a", "snippet": {"text": "y" * 200}}
    kept, _used, exhausted = fit_search_items([item], 120)
    assert len(kept) == 1 and exhausted is True
    assert len(kept[0]["snippet"]["text"]) < 200


def test_build_tree_items_match_query(tmp_path: Path) -> None:
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / ".config.json").write_text(
        '{"schema_version": 1, "title": "Alpha notes", "aliases": "alpha"}', encoding="utf-8")
    (tmp_path / "other").mkdir()
    payload = {
        "folders": [{"folder_id": "f1", "path": "notes", "dir_type": "input"},
                    {"folder_id": "f2", "path": "other", "dir_type": "input"}],
        "documents": [],
        "diagnostics": [],
        "corpus_digest": "d1",
    }
    items, _diags, _digest = build_tree_items(payload, tmp_path, ".", 3, "alpha")
    assert [item["path"] for item in items] == ["notes"]  # only matching folder kept
    assert items[0]["title"] == "Alpha notes"


def test_relations_tree_text_full_edge_rendering() -> None:
    tree = {
        "root": "root.md",
        "groups": [{
            "type_id": "rel",
            "truncated": True,
            "edges": [
                {"id": "r1", "direction": "in", "fragment": "a", "via": "mention",
                 "cycle": True, "children": []},
                {"id": "r2", "direction": "out", "children": [
                    {"type_id": "rel2", "edges": [], "truncated": False}]},
            ],
        }],
        "truncated": True,
    }
    text = relations_tree_text(tree)
    assert "rel ← r1#a [mention] (cycle)" in text
    assert "… (обрезано)" in text
    assert "… (лимит рёбер)" in text


def test_audit_links_wikilink_handling(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "notes").mkdir()
    content = "[[missing]]\n[[a]]\n[plain](../outside.md)\n"
    (tmp_path / "notes" / "a.md").write_text(content, encoding="utf-8")
    b_content = "body\n"
    (tmp_path / "notes" / "b.md").write_text(b_content, encoding="utf-8")
    hash_value = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    b_hash = "sha256:" + hashlib.sha256(b_content.encode("utf-8")).hexdigest()
    documents = [{"path": "notes/a.md", "hash": hash_value, "format": "markdown", "status": "ok"},
                 {"path": "notes/b.md", "hash": b_hash, "format": "markdown", "status": "ok"}]
    broken, total = audit_links(tmp_path, documents, set(), ".")
    assert total == 3
    targets = {b["target"]: b["kind"] for b in broken}
    assert targets.get("missing") == "wikilink"    # wikilink without record → broken
    assert targets.get("../outside.md") == "md"     # link escaping the dataset → broken
    assert "a" not in targets                        # wikilink matching by basename → ok


def test_fit_search_items_drops_tail_when_budget_exhausted() -> None:
    items = [{"id": f"doc-{i}"} for i in range(10)]
    kept, _used, exhausted = fit_search_items(items, 10)
    assert len(kept) < len(items)
    assert exhausted is True


def test_audit_links_detects_broken(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "notes").mkdir()
    content = "[bad](missing.md)\n[ok](b.md)\n"
    (tmp_path / "notes" / "a.md").write_text(content, encoding="utf-8")
    b_content = "body\n"
    (tmp_path / "notes" / "b.md").write_text(b_content, encoding="utf-8")
    hash_value = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    b_hash = "sha256:" + hashlib.sha256(b_content.encode("utf-8")).hexdigest()
    documents = [{"path": "notes/a.md", "hash": hash_value, "format": "markdown", "status": "ok"},
                 {"path": "notes/b.md", "hash": b_hash, "format": "markdown", "status": "ok"}]
    broken, total = audit_links(tmp_path, documents, set(), ".")
    assert total == 2
    assert len(broken) == 1
    assert broken[0]["target"] == "missing.md"
    assert broken[0]["line"] == 1
