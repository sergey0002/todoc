"""Select a stable page of document metadata from one dataset snapshot."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from todoc.adapters.formats.csvfmt import parse_csv
from todoc.adapters.formats.jsonfmt import parse_json, resolve_pointer
from todoc.adapters.formats.markdown import heading_path_for, parse_markdown
from todoc.errors import TodocError, EXIT_USAGE, ValidationError
from todoc.domain.projects import project_of, project_relative
from todoc.application.paging import page
from todoc.application.visibility import select
from todoc.application.filters import (
    compile_conditions,
    compile_expression,
    filter_file_expression,
    matches_conditions,
    matches_dir_types,
    matches_expression,
    matches_scope,
    parse_pipe_filter,
    tag_matches,
)


FIELDS = ("id", "path", "title", "doc_type", "dir_type", "archived", "status", "origin", "parse_status", "tags", "updated", "hash",
          "project")

#: Max lines returned for a full (unbudgeted) section projection.
SECTION_MAX_LINES = 40


def document_origin(doc: dict[str, Any]) -> str:
    """Distinguish authored documents from JSON mirrors under records/ (also inside a project)."""
    path = project_relative(doc["path"]) or doc["path"]
    if doc["format"] == "json" and path.startswith("records/"):
        return "record"
    return "document"


def normalize_scope(within: str) -> str:
    path = PurePosixPath(within)
    if path.is_absolute() or ".." in path.parts or "\\" in within or ":" in within:
        raise TodocError("Expected a path relative to DATA_ROOT.", EXIT_USAGE, "docs.invalid_scope")
    return path.as_posix()


def normalize_scopes(within: str) -> tuple[str, ...]:
    if "|" not in within:
        return (normalize_scope(within),)
    return tuple(dict.fromkeys(normalize_scope(part) for part in parse_pipe_filter([within])))


def within_any(path: str, within: str | tuple[str, ...]) -> bool:
    scopes = (within,) if isinstance(within, str) else within
    return any(w == "." or path == w or path.startswith(w + "/") for w in scopes)


def matching_documents(
    documents: list[dict[str, Any]],
    within: str | tuple[str, ...],
    types: tuple[str, ...],
    file_format: str | None,
    *,
    dir_types: tuple[str, ...] = (),
    archive_scope: str = "all",
) -> list[dict[str, Any]]:
    return [
        doc for doc in documents
        if within_any(doc["path"], within)
        and (not types or doc["doc_type"] in types)
        and matches_dir_types(str(doc.get("dir_type", "unknown")), bool(doc.get("archived", False)), dir_types)
        and matches_scope(bool(doc.get("archived", False)), archive_scope)
        and (file_format is None or doc["format"] == file_format)
    ]


def tag_filter_terms(tag: str | None, any_tags: tuple[str, ...],
                     all_tags: tuple[str, ...]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """``(any_tags, required_tags)`` of ``--tag``/``--tag-in``/``--tag-all`` for ``tag_matches``.

    ``--tag 'a|b'`` joins the alternatives; a single ``--tag`` is required.
    """
    if tag is not None and "|" in tag:
        return tuple(sorted(set(any_tags) | {part.casefold() for part in parse_pipe_filter([tag])})), all_tags
    return any_tags, ((*all_tags, tag.casefold()) if tag is not None else all_tags)


def folders_with_documents(folders: list[dict[str, Any]], paths: set[str],
                           scopes: tuple[str, ...] = (".",)) -> list[dict[str, Any]]:
    """Folders that are a scope root or an ancestor of at least one of ``paths`` (D8)."""
    ancestors = {".", *scopes}
    for path in paths:
        parts = path.split("/")[:-1]
        ancestors.update("/".join(parts[:index]) for index in range(1, len(parts) + 1))
    return [folder for folder in folders if folder["path"] in ancestors]


def select_document_attributes(
    candidates: list[dict[str, Any]], declared: dict[str, Any], attributes: tuple[tuple[str, str], ...],
    filter_file: Path | None, tag: str | None, any_tags: tuple[str, ...], all_tags: tuple[str, ...],
) -> tuple[list[dict[str, Any]], tuple[tuple[str, str, Any], ...] | list[Any]]:
    any_tags, required_tags = tag_filter_terms(tag, any_tags, all_tags)
    expression = filter_file_expression(filter_file)
    if expression is not None:
        compiled = compile_expression(
            [doc["attributes"] for doc in candidates], declared, attributes, filter_file,
        )
        return [
            doc for doc in candidates
            if tag_matches(doc.get("tags", []), any_tags, required_tags)
            and matches_expression(doc["attributes"], compiled)
        ], [asdict(compiled)]
    conditions = compile_conditions([doc["attributes"] for doc in candidates], declared,
                                    attributes, filter_file)
    return [
        doc for doc in candidates
        if tag_matches(doc.get("tags", []), any_tags, required_tags)
        and matches_conditions(doc["attributes"], conditions)
    ], conditions


def list_documents(payload: dict[str, Any], *, types: tuple[str, ...], within: str | tuple[str, ...],
                   tag: str | None, any_tags: tuple[str, ...], all_tags: tuple[str, ...],
                   file_format: str | None, statuses: tuple[str, ...], status_missing: bool,
                   attributes: tuple[tuple[str, str], ...], filter_file: Path | None,
                   declared: dict[str, Any], limit: int, cursor: str | None,
                   origin: str | None = None,
                   dir_types: tuple[str, ...] = (),
                   archive_scope: str = "active",
                   statuses_not: tuple[str, ...] = (),
                   scope: Any = None,
                   project_totals: dict[str | None, int] | None = None,
                   disabled_mode: str = "hide",
                   reason_of: Callable[[str], str | None] | None = None,
                   disabled_counts: dict[str, int] | None = None,
                   ) -> tuple[list[dict[str, Any]], int, str | None]:
    """One page of document metadata.

    ``scope`` (an ``EffectiveScope`` of a ``projects`` dataset) keeps only the
    active projects, adds ``project`` to every item and orders focus → others →
    ``core`` before paging; ``project_totals`` receives each project's size in
    the whole filtered selection (for ``result.groups``). A flat dataset passes
    no scope and gets the old output byte for byte.

    ``reason_of`` (path → why disabled, plan toggleable-rules) applies
    ``disabled_mode`` before paging; ``disabled_counts["hidden"]`` receives how
    many matching documents ``hide`` left out.
    """
    from todoc.application.project_scope import project_rank, scope_allows

    scoped = scope is not None and scope.layout == "projects"
    candidates = matching_documents(
        payload["documents"], within, types, file_format,
        dir_types=dir_types, archive_scope=archive_scope,
    )
    if scoped:
        candidates = [doc for doc in candidates if scope_allows(scope, project_of(doc["path"]))]
    if origin is not None:
        candidates = [doc for doc in candidates if document_origin(doc) == origin]
    candidates, conditions = select_document_attributes(
        candidates, declared, attributes, filter_file, tag, any_tags, all_tags,
    )
    selection = [2, "docs list", payload["dataset_id"], payload["corpus_digest"], within,
                 types, dir_types, archive_scope, tag, any_tags, all_tags, file_format,
                 sorted(set(statuses)), status_missing, conditions, origin]
    if statuses_not:
        # Appended only when used: cursors of selections without it stay byte-identical.
        selection.append(["status_not", sorted(set(statuses_not))])
    if scoped:
        selection.append(["scope", scope.focus_project, list(scope.active_projects), scope.all_projects])
    if disabled_mode != "hide":
        selection.append(["disabled", disabled_mode])
    items = []
    for doc in candidates:
        tags = doc.get("tags", [])
        status = doc.get("lifecycle_status")
        if (statuses or status_missing) and status not in statuses and not (status_missing and status is None):
            continue
        if status is not None and status in statuses_not:
            continue
        items.append({
            "id": doc["document_id"], "path": doc["path"], "title": doc["title"],
            "doc_type": doc["doc_type"], "dir_type": doc.get("dir_type", "unknown"),
            "archived": bool(doc.get("archived", False)),
            "status": status, "origin": document_origin(doc),
            "parse_status": doc["status"], "tags": tags, "updated": doc.get("updated"),
            "hash": doc["hash"], "attributes": doc["attributes"],
        })
        if scoped:
            items[-1]["project"] = project_of(doc["path"])
    reasons = reason_of or (lambda _path: None)
    items, hidden = select(items, disabled_mode, lambda item: reasons(item["path"]))
    (disabled_counts if disabled_counts is not None else {})["hidden"] = hidden
    if scoped:
        items.sort(key=lambda item: (project_rank(scope, item["project"]), item["path"], item["id"]))
        totals = project_totals if project_totals is not None else {}
        for item in items:
            totals[item["project"]] = totals.get(item["project"], 0) + 1
    else:
        items.sort(key=lambda item: (item["path"], item["id"]))
    rows, next_cursor = page(items, selection, limit, cursor)
    return rows, len(items), next_cursor


def within_depth(path: str, scope: str, depth: int) -> bool:
    relative = PurePosixPath(path)
    base = PurePosixPath(scope)
    return relative.is_relative_to(base) and len(relative.relative_to(base).parts) <= depth


def folder_tree(scope: str, rows: list[dict[str, Any]], *,
                folder_metadata: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Attach page rows while restoring only the ancestors needed for navigation."""
    nodes = {row["path"]: {**row, "context_only": False, "children": []} for row in rows}

    def folder(path: str) -> dict[str, Any]:
        if path not in nodes:
            nodes[path] = {
                "id": f"folder:{path}", "path": path, "kind": "folder",
                "context_only": True, "children": [],
            }
            if folder_metadata is not None:
                nodes[path].update({"title": PurePosixPath(path).name or path, **folder_metadata.get(path, {})})
            if path != scope:
                folder(PurePosixPath(path).parent.as_posix())["children"].append(nodes[path])
        return nodes[path]

    root = folder(scope)
    for row in rows:
        path = row["path"]
        if path != scope:
            folder(PurePosixPath(path).parent.as_posix())["children"].append(nodes[path])
    return root


