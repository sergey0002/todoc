"""Typed tree projection with contraction for ``todoc tree`` (plan typed-tree-implementation).

Pure functions over already selected index rows; nothing here reads files.

* A *folder* is a dict with ``path``, ``dir_type`` (effective), ``matches``
  (does the folder pass ``--dir-type``) and optional ``title``,
  ``description``, ``order`` from its ``.config.json``.
* An *item* is a dict with at least ``path``; its parent folder is the
  parent of that path. Items arrive already filtered by doc/entity type,
  format and tags; the projection only attaches them to matching folders.

Tree contraction: a matching folder hangs under its nearest matching
ancestor; ``skipped_dirs`` counts the physical folders between them (for a
root — between it and the ``--within`` folder that contains it).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import PurePosixPath
from typing import Any

Node = dict[str, Any]


def _parent(path: str) -> str:
    return PurePosixPath(path).parent.as_posix()


def _depth(path: str) -> int:
    return len(PurePosixPath(path).parts)


def _skipped(path: str, anchor: str) -> int:
    return max(_depth(path) - _depth(anchor) - 1, 0) if path != anchor else 0


def _within_anchor(path: str, within: Sequence[str]) -> str:
    """The deepest ``--within`` folder containing ``path``."""
    containing = [w for w in within if PurePosixPath(path).is_relative_to(PurePosixPath(w))]
    return max(containing, key=_depth)


def _node(folder: dict[str, Any], anchor: str) -> Node:
    node: Node = {
        "path": folder["path"],
        "dir_type": folder["dir_type"],
        "title": folder.get("title"),
        "description": folder.get("description"),
        "skipped_dirs": _skipped(folder["path"], anchor),
        "items": [],
        "children": [],
    }
    if folder.get("disabled"):  # plan toggleable-rules: the mark rides along, enabled folders are unchanged
        node.update(disabled=True, disabled_by=folder["disabled_by"])
    return node


def _sort_key(node: Node, order: dict[str, int | None]) -> tuple[bool, int, str]:
    rank = order.get(node["path"])
    return (rank is None, rank or 0, node["path"])


def _attach_items(nodes: dict[str, Node], items: Sequence[dict[str, Any]]) -> None:
    for item in sorted(items, key=lambda entry: entry["path"]):
        node = nodes.get(_parent(item["path"]))
        if node is not None:
            node["items"].append(item)


def _prune(nodes: list[Node], keep_empty: bool) -> list[Node]:
    kept = []
    for node in nodes:
        node["children"] = _prune(node["children"], keep_empty)
        if keep_empty or node["items"] or node["children"]:
            kept.append(node)
    return kept


def project_subtree(folders: Sequence[dict[str, Any]], items: Sequence[dict[str, Any]],
                    within: Sequence[str], *, keep_empty: bool = False) -> list[Node]:
    """Contracted forest of matching folders under the ``within`` folders (§4.2, steps 1–4, 8)."""
    matching = {folder["path"]: folder for folder in folders if folder["matches"]}
    order = {path: folder.get("order") for path, folder in matching.items()}
    parents: dict[str, str | None] = {}
    for path in matching:
        cursor, parent = path, None
        while cursor != ".":
            cursor = _parent(cursor)
            if cursor in matching:
                parent = cursor
                break
        parents[path] = parent
    nodes = {path: _node(folder, parents[path] or _within_anchor(path, within))
             for path, folder in matching.items()}
    roots: list[Node] = []
    for path in sorted(matching):
        parent = parents[path]
        (nodes[parent]["children"] if parent is not None else roots).append(nodes[path])
    for node in nodes.values():
        node["children"].sort(key=lambda child: _sort_key(child, order))
    roots.sort(key=lambda root: _sort_key(root, order))
    _attach_items(nodes, items)
    return _prune(roots, keep_empty)


def lineage_paths(target: str) -> list[str]:
    """``.`` → … → ``target``: every folder on the way down to ``target``."""
    parts = PurePosixPath(target).parts
    return ["."] + ["/".join(parts[:index]) for index in range(1, len(parts) + 1)]


def project_lineage(folders: Sequence[dict[str, Any]], items: Sequence[dict[str, Any]],
                    target: str, *, keep_empty: bool = False) -> list[Node]:
    """Ordered chain of matching ancestors of ``target`` (inclusive) with their own items (§4.2, step 7)."""
    by_path = {folder["path"]: folder for folder in folders}
    chain = [by_path[path] for path in lineage_paths(target) if path in by_path and by_path[path]["matches"]]
    nodes = {folder["path"]: _node(folder, ".") for folder in chain}
    _attach_items(nodes, items)
    kept: list[Node] = []
    for folder in chain:
        node = nodes[folder["path"]]
        if keep_empty or node["items"]:
            node["skipped_dirs"] = _skipped(node["path"], kept[-1]["path"] if kept else ".")
            kept.append(node)
    return kept


def cut_depth(nodes: list[Node], max_depth: int, depth: int = 0) -> None:
    """``--max-depth`` on the contracted tree: children below ``max_depth`` become a count."""
    for node in nodes:
        if depth >= max_depth and node["children"]:
            node["children_truncated"] = len(node["children"])
            node["children"] = []
        else:
            cut_depth(node["children"], max_depth, depth + 1)


def count(nodes: list[Node]) -> tuple[int, int]:
    """``(folders, items)`` of a forest."""
    folders, items = 0, 0
    for node in nodes:
        sub_folders, sub_items = count(node["children"])
        folders += 1 + sub_folders
        items += len(node["items"]) + sub_items
    return folders, items


def apply_limit(nodes: list[Node], limit: int) -> bool:
    """Keep at most ``limit`` entries (folders + items) in pre-order; return whether anything was cut."""
    budget = [limit]

    def walk(level: list[Node]) -> list[Node]:
        kept: list[Node] = []
        for node in level:
            if budget[0] <= 0:
                return kept
            budget[0] -= 1
            take = min(len(node["items"]), budget[0])
            if take < len(node["items"]):
                node["items_truncated"] = len(node["items"]) - take
                node["items"] = node["items"][:take]
            budget[0] -= take
            children = walk(node["children"])
            if len(children) < len(node["children"]):
                node["children_truncated"] = node.get("children_truncated", 0) + len(node["children"]) - len(children)
            node["children"] = children
            kept.append(node)
        return kept

    total = sum(count(nodes))
    nodes[:] = walk(nodes)
    return sum(count(nodes)) < total


def _item_line(item: dict[str, Any]) -> str:
    name = PurePosixPath(item["path"]).name
    kind = f"record: {item.get('entity_type')}" if item.get("kind") == "record" else item.get("doc_type")
    title = item.get("title")
    line = f"- {name} [{kind}]" + (f" — {title}" if title and title != name else "")
    return line + (" [disabled]" if item.get("disabled") else "")


def _folder_line(node: Node, label: str) -> str:
    line = f"{label}/ [{node['dir_type']}]"
    if node.get("title"):
        line += f" — {node['title']}"
    if node["skipped_dirs"]:
        line += f" (skipped dirs: {node['skipped_dirs']})"
    return line + (" [disabled]" if node.get("disabled") else "")


def render_outline(nodes: list[Node], *, mode: str = "subtree") -> str:
    """Indented text tree for ``--output table|markdown``."""
    lines: list[str] = []

    def emit(node: Node, depth: int, anchor: str | None) -> None:
        pad = "  " * depth
        label = node["path"] if anchor is None else PurePosixPath(node["path"]).relative_to(anchor).as_posix()
        lines.append(pad + _folder_line(node, label))
        lines.extend(f"{pad}  {_item_line(item)}" for item in node["items"])
        if node.get("items_truncated"):
            lines.append(f"{pad}  … +{node['items_truncated']} items")
        for child in node["children"]:
            emit(child, depth + 1, node["path"])
        if node.get("children_truncated"):
            lines.append(f"{pad}  … +{node['children_truncated']} folders")

    if mode == "lineage":
        for depth, node in enumerate(nodes):
            emit(node, depth, None)
    else:
        for root in nodes:
            emit(root, 0, None)
    return "\n".join(lines) if lines else "(empty)"
