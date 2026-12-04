from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner, Result

from session_mining.cli import main
from session_mining.workspace import apply_init, plan_init

FIXTURES = Path(__file__).parent / "fixtures"
GOLDEN = Path(__file__).parent / "golden"
KILO_SESSION = "ses_dc0a11628ffePOpx4ZxmT7KdEL"


def build_kilo_db(path: Path, rows: dict[str, list[dict[str, Any]]] | None = None) -> Path:
    """A Kilo store from the real DDL and rows dumped from Kilo 7.8.40 (``tests/fixtures``)."""
    conn = sqlite3.connect(path)
    conn.executescript((FIXTURES / "kilo-schema.sql").read_text(encoding="utf-8"))
    data = rows if rows is not None else json.loads((FIXTURES / "kilo-rows.json").read_text(encoding="utf-8"))
    for table in ("project", "session", "message", "part"):
        for row in data.get(table, []):
            cols = ", ".join(row)
            marks = ", ".join("?" for _ in row)
            conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(row.values()))
    conn.commit()
    conn.close()
    return path


def kilo_rows() -> dict[str, list[dict[str, Any]]]:
    rows: dict[str, list[dict[str, Any]]] = json.loads((FIXTURES / "kilo-rows.json").read_text(encoding="utf-8"))
    return rows


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in ("SESSION_MINING_HOME", "KILO_DB"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-empty"))


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    target = tmp_path / "ws"
    apply_init(plan_init(target))
    return target


@pytest.fixture
def kilo_db(tmp_path: Path) -> Path:
    return build_kilo_db(tmp_path / "kilo.db")


Runner = Callable[..., tuple[Result, dict[str, Any]]]


@pytest.fixture
def cli(workspace: Path) -> Iterator[Runner]:
    runner = CliRunner()

    def run(*args: str, input: str | None = None, ws: Path | None = workspace, text: bool = False,
            env: dict[str, str] | None = None) -> tuple[Result, dict[str, Any]]:
        argv = (["--workspace", str(ws)] if ws is not None else []) + list(args)
        result = runner.invoke(main, argv, input=input, env=env, catch_exceptions=False)
        payload: dict[str, Any] = {} if text else json.loads(result.output)
        return result, payload

    yield run


def check_golden(name: str, text: str) -> None:
    path = GOLDEN / name
    if os.environ.get("SESSION_MINING_UPDATE_GOLDEN") == "1":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert path.read_text(encoding="utf-8") == text, f"golden mismatch: {name} (SESSION_MINING_UPDATE_GOLDEN=1)"


# ---------------------------------------------------------------- raw-session builders for unit tests
def user(text: str, ts: int | None = None) -> dict[str, Any]:
    return {"role": "user", "ts": ts, "tokens": None, "parts": [{"type": "text", "text": text}]}


def asst(*parts: dict[str, Any], text: str = "", tokens: tuple[int, int] | None = None) -> dict[str, Any]:
    body = ([{"type": "text", "text": text}] if text else []) + list(parts)
    return {"role": "assistant", "ts": None, "tokens": {"in": tokens[0], "out": tokens[1]} if tokens else None,
            "parts": body}


def tool(name: str, tool_input: Any = None, *, out: str = "", status: str = "ok",
         exit_code: int | None = None) -> dict[str, Any]:
    return {"type": "tool", "tool": name, "input": tool_input if tool_input is not None else {}, "output": out,
            "status": status, "exit_code": exit_code, "duration_ms": None}


def sh(command: str, exit_code: int | None = 0, out: str = "") -> dict[str, Any]:
    return tool("bash", {"command": command}, out=out, status="ok", exit_code=exit_code)


def raw(*messages: dict[str, Any], sid: str = "s1", cwd: str | None = "/w",
        children: tuple[dict[str, Any], ...] = ()) -> dict[str, Any]:
    from session_mining.drivers.base import raw_session

    session = raw_session(id=sid, driver="file", title="t", cwd=cwd, messages=list(messages))
    session["children"] = list(children)
    return session


def events_of(*messages: dict[str, Any], config: dict[str, Any] | None = None, **kw: Any) -> list[dict[str, Any]]:
    from session_mining.config import DEFAULTS
    from session_mining.parse import normalize

    events: list[dict[str, Any]] = normalize(raw(*messages, **kw), config or DEFAULTS)["events"]
    return events
