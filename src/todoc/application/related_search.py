"""One graph of everything related, for ``todoc relations search`` (plan related-search-implementation).

Pure functions over index rows. The index keeps links in three shapes:
typed relations between ``record_id`` values, mentions between file paths and
front matter fields (``related`` wikilinks, ``covers`` document ids). Here
every endpoint becomes one canonical node id: a JSON file with a record is its
``record_id``, any other document is its ``document_id``.
"""

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from todoc.application.project_scope import scoped_link_candidates

DETAILS = ("minimal", "brief", "full")
_BRIEF = ("kind", "type", "title", "status")
_FULL = (*_BRIEF, "tags", "dir_type", "archived", "updated", "format")
#: Edge kinds this module adds to the typed relation types of a dataset.
DERIVED_TYPES = ("mention", "related", "covers", "derived_from")


@dataclass
class Graph:
    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)  # document_id / record_id / path → node id
    edges: list[dict[str, Any]] = field(default_factory=list)
    unresolved: list[dict[str, Any]] = field(default_factory=list)

    def canonical(self, value: str) -> str:
        return self.aliases.get(value, value)


def _as_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value] if isinstance(value, list) else []


def _raw_list(value: Any) -> list[Any]:
    """The raw items of a front-matter/record field (objects stay objects)."""
    if isinstance(value, str):
        return [value]
    return value if isinstance(value, list) else []


def _anchor_path(value: Any) -> str | None:
    """``path#section:H@sha256:…`` or ``{path: …}`` → path; anything else → None."""
    if isinstance(value, dict):
        path = value.get("path")
        return str(path) if isinstance(path, str) and path else None
    if not isinstance(value, str):
        return None
    head, sep, tail = value.rpartition("@")
    if sep and tail.startswith("sha256:"):
        value = head
    return value.partition("#")[0] or None


def _names(paths: Iterable[str]) -> dict[str, list[str]]:
    names: dict[str, list[str]] = defaultdict(list)
    for path in sorted(paths):
        pure = PurePosixPath(path)
        for name in dict.fromkeys((pure.name, pure.stem)):
            names[name].append(path)
    return names


def resolve_wikilink(value: str, source_path: str, graph: Graph,
                     names: dict[str, list[str]]) -> tuple[str | None, list[str]]:
    """``[[target|label#anchor]]`` → ``(node id, [])`` or ``(None, candidates)`` (§4.2, step 3)."""
    target = value.strip()
    if target.startswith("[[") and target.endswith("]]"):
        target = target[2:-2]
    target = target.split("|", 1)[0].split("#", 1)[0].strip()
    for key in (target, f"{target}.md", f"{target}.json"):
        if key in graph.aliases:
            return graph.aliases[key], []
    candidates = scoped_link_candidates(source_path, names.get(target, []))
    if len(candidates) > 1:
        markdown = [path for path in candidates if path.endswith(".md")]
        candidates = markdown if len(markdown) == 1 else candidates
    if len(candidates) == 1:
        return graph.aliases[candidates[0]], []
    return None, candidates


def _missing(node_id: str) -> dict[str, Any]:
    return {"id": node_id, "path": None, "kind": "missing", "type": None, "doc_type": None, "title": None, "status": None,
            "tags": [], "dir_type": None, "archived": False, "updated": None, "format": None}


