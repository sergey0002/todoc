"""File transcripts: ``kilo-export`` (``kilo export <id>``), ``jsonl`` and ``md``.

``jsonl``: one object per line, ``{"role": "user"|"assistant"|"tool", "content"}``; tool lines also
carry ``tool``, ``input`` (object or command string), ``output``, ``status`` (``ok``/``error``),
``exit_code``; any line may carry ``ts`` and assistant lines ``tokens`` ``{"in", "out"}``. Tool lines
attach to the preceding assistant message.

``md``: sections ``## user``, ``## assistant`` and ``## tool: <name>`` with an optional
``(exit N)``; in a tool body a first line ``$ <text>`` is the command of a shell tool (``bash``…) or
the file path of any other tool (``read``, ``edit``…); the rest is its output.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from session_mining.drivers.base import SHELL_TOOLS, RawSession, SessionRef, raw_session
from session_mining.drivers.kilo import kilo_messages
from session_mining.errors import MiningError
from session_mining.jsonio import digest

FORMATS = ("auto", "kilo-export", "jsonl", "md")
_MD_HEADER = re.compile(r"^## (user|assistant|tool)(?::\s*(\S+))?(?:\s*\(exit (-?\d+)\))?\s*$")


def detect_format(text: str) -> str:
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            value = json.loads(stripped)
        except json.JSONDecodeError:
            value = None
        if isinstance(value, dict) and "info" in value and "messages" in value:
            return "kilo-export"
        first = stripped.splitlines()[0]
        try:
            row = json.loads(first)
        except json.JSONDecodeError:
            row = None
        if isinstance(row, dict) and "role" in row:
            return "jsonl"
    if any(_MD_HEADER.match(line) for line in text.splitlines()):
        return "md"
    raise MiningError("parse.format_unknown", "Transcript format not recognised.", kind="validation",
                      hint="Pass --format kilo-export|jsonl|md; see the README for each layout.")


def _tool_part(tool: str, tool_input: Any, output: str, status: str, exit_code: int | None) -> dict[str, Any]:
    if isinstance(tool_input, str):
        tool_input = {"command": tool_input}
    return {"type": "tool", "tool": tool, "input": tool_input or {}, "output": output,
            "status": status if status in ("ok", "error") else "unknown", "exit_code": exit_code,
            "duration_ms": None}


def _assistant(messages: list[dict[str, Any]]) -> dict[str, Any]:
    if not messages or messages[-1]["role"] != "assistant":
        messages.append({"role": "assistant", "ts": None, "tokens": None, "parts": []})
    return messages[-1]


def _jsonl(text: str) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise MiningError("parse.invalid_line", f"jsonl line {number}: {exc.msg}.", kind="validation",
                              hint="Every line must be one JSON object.") from exc
        role = row.get("role")
        if role == "tool":
            exit_code = row.get("exit_code")
            _assistant(messages)["parts"].append(_tool_part(
                str(row.get("tool", "bash")), row.get("input"), str(row.get("output", "")),
                str(row.get("status", "")), exit_code if isinstance(exit_code, int) else None))
            continue
        tokens = row.get("tokens")
        messages.append({"role": "assistant" if role == "assistant" else "user", "ts": row.get("ts"),
                         "tokens": {"in": int(tokens.get("in", 0)), "out": int(tokens.get("out", 0))}
                         if isinstance(tokens, dict) else None,
                         "parts": [{"type": "text", "text": str(row.get("content", ""))}]})
    return messages


def _md(text: str) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    current: tuple[str, str | None, int | None] | None = None
    body: list[str] = []

    def flush() -> None:
        if current is None:
            return
        role, tool, exit_code = current
        content = "\n".join(body).strip("\n")
        if role == "tool":
            lines = content.splitlines()
            command = lines[0][2:] if lines and lines[0].startswith("$ ") else None
            output = "\n".join(lines[1:] if command is not None else lines)
            status = "unknown" if exit_code is None else ("ok" if exit_code == 0 else "error")
            name = tool or "bash"
            tool_input: Any = (command or {}) if name in SHELL_TOOLS else ({"filePath": command} if command else {})
            _assistant(messages)["parts"].append(_tool_part(name, tool_input, output, status, exit_code))
        else:
            messages.append({"role": role, "ts": None, "tokens": None, "parts": [{"type": "text", "text": content}]})

    for line in text.splitlines():
        match = _MD_HEADER.match(line)
        if match:
            flush()
            current = (match.group(1), match.group(2), int(match.group(3)) if match.group(3) else None)
            body = []
        elif current is not None:
            body.append(line)
    flush()
    return messages


def parse_text(text: str, *, fmt: str = "auto", cwd: str | None = None, driver: str = "file") -> RawSession:
    """A transcript text as a raw session; ids of non-Kilo formats are content hashes."""
    if fmt == "auto":
        fmt = detect_format(text)
    if fmt == "kilo-export":
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            raise MiningError("parse.invalid_json", f"kilo-export: {exc.msg} (line {exc.lineno}).",
                              kind="validation", hint="Pass the unmodified output of `kilo export <id>`.") from exc
        info = value.get("info") or {}
        times = info.get("time") or {}
        rows = [(m.get("info") or {}, m.get("parts") or []) for m in value.get("messages") or []]
        return raw_session(id=str(info.get("id") or f"file-{digest(text, 12)}"), driver=driver,
                           title=str(info.get("title", "")), cwd=cwd or info.get("directory"),
                           parent_id=info.get("parentID"), store_version=info.get("version"),
                           started_at=times.get("created"), updated_at=times.get("updated"),
                           messages=kilo_messages(rows))
    if fmt == "jsonl":
        messages = _jsonl(text)
    elif fmt == "md":
        messages = _md(text)
    else:
        raise MiningError("parse.format_unknown", f"Unknown format {fmt!r}.", kind="usage",
                          hint=f"Formats: {', '.join(FORMATS)}.")
    return raw_session(id=f"file-{digest(text, 12)}", driver=driver, cwd=cwd, messages=messages)


class FileDriver:
    name = "file"

    def location(self) -> str:
        return "-"

    def available(self) -> bool:
        return True

    def store_version(self) -> str | None:
        return None

    def count(self) -> int | None:
        return None

    def find_ids(self, needle: str, *, limit: int = 50, cwd: str | None = None) -> list[SessionRef]:
        raise MiningError("driver.find_unsupported", "The file driver has no store to search.", kind="usage",
                          hint="Search a harness store, e.g. --driver kilo.")

    def read(self, session_id: str, *, with_children: bool = False) -> RawSession:
        path = Path(session_id)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise MiningError("parse.unreadable", f"Cannot read {path}: {exc.strerror}.", kind="access",
                              hint="Check the transcript path.") from exc
        return parse_text(text)
