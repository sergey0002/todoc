"""Cross-type status overview of plans and ideas (``todoc plan portfolio``, BUG-069).

One read answers "what is open, deferred, done or dropped" across document types
whose status words differ: each type maps its statuses onto shared phases through
``status_phases`` (see :func:`todoc.typing_system.descriptors.status_phase`).
The coverage section lists disagreements between plans and the ideas they cover;
it only reports them — status transitions stay with the ``todoc-transitions`` skill.

Pure function: no I/O, no writes. Filtering by phase, projection and paging belong
to the CLI handler.
"""

from __future__ import annotations

from typing import Any

from todoc.application.documents import document_origin
from todoc.typing_system.descriptors import PHASES, UNKNOWN_PHASE, status_phase

#: Types reported when ``--doc-type`` is not given.
DEFAULT_TYPES: tuple[str, ...] = ("plan", "idea", "after_plan")


def _type_key(type_id: str) -> str:
    """Legacy kebab spelling (``after-plan``) matches its snake_case form (``after_plan``)."""
    return type_id.replace("-", "_")

#: Every phase an item can carry, in reporting order.
ALL_PHASES: tuple[str, ...] = (*PHASES, UNKNOWN_PHASE)

#: Item fields, in output order (``covers`` / ``covered_by`` only when non-empty).
FIELDS: tuple[str, ...] = ("id", "path", "title", "doc_type", "status", "phase", "covers", "covered_by")

#: Example ids carried by one ``portfolio.unmapped_status`` warning.
_EXAMPLES = 5


def _covers(doc: dict[str, Any]) -> list[str]:
    value = doc.get("attributes", {}).get("covers")
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(item.strip() for item in value if isinstance(item, str) and item.strip()))


def _entry(doc: dict[str, Any], descriptors: dict[str, dict[str, Any]]) -> dict[str, Any]:
    status = doc.get("lifecycle_status")
    entry: dict[str, Any] = {"id": doc["document_id"], "path": doc["path"], "title": doc["title"],
                             "doc_type": doc["doc_type"], "status": status,
                             "phase": status_phase(descriptors.get(doc["doc_type"], {}), status)}
    if covers := _covers(doc):
        entry["covers"] = covers
    return entry


def _coverage(entries: list[dict[str, Any]], known_ids: set[str]) -> dict[str, list[Any]]:
    by_id = {entry["id"]: entry for entry in entries}
    dangling: list[dict[str, str]] = []
    for entry in entries:
        for target in entry.get("covers", []):
            if target not in known_ids:
                dangling.append({"plan": entry["id"], "target": target})

    def owners_in(idea_id: str, phases: tuple[str, ...]) -> list[str]:
        return [owner for owner in by_id[idea_id].get("covered_by", []) if by_id[owner]["phase"] in phases]

    ideas = [entry for entry in entries if entry["doc_type"] == "idea"]
    live = ("open", "deferred", "done", UNKNOWN_PHASE)
    return {
        "orphan_ideas": [idea["id"] for idea in ideas
                         if idea["phase"] == "open" and not owners_in(idea["id"], live)],
        "planned_without_plan": [idea["id"] for idea in ideas
                                 if idea["status"] == "planned" and not owners_in(idea["id"], ("open",))],
        "done_plan_open_ideas": [
            {"plan": entry["id"], "ideas": open_ideas}
            for entry in entries if entry["phase"] == "done"
            if (open_ideas := [target for target in entry.get("covers", [])
                               if target in by_id and by_id[target]["doc_type"] == "idea"
                               and by_id[target]["phase"] == "open"])
        ],
        "duplicate_assignments": [
            {"idea": idea["id"], "plans": owners}
            for idea in ideas if len(owners := owners_in(idea["id"], ("open",))) > 1
        ],
        "dangling_covers": dangling,
    }


def build_portfolio(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]], *,
                    types: tuple[str, ...] = DEFAULT_TYPES) -> dict[str, Any]:
    """Items with comparable phases, phase counts, coverage findings and warnings.

    ``documents`` are index entries (``docs list`` source). JSON mirrors under
    ``records/`` repeat their markdown source and are left out. ``types`` selects
    the items; coverage is computed over every authored document, so narrowing
    ``--doc-type`` never turns a covered idea into an orphan. A ``covers`` target is
    matched against every indexed document id: ``dangling_covers`` means the target
    does not exist at all.
    """
    known_ids = {doc["document_id"] for doc in documents}
    entries = [_entry(doc, descriptors)
               for doc in sorted((doc for doc in documents if document_origin(doc) == "document"),
                                 key=lambda doc: (doc["path"], doc["document_id"]))]
    by_id = {entry["id"]: entry for entry in entries}
    for entry in entries:
        for target in entry.get("covers", []):
            if target in by_id:
                by_id[target].setdefault("covered_by", []).append(entry["id"])
    wanted = {_type_key(type_id) for type_id in types}
    items = [entry for entry in entries if _type_key(entry["doc_type"]) in wanted]
    unmapped: dict[tuple[str, str | None], list[str]] = {}
    by_phase = dict.fromkeys(ALL_PHASES, 0)
    for item in items:
        by_phase[item["phase"]] += 1
        if item["phase"] == UNKNOWN_PHASE:
            unmapped.setdefault((item["doc_type"], item["status"]), []).append(item["id"])
    warnings = [
        {"code": "portfolio.unmapped_status", "severity": "warning", "path": "",
         "message": (f"{len(ids)} {doc_type} document(s) with status {status!r} have no phase: "
                     f"the type does not map this status in status_phases."),
         "evidence": ", ".join(ids[:_EXAMPLES]) + (" …" if len(ids) > _EXAMPLES else "")}
        for (doc_type, status), ids in sorted(unmapped.items(), key=lambda pair: (pair[0][0], str(pair[0][1])))
    ]
    return {
        "types": list(types),
        "counts": {"total": len(items), "by_phase": by_phase},
        "items": items,
        "coverage": _coverage(entries, known_ids),
        "warnings": warnings,
    }


def coverage_is_empty(coverage: dict[str, list[Any]]) -> bool:
    return not any(coverage.values())
