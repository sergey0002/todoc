"""One read-only audit of a plan and everything related (plan plan-audit-consistency)."""

from __future__ import annotations

import re
from typing import Any, Sequence

from todoc.application.portfolio import touched_files, wave_report
from todoc.application.related_search import build_graph, traverse
from todoc.errors import ValidationError
from todoc.typing_system.descriptors import PHASES, UNKNOWN_PHASE, status_phase

AUDIT_UNKNOWN = "plan.audit_unknown"
AUDIT_NOT_PLAN = "plan.audit_not_plan"
PLAN_TYPES: tuple[str, ...] = ("plan", "roadmap")
CONTRACT_SECTIONS: tuple[str, ...] = (
    "Критерии успеха", "Вне скоупа", "Глобальные ограничения", "Definition of Done",
    "Прогресс и отклонения", "Суть", "Проблема", "Предложение",
)
BUSINESS_GROUPS: dict[str, str] = {
    "term": "term", "glossary_entry": "term",
    "rule": "rule", "decision": "decision", "change": "change",
    "flow": "flow", "flow_doc": "flow",
    "bounded_context": "domain", "domain_event": "domain", "api_endpoint": "domain",
    "slo": "domain", "dependency": "domain",
    "spec_doc": "spec", "state_doc": "spec", "adr": "spec",
}
RECORD_PHASES: dict[str, str] = {
    "active": "open", "accepted": "open", "proposed": "open",
    "in_progress": "open", "blocked": "open", "draft": "open", "open": "open",
    "applied": "done", "archived": "done", "done": "done",
    "superseded": "dropped", "rejected": "dropped", "reverted": "dropped",
    "deprecated": "dropped", "cancelled": "dropped",
}
BUSINESS_POINTERS: dict[str, str] = {
    "rule": "/statement", "decision": "/decision", "term": "/definition", "change": "/requirements_delta",
}
STALE_BUSINESS_STATUSES = frozenset({"superseded", "rejected", "archived", "reverted", "deprecated"})


def _role(type_id: str, direction: str) -> str:
    if type_id == "covers" and direction == "out":
        return "covered_idea"
    if type_id == "derived_from":
        return "source" if direction == "out" else "dependent"
    if type_id == "implements":
        return "implementer" if direction == "in" else "implemented"
    return {"related": "sibling", "mention": "mention", "references": "reference"}.get(type_id, type_id)


def _phase(node: dict[str, Any], descriptors: dict[str, dict[str, Any]]) -> str:
    if node.get("kind") == "record":
        return RECORD_PHASES.get(str(node.get("status") or "").strip(), UNKNOWN_PHASE)
    return status_phase(descriptors.get(node.get("doc_type") or "", {}), node.get("status"))


_HEADING_NUMBER = re.compile(r"^\d+(?:\.\d+)*\.?\s*")


def _section_title(title: str) -> str:
    return _HEADING_NUMBER.sub("", title.strip())


def _sections(headings: Sequence[dict[str, Any]], node_id: str) -> list[dict[str, Any]]:
    return [{"doc": node_id, "heading": str(heading.get("title") or ""), "line": heading.get("line")}
            for heading in headings
            if any(_section_title(str(heading.get("title") or "")).startswith(prefix)
                   for prefix in CONTRACT_SECTIONS)]


