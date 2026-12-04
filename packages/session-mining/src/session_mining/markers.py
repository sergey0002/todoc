"""Marking protocol: boundary markers written by the agent as plain lines of its reply.

``#session-<id>#`` once per session; ``#skill-<name>#`` … ``#/skill-<name>#`` around a skill
(nesting allowed); ``#rules-<path>#`` when a rules file is read or applied. A marker stands on its
own line from the first column; lines inside fenced code blocks, quotes (``>``) and escaped
markers (``\\#…#``) do not count.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

SESSION_ID = r"[0-9a-f]{32}|\d{8}T\d{6}Z-[0-9a-f]{8}"
NAME = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
MARKER = re.compile(rf"^#(?:session-(?P<session>{SESSION_ID})|skill-(?P<open>{NAME})|/skill-(?P<close>{NAME})"
                    rf"|rules-(?P<rules>\S+))#$")
_LOOKS = re.compile(r"^#/?(?:session|skill|rules)-\S*#?$")


@dataclass(frozen=True)
class Marker:
    line: int
    kind: str  # session | skill.open | skill.close | rules
    value: str
    text: str


def scan(text: str) -> tuple[list[Marker], list[dict[str, Any]]]:
    """Markers of ``text`` in order and ``marker.invalid`` diagnostics for malformed ones."""
    markers: list[Marker] = []
    diags: list[dict[str, Any]] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced or line.startswith(">"):
            continue
        candidate = line.rstrip()
        match = MARKER.match(candidate)
        if match is None:
            if _LOOKS.match(candidate):
                diags.append({"code": "marker.invalid", "severity": "error", "line": number,
                              "message": f"Malformed marker {candidate!r}.",
                              "hint": "Use #session-<32 hex>#, #skill-<name>#, #/skill-<name># or #rules-<path>#."})
            continue
        if match.group("session"):
            markers.append(Marker(number, "session", match.group("session"), candidate))
        elif match.group("open"):
            markers.append(Marker(number, "skill.open", match.group("open"), candidate))
        elif match.group("close"):
            markers.append(Marker(number, "skill.close", match.group("close"), candidate))
        else:
            markers.append(Marker(number, "rules", match.group("rules").replace("%20", " "), candidate))
    return markers, diags


def check_sequence(markers: list[Marker]) -> list[dict[str, Any]]:
    """Session marker once, skills balanced and properly nested."""
    diags: list[dict[str, Any]] = []
    stack: list[Marker] = []
    sessions = [m for m in markers if m.kind == "session"]
    if not sessions:
        diags.append({"code": "marker.no_session", "severity": "warning", "line": None,
                      "message": "No #session-<id># marker.", "hint": "Print it in the first reply of the session."})
    for extra in sessions[1:]:
        diags.append({"code": "marker.duplicate_session", "severity": "error", "line": extra.line,
                      "message": "A second session marker.", "hint": "Print the session marker only once."})
    for marker in markers:
        if marker.kind == "skill.open":
            stack.append(marker)
        elif marker.kind == "skill.close":
            if not stack or all(m.value != marker.value for m in stack):
                diags.append({"code": "marker.unbalanced", "severity": "error", "line": marker.line,
                              "message": f"#/skill-{marker.value}# without an opening marker.",
                              "hint": f"Open the skill with #skill-{marker.value}# first."})
            elif stack[-1].value != marker.value:
                diags.append({"code": "marker.nesting", "severity": "error", "line": marker.line,
                              "message": f"#/skill-{marker.value}# closes over #skill-{stack[-1].value}#.",
                              "hint": "Close nested skills first."})
                while stack[-1].value != marker.value:
                    stack.pop()
                stack.pop()
            else:
                stack.pop()
    for left in stack:
        diags.append({"code": "marker.unclosed", "severity": "error", "line": left.line,
                      "message": f"#skill-{left.value}# is never closed.",
                      "hint": f"Print #/skill-{left.value}# after Verification or on interruption."})
    return diags


def validate(text: str) -> list[dict[str, Any]]:
    markers, diags = scan(text)
    return diags + check_sequence(markers)


def new_session_marker(now: datetime | None = None, token: str | None = None) -> str:
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    return f"#session-{stamp}-{token or secrets.token_hex(4)}#"
