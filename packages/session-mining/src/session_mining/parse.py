"""Normalizer: a raw session becomes a flat, ordered list of events (see ``references/event-model.md``).

Counting and structure only — no guessing: a missing signal becomes ``unknown``.
"""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Mapping, Sequence
from typing import Any

from session_mining import markers as mk
from session_mining import tokens as tk
from session_mining.drivers.base import SHELL_TOOLS, RawSession
from session_mining.jsonio import digest

READ_TOOLS = frozenset({"read", "read_file", "view", "cat"})
WRITE_TOOLS = frozenset({"write", "write_to_file", "create_file"})
EDIT_TOOLS = frozenset({"edit", "multiedit", "apply_diff", "str_replace", "str_replace_editor", "replace_in_file",
                        "apply_patch"})
NETWORK_TOOLS = frozenset({"webfetch", "websearch", "fetch", "web_search", "web_fetch"})
SCRIPT_EXT = (".py", ".sh", ".js", ".mjs", ".ts", ".ps1", ".rb")
_PATH_KEYS = ("filePath", "file_path", "path", "target_file", "file")
_SEGMENTS = re.compile(r"\s*(?:&&|\|\||;)\s*")
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_HEREDOC_FILE = re.compile(r"(?:cat|tee)\s+(?:-a\s+)?>?\s*['\"]?(?P<path>[^\s'\"<>|&;]+)['\"]?\s*<<|"
                           r"cat\s+<<-?\s*['\"]?\w+['\"]?\s*>\s*(?P<path2>[^\s'\"<>|&;]+)|"
                           r"Set-Content\s+(?:-Path\s+)?['\"]?(?P<path3>[^\s'\"]+)")
_INLINE_SCRIPT = re.compile(r"\b(?:python3?|node|ruby|perl|bash|sh)\s+(?:-\s*<<|-c\s|-e\s)")
_REDIRECT_NOISE = re.compile(r"\d?>&\d|&>\s*/dev/null|\d?>\s*/dev/null")
_REDIRECT = re.compile(r"(?:^|[^0-9&>=\-])>>?\s*[^\s&|>]")


