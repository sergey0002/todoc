"""Read-side use-cases: document tree building and the Retriever port (stage 10).

CLI read-handlers stay thin: they parse arguments, call a use-case here, and
render the result through the unified envelope. The tree builder is pure:
given a read-index payload, scope, depth and optional query, return the flat
item list (folders + documents) plus diagnostics and the corpus digest.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from todoc.application.documents import within_depth
from todoc.application.folder_config import load_folder_configs, score_folder_configs
from todoc.application.placement import allowed_doc_types
from todoc.application.search import search_documents
from todoc.domain.models import SearchHit


class Retriever(Protocol):
    """Search backend port: lexical baseline now, future ranker/bm25 behind it."""

    def search(self, documents: list[dict[str, Any]], query: str,
               **options: Any) -> tuple[list[SearchHit], int, bool]: ...


class LexicalRetriever:
    """Default Retriever implementation: deterministic lexical search.

    Wraps :func:`search_documents` so the CLI search path goes through the
    Retriever port (stage 13); other backends can implement the same
    interface and be substituted at the composition root.
    """

    def __init__(self, root: Path) -> None:
        self.root = root

    def search(self, documents: list[dict[str, Any]], query: str,
               **options: Any) -> tuple[list[SearchHit], int, bool]:
        return search_documents(self.root, documents, query, **options)


_READ_FAILURE_CODES = {"file.unsupported", "file.permission_denied", "file.unreadable",
                       "markdown.front_matter.yaml_unsafe"}


def document_read_failures(payload: dict[str, Any], within: str) -> list[dict[str, Any]]:
    """Read-failure diagnostics: error diagnostics inside the given scope."""
    return [
        {**item, "severity": "error"} for item in payload.get("diagnostics", [])
        if item["code"] in _READ_FAILURE_CODES
        and (within == "." or item["path"] == within or item["path"].startswith(within + "/"))
    ]


def build_tree_items(
    payload: dict[str, Any],
    root: Path,
    scope: str,
    depth: int,
    match_q: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    """Build the flat tree item list (folders + documents) for docs tree.

    Pure projection over a read-index payload. Folder config titles
    (from nearest own ``.config.json``) are merged onto folders; with a
    match query, folders are ranked by their config score and only matching
    ones are kept.
    """
    folders = [dict(f) for f in payload.get("folders", []) if within_depth(f["path"], scope, depth)]
    documents = [d for d in payload.get("documents", []) if within_depth(d["path"], scope, depth)]
    folder_configs, cfg_diags = load_folder_configs(root)
    for f in folders:  # flat fields from nearest own .config.json (null without)
        fc = folder_configs.get(f["path"])
        f["title"] = fc.title if fc else None
        f["description"] = fc.description if fc else None
        f["order"] = fc.order if fc else None
    if match_q:
        candidates, _discarded = score_folder_configs(folder_configs, match_q)
        rank = {c["path"]: i for i, c in enumerate(candidates)}
        folders = [f for f in folders if f["path"] in rank]
        folders.sort(key=lambda f: rank[f["path"]])
    items = [{"id": f["folder_id"], "kind": "folder", **f} for f in folders]
    items.extend({
        **d, "id": d["document_id"], "kind": "document", "parse_status": d["status"],
        "status": d.get("lifecycle_status"),
    } for d in documents)
    return items, cfg_diags + document_read_failures(payload, scope), payload["corpus_digest"]


def ancestor_fields(path: str, folder_configs: dict[str, Any]) -> dict[str, Any]:
    """Nearest own ``.config.json`` metadata for a path's ancestor chain.

    Folders look at themselves; documents look at their parent folder.
    Returns ``{"title": ..., "description": ..., "order": ...}`` with ``None``
    when no ancestor carries a config.
    """
    cur = Path(path)  # folder — itself; document — its folder
    while str(cur) != ".":
        fc = folder_configs.get(cur.as_posix())
        if fc:
            return {"title": fc.title, "description": fc.description, "order": fc.order}
        cur = cur.parent
    return {"title": None, "description": None, "order": None}


def explain_path_info(path: str, folders: list[dict[str, Any]], documents: list[dict[str, Any]],
                      folder_configs: dict[str, Any],
                      dir_types: Mapping[str, dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Resolve the type/rule description for a path (folder or document).

    Pure lookup: returns ``None`` when the path is neither a known folder nor
    a known document.
    """
    folder_map = {f["path"]: f for f in folders}
    fm = folder_map.get(path)
    if fm is not None:
        allowed = allowed_doc_types(dir_types or {}, fm["dir_type"])
        return {"path": path, "folder": True,
                "dir_type": fm["dir_type"], "rule_source": fm["rule_source"],
                "allowed_doc_types": list(allowed) if allowed is not None else None,
                **ancestor_fields(path, folder_configs)}
    for doc in documents:
        if doc["path"] == path:
            return {"path": path, "doc_type": doc["doc_type"],
                    "format": doc["format"], "rule_source": doc["rule_source"],
                    "document_id": doc["document_id"],
                    **ancestor_fields(path, folder_configs)}
    return None