def project_document(doc: dict[str, Any], text: str, *, section: str | None = None,
                     anchor: str | None = None, line_range: str | None = None,
                     pointer: str | None = None, columns: str | None = None,
                     rows: int | None = None, where: str | None = None,
                     budget: int | None = None) -> dict[str, Any]:
    """Project a document's content by format and the requested selectors.

    Pure computation over the already-read ``text``: no I/O. Mirrors the
    ``docs read`` projection (section/pointer/columns/rows) so the CLI handler
    only resolves the document and emits the result.
    """
    data: dict[str, Any] = {}
    if budget is not None and doc["format"] in ("json", "csv"):
        raise TodocError("--budget applies to text projections. Use --pointer or --rows for structured data.",
                         EXIT_USAGE, "docs.budget_not_applicable")
    markdown_selections = sum(value is not None for value in (section, anchor, line_range))
    csv_selection = any(value is not None for value in (columns, rows, where))
    if (markdown_selections > 1 or (markdown_selections and doc["format"] != "markdown")
            or (pointer is not None and doc["format"] != "json") or (csv_selection and doc["format"] != "csv")):
        raise TodocError("Use one selector supported by the file format.", EXIT_USAGE, "docs.invalid_selector")
    if doc["format"] == "markdown":
        md = parse_markdown(text)
        fm = md.front_matter
        data["tags"] = fm.get("tags")
        data["updated"] = fm.get("updated")
        data["related"] = fm.get("related")
        if section or anchor:
            wanted = section or anchor or ""
            selected = None
            selected_index = -1
            for i, h in enumerate(md.headings):
                if h.title == wanted or h.anchor == wanted:
                    selected = h
                    selected_index = i
                    break
            if selected is None:
                raise ValidationError(f"Section not found: {wanted}", "docs.section_not_found")
            lines = text.splitlines()
            end_line = len(lines)
            for h in md.headings[selected_index + 1:]:
                if h.level <= selected.level:
                    end_line = h.line - 1
                    break
            section_lines = lines[selected.line - 1:end_line]
            section_text = "\n".join(section_lines)
            if budget is not None:
                excerpt = section_text[:budget]
                window = excerpt.split("\n")
            else:
                window = section_lines[:SECTION_MAX_LINES]
                excerpt = "\n".join(window)
            data["section"] = selected.title
            data["heading_path"] = heading_path_for(md.headings, selected_index)
            data["line_start"] = selected.line
            data["line_end"] = selected.line + len(window) - 1
            data["lines"] = window
            data["section_total_lines"] = len(section_lines)
            data["truncated"] = len(excerpt) < len(section_text)
            data["text"] = excerpt
        elif line_range:
            start, end = parse_line_range(line_range)
            lines = text.splitlines()
            check_line_start(start, len(lines), line_range)
            selected_lines = lines[start - 1:end]
            requested_text = "\n".join(selected_lines)
            excerpt = requested_text[:budget]
            data["lines"] = excerpt.split("\n") if selected_lines else []
            data["text"] = excerpt
            data["line_start"] = start
            data["line_end"] = start + len(data["lines"]) - 1
            data["line_total"] = len(lines)
            data["truncated"] = len(excerpt) < len(requested_text)
        else:
            data["title"] = md.title
            data["headings"] = [{"title": h.title, "level": h.level, "line": h.line, "anchor": h.anchor}
                                for h in md.headings]
            data["text"] = text[: budget or 4000]
            data["truncated"] = len(data["text"]) < len(text)
    elif doc["format"] == "json":
        value, errors = parse_json(text)
        if errors:
            raise ValidationError(f"Cannot project invalid JSON: {errors[0]}", "docs.invalid_json")
        if pointer:
            try:
                data["value"] = resolve_pointer(value, pointer)
            except (KeyError, IndexError, ValueError) as exc:
                raise ValidationError(f"Pointer not found: {pointer}: {exc}", "docs.pointer_not_found") from exc
        else:
            data["value"] = value
    elif doc["format"] == "csv":
        csv_doc = parse_csv(text)
        if csv_doc.errors:
            raise ValidationError(f"Cannot project invalid CSV: {errors_csv(csv_doc)}", "docs.invalid_csv")
        cols = [c.strip() for c in columns.split(",")] if columns else csv_doc.headers
        if set(cols) - set(csv_doc.headers):
            raise TodocError("Unknown CSV column.", EXIT_USAGE, "docs.invalid_selector")
        # Select first, then window: --rows 3 --where k=v returns three matching
        # rows, not the first three rows filtered afterwards (P1-5).
        selected_rows = csv_doc.rows
        if where:
            key, equals, val = where.partition("=")
            if not equals or key.strip() not in csv_doc.headers:
                raise TodocError("--where expects a valid COLUMN=VALUE.", EXIT_USAGE, "docs.invalid_selector")
            selected_rows = [r for r in selected_rows if str(r.get(key.strip(), "")) == val.strip()]
        matched = len(selected_rows)
        if rows is not None:
            selected_rows = selected_rows[:rows]
        data["columns"] = cols
        data["rows"] = [{c: r.get(c, "") for c in cols} for r in selected_rows]
        data["total"] = len(csv_doc.rows)
        data["matched"] = matched
        data["truncated"] = matched > len(selected_rows)
    else:
        data["text"] = text[: budget or 4000]
        data["truncated"] = len(data["text"]) < len(text)
    return data


def errors_csv(csv_doc: Any) -> str:
    """First CSV parse error message (helper for projection diagnostics)."""
    return csv_doc.errors[0]


def parse_line_range(line_range: str) -> tuple[int, int]:
    """Parse ``N`` or ``N-M`` into a 1-based inclusive range."""
    start_s, sep, end_s = line_range.partition("-")
    try:
        start = int(start_s)
        end = int(end_s) if sep and end_s else start
    except ValueError as exc:
        raise ValidationError(f"Invalid --line-range: {line_range!r} (expected N or N-M)",
                              "usage.invalid_line_range") from exc
    if start < 1 or end < start:
        raise ValidationError(f"Invalid --line-range: {line_range!r} (expected N or N-M, N >= 1, M >= N)",
                              "usage.invalid_line_range")
    return start, end


def check_line_start(start: int, total: int, line_range: str) -> None:
    """A range starting after the last line is a bad selector, not an empty success."""
    if start > total:
        raise ValidationError(
            f"Invalid --line-range: {line_range!r} starts after the file end ({total} lines).",
            "usage.invalid_line_range")