def build_graph(documents: Sequence[dict[str, Any]], records: Sequence[dict[str, Any]],
                relations: Sequence[dict[str, Any]], mentions: Sequence[dict[str, Any]]) -> Graph:
    """Nodes and deduplicated edges of a whole index snapshot (§4.2, steps 1–3)."""
    graph = Graph()
    by_path = {record["path"]: record for record in records}
    doc_by_path = {doc["path"]: doc for doc in documents}
    mirror_targets: dict[str, str] = {}
    for record in records:
        source = (record.get("data") or {}).get("source_path")
        if record.get("entity_type") == "document" and isinstance(source, str) and source in doc_by_path:
            mirror_targets[record["path"]] = source
    # Files with a record first: a record owns its id even when a Markdown card
    # declares the same id in front matter (demo competitor cards); the card
    # then becomes ``doc:<path>``.
    for doc in sorted(documents, key=lambda row: row["path"] not in by_path):
        if doc["path"] in mirror_targets:
            by_path.pop(doc["path"], None)
            continue
        record = by_path.pop(doc["path"], None)
        node_id = record["record_id"] if record else doc["document_id"]
        if node_id in graph.nodes:
            node_id = f"doc:{doc['path']}"
        data = (record.get("data") or {}) if record else {}
        graph.nodes[node_id] = {
            "id": node_id, "path": doc["path"], "kind": "record" if record else "document",
            "type": record["entity_type"] if record else doc.get("doc_type"), "doc_type": doc.get("doc_type"),
            "title": doc.get("title"),
            "status": doc.get("lifecycle_status") or data.get("status"), "tags": list(doc.get("tags") or []),
            "dir_type": doc.get("dir_type"), "archived": bool(doc.get("archived", False)),
            "updated": doc.get("updated"), "format": doc.get("format"),
        }
        graph.aliases.setdefault(doc["document_id"], node_id)
        graph.aliases[doc["path"]] = node_id
        if record:
            graph.aliases[record["record_id"]] = node_id
    for path, record in by_path.items():  # a record without a document row (defensive)
        data = record.get("data") or {}
        graph.nodes[record["record_id"]] = {
            **_missing(record["record_id"]), "path": path, "kind": "record", "type": record["entity_type"],
            "title": data.get("title"), "status": data.get("status"), "dir_type": record.get("dir_type"),
            "archived": bool(record.get("archived", False)), "format": "json"}
        graph.aliases.update({record["record_id"]: record["record_id"], path: record["record_id"]})
    for record in records:
        source = mirror_targets.get(record["path"])
        target = graph.aliases.get(source) if source else None
        if target is not None:
            graph.aliases[record["record_id"]] = target
            graph.aliases[record["path"]] = target
    seen: set[tuple[str, str, str]] = set()

    def add(type_id: str, source: str, target: str, via: str, provenance: dict[str, Any]) -> None:
        source, target = graph.canonical(source), graph.canonical(target)
        if (type_id, source, target) in seen:
            return
        seen.add((type_id, source, target))
        for node_id in (source, target):
            graph.nodes.setdefault(node_id, _missing(node_id))
        graph.edges.append({"type_id": type_id, "from": source, "to": target, "via": via, "provenance": provenance})

    for relation in relations:
        provenance = ({"path": relation["source_path"], "pointer": relation.get("source_pointer")}
                      if "source_path" in relation else {})
        add(str(relation["type_id"]), relation["source_id"], relation["target_id"], "relation", provenance)
    for mention in mentions:
        add("mention", mention["source_file"], mention["target"], "mention",
            {"path": mention["source_file"], "line": mention.get("source_line")})
    names = _names(node["path"] for node in graph.nodes.values() if node["path"])
    for doc in documents:
        attributes = doc.get("attributes") or {}
        for value in _as_list(attributes.get("related")):
            target, candidates = resolve_wikilink(value, doc["path"], graph, names)
            if target is None:
                graph.unresolved.append({"source": graph.canonical(doc["path"]), "field": "related",
                                         "value": value, "candidates": candidates})
            else:
                add("related", doc["path"], target, "front_matter", {"path": doc["path"], "field": "related"})
        for value in _as_list(attributes.get("covers")):
            if value in graph.aliases:
                add("covers", doc["path"], value, "front_matter", {"path": doc["path"], "field": "covers"})
            else:
                graph.unresolved.append({"source": graph.canonical(doc["path"]), "field": "covers",
                                         "value": value, "candidates": []})
        for value in _raw_list(attributes.get("derived_from")):
            target_path = _anchor_path(value)
            target = graph.aliases.get(target_path) if target_path else None
            if target is None:
                graph.unresolved.append({"source": graph.canonical(doc["path"]), "field": "derived_from",
                                         "value": str(value), "candidates": []})
            else:
                add("derived_from", doc["path"], target, "front_matter",
                    {"path": doc["path"], "field": "derived_from"})
    for record in records:
        for value in _raw_list((record.get("data") or {}).get("derived_from")):
            target_path = _anchor_path(value)
            target = graph.aliases.get(target_path) if target_path else None
            if target is None:
                graph.unresolved.append({"source": record["record_id"], "field": "derived_from",
                                         "value": str(value), "candidates": []})
            else:
                add("derived_from", record["record_id"], target, "record",
                    {"path": record["path"], "field": "derived_from"})
    return graph


