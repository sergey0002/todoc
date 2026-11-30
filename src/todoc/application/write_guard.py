"""One guard for every generic source write (queue plan T9 §4.10, multi-project §4.1 G).

Generic writers — ``apply_write_plan`` (records create/edit/status, docs edit,
tags, revert, SDK), ``apply_fix``, ``apply_undo_relation``, change apply/revert
and ``commit_sources`` (move, move revert, project init) — call
:func:`guard_source_changes` with the exact before/after bytes **before** the
first write. The guard refuses a change that creates, edits, deletes or
retypes a record of a semantically owned entity type (``work_queue``): such
records change only through their own use-case, which passes its owner in
``owner``. Moving identical bytes to another path is not a semantic change and
stays allowed. Direct editor changes are not intercepted (see ``sync``).

Multi-project write protection plugs into the same seam: every changed path
(or the caller's ``primary`` paths, e.g. the moved files of ``docs move`` but not
the inbound links it rewrites) goes through
:func:`todoc.application.project_scope.check_write_paths`, a no-op unless the
CLI armed a write window.
"""
from __future__ import annotations

import json
from typing import Iterable

from todoc.application.project_scope import check_write_paths
from todoc.errors import AccessError

#: entity_type → the CLI group that owns its semantic transitions.
SEMANTIC_OWNERS: dict[str, str] = {"work_queue": "queues"}

_ROUTE_HINTS: dict[str, str] = {
    "delete": "a queue is never deleted generically: cancel it with "
              "`todoc queues status --id <id> --set cancelled --input-file <json>`",
    "revert": "a queue is never reverted generically: read `todoc queues history --id <id>`, "
              "then add new steps (repeat_of) or decide incidents through `todoc queues`",
}

Change = tuple[str, "bytes | None", "bytes | None"]


def semantic_entity_type(path: str, data: bytes | None) -> str | None:
    """Owned entity type of a JSON record in ``data``, else ``None`` (never raises)."""
    if data is None or not path.lower().endswith(".json"):
        return None
    try:
        value = json.loads(data)
    except (ValueError, UnicodeDecodeError):
        return None
    entity_type = value.get("entity_type") if isinstance(value, dict) else None
    return entity_type if entity_type in SEMANTIC_OWNERS else None


def guard_source_changes(changes: Iterable[Change], *, route: str, owner: str | None = None,
                         primary: Iterable[str] | None = None) -> None:
    """Refuse generic semantic changes of owned records (``queue.semantic_write_required``).

    ``route`` names the generic writer (``edit``, ``create``, ``delete``,
    ``revert``, ``change.apply``, ``move`` ...) for the message; ``owner`` is the
    entity type whose own use-case performs the write. ``primary`` narrows the
    project check to the operation's own targets (default: every changed path).
    """
    rows = list(changes)
    check_write_paths(primary if primary is not None else (path for path, _before, _after in rows))
    deleted = {before for _path, before, after in rows if after is None and before is not None}
    created = {after for _path, before, after in rows if before is None and after is not None}
    for path, before, after in rows:
        kinds = {kind for kind in (semantic_entity_type(path, before), semantic_entity_type(path, after)) if kind}
        kinds.discard(owner or "")
        if not kinds or before == after:
            continue
        if (after is None and before in created) or (before is None and after in deleted):
            continue  # the same bytes move to another path: no semantic change
        kind = sorted(kinds)[0]
        verb = "delete" if after is None else route
        hint = _ROUTE_HINTS.get("revert" if "revert" in verb else verb,
                                f"use `todoc {SEMANTIC_OWNERS[kind]}` commands")
        raise AccessError(f"{path}: {kind} records change only through todoc {SEMANTIC_OWNERS[kind]} "
                          f"(generic {verb} refused); {hint}.", "queue.semantic_write_required")


def guard_text_write(path: str, before: bytes | None, after: str | bytes | None, *, route: str) -> None:
    """Single-path convenience wrapper for text writers."""
    data = after.encode("utf-8") if isinstance(after, str) else after
    guard_source_changes(((path, before, data),), route=route)


def refuse_owned_record(entity_type: str | None, record_id: str, *, route: str) -> None:
    """Early refusal at preview time, so a generic route never hands out a usable plan hash."""
    if entity_type in SEMANTIC_OWNERS:
        hint = _ROUTE_HINTS.get(route, f"use `todoc {SEMANTIC_OWNERS[entity_type]}` commands")
        raise AccessError(f"{record_id}: {entity_type} records change only through todoc "
                          f"{SEMANTIC_OWNERS[entity_type]} (generic {route} refused); {hint}.",
                          "queue.semantic_write_required")