def build_plan_audit(
    documents: Sequence[dict[str, Any]], records: Sequence[dict[str, Any]],
    relations: Sequence[dict[str, Any]], mentions: Sequence[dict[str, Any]],
    descriptors: dict[str, dict[str, Any]], texts: dict[str, str], *,
    plan_id: str, depth: int = 2, stale: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    graph = build_graph(documents, records, relations, mentions)
    seed = graph.canonical(plan_id)
    node = graph.nodes.get(seed)
    if node is None or node["kind"] == "missing":
        raise ValidationError(f"Unknown plan: {plan_id}", AUDIT_UNKNOWN)
    if node["doc_type"] not in PLAN_TYPES:
        raise ValidationError(f"Not a plan document: {plan_id}", AUDIT_NOT_PLAN)
    walk = traverse(graph, [seed], depth=depth)
    distances = {seed: 0}
    for parent, child, _edge_type, _direction in walk.discovery:
        distances.setdefault(child, distances[parent] + 1)
    headings = {doc["path"]: doc.get("headings") or [] for doc in documents}
    stale_by_path = {item["path"]: item for item in stale if item.get("path")}
    related: list[dict[str, Any]] = []
    for child in walk.reached:
        if child == seed:
            continue
        child_node = graph.nodes[child]
        distance = distances.get(child, 1)
        types: set[tuple[str, str]] = set()
        for edge in walk.edges:
            if edge["from"] == child and distances.get(edge["to"]) == distance - 1:
                types.add((edge["type_id"], "in"))
            elif edge["to"] == child and distances.get(edge["from"]) == distance - 1:
                types.add((edge["type_id"], "out"))
        related.append({
            "id": child, "path": child_node["path"],
            "doc_type": child_node["doc_type"] or child_node["type"],
            "status": child_node["status"],
            "phase": _phase(child_node, descriptors),
            "role": sorted({_role(edge_type, direction) for edge_type, direction in types}),
            "relation_types": sorted({edge_type for edge_type, _ in types}),
            "distance": distance,
        })
    order = {phase: index for index, phase in enumerate((*PHASES, UNKNOWN_PHASE))}
    related.sort(key=lambda item: (order[item["phase"]], item["path"] or "", item["id"]))
    plan_path = node["path"] or ""
    plan_doc = next((doc for doc in documents if doc["path"] == plan_path), {})
    files = set(touched_files(plan_doc, texts.get(plan_path, ""))) if plan_doc else set()
    report = wave_report(documents, descriptors, texts)
    sections = _sections(headings.get(plan_path, []), seed)
    for item in related:
        if item["path"] and item["path"].endswith(".md"):
            sections.extend(_sections(headings.get(item["path"], []), item["id"]))
    near = {seed, *(item["id"] for item in related)}
    counts = dict.fromkeys((*PHASES, UNKNOWN_PHASE), 0)
    for item in related:
        counts[item["phase"]] += 1
    business: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    for item in related:
        child_node = graph.nodes[item["id"]]
        group = BUSINESS_GROUPS.get(child_node.get("type") or "") or BUSINESS_GROUPS.get(
            child_node.get("doc_type") or "")
        if group is None:
            continue
        pointer = BUSINESS_POINTERS.get(child_node.get("type") or "")
        business.append({"id": item["id"], "group": group, "status": item["status"],
                         "phase": item["phase"], "role": item["role"], "distance": item["distance"],
                         "stale": item["path"] in stale_by_path, "pointer": pointer})
        if item["status"] in STALE_BUSINESS_STATUSES:
            warnings.append({"code": "plan.audit_superseded_dependency", "id": item["id"],
                             "status": item["status"]})
        if pointer:
            sections.append({"doc": item["id"], "pointer": pointer})
    business.sort(key=lambda entry: (entry["group"], entry["id"]))
    warnings.sort(key=lambda entry: (entry["code"], entry["id"]))
    by_group = {group: 0 for group in dict.fromkeys(BUSINESS_GROUPS.values())}
    for entry in business:
        by_group[entry["group"]] += 1
    history = [{"from": edge["from"], "to": edge["to"]} for edge in graph.edges
               if edge["type_id"] == "supersedes" and (edge["from"] in near or edge["to"] in near)]
    return {
        "plan": {"id": seed, "path": plan_path, "doc_type": node["doc_type"],
                 "status": node["status"],
                 "phase": status_phase(descriptors.get(node["doc_type"], {}), node["status"])},
        "related": {"by_phase": counts, "items": related},
        "sections": sections,
        "collisions": {
            "open": [item for item in report["file_collisions"] if seed in item["plans"]],
            "done": [item for item in report["done_collisions"] if item["file"] in files],
        },
        "business": {"by_group": by_group, "items": business,
                     "history": sorted(history, key=lambda entry: (entry["from"], entry["to"])),
                     "warnings": warnings},
        "unresolved": [item for item in graph.unresolved if item["source"] in near],
        "stale": [item for item in stale if item.get("path") == plan_path],
    }