@dataclass
class Traversal:
    edges: list[dict[str, Any]]
    reached: list[str]
    discovery: list[tuple[str, str, str, str]]  # (parent, child, type_id, direction)
    nodes_truncated: bool


def traverse(graph: Graph, seeds: Sequence[str], *, depth: int, relation_types: Sequence[str] = (),
             related_types: Sequence[str] = (), visible: Callable[[str], bool] = lambda _node: True,
             boundary: Callable[[str], bool] = lambda _node: False, max_nodes: int = 2000) -> Traversal:
    """Breadth-first walk from ``seeds`` over edges in both directions (§4.2, step 4)."""
    adjacency: dict[str, list[tuple[int, dict[str, Any], str, str]]] = defaultdict(list)
    for index, edge in enumerate(graph.edges):
        if relation_types and edge["type_id"] not in relation_types:
            continue
        adjacency[edge["from"]].append((index, edge, edge["to"], "out"))
        if edge["from"] != edge["to"]:
            adjacency[edge["to"]].append((index, edge, edge["from"], "in"))
    reached = {seed: 0 for seed in seeds}
    queue = deque(seeds)
    seen_edges: set[int] = set()
    edges: list[dict[str, Any]] = []
    discovery: list[tuple[str, str, str, str]] = []
    truncated = False
    while queue:
        node = queue.popleft()
        distance = reached[node]
        if distance >= depth or boundary(node):
            continue
        for index, edge, other, direction in adjacency[node]:
            if index in seen_edges:
                continue
            if other not in reached:
                if (related_types and graph.nodes[other]["type"] not in related_types) or not visible(other):
                    continue
                if len(reached) >= max_nodes:
                    truncated = True
                    continue
                reached[other] = distance + 1
                queue.append(other)
                discovery.append((node, other, edge["type_id"], direction))
            seen_edges.add(index)
            edges.append({**edge, "distance": distance + 1})
    edges.sort(key=lambda item: (item["distance"], item["type_id"], item["from"], item["to"]))
    return Traversal(edges, list(reached), discovery, truncated)


def build_tree(seed: str, discovery: Sequence[tuple[str, str, str, str]]) -> dict[str, Any]:
    """Spanning tree of one seed from the discovery order of ``traverse``."""
    children: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for parent, child, type_id, direction in discovery:
        children[parent].append((child, type_id, direction))

    def expand(node: str) -> list[dict[str, Any]]:
        return [{"id": child, "type_id": type_id, "direction": direction, "children": expand(child)}
                for child, type_id, direction in children[node]]

    return {"id": seed, "children": expand(seed)}


def project_node(node: dict[str, Any], detail: str, *, disabled_by: str | None = None) -> dict[str, Any]:
    """``minimal`` → id + path; ``brief`` → + kind, type, title, status; ``full`` → + tags and file facts.

    A disabled node carries ``disabled: true`` and ``disabled_by`` at every detail level;
    enabled nodes keep the exact previous shape (plan toggleable-rules, task 5).
    """
    keys = {"minimal": (), "brief": _BRIEF, "full": _FULL}[detail]
    out = {"id": node["id"], "path": node["path"], **{key: node[key] for key in keys}}
    if disabled_by is not None:
        out.update(disabled=True, disabled_by=disabled_by)
    return out


def tree_outline(trees: Sequence[dict[str, Any]], nodes: dict[str, dict[str, Any]]) -> str:
    """Indented text of ``--view tree`` for ``--output table|markdown``."""
    lines: list[str] = []

    def label(node_id: str) -> str:
        node = nodes[node_id]
        title = node.get("title")
        return f"{node_id}" + (f" — {title}" if title else "")

    def emit(branch: dict[str, Any], depth: int) -> None:
        arrow = "→" if branch["direction"] == "out" else "←"
        lines.append(f"{'  ' * depth}{arrow} {branch['type_id']}: {label(branch['id'])}")
        for child in branch["children"]:
            emit(child, depth + 1)

    for tree in trees:
        lines.append(label(tree["id"]))
        for child in tree["children"]:
            emit(child, 1)
    return "\n".join(lines) if lines else "(empty)"
