"""Kilo Code driver: the local SQLite store ``kilo.db`` (tables ``session``, ``message``, ``part``).

The same ``{info, parts}`` message shape is produced by ``kilo export <id>``; :func:`kilo_messages`
maps both. The store is opened read-only in place (``file:...?mode=ro`` plus ``PRAGMA query_only``),
so a running Kilo is not disturbed and nothing is written to the original; if read-only opening is
not possible (a WAL store whose ``-shm`` shared-memory file is missing or unreadable), the database
and its ``-wal``/``-shm`` companions are copied to a temporary folder first as a fallback.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from session_mining.drivers.base import RawSession, SessionRef, raw_session
from session_mining.errors import MiningError

REQUIRED: dict[str, tuple[str, ...]] = {
    "session": ("id", "parent_id", "directory", "title", "version", "time_created", "time_updated"),
    "message": ("id", "session_id", "time_created", "data"),
    "part": ("id", "message_id", "session_id", "time_created", "data"),
}
_STATUS = {"completed": "ok", "error": "error"}


def resolve_db(config: Mapping[str, Any], env: Mapping[str, str] | None = None) -> Path:
    """Config ``drivers.kilo.db``, else ``$KILO_DB``, else ``$XDG_DATA_HOME/kilo/kilo.db``."""
    env = os.environ if env is None else env
    configured = str(config.get("drivers", {}).get("kilo", {}).get("db") or "")
    if configured:
        return Path(configured).expanduser()
    if env.get("KILO_DB"):
        return Path(env["KILO_DB"]).expanduser()
    data = env.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(data) / "kilo" / "kilo.db"


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def kilo_part(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """One Kilo part as a raw part; ``None`` for parts the analysis does not use."""
    kind = data.get("type")
    if kind == "text":
        if data.get("synthetic") or data.get("ignored"):
            return None
        return {"type": "text", "text": str(data.get("text", ""))}
    if kind == "tool":
        state = data.get("state") or {}
        meta = state.get("metadata") or {}
        times = state.get("time") or {}
        start, end = _int(times.get("start")), _int(times.get("end"))
        output = state.get("output") if state.get("status") == "completed" else state.get("error")
        return {"type": "tool", "tool": str(data.get("tool", "")), "input": state.get("input") or {},
                "output": str(output or ""), "status": _STATUS.get(str(state.get("status")), "unknown"),
                "exit_code": _int(meta.get("exit")),
                "duration_ms": end - start if start is not None and end is not None else None}
    if kind == "compaction":
        return {"type": "compaction"}
    if kind == "subtask":
        return {"type": "subtask", "description": str(data.get("description", ""))}
    if kind == "patch":
        return {"type": "patch", "files": [str(f) for f in data.get("files", [])]}
    return None


def kilo_message(info: Mapping[str, Any], parts: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    tokens = info.get("tokens")
    raw_tokens = None
    if isinstance(tokens, Mapping):
        cache = tokens.get("cache") or {}
        raw_tokens = {"in": int(tokens.get("input", 0)) + int(cache.get("read", 0)) + int(cache.get("write", 0)),
                      "out": int(tokens.get("output", 0)) + int(tokens.get("reasoning", 0))}
    mapped = [p for p in (kilo_part(part) for part in parts) if p is not None]
    return {"role": "assistant" if info.get("role") == "assistant" else "user",
            "ts": _int((info.get("time") or {}).get("created")), "tokens": raw_tokens, "parts": mapped}


def kilo_messages(rows: Sequence[tuple[Mapping[str, Any], Sequence[Mapping[str, Any]]]]) -> list[dict[str, Any]]:
    return [kilo_message(info, parts) for info, parts in rows]


class KiloDriver:
    name = "kilo"

    def __init__(self, config: Mapping[str, Any], env: Mapping[str, str] | None = None) -> None:
        self.path = resolve_db(config, env)

    def location(self) -> str:
        return str(self.path)

    def available(self) -> bool:
        return self.path.is_file()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if not self.available():
            raise MiningError("driver.unavailable", f"Kilo store not found: {self.path}.", kind="access",
                              hint="Run `kilo db path` and put the path into config.json (drivers.kilo.db) or "
                                   "$KILO_DB; from WSL a Windows store is /mnt/c/Users/<name>/.local/share/kilo/kilo.db.")
        try:
            conn = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
            conn.execute("PRAGMA query_only=ON")
        except sqlite3.Error:
            with tempfile.TemporaryDirectory(prefix="session-mining-kilo-") as tmp:
                copy = Path(tmp) / self.path.name
                for suffix in ("", "-wal", "-shm"):
                    source = Path(str(self.path) + suffix)
                    if source.is_file():
                        shutil.copyfile(source, Path(str(copy) + suffix))
                conn = sqlite3.connect(copy)
        try:
            self._check_schema(conn)
            yield conn
        finally:
            conn.close()

    def _check_schema(self, conn: sqlite3.Connection) -> None:
        missing: list[str] = []
        for table, columns in REQUIRED.items():
            present = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            missing += [f"{table}.{c}" for c in columns if c not in present]
        if missing:
            try:
                row = conn.execute("SELECT version FROM session ORDER BY time_updated DESC LIMIT 1").fetchone()
            except sqlite3.Error:
                row = None
            raise MiningError("driver.store_unknown", f"Unknown Kilo store layout at {self.path}.",
                              kind="validation", hint="Update session-mining or export the session with "
                                                      "`kilo export <id>` and parse it with --file.",
                              details={"missing": missing, "store_version": row[0] if row else None})

    def store_version(self) -> str | None:
        with self._connect() as conn:
            row = conn.execute("SELECT version FROM session ORDER BY time_updated DESC, id LIMIT 1").fetchone()
        return str(row[0]) if row else None

    def count(self) -> int | None:
        with self._connect() as conn:
            return int(conn.execute("SELECT count(*) FROM session").fetchone()[0])

    def find_ids(self, needle: str, *, limit: int = 50, cwd: str | None = None) -> list[SessionRef]:
        query = """
            SELECT s.id, s.title, s.time_created, s.time_updated, s.directory, s.parent_id FROM session s
            WHERE (instr(lower(s.title), :n) > 0
                   OR EXISTS (SELECT 1 FROM part p WHERE p.session_id = s.id AND instr(lower(p.data), :n) > 0))
              AND (:cwd IS NULL OR s.directory = :cwd)
            ORDER BY s.time_updated DESC, s.id LIMIT :limit"""
        with self._connect() as conn:
            rows = conn.execute(query, {"n": needle.lower(), "cwd": cwd, "limit": limit}).fetchall()
        return [SessionRef("kilo", r[0], r[1], r[2], r[3], r[4], r[5], self.location()) for r in rows]

    def read(self, session_id: str, *, with_children: bool = False) -> RawSession:
        with self._connect() as conn:
            return self._read(conn, session_id, with_children)

    def _read(self, conn: sqlite3.Connection, session_id: str, with_children: bool) -> RawSession:
        row = conn.execute("SELECT id, title, directory, parent_id, version, time_created, time_updated "
                           "FROM session WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise MiningError("session.not_found", f"No Kilo session {session_id!r}.", kind="usage",
                              hint="Find the id with `session-mining find <text> --driver kilo`.")
        parts: dict[str, list[dict[str, Any]]] = {}
        for message_id, data in conn.execute("SELECT message_id, data FROM part WHERE session_id = ? "
                                             "ORDER BY time_created, id", (session_id,)):
            parts.setdefault(message_id, []).append(json.loads(data))
        messages = [(json.loads(data), parts.get(mid, [])) for mid, data in conn.execute(
            "SELECT id, data FROM message WHERE session_id = ? ORDER BY time_created, id", (session_id,))]
        session = raw_session(id=row[0], driver="kilo", title=row[1], cwd=row[2], parent_id=row[3],
                              store_version=row[4], started_at=row[5], updated_at=row[6],
                              messages=kilo_messages(messages))
        if with_children:
            for (child,) in conn.execute("SELECT id FROM session WHERE parent_id = ? ORDER BY time_created, id",
                                         (session_id,)).fetchall():
                session["children"].append(self._read(conn, child, True))
        return session
