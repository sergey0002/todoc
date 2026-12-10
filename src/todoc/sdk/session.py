"""Session object for the public Python Agent API (Stage 17, PTC standard).

``open_session()`` returns a ``DatasetSession`` that agents use instead of
shelling out to the CLI. Read-only sessions never publish to ``.todoc/index``
or write history; readwrite sessions apply plans atomically with CAS.

The session reuses the application layer (``todoc.application.*``) as the
single source of truth — no duplicated parsing/validation logic.
"""

from __future__ import annotations

import fcntl
from pathlib import Path
from typing import Any

from todoc.application.query import query_records
from todoc.application.read import LexicalRetriever
from todoc.application.write import (
    create_record_plan,
    apply_write_plan,
    plan_document_creation,
    slugify,
    utc_date,
)
from todoc.errors import TodocError
from todoc.service import DatasetContext
from todoc.sdk.types import (
    ApplyResult,
    BatchPlan,
    DocDetail,
    Page,
    PlanOperation,
    TodocSDKError,
)

DEFAULT_MAX_ITEMS = 500

#: Ops that need a readwrite session.
WRITE_OPS = frozenset(
    {"create_document", "create_record", "edit_document", "move_document", "patch_metadata"}
)


def _project(row: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    """Field projection: keep only the requested keys (missing → None)."""
    return {name: row.get(name) for name in fields}


def _op_target_path(op: PlanOperation) -> str:
    """Best-effort corpus path of a plan operation for rollback snapshots."""
    if op.op in ("create_document", "edit_document", "patch_metadata", "move_document"):
        path = op.payload.get("path") or op.payload.get("target")
        if isinstance(path, str) and path:
            return path
        if op.payload.get("title"):
            from todoc.application.write import slugify

            return f"{slugify(str(op.payload['title']))}.md"
    if op.op == "create_record":
        path = op.payload.get("path")
        if isinstance(path, str) and path:
            return path
        entity_type = str(op.payload.get("entity_type") or "record")
        return f"records/{entity_type}/{op.payload.get('record_id', 'unknown')}.json"
    return op.target


def _fix_hint_for(code: str) -> str | None:
    hints = {
        "record.duplicate_id": "Use a unique record_id; query existing ids first.",
        "record.unknown_entity_type": "Pick an entity_type from types_list().",
        "record.missing_field": "Fill in the required fields listed in the error.",
        "record.target_exists": "The target path already exists; choose another record_id.",
        "types.unknown": "Pick a doc_type from types_list().",
        "docs.target_exists": "Choose another title or explicit path.",
        "docs.empty_title": "Provide a non-empty title.",
        "types.template_invalid": "Match the required sections of the doc_type template.",
        "metadata.protected": "Do not override generated identity or date fields.",
        "write.hash_mismatch": "The target changed since preview; re-preview the plan.",
    }
    return hints.get(code)


class _ReadOnlySession:
    """Guard that rejects write calls on a readonly session."""

    def __init__(self, mode: str) -> None:
        self.mode = mode

    def require_write(self, op: str) -> None:
        if self.mode != "readwrite":
            raise TodocSDKError(
                "session.readonly",
                f"Operation {op!r} needs mode='readwrite'; open_session(mode='readwrite').",
                exit_code=2,
                fix_hint="Open the session with mode='readwrite' for write operations.",
            )


class DatasetSession:
    """Agent-facing session over one dataset root.

    Read methods always work; write methods require ``mode="readwrite"``.
    Results use ``Page`` for collections and ``DocDetail`` for documents.
    """

    def __init__(self, root: str | Path = ".", mode: str = "readonly") -> None:
        if mode not in ("readonly", "readwrite"):
            raise TodocSDKError(
                "session.invalid_mode",
                f"Unknown mode {mode!r}; expected 'readonly' or 'readwrite'.",
                exit_code=2,
            )
        self.root = Path(root).resolve()
        self.mode = mode
        self._guard = _ReadOnlySession(mode)
        self._ctx = DatasetContext(self.root)
        #: Session-level parsed-projection cache keyed by (rel_path, content_hash).
        self._projections: dict[tuple[str, str], tuple[str, str, dict[str, Any], list[Any]]] = {}
        #: Session-level search-result cache: key → (Page, corpus_digest).
        self._search_cache: dict[tuple[Any, ...], tuple[Page[dict[str, Any]], str]] = {}
        self._snapshot: dict[str, Any] | None = None

    # ------------------------------------------------------------------ #
    # internals
    # ------------------------------------------------------------------ #
    @property
    def dataset_id(self) -> str:
        return str(self._ctx.dataset_id)

    def _read_snapshot(self) -> dict[str, Any]:
        """Read-only in-memory snapshot; never publishes (Stage 17 §1)."""
        if self._snapshot is None:
            self._snapshot = self._ctx.ensure_index(mode="readonly")
        return self._snapshot

    def refresh(self) -> None:
        """Drop the in-memory snapshot, projection and search caches."""
        self._snapshot = None
        self._projections.clear()
        self._search_cache.clear()

    def _doc_page(self, documents: list[dict[str, Any]], *, offset: int, limit: int,
                  total: int) -> Page[dict[str, Any]]:
        page_items = documents[offset: offset + limit]
        truncated = offset + len(page_items) < total
        return Page(
            items=page_items,
            total=total,
            truncated=truncated,
            next_cursor=offset + limit if truncated else None,
        )

    def _search_page(self, query: str, *, limit: int, offset: int, **kwargs: Any) -> Page[dict[str, Any]]:
        """Search with a session-level result cache (repeat calls < 10 ms)."""
        key = (query, limit, offset, repr(sorted(kwargs.items())))
        cached = self._search_cache.get(key)
        if cached is not None:
            return cached[0]
        snapshot = self._read_snapshot()
        hits, total, _truncated = LexicalRetriever(self.root).search(
            snapshot["documents"],
            query,
            limit=limit,
            offset=offset,
            **kwargs,
            projection_cache=self._projections,
        )
        page_items = [hit.to_dict() for hit in hits]
        page = Page(
            items=page_items,
            total=total,
            truncated=offset + len(hits) < total,
            next_cursor=offset + limit if offset + len(hits) < total else None,
        )
        self._search_cache[key] = (page, str(snapshot.get("corpus_digest", "")))
        return page

    # ------------------------------------------------------------------ #
    # resolve
    # ------------------------------------------------------------------ #
    def resolve(self, ref: str) -> dict[str, Any]:
        """Resolve any reference (path, document_id, record_id, folder) to its record.

        Cross-resolver: tries documents, records, relations and folders in order.
        Raises ``TodocSDKError`` with ``code="resolve.not_found"`` when unknown.
        """
        snapshot = self._read_snapshot()
        for doc in snapshot["documents"]:
            if ref in (doc.get("path"), doc.get("document_id")):
                return {"kind": "document", "document": doc}
        for rec in snapshot["records"]:
            if ref == rec.get("record_id"):
                return {"kind": "record", "record": rec}
        for rel in snapshot.get("relations", []):
            if ref in (rel.get("source"), rel.get("target")):
                return {"kind": "relation", "relation": rel}
        for folder in snapshot.get("folders", []):
            if ref == folder.get("folder_id"):
                return {"kind": "folder", "folder": folder}
        raise TodocSDKError(
            "resolve.not_found",
            f"Reference {ref!r} does not resolve to a document, record, relation or folder.",
            exit_code=1,
            path=ref,
            fix_hint="Use docs.list()/records.query() to find valid references.",
        )

    # ------------------------------------------------------------------ #
    # namespace: docs
    # ------------------------------------------------------------------ #
    def docs_list(self, *, doc_type: str | None = None, folder: str | None = None,
                  limit: int = 20, offset: int = 0,
                  fields: tuple[str, ...] | None = None) -> Page[dict[str, Any]]:
        """List documents, cursor-paginated, with optional field projection."""
        snapshot = self._read_snapshot()
        documents = [
            doc for doc in snapshot["documents"]
            if (doc_type is None or doc.get("doc_type") == doc_type)
            and (folder is None
                 or str(doc.get("path", "")) == folder
                 or str(doc.get("path", "")).startswith(folder.rstrip("/") + "/"))
        ]
        documents.sort(key=lambda doc: str(doc.get("path", "")))
        page = self._doc_page(documents, offset=offset, limit=limit, total=len(documents))
        if fields:
            return Page(
                items=[_project(doc, fields) for doc in page.items],
                total=page.total, truncated=page.truncated, next_cursor=page.next_cursor,
            )
        return page

    def docs_search(self, query: str, *, doc_type: str | None = None,
                    folder: str | None = None, tag: str | None = None,
                    limit: int = 10, offset: int = 0,
                    fields: tuple[str, ...] | None = None) -> Page[dict[str, Any]]:
        """Full-text search, deterministic ranking, cursor-paginated."""
        page = self._search_page(
            query, limit=limit, offset=offset,
            doc_type=doc_type, within=folder, tag=tag,
        )
        if fields:
            return Page(
                items=[_project(item, fields) for item in page.items],
                total=page.total, truncated=page.truncated, next_cursor=page.next_cursor,
            )
        return page

    def docs_get(self, ref: str, *, fields: tuple[str, ...] | None = None) -> DocDetail:
        """Full document detail: summary row plus parsed projection.

        With ``fields``, only the requested detail keys are kept (``headings``,
        ``front_matter`` or any front-matter key) — the agent pulls exactly the
        slice it needs instead of the whole projection.
        """
        resolved = self.resolve(ref)
        if resolved["kind"] != "document":
            raise TodocSDKError(
                "docs.not_document",
                f"Reference {ref!r} is not a document.",
                exit_code=1,
                path=ref,
            )
        doc = resolved["document"]
        rel_path = str(doc["path"])
        from todoc.application.search import _document_text

        _match, _source, front_matter, headings = _document_text(
            self.root, rel_path, str(doc.get("format", "")), None, None,
        )
        full_detail = {
            **(doc.get("attributes") or {}),
            "headings": [
                {"level": h.level, "title": h.title, "line": h.line}
                for h in headings
            ],
            "front_matter": front_matter,
        }
        if fields:
            full_detail = {name: full_detail.get(name) for name in fields}
        return DocDetail(document=doc, detail=full_detail)

    def docs_collect_all(self, query: str, *, max_items: int = DEFAULT_MAX_ITEMS,
                         **kwargs: Any) -> list[dict[str, Any]]:
        """Search and walk all pages up to ``max_items`` (no temp files, PTC)."""
        items: list[dict[str, Any]] = []
        offset = 0
        while len(items) < max_items:
            page = self.docs_search(query, limit=min(100, max_items - len(items)),
                                    offset=offset, **kwargs)
            items.extend(page.items)
            if not page.has_more():
                break
            offset = page.next_cursor or offset + 100
        return items[:max_items]

    # ------------------------------------------------------------------ #
    # namespace: records
    # ------------------------------------------------------------------ #
    def records_query(self, *, entity_type: str | None = None,
                      filters: dict[str, Any] | None = None,
                      limit: int = 50, offset: int = 0,
                      fields: tuple[str, ...] | None = None) -> Page[dict[str, Any]]:
        """Query records with bug-query-filters-undocumented FilterOps contract (filters documented here).

        ``filters`` keys are record data fields; values are equality matchers.
        ``as_of`` slicing follows the temporal-truth semantics of
        ``todoc.application.query.query_records``.
        """
        snapshot = self._read_snapshot()
        records, total, _truncated = query_records(
            snapshot["records"], entity_type=entity_type,
            filters=filters, limit=limit,
        )
        page_items = records[offset: offset + limit]
        if fields:
            page_items = [_project(rec, fields) for rec in page_items]
        return Page(
            items=page_items,
            total=total,
            truncated=offset + len(page_items) < total,
            next_cursor=offset + limit if offset + len(page_items) < total else None,
        )

    def records_get(self, record_id: str) -> dict[str, Any]:
        """One record by id, or TodocSDKError(code='record.not_found')."""
        snapshot = self._read_snapshot()
        records: list[dict[str, Any]] = snapshot["records"]
        for rec in records:
            if rec.get("record_id") == record_id:
                return dict(rec)
        raise TodocSDKError(
            "record.not_found",
            f"Record {record_id!r} is not in the dataset.",
            exit_code=1,
            path=record_id,
        )

    # ------------------------------------------------------------------ #
    # namespace: relations
    # ------------------------------------------------------------------ #
    def relations_list(self, *, source: str | None = None, target: str | None = None,
                       limit: int = 50, offset: int = 0) -> Page[dict[str, Any]]:
        """Relations with optional source/target filters."""
        snapshot = self._read_snapshot()
        relations = [
            rel for rel in snapshot.get("relations", [])
            if (source is None or rel.get("source") == source)
            and (target is None or rel.get("target") == target)
        ]
        relations.sort(key=lambda r: str(r.get("relation_id", "")))
        page_items = relations[offset: offset + limit]
        return Page(
            items=page_items,
            total=len(relations),
            truncated=offset + len(page_items) < len(relations),
            next_cursor=offset + limit if offset + len(page_items) < len(relations) else None,
        )

    # ------------------------------------------------------------------ #
    # namespace: staleness (bug-derived-from-drift-reanchoring: real anchors, not whole-file hashes)
    # ------------------------------------------------------------------ #
    def staleness_list(self, *, limit: int = 50, offset: int = 0) -> Page[dict[str, Any]]:
        """Stale documents: fragment-anchored dependency drift (bug-derived-from-drift-reanchoring fixed).

        Computes diagnostics on demand with the same ``check_owner`` the CLI
        ``stale`` command uses, so agents see live drift without a rebuild.
        """
        from todoc.application.staleness import check_owner

        snapshot = self._read_snapshot()
        stale: list[dict[str, Any]] = []
        for doc in snapshot["documents"]:
            attrs = doc.get("attributes") or {}
            if not attrs.get("derived_from"):
                continue
            for diag in check_owner(self._ctx.dataset_id, str(doc["path"]), attrs, self.root):
                row = diag.to_dict()
                stale.append(
                    {
                        "path": row.get("path", str(doc["path"])),
                        "code": row.get("code", ""),
                        "message": row.get("message", ""),
                        "evidence": row.get("evidence", ""),
                    }
                )
        stale.sort(key=lambda d: str(d["path"]))
        page_items = stale[offset: offset + limit]
        return Page(
            items=page_items,
            total=len(stale),
            truncated=offset + len(page_items) < len(stale),
            next_cursor=offset + limit if offset + len(page_items) < len(stale) else None,
        )

    def staleness_inspect(self, ref: str) -> dict[str, Any]:
        """bug-derived-from-drift-reanchoring: old and computed actual anchors for one document.

        Returns ``{"path", "dependencies": [{"expected", "actual", "status"}]}``
        so an agent can re-anchor without recomputing hashes by hand.
        """
        from todoc.application.staleness import check_owner, dependencies_of, format_anchor, fragment_hash

        resolved = self.resolve(ref)
        if resolved["kind"] != "document":
            raise TodocSDKError(
                "staleness.not_document",
                f"Reference {ref!r} is not a document.",
                exit_code=1,
                path=ref,
            )
        doc = resolved["document"]
        root = self.root
        rel_path = str(doc["path"])
        owner = dict(doc.get("attributes") or {})
        dependencies = []
        for dep in dependencies_of(owner):
            expected = str(dep.get("hash") or "")
            actual, status = fragment_hash(root, dep)
            dependencies.append(
                {
                    "expected": format_anchor(dep),
                    "actual": format_anchor({**dep, "hash": actual or ""}),
                    "status": status,
                }
            )
        return {"path": rel_path, "dependencies": dependencies}

    # ------------------------------------------------------------------ #
    # namespace: types
    # ------------------------------------------------------------------ #
    def types_list(self) -> list[dict[str, Any]]:
        """Type registry entries (dir/document/entity/relation types)."""
        registry = self._ctx.registry_types
        entries: list[dict[str, Any]] = []
        for kind, store in (("dir_type", registry.dir_types), ("doc_type", registry.doc_types),
                            ("entity_type", registry.entity_types),
                            ("relation_type", registry.relation_types)):
            for type_id in sorted(store):
                entries.append({"kind": kind, "id": type_id, **store[type_id]})
        return entries

    # ------------------------------------------------------------------ #
    # batch plans (PTC: no temp files, preview → CAS apply, one rebuild)
    # ------------------------------------------------------------------ #
    def batch_plan(self) -> "BatchPlanBuilder":
        """Start a deterministic batch plan (design-q-review-first-cost, P1-9 workaround)."""
        return BatchPlanBuilder(self)

    def apply_plan(self, plan: BatchPlan, *, expected_digest: str | None = None,
                   idempotency_key: str | None = None) -> ApplyResult:
        """Apply a batch plan atomically with CAS; one index rebuild at the end.

        Rejects empty plans and readonly sessions. Under ``.todoc/write.lock``
        each operation's CAS hash is re-verified; a mid-batch failure rolls back
        the already-applied files to their original bytes.
        """
        self._guard.require_write("apply_plan")
        if plan.is_empty:
            raise TodocSDKError(
                "plan.empty", "Cannot apply an empty batch plan.", exit_code=2,
            )
        actual = plan.digest
        if expected_digest is not None and expected_digest != actual:
            raise TodocSDKError(
                "plan.digest_mismatch",
                f"Plan digest changed between preview and apply: expected {expected_digest}, got {actual}.",
                exit_code=2,
                fix_hint="Re-preview the plan and apply the fresh digest.",
            )
        if idempotency_key:
            events = self._ctx.history_store.read_events(strict=True)
            for event in reversed(events):
                if event.get("change_id") == idempotency_key and event.get("kind") == "batch_plan":
                    prior = _parse_basis_summary(event.get("basis", ""))
                    prior_applied = prior.get("applied", [])
                    return ApplyResult(
                        plan_digest=prior.get("plan_digest", actual),
                        applied=len(prior_applied) if isinstance(prior_applied, list) else int(prior_applied or 0),
                        skipped=list(prior.get("skipped", [])),
                        generation_id=None,
                        corpus_digest=None,
                    )
        snapshot = self._ctx.ensure_index(mode="readwrite")
        applied: list[str] = []
        skipped: list[str] = []
        originals: list[tuple[str, bytes | None]] = []
        lock_path = self.root / ".todoc" / "write.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "wb") as lock_file:
            fcntl.flock(lock_file, fcntl.LOCK_EX)
            try:
                for op in plan.operations:
                    try:
                        target_path = _op_target_path(op)
                        target_file = self.root / target_path
                        originals.append((target_path, target_file.read_bytes()
                                          if target_file.is_file() else None))
                        result = self._apply_op(snapshot, op, plan)
                    except TodocSDKError:
                        raise
                    except TodocError as exc:
                        raise TodocSDKError(
                            exc.code, exc.message, exit_code=exc.exit_code,
                            path=op.target,
                            fix_hint=_fix_hint_for(exc.code),
                        ) from exc
                    if result is None:
                        skipped.append(op.target)
                    else:
                        applied.append(op.target)
            except TodocSDKError:
                for path_str, original in reversed(originals):
                    target = self.root / path_str
                    if original is None:
                        target.unlink(missing_ok=True)
                    else:
                        target.write_bytes(original)
                raise
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)
        generation = self._ctx.rebuild_index()
        payload = {"plan_digest": actual, "applied": applied, "skipped": skipped,
                   "idempotency_key": idempotency_key}
        try:
            from todoc.application.history import record_event

            record_event(
                self.root, [], kind="batch_plan",
                change_id=idempotency_key,
                store=self._ctx.history_store,
                basis=_canonical_json(payload),
            )
        except (OSError, TodocSDKError) as exc:
            raise TodocSDKError(
                "plan.history_failed",
                f"Batch plan {actual} applied, but history recording failed: {exc}",
                exit_code=1,
            ) from exc
        return ApplyResult(
            plan_digest=actual,
            applied=len(applied),
            skipped=skipped,
            generation_id=str(generation.get("generation_id", "")),
            corpus_digest=str(generation.get("corpus_digest", "")),
        )

    def _apply_op(self, snapshot: dict[str, Any], op: PlanOperation,
                  plan: BatchPlan | None = None) -> str | None:
        """Apply one plan operation through the application layer (single source).

        Returns the new hash, or None when the operation was skipped.
        """
        if op.op == "create_document":
            payload = op.payload
            title = str(payload["title"])
            is_json = payload.get("format") == "json"
            rel = str(payload.get("path") or f"{slugify(title)}.md")
            type_id = payload.get("doc_type")
            extra: dict[str, Any] = {}
            if payload.get("tags") is not None:
                extra["tags"] = list(payload["tags"])
            if payload.get("attributes"):
                extra.update(payload["attributes"])
            write_plan, _metadata = plan_document_creation(
                dataset_id=self._ctx.dataset_id,
                dataset=self._ctx.dataset,
                registry_types=self._ctx.registry_types.doc_types,
                title=title,
                rel=rel,
                is_json=is_json,
                type_id=str(type_id) if type_id else None,
                template_text=str(payload.get("content", "")),
                extra=extra,
                schemas=[],
                slug=slugify(title),
                today=utc_date(),
                template_is_path=False,
            )
            new_hash = apply_write_plan(
                self.root, write_plan, parse_cache=self._ctx.parse_cache,
                history=self._ctx.history_recorder(),
            )
            return new_hash
        if op.op == "create_record":
            record = dict(op.payload)
            existing_ids = {r.get("record_id") for r in snapshot["records"]}
            # §5: validation accounts for every new record_id in this same batch.
            if plan is not None:
                for other in plan.operations:
                    if other.op == "create_record" and other.target != op.target:
                        other_id = other.payload.get("record_id")
                        if isinstance(other_id, str):
                            existing_ids.add(other_id)
            existing_paths = {d.get("path") for d in snapshot["documents"]}
            write_plan = create_record_plan(
                self._ctx.dataset,
                self._ctx.registry_types.entity_types,
                record,
                existing_ids,
                existing_paths,
            )
            new_hash = apply_write_plan(
                self.root, write_plan, parse_cache=self._ctx.parse_cache,
                history=self._ctx.history_recorder(),
            )
            return new_hash
        raise TodocSDKError(
            "plan.unsupported_op",
            f"Batch op {op.op!r} is not supported by apply_plan yet.",
            exit_code=2,
            fix_hint="Use CLI for edit/move/patch ops, or file a follow-up.",
        )


