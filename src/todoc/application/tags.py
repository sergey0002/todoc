"""Tag catalog and tag writes (``todoc tags list`` / ``tags set``, bug-no-tag-listing-or-record-filter).

The unit of counting is an entity: a document, a typed JSON record, or a folder
described by ``.config.json``. A JSON record whose ``source_path`` names an
existing document is a *mirror* of it: it is reported in its own column and does
not inflate ``count``, so a tag used by one markdown file and its mirror counts once.

Pure functions: reading the index and folder configs, and writing, belong to the
CLI handler.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

from todoc.adapters.formats.jsonfmt import parse_json
from todoc.application.metadata_patch import plan_metadata_patch
from todoc.domain.models import WritePlan
from todoc.errors import ValidationError

#: Entity kinds of the catalog, in output order.
KINDS: tuple[str, ...] = ("document", "record", "folder")

#: Write modes of ``tags set``.
MODES: tuple[str, ...] = ("replace", "add", "remove")

#: Catalog columns, in output order.
CATALOG_FIELDS: tuple[str, ...] = ("tag", "count", "docs", "records", "folders", "mirrors")


def normalize_tag(value: str) -> str:
    return value.strip().casefold()


def normalize_tags(values: Iterable[Any]) -> list[str]:
    """Normalized, de-duplicated tags in first-seen order; non-strings and blanks dropped."""
    return list(dict.fromkeys(tag for value in values if isinstance(value, str)
                              if (tag := normalize_tag(value))))


def _in_scope(path: str, within: str) -> bool:
    scope = within.strip("/")
    return scope in ("", ".") or path == scope or path.startswith(scope + "/")


def mirror_source(record: dict[str, Any], document_paths: set[str]) -> str | None:
    """Path of the document a record mirrors, or None for an ordinary record."""
    source = (record.get("data") or {}).get("source_path")
    return source if isinstance(source, str) and source in document_paths else None


def tag_catalog(documents: list[dict[str, Any]], records: list[dict[str, Any]],
                folders: dict[str, Any], *, kinds: tuple[str, ...] = KINDS, within: str = ".",
                match: str | None = None, sort: str = "count") -> list[dict[str, Any]]:
    """Catalog rows ``{tag, count, docs, records, folders, mirrors}``.

    ``documents`` / ``records`` are index entries; ``folders`` maps folder paths to
    objects with a ``tags`` attribute (``FolderConfig``). An index document whose
    path is a record's path is that record and is not counted twice. Sorted by
    ``count`` descending then ``tag``, or by ``tag`` when ``sort == "tag"``.
    """
    record_paths = {record["path"] for record in records}
    document_paths = {doc["path"] for doc in documents if doc["path"] not in record_paths}
    rows: dict[str, dict[str, Any]] = {}

    def add(tags: Iterable[Any], column: str) -> None:
        for tag in normalize_tags(tags):
            row = rows.setdefault(tag, dict.fromkeys(CATALOG_FIELDS, 0) | {"tag": tag})
            row[column] += 1

    if "document" in kinds:
        for doc in documents:
            if doc["path"] in document_paths and _in_scope(doc["path"], within):
                add(doc.get("tags") or [], "docs")
    if "record" in kinds:
        for record in records:
            tags = (record.get("data") or {}).get("tags")
            if isinstance(tags, list) and _in_scope(record["path"], within):
                add(tags, "mirrors" if mirror_source(record, document_paths) else "records")
    if "folder" in kinds:
        for path, config in folders.items():
            if _in_scope(path, within):
                add(getattr(config, "tags", []) or [], "folders")
    wanted = normalize_tag(match) if match else ""
    items = [row | {"count": row["docs"] + row["records"] + row["folders"]}
             for row in rows.values() if wanted in row["tag"]]
    if sort == "tag":
        return sorted(items, key=lambda row: row["tag"])
    return sorted(items, key=lambda row: (-row["count"], row["tag"]))


def plan_tags(current: list[Any], given: list[Any], mode: str) -> list[str]:
    """Resulting tag set: normalized, de-duplicated, order preserved."""
    have = normalize_tags(current)
    new = normalize_tags(given)
    if mode == "replace":
        return new
    if mode == "add":
        return normalize_tags([*have, *new])
    if mode == "remove":
        return [tag for tag in have if tag not in set(new)]
    raise ValidationError(f"Unknown mode {mode!r} (allowed: {'|'.join(MODES)}).", "usage.unknown_value")


class MirrorRecordError(ValidationError):
    """The target is a JSON mirror: tags belong to its source document."""

    def __init__(self, target: str, source_path: str, source_id: str) -> None:
        super().__init__(f"{target} mirrors {source_path}: set tags on the source document.",
                         "tags.mirror_record")
        self.source_id = source_id


@dataclass(frozen=True)
class TagTarget:
    kind: str                 # document | record | folder
    path: str                 # file to write, relative to DATA_ROOT
    entry: dict[str, Any]     # index entry (document / record) or {"path", "hash"} for a folder
    tags: list[Any]


def resolve_tag_target(target: str, documents: list[dict[str, Any]], records: list[dict[str, Any]],
                       folders: dict[str, Any]) -> TagTarget:
    """Resolve ``doc:<id-or-path>``, ``folder:<path>`` or a ``record_id``.

    Raises ``tags.target_not_found`` or :class:`MirrorRecordError`. A folder entry
    carries no hash: the handler reads the config file itself.
    """
    record_by_path = {record["path"]: record for record in records}
    document_paths = {doc["path"] for doc in documents if doc["path"] not in record_by_path}
    record: dict[str, Any] | None = None
    if target.startswith("folder:"):
        path = target[len("folder:"):].strip("/")
        if path not in folders:
            raise ValidationError(f"No valid .config.json for folder {path!r}.", "tags.target_not_found")
        return TagTarget("folder", f"{path}/.config.json" if path else ".config.json",
                         {"path": path}, list(getattr(folders[path], "tags", []) or []))
    if target.startswith("doc:"):
        doc = next((d for d in documents if d["document_id"] == target), None)
        if doc is None:
            doc = next((d for d in documents if d["path"] == target[len("doc:"):]), None)
        if doc is None:
            raise ValidationError(f"Document not found: {target}", "tags.target_not_found")
        record = record_by_path.get(doc["path"])
        if record is None:
            return TagTarget("document", doc["path"], doc, list(doc.get("tags") or []))
    else:
        record = next((r for r in records if r["record_id"] == target), None)
        if record is None:
            raise ValidationError(f"Record not found: {target}", "tags.target_not_found")
    if (source := mirror_source(record, document_paths)) is not None:
        source_doc = next(d for d in documents if d["path"] == source)
        raise MirrorRecordError(target, source, source_doc["document_id"])
    tags = (record.get("data") or {}).get("tags")
    return TagTarget("record", record["path"], record, list(tags) if isinstance(tags, list) else [])


def _digest(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def plan_tag_write(root: Path, dataset_id: str, target: TagTarget, proposed: list[str],
                   schemas: list[tuple[dict[str, Any], str]]) -> WritePlan:
    """WritePlan replacing the target's tags through the existing writers.

    Documents and records go through ``plan_metadata_patch`` (one ``set`` of
    ``tags``: the body stays byte-for-byte, ``updated`` is bumped by the writer).
    A folder's ``.config.json`` keeps its key order and layout; only ``tags`` changes.
    """
    if target.kind != "folder":
        plan, _before, _after = plan_metadata_patch(
            root, dataset_id, target.entry, "json" if target.kind == "record" else target.entry["format"],
            [{"op": "set", "field": "tags", "value": proposed}], schemas, record=target.kind == "record")
        return replace(plan, basis="tags set")
    raw = (root / target.path).read_bytes()
    text = raw.decode("utf-8")
    value, _errors = parse_json(text)      # the folder resolved as a valid config: it parses
    if value.get("tags") == proposed:
        content = text
    else:
        indent = 2 if "\n " in text else None
        content = json.dumps({**value, "tags": proposed}, ensure_ascii=False, indent=indent) + "\n"
    return WritePlan(dataset_id=dataset_id, target_path=target.path, new_content=content,
                     expected_hash=_digest(raw), new_hash=_digest(content.encode("utf-8")), basis="tags set")
