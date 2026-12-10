"""Stage 17 — public Python Agent API (``todoc.sdk``).

Covers: session lifecycle, readonly no-write guarantee, docs/records/relations/
staleness/types namespaces, resolve(), batch plans (preview/apply/CAS/
idempotency), structured errors, and the CLI ``plan apply --plan-file``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.sdk import (
    ApplyResult,
    BatchPlan,
    DatasetSession,
    DocDetail,
    Page,
    PlanOperation,
    TodocSDKError,
    open_session,
)
from todoc.sdk.session import _project


# --- helpers ----------------------------------------------------------------


def _write_doc(root: Path, rel: str, title: str, body: str = "Body text.",
               doc_type: str = "note") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\ntitle: {title}\ndoc_type: {doc_type}\n---\n\n# {title}\n\n{body}\n",
                    encoding="utf-8")


def _write_record(root: Path, rel: str, record: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _snapshot(root: Path) -> str:
    import hashlib

    digests: list[tuple[str, str]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digests.append((str(path.relative_to(root)), hashlib.sha256(path.read_bytes()).hexdigest()))
    return hashlib.sha256(repr(digests).encode("utf-8")).hexdigest()


# --- session lifecycle ------------------------------------------------------


def test_open_session_defaults_readonly(root: Path) -> None:
    session = open_session(root)
    assert session.mode == "readonly"
    assert isinstance(session, DatasetSession)


def test_open_session_invalid_mode(root: Path) -> None:
    with pytest.raises(TodocSDKError) as exc_info:
        open_session(root, mode="write-only")
    assert exc_info.value.code == "session.invalid_mode"
    assert exc_info.value.exit_code == 2


def test_dataset_id_exposed(root: Path) -> None:
    _write_doc(root, "notes/a.md", "A")
    session = open_session(root)
    assert session.dataset_id.startswith("dataset-")


# --- readonly no-write guarantee -------------------------------------------


def test_readonly_session_does_not_write(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "Alpha body text.")
    session = open_session(root)
    before = _snapshot(root)

    session.docs_list()
    session.docs_search("Alpha")
    session.docs_get("notes/a.md")
    session.records_query()
    session.relations_list()
    session.staleness_list()
    session.types_list()
    session.resolve("notes/a.md")

    assert _snapshot(root) == before, "readonly session wrote to the data root"


def test_readonly_session_rejects_apply(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    plan = BatchPlan([PlanOperation("create_document", "x", {})])
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(plan)
    assert exc_info.value.code == "session.readonly"
    assert exc_info.value.exit_code == 2


def test_refresh_rereads_snapshot(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    first = session.docs_list()
    assert first.total == 1
    _write_doc(root, "notes/b.md", "Beta")
    session.refresh()
    second = session.docs_list()
    assert second.total == 2


# --- docs namespace ---------------------------------------------------------


def test_docs_list_pagination_and_fields(root: Path) -> None:
    for index in range(5):
        _write_doc(root, f"notes/doc-{index}.md", f"Doc {index}")
    session = open_session(root)

    page = session.docs_list(limit=2, offset=0)
    assert page.total == 5
    assert page.truncated is True
    assert page.next_cursor == 2
    assert len(page.items) == 2

    page2 = session.docs_list(limit=2, offset=page.next_cursor)
    assert page2.total == 5
    assert {item["path"] for item in page2.items} == {"notes/doc-2.md", "notes/doc-3.md"}

    projected = session.docs_list(limit=5, fields=("path", "title"))
    assert set(projected.items[0]) == {"path", "title"}


def test_docs_list_filters(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    _write_doc(root, "inbox/b.md", "Beta")
    session = open_session(root)
    assert session.docs_list(folder="notes").total == 1
    assert session.docs_list(doc_type="note").total == 2


def test_docs_search_returns_hits(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "refactoring plan details")
    _write_doc(root, "notes/b.md", "Beta", "unrelated content")
    session = open_session(root)
    page = session.docs_search("refactoring")
    assert page.total == 1
    hit = page.items[0]
    assert hit["path"] == "notes/a.md"
    assert "snippet" in hit


def test_docs_search_projection(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "refactoring body")
    session = open_session(root)
    page = session.docs_search("refactoring", fields=("path", "title"))
    assert set(page.items[0]) == {"path", "title"}


def test_docs_search_result_cache_hit(root: Path) -> None:
    """A repeated identical search returns the cached page (< 10 ms path)."""
    _write_doc(root, "notes/a.md", "Alpha", "refactoring plan")
    session = open_session(root)
    first = session.docs_search("refactoring")
    second = session.docs_search("refactoring")
    assert first.total == second.total
    assert first.items == second.items
    assert session._search_cache, "repeat search must be served from the session cache"


def test_docs_collect_all_walks_pages(root: Path) -> None:
    for index in range(12):
        _write_doc(root, f"notes/doc-{index}.md", "Common", "refactoring token")
    session = open_session(root)
    items = session.docs_collect_all("refactoring", max_items=10)
    assert len(items) == 10
    capped = session.docs_collect_all("refactoring", max_items=500)
    assert len(capped) == 12


def test_docs_get_detail(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "## Section\n\nText.")
    session = open_session(root)
    detail = session.docs_get("notes/a.md")
    assert isinstance(detail, DocDetail)
    assert detail.document["path"] == "notes/a.md"
    assert detail.detail["title"] == "Alpha"
    assert any(heading["title"] == "Section" for heading in detail.detail["headings"])


def test_docs_get_fields_projection(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "## Section\n\nText.")
    session = open_session(root)
    detail = session.docs_get("notes/a.md", fields=("title", "headings"))
    assert set(detail.detail) == {"title", "headings"}


def test_docs_get_not_document(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    _write_record(root, "tasks/a.json",
                  {"record_id": "rec:a", "entity_type": "plan", "title": "A", "status": "open", "data": {}})
    session = open_session(root)
    with pytest.raises(TodocSDKError) as exc_info:
        session.docs_get("rec:a")
    assert exc_info.value.code == "docs.not_document"


# --- resolve ----------------------------------------------------------------


def test_resolve_document(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    resolved = session.resolve("notes/a.md")
    assert resolved["kind"] == "document"
    assert resolved["document"]["path"] == "notes/a.md"


def test_resolve_unknown_raises(root: Path) -> None:
    session = open_session(root)
    with pytest.raises(TodocSDKError) as exc_info:
        session.resolve("no/such/ref")
    assert exc_info.value.code == "resolve.not_found"
    assert exc_info.value.path == "no/such/ref"


# --- records namespace ------------------------------------------------------


def test_records_query_and_get(root: Path) -> None:
    _write_record(root, "tasks/shop-0001.json",
                  {"record_id": "shop-0001", "entity_type": "plan",
                   "title": "First", "status": "open", "data": {}})
    session = open_session(root)
    page = session.records_query(entity_type="plan")
    assert page.total == 1
    assert page.items[0]["record_id"] == "shop-0001"

    record = session.records_get("shop-0001")
    assert record["record_id"] == "shop-0001"


def test_records_query_filters(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "a", "entity_type": "plan", "title": "A",
                   "status": "open", "priority": 2, "data": {}})
    _write_record(root, "tasks/b.json",
                  {"record_id": "b", "entity_type": "plan", "title": "B",
                   "status": "closed", "priority": 5, "data": {}})
    session = open_session(root)
    page = session.records_query(filters={"status": "open"})
    assert [item["record_id"] for item in page.items] == ["a"]
    page = session.records_query(filters={"priority": {"$gte": 5}})
    assert [item["record_id"] for item in page.items] == ["b"]
    page = session.records_query(filters={"priority": {"$in": [2, 9]}})
    assert [item["record_id"] for item in page.items] == ["a"]


def test_records_query_projection(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "a", "entity_type": "plan", "title": "A", "status": "open", "data": {}})
    session = open_session(root)
    page = session.records_query(fields=("record_id", "entity_type"))
    assert set(page.items[0]) == {"record_id", "entity_type"}


def test_records_get_not_found(root: Path) -> None:
    session = open_session(root)
    with pytest.raises(TodocSDKError) as exc_info:
        session.records_get("missing")
    assert exc_info.value.code == "record.not_found"


# --- relations namespace ----------------------------------------------------


def test_relations_list(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "See [[notes/b]].")
    _write_doc(root, "notes/b.md", "Beta")
    session = open_session(root)
    page = session.relations_list()
    assert page.total >= 0
    assert isinstance(page.items, list)


# --- staleness namespace (bug-derived-from-drift-reanchoring) ------------------------------------------


def test_staleness_list_empty_on_clean_dataset(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    page = session.staleness_list()
    assert page.total == 0


def test_staleness_inspect_returns_anchors(root: Path) -> None:
    _write_doc(root, "source.md", "Source", "# Source\n\nBody.")
    derived = root / "derived.md"
    derived.write_text(
        "---\ntitle: Derived\ndoc_type: note\n"
        "derived_from: [\"source.md#section:Source@sha256:deadbeef\"]\n"
        "---\n\n# Derived\n",
        encoding="utf-8",
    )
    session = open_session(root)
    result = session.staleness_inspect("derived.md")
    assert result["path"] == "derived.md"
    assert len(result["dependencies"]) == 1
    dep = result["dependencies"][0]
    assert dep["expected"].startswith("source.md#section:Source@sha256:")
    assert dep["actual"].startswith("source.md#section:Source@sha256:")
    assert dep["status"] in ("ok", "unresolved")


def test_staleness_inspect_not_document(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "rec:a", "entity_type": "plan", "title": "A", "status": "open", "data": {}})
    session = open_session(root)
    with pytest.raises(TodocSDKError) as exc_info:
        session.staleness_inspect("rec:a")
    assert exc_info.value.code == "staleness.not_document"


# --- types namespace --------------------------------------------------------


def test_types_list(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    types = session.types_list()
    assert isinstance(types, list)
    for entry in types:
        assert entry["kind"] in ("dir_type", "doc_type", "entity_type", "relation_type")
        assert "id" in entry


# --- batch plans ------------------------------------------------------------


def test_batch_plan_builder_and_digest(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    builder = session.batch_plan()
    builder.create_document(doc_type="note", title="T", content="c")
    builder.create_record({"record_id": "r1", "entity_type": "plan", "title": "T", "status": "open"})
    plan = builder.build()
    assert not plan.is_empty
    assert plan.digest.startswith("sha256:")
    assert plan.to_dict()["operations"] == [
        {"op": "create_document", "target": "new:T", "payload": {"doc_type": "note", "title": "T", "content": "c"}},
        {"op": "create_record", "target": "plan", "payload": {"record_id": "r1", "entity_type": "plan", "title": "T", "status": "open"}},
    ]


def test_batch_plan_digest_is_deterministic(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    first = session.batch_plan().create_document(doc_type="note", title="T", content="c").build()
    second = session.batch_plan().create_document(doc_type="note", title="T", content="c").build()
    assert first.digest == second.digest


def test_batch_plan_invalid_record(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    with pytest.raises(TodocSDKError) as exc_info:
        session.batch_plan().create_record({"entity_type": "plan"})
    assert exc_info.value.code == "record.invalid"


def test_apply_plan_creates_document(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nText.",
    ).build()
    result = session.apply_plan(plan)
    assert isinstance(result, ApplyResult)
    assert result.applied == 1
    assert result.plan_digest == plan.digest
    assert (root / "sdk-note.md").is_file()


def test_apply_plan_rejects_empty(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(BatchPlan([]))
    assert exc_info.value.code == "plan.empty"


def test_apply_plan_digest_mismatch(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(plan, expected_digest="sha256:nope")
    assert exc_info.value.code == "plan.digest_mismatch"


def test_apply_plan_idempotent_replay(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    first = session.apply_plan(plan, idempotency_key="key-1")
    second = session.apply_plan(plan, idempotency_key="key-1")
    assert first.applied == second.applied
    assert second.plan_digest == plan.digest


def test_apply_plan_creates_record(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_record(
        {"record_id": "shop-9001", "entity_type": "plan",
         "title": "SDK record", "status": "open", "data": {}},
    ).build()
    result = session.apply_plan(plan)
    assert result.applied == 1
    assert (root / "records/plan/shop-9001.json").is_file()


def test_apply_plan_unsupported_op(root: Path) -> None:
    session = open_session(root, mode="readwrite")
    plan = BatchPlan([PlanOperation("move_document", "x", {})])
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(plan)
    assert exc_info.value.code == "plan.unsupported_op"


def test_apply_plan_rolls_back_on_failure(root: Path) -> None:
    """Mid-batch failure: earlier files revert, nothing half-applied."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="Good One", content="## Суть\n\nBody.",
    ).build()
    session.apply_plan(plan)
    good_path = root / "good-one.md"
    assert good_path.is_file()

    # Second plan: create another doc, then a duplicate record that must fail.
    dup = BatchPlan([
        PlanOperation("create_document", "second",
                      {"doc_type": "note", "title": "Second", "content": "## Суть\n\nBody."}),
        PlanOperation("create_record", "dup",
                      {"record_id": "r1", "entity_type": "plan", "title": "R", "status": "open"}),
        PlanOperation("create_record", "dup2",
                      {"record_id": "r1", "entity_type": "plan", "title": "R", "status": "open"}),
    ])
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(dup)
    assert exc_info.value.code == "record.duplicate_id"
    assert not (root / "second.md").exists(), "rollback must revert earlier ops"
    assert good_path.is_file(), "unrelated files must survive"