def session_key(session_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", session_id)[:80] or "session"


def _rel(path: str, cwd: str | None) -> str:
    if cwd and path.startswith(cwd.rstrip("/") + "/"):
        return path[len(cwd.rstrip("/")) + 1:]
    return path


def _split(command: str) -> list[str]:
    try:
        return shlex.split(command, comments=False, posix=True)
    except ValueError:
        return command.split()


def main_argv(command: str) -> list[str]:
    """argv of the meaningful segment: skips ``cd …`` prefixes and ``VAR=value`` / ``env`` wrappers."""
    first_line = command.strip().splitlines()[0] if command.strip() else ""
    segments = [s for s in _SEGMENTS.split(first_line) if s.strip()]
    segment = next((s for s in segments if not s.lstrip().startswith(("cd ", "export ", "source ", ". "))),
                   segments[-1] if segments else "")
    argv = _split(segment)
    while argv and (argv[0] == "env" or _ASSIGN.match(argv[0])):
        argv = argv[1:]
    return argv


def matches_words(argv: Sequence[str], patterns: Sequence[str]) -> bool:
    """A pattern of whole words (``"git diff"``) occurs as consecutive argv items."""
    for pattern in patterns:
        words = pattern.split()
        if words and any(list(argv[i:i + len(words)]) == words for i in range(len(argv) - len(words) + 1)):
            return True
    return False


def matches_any(command: str, patterns: list[str]) -> bool:
    """Whole-word (phrase) patterns: ``git merge`` matches ``git merge x``, not ``git merge-base``."""
    lowered = command.lower()
    return any(
        re.search(rf"(?<![a-z0-9_-]){re.escape(p.strip().lower())}(?![a-z0-9_-])", lowered)
        for p in patterns if p.strip()
    )


def is_mutating(command: str, patterns: list[str]) -> bool:
    cleaned = _REDIRECT_NOISE.sub(" ", command)
    others = [p for p in patterns if p != ">"]
    return (">" in patterns and _REDIRECT.search(cleaned) is not None) or matches_any(cleaned, others)


def _signature(tool: str, tool_input: Mapping[str, Any]) -> str:
    payload = {k: v for k, v in tool_input.items() if k != "description"}
    return tool + ":" + json.dumps(payload, sort_keys=True, ensure_ascii=False)


def _short(text: str, size: int = 200) -> str:
    line = " ".join(text.split())
    return line if len(line) <= size else line[: size - 1] + "…"


class _Builder:
    def __init__(self, config: Mapping[str, Any]) -> None:
        self.config = config
        self.events: list[dict[str, Any]] = []
        self.seq = 0

    # ------------------------------------------------------------------ session
    def session(self, raw: RawSession, parent: str | None) -> dict[str, Any]:
        sid = str(raw["id"])
        cwd = raw.get("cwd")
        explicit = any(
            m.kind != "session"
            for msg in raw["messages"] if msg["role"] == "assistant"
            for part in msg["parts"] if part["type"] == "text"
            for m in mk.scan(part["text"])[0])
        state: dict[str, Any] = {"sid": sid, "parent": parent, "cwd": cwd, "turn": 0, "stack": [],
                                 "rules": None, "scripts": {}, "tools": [], "explicit": explicit}
        for message in raw["messages"]:
            if message["role"] == "user":
                self._user(state, message)
            else:
                self._assistant(state, message)
        children = [self.session(child, sid) for child in raw.get("children", [])]
        return {"id": sid, "key": session_key(sid), "driver": raw.get("driver"), "title": raw.get("title", ""),
                "cwd": cwd, "parent_id": raw.get("parent_id"), "store_version": raw.get("store_version"),
                "started_at": raw.get("started_at"), "updated_at": raw.get("updated_at"),
                "turns": state["turn"], "children": children}

    # ------------------------------------------------------------------ events
    def _event(self, state: dict[str, Any], kind: str, *, level: str = "action", ts: int | None = None,
               **fields: Any) -> dict[str, Any]:
        self.seq += 1
        event: dict[str, Any] = {
            "seq": self.seq, "ts": ts, "kind": kind, "level": level, "session_id": state["sid"],
            "parent_session": state["parent"], "turn": state["turn"], "skill_stack": [n for n, _ in state["stack"]],
            "rules_ctx": state["rules"], "tool": None, "argv": None, "command": None, "cwd": state["cwd"],
            "exit_code": None, "duration_ms": None, "tokens": tk.estimated("", ""), "bytes": {"out": 0, "err": 0},
            "stdout_digest": None, "files": {"read": [], "written": []}, "outcome": "unknown", "retry_of": None,
            "script_of": None, "marker": None, "text": None, "text_digest": None, "summary": "",
            "state_change": False, "verify": False, "step_tokens": 0,
        }
        event.update(fields)
        self.events.append(event)
        return event

    def _user(self, state: dict[str, Any], message: Mapping[str, Any]) -> None:
        state["turn"] += 1
        state["stack"] = [entry for entry in state["stack"] if entry[1]]  # implicit skills end with the turn
        text = "\n".join(p["text"] for p in message["parts"] if p["type"] == "text")
        self._event(state, "message.user", level="turn", ts=message.get("ts"), text=text, text_digest=digest(text),
                    tokens=tk.estimated(text, ""), summary=_short(text), outcome="ok")

    def _assistant(self, state: dict[str, Any], message: Mapping[str, Any]) -> None:
        texts = [p["text"] for p in message["parts"] if p["type"] == "text"]
        text = "\n".join(texts)
        raw_tokens = message.get("tokens")
        tokens = tk.harness(raw_tokens["in"], raw_tokens["out"]) if raw_tokens else tk.estimated("", text)
        self._event(state, "message.assistant", ts=message.get("ts"), text=text, text_digest=digest(text),
                    tokens=tokens, summary=_short(text), outcome="ok")
        for chunk in texts:
            for marker in mk.scan(chunk)[0]:
                self._marker(state, marker, message.get("ts"))
        tools: list[dict[str, Any]] = []
        for part in message["parts"]:
            kind = part["type"]
            if kind == "tool":
                tools.append(self._tool(state, part, message.get("ts")))
            elif kind == "compaction":
                self._event(state, "compaction", ts=message.get("ts"), summary="context compaction")
            elif kind == "subtask":
                self._event(state, "subtask", ts=message.get("ts"), summary=_short(part.get("description", "")))
            elif kind == "patch":
                files = sorted({_rel(f, state["cwd"]) for f in part["files"]})
                # The harness saw files change during this step: credit the last successful shell call.
                shell = [e for e in tools if e["kind"] in ("tool.cli", "tool.shell") and e["outcome"] == "ok"]
                if files and shell:
                    shell[-1]["state_change"] = True
                    shell[-1]["files"]["written"] = files
                self._event(state, "patch", ts=message.get("ts"), files={"read": [], "written": files},
                            outcome="ok", state_change=bool(files), summary=_short("patch: " + ", ".join(files)))
        if raw_tokens and tools:
            # The whole model step (context in + reply out) was spent to issue these calls.
            share = (int(raw_tokens["in"]) + int(raw_tokens["out"])) // len(tools)
            for event in tools:
                event["step_tokens"] = share

    def _marker(self, state: dict[str, Any], marker: mk.Marker, ts: int | None) -> None:
        if marker.kind == "session":
            self._event(state, "marker.session", level="session", ts=ts, marker=marker.text, summary=marker.text)
        elif marker.kind == "skill.open":
            state["stack"].append((marker.value, True))
            self._event(state, "marker.skill.open", ts=ts, marker=marker.text, summary=marker.text)
        elif marker.kind == "skill.close":
            self._event(state, "marker.skill.close", ts=ts, marker=marker.text, summary=marker.text)
            names = [n for n, _ in state["stack"]]
            if marker.value in names:
                del state["stack"][len(names) - 1 - names[::-1].index(marker.value):]
        else:
            state["rules"] = marker.value
            self._event(state, "marker.rules", ts=ts, marker=marker.text, summary=marker.text)

    def _implicit_skill(self, state: dict[str, Any], name: str) -> None:
        if name and not state["explicit"] and name not in [n for n, _ in state["stack"]]:
            state["stack"].append((name, False))

    def _tool(self, state: dict[str, Any], part: Mapping[str, Any], ts: int | None) -> dict[str, Any]:
        tool = str(part["tool"])
        raw_input = part.get("input")
        tool_input: dict[str, Any] = dict(raw_input) if isinstance(raw_input, Mapping) else {}
        output = str(part.get("output", ""))
        command = tool_input.get("command") if isinstance(tool_input.get("command"), str) else None
        path_value = next((tool_input[k] for k in _PATH_KEYS if isinstance(tool_input.get(k), str)), None)
        path = _rel(path_value, state["cwd"]) if path_value else None
        exit_code = part.get("exit_code")
        status = part.get("status")
        outcome = "error" if status == "error" else (
            ("ok" if exit_code == 0 else "error") if exit_code is not None else ("ok" if status == "ok" else "unknown"))
        fields: dict[str, Any] = {"tool": tool, "exit_code": exit_code, "duration_ms": part.get("duration_ms"),
                                  "outcome": outcome, "tokens": tk.estimated(output, json.dumps(tool_input)),
                                  "bytes": {"out": len(output.encode("utf-8")), "err": 0},
                                  "stdout_digest": digest(output) if output else None}
        files: dict[str, list[str]] = {"read": [], "written": []}
        script_path: str | None = None
        if command is not None or tool in SHELL_TOOLS:
            command = command or ""
            argv = main_argv(command)
            heredoc = _HEREDOC_FILE.search(command)
            if heredoc or _INLINE_SCRIPT.search(command):
                kind = "tool.script.temp"
                if heredoc:
                    script_path = next(g for g in heredoc.groups() if g)
            elif argv and argv[0].rsplit("/", 1)[-1] in self.config["cli_commands"]:
                kind = "tool.cli"
            else:
                kind = "tool.shell"
            tokens_all = set(_split(command))
            script_of = next((seq for p, seq in state["scripts"].items() if p in tokens_all), None)
            fields.update(argv=argv, command=command, script_of=script_of, summary=_short(f"$ {command}"),
                          state_change=outcome == "ok" and kind != "tool.script.temp"
                          and is_mutating(command, self.config["mutating_patterns"]),
                          verify=outcome == "ok" and matches_words(argv, self.config["verify_patterns"])
                          and not matches_words(argv, self.config["orientation_patterns"]))
        elif tool in READ_TOOLS:
            kind = "tool.file.read"
            files["read"] = [path] if path else []
            fields["summary"] = _short(f"read {path or ''}")
        elif tool in WRITE_TOOLS or tool in EDIT_TOOLS:
            kind = "tool.file.write" if tool in WRITE_TOOLS else "tool.file.edit"
            files["written"] = [path] if path else []
            fields.update(summary=_short(f"{tool} {path or ''}"), state_change=outcome == "ok")
            if path and tool in WRITE_TOOLS and path.endswith(SCRIPT_EXT):
                script_path = path
        elif tool in NETWORK_TOOLS:
            kind = "tool.network"
            fields["summary"] = _short(f"{tool} {tool_input.get('url', '')}")
        else:
            kind = "tool.other"
            fields["summary"] = _short(f"{tool} {json.dumps(tool_input, ensure_ascii=False, sort_keys=True)}")
        if tool == "skill":
            self._implicit_skill(state, str(tool_input.get("name", "")))
        elif kind == "tool.file.read" and path and path.endswith("SKILL.md") and "/" in path:
            self._implicit_skill(state, path.rsplit("/", 2)[-2])
        signature = _signature(tool, tool_input)
        recent = [e for e in state["tools"][-3:] if e["signature"] == signature and e["outcome"] == "error"]
        fields["retry_of"] = recent[-1]["seq"] if recent else None
        event = self._event(state, kind, ts=ts, files=files, **fields)
        state["tools"].append({"seq": event["seq"], "signature": signature, "outcome": outcome})
        if script_path:
            state["scripts"][script_path] = event["seq"]
        return event


def normalize(raw: RawSession, config: Mapping[str, Any]) -> dict[str, Any]:
    """``{"session": meta (children nested), "events": [...]}`` — events of child sessions follow the parent."""
    builder = _Builder(config)
    meta = builder.session(raw, None)
    return {"session": meta, "events": builder.events}