def relations_tree_text(tree: dict[str, Any]) -> str:
    """Compact text rendering of a relation tree (entity-catalog §3/T11)."""
    lines = [str(tree["root"])]

    def render(groups: list[dict[str, Any]], indent: str) -> None:
        arrow = {"out": "→", "in": "←"}
        for group in groups:
            for edge in group["edges"]:
                mark = " [mention]" if edge.get("via") == "mention" else ""
                fragment = f"#{edge['fragment']}" if edge.get("fragment") else ""
                suffix = " (cycle)" if edge.get("cycle") else ""
                lines.append(f"{indent}{group['type_id']} {arrow[edge['direction']]} "
                             f"{edge['id']}{fragment}{mark}{suffix}")
                render(edge.get("children") or [], indent + "  ")
            if group.get("truncated"):
                lines.append(f"{indent}… (обрезано)")

    render(tree["groups"], "  ")
    if tree.get("truncated"):
        lines.append("… (лимит рёбер)")
    return "\n".join(lines)


def audit_links(
    root: Path,
    documents: list[dict[str, Any]],
    record_ids: set[str],
    scope: str,
) -> tuple[list[dict[str, Any]], int]:
    """Audit broken local Markdown links with source coordinates.

    Pure scan over the scope's markdown documents: returns the broken links
    (source, target, kind, line, column) and the total number of links seen.
    """
    from todoc.adapters.filesystem.scanner import read_verified_text
    from todoc.adapters.formats.markdown import parse_markdown, resolve_link_target
    from todoc.application.documents import matching_documents
    from todoc.application.validator import _basename_index, _wikilink_candidates

    paths = {doc["path"] for doc in documents}
    by_basename, _ = _basename_index(paths)
    broken: list[dict[str, Any]] = []
    total_links = 0
    for doc in matching_documents(documents, scope, (), "markdown"):
        source = doc["path"]
        text = read_verified_text(root, source, doc["hash"])
        for link in parse_markdown(text).links:
            if link.is_wikilink:
                if not link.target:
                    continue
                kind = "wikilink"
                exists = link.target in record_ids or bool(_wikilink_candidates(link.target, by_basename,
                                                                                source_path=source))
            else:
                target = resolve_link_target(source, link.target, parsed=True)
                if target is None:
                    continue
                kind = "md"
                exists = target in paths
            total_links += 1
            if not exists:
                broken.append({"source": source, "target": link.target, "kind": kind,
                               "line": link.line, "column": link.column})
    return broken, total_links


def search_items_bytes(items: list[dict[str, Any]]) -> int:
    """UTF-8 bytes of the serialized result items (envelope excluded)."""
    if not items:
        return 0
    import json
    return len(json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def trim_first_search_item(item: dict[str, Any], budget: int) -> dict[str, Any] | None:
    """Largest snippet prefix whose item still fits ``budget``; ``None`` if even metadata does not."""
    snippet = item.get("snippet")
    if not isinstance(snippet, dict):
        return None
    text = str(snippet.get("text") or "")
    trial = {**item, "snippet": {**snippet, "text": "", "snippet_truncated": True}}
    if search_items_bytes([trial]) > budget:
        return None
    best = trial
    low, high = 0, len(text)
    while low <= high:
        middle = (low + high) // 2
        candidate = {**trial, "snippet": {**trial["snippet"], "text": text[:middle]}}
        if search_items_bytes([candidate]) <= budget:
            best = candidate
            low = middle + 1
        else:
            high = middle - 1
    return best


def fit_search_items(items: list[dict[str, Any]], budget: int) -> tuple[list[dict[str, Any]], int, bool]:
    """Keep the highest-ranked hits that fit; trim only the first one when it alone overflows."""
    kept: list[dict[str, Any]] = []
    for item in items:
        candidate = [*kept, item]
        if search_items_bytes(candidate) <= budget:
            kept = candidate
            continue
        if not kept:
            trimmed = trim_first_search_item(item, budget)
            if trimmed is not None:
                kept = [trimmed]
        break
    used = search_items_bytes(kept)
    return kept, used, used != search_items_bytes(items)
