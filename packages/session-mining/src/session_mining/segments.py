"""Candidate segments of a session with a verdict ``success | failure | unknown``.

Segments are top-level explicit skill spans when the session has skill markers, otherwise the
question–answer turns. ``success`` = a verification step succeeded after the last successful state
change; ``failure`` = the segment ends with a failed step or its skill was never closed.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from session_mining.metrics import tool_events
from session_mining.tokens import cost


def _verdict(events: Sequence[dict[str, Any]], closed: bool) -> str:
    if not closed:
        return "failure"
    tools = tool_events(events)
    changes = [e for e in events if e["state_change"]]
    if changes and any(e["verify"] and e["seq"] > changes[-1]["seq"] for e in tools):
        return "success"
    if tools and tools[-1]["outcome"] == "error":
        return "failure"
    return "unknown"


def _goal(events: Sequence[dict[str, Any]], turn: int) -> str:
    return next((e["summary"] for e in events if e["kind"] == "message.user" and e["turn"] == turn), "")


def find_segments(meta: dict[str, Any], events: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    own = [e for e in events if e["session_id"] == meta["id"]]
    spans: list[tuple[str, str | None, list[dict[str, Any]], bool]] = []
    stack_depth = 0
    current: list[dict[str, Any]] | None = None
    name: str | None = None
    for event in own:
        if event["kind"] == "marker.skill.open":
            stack_depth += 1
            if stack_depth == 1:
                current, name = [], event["skill_stack"][-1]
        if current is not None:
            current.append(event)
        if event["kind"] == "marker.skill.close" and stack_depth:
            stack_depth -= 1
            if stack_depth == 0 and current is not None:
                spans.append(("skill", name, current, True))
                current = None
    if current is not None:
        spans.append(("skill", name, current, False))
    if not spans:
        for turn in sorted({e["turn"] for e in own if e["turn"] > 0}):
            spans.append(("turn", None, [e for e in own if e["turn"] == turn], True))
    result = []
    for index, (kind, skill, evs, closed) in enumerate(spans, 1):
        tools = tool_events(evs)
        result.append({
            "index": index, "kind": kind, "name": skill, "turn": evs[0]["turn"], "start_seq": evs[0]["seq"],
            "end_seq": evs[-1]["seq"], "closed": closed, "verdict": _verdict(evs, closed),
            "tool_calls": len(tools), "failed": sum(1 for e in tools if e["outcome"] == "error"),
            "state_changes": sum(1 for e in tools if e["state_change"]),
            "verify_steps": sum(1 for e in tools if e["verify"]), "tokens": sum(cost(e) for e in evs),
            "goal": _goal(own, evs[0]["turn"]),
        })
    return result
