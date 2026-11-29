"""In-memory fakes for the storage ports.

These implement the same contracts as the filesystem adapters
(``RegistryStore``, ``JsonParseCache``, ``FileHistoryStore``) but keep all
state in memory, so tests can exercise the application layer without touching
disk. Contract tests assert the fake and the real adapter behave identically
on paired calls.
"""

from __future__ import annotations

import hashlib
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, ContextManager, Iterator

from todoc.application.storage import IndexStatus, SnapshotQuery


def _digest(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


class FakeIndexStore:
    """In-memory ``IndexStore``."""

    def __init__(self) -> None:
        self._current: dict[str, Any] | None = None
        self._stats: dict[str, dict[str, Any]] = {}
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._generation: str | None = None

    # --- IndexRead ---
    def inspect(self, dataset_id: str, fingerprint: str | None = None) -> IndexStatus:
        if self._current is None:
            return IndexStatus("missing")
        corpus = (self._current.get("meta") or {}).get("corpus_digest")
        if fingerprint is not None and corpus != fingerprint:
            return IndexStatus("stale", self._current.get("meta"))
        return IndexStatus("valid", self._current.get("meta"))

    def read_snapshot(self, query: SnapshotQuery) -> dict[str, Any] | None:
        return self._snapshots.get(query.fingerprint)

    def load_current(self) -> dict[str, Any] | None:
        return self._current

    def read_current_meta(self) -> dict[str, Any] | None:
        return self._current.get("meta") if self._current else None

    def read_stats(self) -> dict[str, dict[str, Any]]:
        return self._stats

    # --- IndexWrite ---
    def write_stats(self, files: list[Any]) -> None:
        self._stats = {
            "files": {"count": len(files), "bytes": sum(getattr(f, "size", 0) for f in files)}
        }

    def publish(self, dataset: dict[str, Any], folders: list[dict[str, Any]],
                documents: list[dict[str, Any]], records: list[dict[str, Any]],
                relations: list[dict[str, Any]], diagnostics: list[dict[str, Any]],
                digest: str | None = None, mentions: list[dict[str, Any]] | None = None,
                ) -> str:
        import uuid

        gen_id = uuid.uuid4().hex[:12]
        self._current = {
            "dataset": dataset,
            "meta": {"dataset_id": dataset.get("dataset_id"),
                     "corpus_digest": digest, "generation_id": gen_id},
            "folders": folders, "documents": documents, "records": records,
            "relations": relations, "diagnostics": diagnostics,
            "mentions": mentions or [],
        }
        self._snapshots[gen_id] = self._current
        self._generation = gen_id
        return gen_id

    # --- RegistryStore convenience surface ---
    def config_digest(self) -> str:
        return _digest(json.dumps(self._current or {}, sort_keys=True).encode("utf-8"))

    def current_generation_id(self) -> str | None:
        return self._generation

    def require_current(self) -> dict[str, Any]:
        if self._current is None:
            raise RuntimeError("no current index")
        return self._current


class FakeParseCache:
    """In-memory ``ParseCache``."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], dict[str, Any]] = {}

    def read(self, path: str, content_hash: str) -> dict[str, Any] | None:
        return self._cache.get((path, content_hash))

    def write(self, path: str, content_hash: str, payload: dict[str, Any]) -> None:
        self._cache[(path, content_hash)] = payload

    def invalidate(self, path: str) -> bool:
        keys = [key for key in self._cache if key[0] == path]
        for key in keys:
            del self._cache[key]
        return bool(keys)


class FakeHistoryStore:
    """In-memory ``HistoryStore``."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._refs: dict[str, Any] = {}
        self._snapshots: dict[str, bytes] = {}

    @contextmanager
    def transaction(self) -> ContextManager[None]:
        yield

    def read_refs(self) -> dict[str, Any]:
        return dict(self._refs)

    def write_refs(self, refs: dict[str, Any]) -> None:
        self._refs = dict(refs)

    def read_events(self, *, strict: bool = False) -> list[dict[str, Any]]:
        return list(self._events)

    def append_event(self, event: dict[str, Any]) -> str:
        event_id = str(len(self._events))
        self._events.append({**event, "id": event_id})
        return event_id

    def event_bytes(self, event: dict[str, Any]) -> int:
        return len(json.dumps(event, sort_keys=True).encode("utf-8"))

    def replace_events(self, events: list[dict[str, Any]]) -> None:
        self._events = list(events)

    def list_snapshots(self) -> list[str]:
        return list(self._snapshots)

    def remove_snapshot(self, digest: str) -> bool:
        return self._snapshots.pop(digest, None) is not None

    def read_snapshot(self, digest: str) -> bytes | None:
        return self._snapshots.get(digest)

    def write_snapshot(self, content: bytes) -> str:
        digest = _digest(content)
        self._snapshots[digest] = content
        return digest

    def check_backup_destination(self, destination: Path) -> None:
        return None

    def backup_manifest(self) -> dict[str, str]:
        return {}

    def write_backup(self, destination: Path, manifest: dict[str, str]) -> int:
        return 0

    def events_iter(self) -> Iterator[dict[str, Any]]:
        return iter(self._events)
