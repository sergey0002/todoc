"""Read side of ``todoc queues`` (queue plan T9 §4.9): bounded, side-effect free.

Reads never rebuild the index, observe history or write caches: every value
comes from the current source bytes and one read-only validation pass. A
``fingerprint`` of the scanned sources binds cursors to the snapshot, so a
change between pages invalidates the cursor instead of skipping rows.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from todoc.application.fingerprint import source_fingerprint
from todoc.application.paging import selection_key
from todoc.application.queue_bindings import resolve_queue_context
from todoc.application.queue_model import queue_status, validate_queue
from todoc.application.queues import _records, read_queue
from todoc.errors import ValidationError

if TYPE_CHECKING:
    from todoc.service import DatasetContext

QUEUE_FIELDS = ("record_id", "path", "title", "goal", "status", "status_reason", "revision", "created", "updated",
                "created_by", "counts", "ready_count", "can_finish", "finish_blockers", "open_incidents",
                "bindings", "conformance")
QUEUE_EXTRA_FIELDS = ("tree", "on_error", "based_on", "conforms_to", "incidents", "receipts", "steps")
LIST_FIELDS = ("record_id", "path", "title", "status", "revision", "updated", "created_by", "counts",
               "ready_count", "can_finish", "invalid")
STEP_FIELDS = ("id", "type", "effective_status", "activation", "ready", "actor", "attempt_count")
STEP_EXTRA_FIELDS = ("blockers", "reason", "started_at", "finished_at", "finished_by", "result", "error",
                     "late_reports")
STEP_READ_FIELDS = ("id", "type", "prompt", "props", "effective_status", "activation", "ready", "blockers",
                    "attempt_count", "last_attempt", "incidents", "task_ref", "input_refs", "procedure",
                    "origin", "repeat_of", "on_error", "entry", "mode", "reason")
HISTORY_FIELDS = ("rev", "at", "kind", "change_id", "semantic", "operation", "request_id", "node_id",
                  "attempt_id", "incident_id", "path")
_RESOLVED_INCIDENTS = frozenset({"stopped", "resolved"})


@dataclass(frozen=True)
class QueueView:
    value: dict
    path: str
    context: dict
    status: dict
    fingerprint: str


def _scan(ctx: DatasetContext) -> tuple[Any, list[dict], str]:
    scanned = ctx.scan()
    fingerprint = source_fingerprint(ctx.root, *scanned, ignore_files=ctx.ignore_matcher.ignore_files)
    return scanned, _records(ctx, scanned), fingerprint


def _view(ctx: DatasetContext, value: dict, path: str, records: list[dict], fingerprint: str) -> QueueView:
    diagnostics = validate_queue(value, path=path)
    if diagnostics:
        first = diagnostics[0]
        raise ValidationError(f"Current queue snapshot is invalid ({first['location'].get('pointer', '')}): "
                              f"{first['message']}; fix the file and run todoc sync, or see todoc queues validate.",
                              first["code"])
    context = resolve_queue_context(ctx.root, value, records)
    return QueueView(value, path, context, queue_status(value, context), fingerprint)


def load_view(ctx: DatasetContext, queue_id: str) -> QueueView:
    _scanned, records, fingerprint = _scan(ctx)
    value, source = read_queue(ctx, queue_id, records)
    return _view(ctx, value, source["path"], records, fingerprint)


def _summary(view: QueueView) -> dict:
    value, status = view.value, view.status
    return {
        "record_id": value["record_id"], "path": view.path, "title": value["title"], "goal": value["goal"],
        "status": value["status"], "status_reason": deepcopy(value.get("status_reason")),
        "revision": value["revision"], "created": value["created"], "updated": value["updated"],
        "created_by": deepcopy(value["created_by"]), "counts": status["counts"],
        "ready_count": status["ready_count"], "can_finish": status["can_finish"],
        "finish_blockers": status["finish_blockers"],
        "open_incidents": [{"incident_id": i["incident_id"], "node_id": i["node_id"], "status": i["status"]}
                           for i in value["incidents"] if i["status"] not in _RESOLVED_INCIDENTS],
        "bindings": [row for row in view.context["advisory"]],
        "conformance": [row for row in view.context["conformance"]],
        "tree": deepcopy(value["tree"]), "on_error": deepcopy(value.get("on_error")),
        "based_on": deepcopy(value.get("based_on", [])), "conforms_to": deepcopy(value.get("conforms_to", [])),
        "incidents": deepcopy(value["incidents"]), "receipts": deepcopy(value["receipts"]),
        "steps": status["steps"],
    }


def bounded(items: list, budget: int | None) -> tuple[list, bool]:
    """Newest ``budget`` items (lists are append-only, so the tail is the news)."""
    if budget is None or len(items) <= budget:
        return items, False
    return items[len(items) - budget:], True


def queue_read(ctx: DatasetContext, queue_id: str, fields: tuple[str, ...], budget: int | None) -> dict:
    view = load_view(ctx, queue_id)
    full = _summary(view)
    out: dict[str, Any] = {}
    truncated = []
    for name in fields:
        value = full[name]
        if name in ("incidents", "receipts", "steps"):
            value, cut = bounded(value, budget)
            if cut:
                truncated.append(name)
        out[name] = value
    return {"queue": out, "complete": not truncated, "truncated_fields": truncated}


def list_queues(ctx: DatasetContext, *, status: str | None = None, actor: str | None = None,
                within: str | None = None) -> tuple[list[dict], str]:
    """Summary rows of every work_queue (file order) and the snapshot fingerprint."""
    _scanned, records, fingerprint = _scan(ctx)
    rows = []
    for record in sorted((r for r in records if r.get("entity_type") == "work_queue"), key=lambda r: r["path"]):
        path = record["path"]
        if within not in (None, ".", "") and not (path == within or path.startswith(within.rstrip("/") + "/")):
            continue
        value, _source = read_queue(ctx, record["record_id"], records)
        if status is not None and value.get("status") != status:
            continue
        try:
            view = _view(ctx, value, path, records, fingerprint)
        except ValidationError as exc:
            if actor is not None:
                continue
            rows.append({"record_id": record["record_id"], "path": path, "title": value.get("title"),
                         "status": value.get("status"), "revision": value.get("revision"),
                         "updated": value.get("updated"), "created_by": value.get("created_by"),
                         "counts": {}, "ready_count": 0, "can_finish": False, "invalid": exc.code})
            continue
        if actor is not None and not _touched_by(view.value, actor):
            continue
        summary = _summary(view)
        rows.append({name: summary[name] for name in LIST_FIELDS if name in summary})
    return rows, fingerprint


def _touched_by(value: dict, actor: str) -> bool:
    if value["created_by"]["id"] == actor:
        return True
    for node in value["tree"]["nodes"]:
        for attempt in node.get("execution", {}).get("attempts", []):
            if actor in (attempt["actor"]["id"], (attempt.get("finished_by") or {}).get("id")):
                return True
    return False


def step_rows(view: QueueView, *, status: str | None = None, actor: str | None = None) -> list[dict]:
    rows = []
    for row in view.status["steps"]:
        if status is not None and row["effective_status"] != status:
            continue
        if actor is not None and (row.get("actor") or {}).get("id") != actor:
            continue
        rows.append(row)
    return rows


def step_read(view: QueueView, node_id: str, fields: tuple[str, ...], budget: int | None) -> dict:
    node = next((n for n in view.value["tree"]["nodes"] if n["id"] == node_id), None)
    if node is None:
        raise ValidationError(f"Step not found in {view.value['record_id']}: {node_id}", "queue.not_found")
    row = next(r for r in view.status["steps"] if r["id"] == node_id)
    attempts = node.get("execution", {}).get("attempts", [])
    full: dict[str, Any] = {**{key: deepcopy(node.get(key)) for key in STEP_READ_FIELDS if key in node},
                            **{key: row[key] for key in ("effective_status", "activation", "ready", "blockers",
                                                         "attempt_count")},
                            "last_attempt": deepcopy(attempts[-1]) if attempts else None,
                            "reason": deepcopy(node.get("execution", {}).get("reason")),
                            "incidents": [deepcopy(i) for i in view.value["incidents"] if i["node_id"] == node_id]}
    out = {key: full[key] for key in fields if key in full}
    truncated = False
    if "attempts" in fields:
        out["attempts"], truncated = bounded(deepcopy(attempts), budget)
    return {"queue_id": view.value["record_id"], "step": out, "complete": not truncated}


def explain_next(view: QueueView) -> dict | None:
    """Why ``next`` is empty: a concrete reason, ids and the decision to take (§4.9)."""
    value, status = view.value, view.status
    if status["ready_count"]:
        return None
    if value["status"] in ("done", "cancelled"):
        return {"reason": "terminal", "queue_status": value["status"]}
    if value["status"] == "paused":
        return {"reason": "paused", "status_reason": deepcopy(value.get("status_reason"))}
    awaiting = [i for i in value["incidents"] if i["status"] == "awaiting_user"]
    if awaiting:
        return {"reason": "awaiting_user", "incidents": [
            {"incident_id": i["incident_id"], "node_id": i["node_id"],
             "prompt": i["selected_action"].get("prompt"), "reason": deepcopy(i.get("reason"))} for i in awaiting]}
    retry = [i for i in value["incidents"] if i["status"] == "awaiting_retry"]
    if retry:
        return {"reason": "awaiting_retry", "incidents": [{"incident_id": i["incident_id"], "node_id": i["node_id"]}
                                                          for i in retry]}
    for state in ("in_progress", "waiting", "blocked"):
        rows = [r for r in status["steps"] if r["effective_status"] == state and r["activation"] == "active"]
        if rows:
            return {"reason": state, "steps": [{"node_id": r["id"], "reason": r.get("reason")} for r in rows]}
    unresolved = [b for r in status["steps"] for b in r["blockers"] if b["code"] == "queue.branch_unresolved"
                  and "source_id" in b]
    if unresolved:
        return {"reason": "unresolved_branch", "blockers": unresolved}
    if status["can_finish"]:
        return {"reason": "can_finish"}
    return {"reason": "blocked_by_conditions", "finish_blockers": status["finish_blockers"]}


def queue_history(ctx: DatasetContext, queue_id: str, step: str | None = None) -> tuple[list[dict], str]:
    """Events of one queue: semantic transitions plus other writes of its file (sync, move).

    Works on an invalid snapshot too: history is the recovery source (§4.10).
    """
    _scanned, records, fingerprint = _scan(ctx)
    _value, source = read_queue(ctx, queue_id, records)
    path = source["path"]
    rows = []
    for event in ctx.history_store.read_events():
        metadata = event.get("metadata") or {}
        semantic = metadata.get("queue_id") == queue_id
        paths = [item.get("path") for item in event.get("paths", [])]
        if not semantic and path not in paths:
            continue
        if step is not None and metadata.get("node_id") != step:
            continue
        rows.append({"rev": event.get("rev"), "at": event.get("at"), "kind": event.get("kind"),
                     "change_id": event.get("change_id"), "semantic": semantic,
                     "operation": metadata.get("operation"), "request_id": metadata.get("request_id"),
                     "node_id": metadata.get("node_id"), "attempt_id": metadata.get("attempt_id"),
                     "incident_id": metadata.get("incident_id"),
                     "path": path if path in paths else (paths[0] if paths else None)})
    return rows, selection_key([fingerprint, rows])


def validate_one(ctx: DatasetContext, queue_id: str) -> dict:
    """Structural/semantic findings, binding warnings and the shared validator for one queue file."""
    scanned, records, _fingerprint = _scan(ctx)
    value, source = read_queue(ctx, queue_id, records)
    path = source["path"]
    findings = [dict(d, severity=d.get("severity", "error")) for d in validate_queue(value, path=path)]
    shared = [d for d in ctx.scan_and_validate(scanned, write_cache=False)[4] if d.get("path") == path]
    seen = {(d["code"], d["message"]) for d in findings}
    findings += [d for d in shared if (d["code"], d["message"]) not in seen]
    if not any(d["severity"] == "error" for d in findings):
        context = resolve_queue_context(ctx.root, value, records)
        findings += [{"code": "queue.binding_" + row["status"], "severity": "warning", "path": path,
                      "message": f"{row['kind']} reference is {row['status']}", "location": {"pointer": row["pointer"]}}
                     for row in context["advisory"] if row["status"] != "resolved"]
        findings += [{"code": "queue.conformance_unverified", "severity": "warning", "path": path,
                      "message": f"conformance unverified: {row['reason']}"
                                 + (" (mandatory: blocks done)" if row["mandatory"] else ""),
                      "location": {"pointer": row["pointer"]}} for row in context["conformance"]]
    valid = not any(d["severity"] == "error" for d in findings)
    return {"queue_id": queue_id, "path": path, "valid": valid, "diagnostics": findings}