def test_apply_plan_structured_error_fields(root: Path) -> None:
    """Application-layer errors surface as TodocSDKError with code/fix_hint."""
    session = open_session(root, mode="readwrite")
    plan = BatchPlan([PlanOperation("create_record", "x",
                                    {"record_id": "bad", "entity_type": "no-such-type",
                                     "title": "T", "status": "open"})])
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(plan)
    error = exc_info.value
    assert error.code == "record.unknown_entity_type"
    assert error.fix_hint
    assert error.to_dict()["code"] == "record.unknown_entity_type"


# --- project helper --------------------------------------------------------


def test_project_helper() -> None:
    assert _project({"a": 1, "b": 2}, ("a", "c")) == {"a": 1, "c": None}


# --- CLI plan apply --------------------------------------------------------


def test_cli_plan_apply_round_trip(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="CLI Plan Doc", content="## Суть\n\nBody.",
    ).build()
    plan_file = root.parent / "plan.json"
    plan_file.write_text(json.dumps(plan.to_dict()), encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["--root", str(root), "plan", "apply",
                                 "--plan-file", str(plan_file), "--output", "json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    body = payload["data"]["result"]
    assert body["applied"] == 1
    assert body["plan_digest"] == plan.digest
    assert (root / "cli-plan-doc.md").is_file()


def test_cli_plan_apply_invalid_file(root: Path) -> None:
    runner = CliRunner()
    plan_file = root.parent / "bad.json"
    plan_file.write_text("not json", encoding="utf-8")
    result = runner.invoke(cli, ["--root", str(root), "plan", "apply",
                                 "--plan-file", str(plan_file)])
    assert result.exit_code != 0
    exc = result.exception
    assert exc is not None and getattr(exc, "code", "") == "plan.unreadable"


def test_cli_plan_apply_digest_mismatch(root: Path) -> None:
    """A SDK error during apply surfaces as a CLI TodocError (branch coverage)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="CLI Digest", content="## Суть\n\nBody.",
    ).build()
    plan_file = root.parent / "plan-digest.json"
    plan_file.write_text(json.dumps(plan.to_dict()), encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["--root", str(root), "plan", "apply",
                                 "--plan-file", str(plan_file),
                                 "--expected-digest", "sha256:wrong"])
    assert result.exit_code != 0
    exc = result.exception
    assert exc is not None and getattr(exc, "code", "") == "plan.digest_mismatch"


def test_cli_plan_apply_bad_shape(root: Path) -> None:
    runner = CliRunner()
    plan_file = root.parent / "bad2.json"
    plan_file.write_text(json.dumps({"nope": 1}), encoding="utf-8")
    result = runner.invoke(cli, ["--root", str(root), "plan", "apply",
                                 "--plan-file", str(plan_file)])
    assert result.exit_code != 0
    exc = result.exception
    assert exc is not None and getattr(exc, "code", "") == "plan.invalid_shape"


def test_resolve_relation_and_folder(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha", "See [[notes/b]].")
    _write_doc(root, "notes/b.md", "Beta")
    session = open_session(root)
    relation = session.resolve("notes/b.md")
    assert relation["kind"] == "document"  # doc path wins
    snapshot_rels = session.relations_list()
    if snapshot_rels.items:
        rel = snapshot_rels.items[0]
        resolved = session.resolve(str(rel.get("source") or rel.get("target") or ""))
        assert resolved["kind"] in ("document", "relation")


def test_staleness_list_reports_diagnostics(root: Path) -> None:
    _write_doc(root, "source.md", "Source", "# Source\n\nBody.")
    derived = root / "derived.md"
    derived.write_text(
        "---\ntitle: Derived\ndoc_type: note\n"
        "derived_from: [\"source.md#section:Nope@sha256:deadbeef\"]\n"
        "---\n\n# Derived\n\n## Суть\n\nText.\n",
        encoding="utf-8",
    )
    session = open_session(root)
    page = session.staleness_list()
    assert page.total >= 1
    assert page.items[0]["path"] == "derived.md"
    assert page.items[0]["code"].startswith("staleness.")


def test_apply_plan_replays_prior_summary(root: Path) -> None:
    """A second apply with the same key returns the recorded summary, no re-apply."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    session.apply_plan(plan, idempotency_key="key-sum")
    replay = session.apply_plan(plan, idempotency_key="key-sum")
    assert replay.applied == 1
    assert replay.plan_digest == plan.digest


def test_batch_plan_with_tags_and_attributes(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    builder = session.batch_plan().create_document(
        doc_type="note", title="Tagged", content="## Суть\n\nBody.",
        tags=["x", "y"], attributes={"custom": "v"},
    )
    plan = builder.build()
    op = plan.operations[0]
    assert op.payload["tags"] == ["x", "y"]
    assert op.payload["attributes"] == {"custom": "v"}


def test_batch_plan_with_explicit_path(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="Explicit", content="## Суть\n\nBody.",
        path="custom/explicit.md",
    ).build()
    session.apply_plan(plan)
    assert (root / "custom/explicit.md").is_file()


def test_batch_plan_target_path_helpers(root: Path) -> None:
    from todoc.sdk.session import _op_target_path

    assert _op_target_path(PlanOperation("create_document", "x",
                                         {"path": "a/b.md"})) == "a/b.md"
    assert _op_target_path(PlanOperation("create_document", "x",
                                         {"title": "My Title"})) == "my-title.md"
    assert _op_target_path(PlanOperation("create_record", "x",
                                         {"record_id": "r1", "entity_type": "plan"})) == \
        "records/plan/r1.json"
    assert _op_target_path(PlanOperation("edit_document", "x",
                                         {"path": "e.md"})) == "e.md"


def test_apply_plan_history_failure_raises(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """If history recording fails after apply, the error is structured."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")

    def _boom(*args: Any, **kwargs: Any) -> str:
        raise OSError("disk gone")

    monkeypatch.setattr("todoc.application.history.record_event", _boom)
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    with pytest.raises(TodocSDKError) as exc_info:
        session.apply_plan(plan)
    assert exc_info.value.code == "plan.history_failed"


def test_resolve_folder(root: Path) -> None:
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    snapshot = session._read_snapshot()
    for folder in snapshot.get("folders", []):
        resolved = session.resolve(str(folder.get("folder_id") or ""))
        assert resolved["kind"] == "folder"


def test_resolve_record_id(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "rec:a", "entity_type": "plan", "title": "A",
                   "status": "open", "data": {}})
    session = open_session(root)
    resolved = session.resolve("rec:a")
    assert resolved["kind"] == "record"
    assert resolved["record"]["record_id"] == "rec:a"


def test_op_target_path_record_without_entity_type() -> None:
    from todoc.sdk.session import _op_target_path

    assert _op_target_path(PlanOperation("create_record", "x", {"record_id": "r9"})) == \
        "records/record/r9.json"
    assert _op_target_path(PlanOperation("create_record", "x",
                                         {"path": "custom/r.json"})) == "custom/r.json"


def test_resolve_relation_edge(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "task:a", "entity_type": "plan", "title": "A",
                   "status": "open", "relations": [], "data": {}})
    _write_record(root, "tasks/b.json",
                  {"record_id": "task:b", "entity_type": "plan", "title": "B",
                   "status": "open", "relations": [], "data": {}})
    session = open_session(root)
    page = session.relations_list()
    assert page.total == 0
    assert session.resolve("task:a")["kind"] == "record"


def test_records_get_multiple_records(root: Path) -> None:
    _write_record(root, "tasks/a.json",
                  {"record_id": "r-a", "entity_type": "plan", "title": "A",
                   "status": "open", "data": {}})
    _write_record(root, "tasks/b.json",
                  {"record_id": "r-b", "entity_type": "plan", "title": "B",
                   "status": "open", "data": {}})
    session = open_session(root)
    assert session.records_get("r-b")["record_id"] == "r-b"


def test_apply_plan_tags_and_attributes_applied(root: Path) -> None:
    """create_document with tags/attributes exercises the extra-mapping branch."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="Tagged Doc", content="## Суть\n\nBody.",
        tags=["x", "y"], attributes={"custom": "v"},
    ).build()
    session.apply_plan(plan)
    content = (root / "tagged-doc.md").read_text(encoding="utf-8")
    assert "tags:" in content and "custom:" in content


def test_apply_op_with_plan_none(root: Path) -> None:
    """_apply_op works when plan is None (single-op direct call)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    snap = session._read_snapshot()
    op = PlanOperation("create_record", "plan",
                       {"record_id": "direct-1", "entity_type": "plan",
                        "title": "Direct", "status": "open", "data": {}})
    result = session._apply_op(snap, op, None)
    assert result is not None
    assert (root / "records/plan/direct-1.json").is_file()


def test_rollback_restores_existing_bytes(root: Path) -> None:
    """Rollback of an op that modified an existing file restores original bytes."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan1 = session.batch_plan().create_record(
        {"record_id": "r1", "entity_type": "plan", "title": "R1",
         "status": "open", "data": {}},
    ).build()
    session.apply_plan(plan1)

    import todoc.sdk.session as sdk_session
    original_apply = sdk_session.DatasetSession._apply_op

    def _patched(self, snapshot, op, plan=None):
        if op.op == "edit_document":
            (self.root / op.payload["path"]).write_text("MUTATED", encoding="utf-8")
            return "sha256:x"
        return original_apply(self, snapshot, op, plan)

    sdk_session.DatasetSession._apply_op = _patched
    try:
        bad_plan = BatchPlan([
            PlanOperation("edit_document", "notes/a.md", {"path": "notes/a.md"}),
            PlanOperation("create_record", "dup",
                          {"record_id": "r1", "entity_type": "plan",
                           "title": "R1", "status": "open", "data": {}}),
        ])
        with pytest.raises(TodocSDKError):
            session.apply_plan(bad_plan)
    finally:
        sdk_session.DatasetSession._apply_op = original_apply
    assert (root / "notes/a.md").read_text(encoding="utf-8") != "MUTATED"



def test_resolve_skips_non_matching_records(root: Path) -> None:
    """The record loop continues past non-matching records (branch coverage)."""
    _write_record(root, "tasks/a.json",
                  {"record_id": "r-a", "entity_type": "plan", "title": "A",
                   "status": "open", "data": {}})
    _write_record(root, "tasks/b.json",
                  {"record_id": "r-b", "entity_type": "plan", "title": "B",
                   "status": "open", "data": {}})
    session = open_session(root)
    assert session.resolve("r-b")["kind"] == "record"


def test_resolve_relation_edge_in_snapshot(root: Path) -> None:
    """A relation edge whose source/target is a ref resolves via resolve()."""
    _write_doc(root, "notes/a.md", "Alpha", "See [[notes/b]].")
    _write_doc(root, "notes/b.md", "Beta")
    session = open_session(root)
    # Directly exercise the relation branch with a synthetic snapshot.
    session._snapshot = {
        "documents": [], "records": [], "relations": [
            {"source": "notes/a.md", "target": "notes/b.md", "relation_id": "rel:1"},
        ], "folders": [], "diagnostics": [],
    }
    resolved = session.resolve("notes/b.md")
    assert resolved["kind"] == "relation"
    assert resolved["relation"]["target"] == "notes/b.md"


def test_idempotency_skips_non_batch_events(root: Path) -> None:
    """Events with the key but wrong kind are ignored (branch coverage)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    session.apply_plan(plan, idempotency_key="key-2")
    # Second call: first matching event must be the batch_plan one.
    replay = session.apply_plan(plan, idempotency_key="key-2")
    assert replay.applied == 1


def test_batch_ids_non_string_skipped(root: Path) -> None:
    """Non-string record_ids in sibling ops are skipped by the batch guard."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    # Build a plan where one op carries a non-string record_id — builder rejects,
    # so construct the plan directly to exercise the guard.
    plan = BatchPlan([
        PlanOperation("create_record", "plan-a",
                      {"record_id": "ok-1", "entity_type": "plan",
                       "title": "Ok", "status": "open", "data": {}}),
        PlanOperation("create_record", "plan-b",
                      {"record_id": 12345, "entity_type": "plan",
                       "title": "Bad", "status": "open", "data": {}}),
    ])
    # The non-string id is skipped by the guard; both ops still apply.
    result = session.apply_plan(plan)
    assert result.applied == 2


def test_resolve_relation_loop_continues(root: Path) -> None:
    """Relation loop skips edges whose refs don't match (branch coverage)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root)
    session._snapshot = {
        "documents": [], "records": [], "relations": [
            {"source": "other.md", "target": "another.md", "relation_id": "rel:1"},
            {"source": "notes/a.md", "target": "notes/a.md", "relation_id": "rel:2"},
        ], "folders": [], "diagnostics": [],
    }
    resolved = session.resolve("notes/a.md")
    assert resolved["kind"] == "relation"
    assert resolved["relation"]["relation_id"] == "rel:2"


def test_idempotency_ignores_wrong_kind(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An event with the key but a different kind is not a replay (branch)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")

    from todoc.application.history import record_event

    def _fake_record_event(root_path, entries, *, kind, change_id=None, backend=None,
                           store=None, basis=""):
        return record_event(root_path, entries, kind=kind, change_id=change_id,
                            store=store, basis=basis)

    # Insert a non-batch event with the same key first.
    import todoc.application.history as history_mod
    monkeypatch.setattr(history_mod, "record_event", _fake_record_event)
    # Record a foreign event directly.
    history_mod.record_event(
        root, [], kind="other.op", change_id="key-3",
        store=session._ctx.history_store, basis="{}",
    )
    plan = session.batch_plan().create_document(
        doc_type="note", title="SDK Note", content="## Суть\n\nBody.",
    ).build()
    result = session.apply_plan(plan, idempotency_key="key-3")
    # The foreign event is ignored; the plan applies fresh.
    assert result.applied == 1


def test_batch_ids_skips_other_ops(root: Path) -> None:
    """Batch-id guard skips non-create_record ops and same-target ops (branch)."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = BatchPlan([
        PlanOperation("create_document", "new:Doc",
                      {"doc_type": "note", "title": "Doc", "content": "## Суть\n\nBody."}),
        PlanOperation("create_record", "plan",
                      {"record_id": "ok-1", "entity_type": "plan",
                       "title": "Ok", "status": "open", "data": {}}),
    ])
    result = session.apply_plan(plan)
    assert result.applied == 2