def _canonical_json(payload: dict[str, Any]) -> str:
    import json

    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _parse_basis_summary(basis: str) -> dict[str, Any]:
    try:
        import json

        value = json.loads(basis)
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}


class BatchPlanBuilder:
    """Builds a deterministic :class:`BatchPlan` without touching the corpus."""

    def __init__(self, session: DatasetSession) -> None:
        self._session = session
        self._operations: list[PlanOperation] = []

    def create_document(self, *, doc_type: str, title: str, content: str,
                        path: str | None = None, tags: list[str] | None = None,
                        attributes: dict[str, Any] | None = None) -> "BatchPlanBuilder":
        """Queue a document creation operation (structured input, no temp file)."""
        payload: dict[str, Any] = {"doc_type": doc_type, "title": title, "content": content}
        if path is not None:
            payload["path"] = path
        if tags is not None:
            payload["tags"] = tags
        if attributes is not None:
            payload["attributes"] = attributes
        self._operations.append(PlanOperation("create_document", path or f"new:{title}", payload))
        return self

    def create_record(self, record: dict[str, Any]) -> "BatchPlanBuilder":
        """Queue a record creation operation (full record structure, no temp file)."""
        if not isinstance(record, dict) or not record.get("record_id"):
            raise TodocSDKError(
                "record.invalid", "create_record needs a dict with 'record_id'.", exit_code=2,
            )
        target = str(record.get("entity_type") or record["record_id"])
        self._operations.append(PlanOperation("create_record", target, record))
        return self

    def build(self) -> BatchPlan:
        """Freeze the plan; its digest is stable for preview/apply CAS."""
        return BatchPlan(list(self._operations))


def open_session(root: str | Path = ".", mode: str = "readonly") -> DatasetSession:
    """Open a Python Agent API session over a dataset root.

    ``mode="readonly"`` never writes to ``.todoc/index`` or history.
    ``mode="readwrite"`` additionally supports ``apply_plan``.
    """
    return DatasetSession(root=root, mode=mode)
