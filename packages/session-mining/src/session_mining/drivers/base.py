"""The driver protocol and the raw session shape shared by all drivers.

A raw session is plain JSON-compatible data::

    {"id", "driver", "title", "cwd", "parent_id", "store_version", "started_at", "updated_at",
     "messages": [{"role": "user"|"assistant", "ts": int|None, "tokens": {"in", "out"}|None,
                   "parts": [part, ...]}],
     "children": [raw session, ...]}

Parts: ``{"type": "text", "text"}``; ``{"type": "tool", "tool", "input", "output", "status":
"ok"|"error"|"unknown", "exit_code", "duration_ms"}``; ``{"type": "compaction"}``;
``{"type": "subtask", "description"}``; ``{"type": "patch", "files"}``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Protocol

RawSession = dict[str, Any]
SHELL_TOOLS = frozenset({"bash", "shell", "sh", "powershell", "pwsh", "run_terminal_cmd", "execute_command",
                         "terminal"})


@dataclass(frozen=True)
class SessionRef:
    driver: str
    id: str
    title: str
    started_at: int | None
    updated_at: int | None
    cwd: str | None
    parent_id: str | None
    path: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class SessionDriver(Protocol):
    name: str

    def available(self) -> bool: ...

    def store_version(self) -> str | None: ...

    def count(self) -> int | None: ...

    def location(self) -> str: ...

    def find_ids(self, needle: str, *, limit: int = 50, cwd: str | None = None) -> list[SessionRef]: ...

    def read(self, session_id: str, *, with_children: bool = False) -> RawSession: ...


def raw_session(*, id: str, driver: str, title: str = "", cwd: str | None = None, parent_id: str | None = None,
                store_version: str | None = None, started_at: int | None = None, updated_at: int | None = None,
                messages: list[dict[str, Any]] | None = None) -> RawSession:
    return {"id": id, "driver": driver, "title": title, "cwd": cwd, "parent_id": parent_id,
            "store_version": store_version, "started_at": started_at, "updated_at": updated_at,
            "messages": messages or [], "children": []}