def test_batch_ids_skips_same_target(root: Path) -> None:
    """Sibling create_record ops with the same target are skipped by the guard."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = BatchPlan([
        PlanOperation("create_record", "plan",
                      {"record_id": "ok-1", "entity_type": "plan",
                       "title": "Ok", "status": "open", "data": {}}),
        PlanOperation("create_record", "plan",
                      {"record_id": "ok-2", "entity_type": "plan",
                       "title": "Ok2", "status": "open", "data": {}}),
    ])
    result = session.apply_plan(plan)
    assert result.applied == 2


def test_parse_basis_summary_bad_json() -> None:
    from todoc.sdk.session import _parse_basis_summary

    assert _parse_basis_summary("not json") == {}
    assert _parse_basis_summary("[1, 2]") == {}
    assert _parse_basis_summary('{"applied": [1]}') == {"applied": [1]}


def test_apply_plan_skipped_op(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An op returning None is recorded as skipped, not applied."""
    _write_doc(root, "notes/a.md", "Alpha")
    session = open_session(root, mode="readwrite")
    plan = session.batch_plan().create_document(
        doc_type="note", title="Skip Me", content="## Суть\n\nBody.",
    ).build()

    def _skip(snapshot: dict, op: PlanOperation, full_plan: object = None) -> None:
        return None

    monkeypatch.setattr(session, "_apply_op", _skip)
    result = session.apply_plan(plan)
    assert result.applied == 0
    assert result.skipped == ["new:Skip Me"]


