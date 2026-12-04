"""Parse artefacts in ``out/<session>/``: ``session.json`` (tree), ``steps.jsonl`` (flat), ``session.md``."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from session_mining.errors import MiningError
from session_mining.jsonio import atomic_write, dumps, dumps_lines, load_json, load_lines
from session_mining.redact import Redactor

SCHEMA = "session-mining/session@1"
SESSION_JSON = "session.json"
STEPS = "steps.jsonl"
SESSION_MD = "session.md"


def _nest(events: Sequence[dict[str, Any]]) -> list[Any]:
    root: list[Any] = []
    path: list[tuple[str, list[Any]]] = [("", root)]
    for event in events:
        stack = event["skill_stack"]
        names = [name for name, _ in path[1:]]
        common = 0
        while common < min(len(names), len(stack)) and names[common] == stack[common]:
            common += 1
        del path[common + 1:]
        for name in stack[common:]:
            node: dict[str, Any] = {"skill": name, "children": []}
            path[-1][1].append(node)
            path.append((name, node["children"]))
        path[-1][1].append(event)
    return root


def tree(meta: dict[str, Any], events: Sequence[dict[str, Any]]) -> dict[str, Any]:
    own = [e for e in events if e["session_id"] == meta["id"]]
    turns: list[dict[str, Any]] = []
    for turn in sorted({e["turn"] for e in own}):
        turns.append({"turn": turn, "children": _nest([e for e in own if e["turn"] == turn])})
    return {"id": meta["id"], "title": meta["title"], "turns": turns,
            "children": [tree(child, events) for child in meta["children"]]}


def _md_lines(meta: dict[str, Any], events: Sequence[dict[str, Any]], redact: Callable[[str], str],
              depth: int = 0) -> list[str]:
    head = "#" * min(depth + 1, 6)
    lines = [f"{head} Session {redact(meta['title'] or meta['id'])}", "",
             f"- driver: {meta['driver']} · id: {meta['id']} · store: {meta['store_version'] or '-'}",
             f"- cwd: {redact(meta['cwd'] or '-')} · turns: {meta['turns']}"]
    if meta["parent_id"]:
        lines.append(f"- parent: {meta['parent_id']}")
    for event in (e for e in events if e["session_id"] == meta["id"]):
        indent = "  " * len(event["skill_stack"])
        summary = redact(event["summary"])
        if event["kind"] == "message.user":
            lines += ["", f"{head}# Turn {event['turn']}", "", f"> {summary}", ""]
        elif event["kind"].startswith("tool."):
            mark = " (retry)" if event["retry_of"] else ""
            lines.append(f"{indent}- [{event['seq']}] {event['kind']} `{summary}` → {event['outcome']}{mark}")
        else:
            lines.append(f"{indent}- [{event['seq']}] {event['kind']}: {summary}")
    for child in meta["children"]:
        lines += ["", *_md_lines(child, events, redact, depth + 1)]
    return lines


def session_md(meta: dict[str, Any], events: Sequence[dict[str, Any]], redact: Callable[[str], str]) -> str:
    return "\n".join(_md_lines(meta, events, redact)) + "\n"


def write_outputs(folder: Path, normalized: dict[str, Any], redact: Redactor) -> list[str]:
    """Write the three outputs; every string passes redaction (digests were taken from the raw text)."""
    meta, events = redact.deep(normalized["session"]), redact.deep(normalized["events"])
    files = {
        SESSION_JSON: dumps({"schema": SCHEMA, "session": meta, "tree": tree(meta, events)}),
        STEPS: dumps_lines(events),
        SESSION_MD: session_md(meta, events, redact),
    }
    for name, text in files.items():
        atomic_write(folder / name, text.encode("utf-8"))
    return sorted(files)


def load(out_root: Path, ref: str) -> tuple[Path, dict[str, Any], list[dict[str, Any]]]:
    """A parsed session by key (``out/<key>``) or by a path to its folder or ``session.json``."""
    candidate = Path(ref)
    folder = candidate.parent if candidate.name == SESSION_JSON else candidate
    if not (folder / SESSION_JSON).is_file():
        folder = out_root / ref
    if not (folder / SESSION_JSON).is_file() or not (folder / STEPS).is_file():
        raise MiningError("session.not_parsed", f"No parsed session {ref!r}.", kind="usage",
                          hint="Run `session-mining parse` first; SESSION is the key printed by parse.")
    meta = load_json(folder / SESSION_JSON)["session"]
    return folder, meta, load_lines(folder / STEPS)