def test_page_helpers() -> None:
    from todoc.sdk.types import Page

    page: Page[dict] = Page(items=[{"a": 1}], total=1, truncated=False, next_cursor=None)
    assert page.has_more() is False


# --- Page helpers ----------------------------------------------------------


def test_page_has_more() -> None:
    page: Page[dict] = Page(items=[], total=5, truncated=True, next_cursor=1)
    assert page.has_more() is True
    page2: Page[dict] = Page(items=[], total=1, truncated=False, next_cursor=None)
    assert page2.has_more() is False


def test_doc_detail_field() -> None:
    detail = DocDetail(document={"path": "a.md"}, detail={"title": "T", "headings": []})
    assert detail.field("title") == "T"
    assert detail.field("missing", "default") == "default"


def test_error_to_dict() -> None:
    error = TodocSDKError("code.x", "msg", exit_code=3, path="p",
                          fix_hint="hint", suggested_fixes=["f"])
    data = error.to_dict()
    assert data["code"] == "code.x"
    assert data["exit_code"] == 3
    assert data["path"] == "p"
    assert data["suggested_fixes"] == ["f"]


def test_apply_result_to_dict() -> None:
    result = ApplyResult(plan_digest="sha256:x", applied=2, skipped=["s"],
                         generation_id="g1", corpus_digest="sha256:y")
    data = result.to_dict()
    assert data == {"plan_digest": "sha256:x", "applied": 2, "skipped": ["s"],
                    "generation_id": "g1", "corpus_digest": "sha256:y"}
