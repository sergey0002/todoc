"""Session metrics by level: whole session, question–answer turns and skills."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from session_mining.parse import matches_words
from session_mining.tokens import cost


def tool_events(events: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [e for e in events if e["kind"].startswith("tool.")]


def is_orientation(event: Mapping[str, Any], patterns: Sequence[str]) -> bool:
    return matches_words(event.get("argv") or [], patterns)


def skill_spans(events: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Skill spans per session: explicit (markers) and implicit (skill loads without markers)."""
    spans: list[dict[str, Any]] = []
    open_spans: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for event in events:
        key_session = event["session_id"]
        if event["kind"] == "marker.skill.open":
            name = event["skill_stack"][-1]
            span = {"name": name, "session_id": key_session, "explicit": True, "open_seq": event["seq"],
                    "close_seq": None, "last_seq": event["seq"]}
            spans.append(span)
            open_spans.setdefault((key_session, name), []).append(span)
        elif event["kind"] == "marker.skill.close":
            name = event["marker"][len("#/skill-"):-1]
            stack = open_spans.get((key_session, name))
            if stack:
                span = stack.pop()
                span["close_seq"] = span["last_seq"] = event["seq"]
    implicit: dict[tuple[str, str], dict[str, Any]] = {}
    explicit_names = {(s["session_id"], s["name"]) for s in spans}
    for event in events:
        for name in event["skill_stack"]:
            key = (event["session_id"], name)
            if key in explicit_names:
                for span in spans:
                    if (span["session_id"], span["name"]) == key and span["close_seq"] is None:
                        span["last_seq"] = max(span["last_seq"], event["seq"])
                continue
            if key not in implicit:
                implicit[key] = {"name": name, "session_id": event["session_id"], "explicit": False,
                                 "open_seq": event["seq"], "close_seq": None, "last_seq": event["seq"]}
                spans.append(implicit[key])
            implicit[key]["last_seq"] = event["seq"]
    return sorted(spans, key=lambda s: (s["open_seq"], s["name"]))


def marker_compliance(events: Sequence[dict[str, Any]]) -> float:
    spans = skill_spans(events)
    used = {s["name"] for s in spans}
    marked = {s["name"] for s in spans if s["explicit"] and s["close_seq"] is not None}
    session = any(e["kind"] == "marker.session" for e in events)
    return round((int(session) + len(marked & used)) / (1 + len(used)), 2)


def compute(events: Sequence[dict[str, Any]], config: Mapping[str, Any],
            wasted_tokens: int | None = None) -> dict[str, Any]:
    tools = tool_events(events)
    reads = Counter(f for e in tools for f in e["files"]["read"])
    spans = skill_spans(events)
    first = next((i for i, e in enumerate(tools, 1) if e["state_change"]), None)
    result: dict[str, Any] = {
        "steps": sum(1 for e in events if e["level"] == "action"),
        "tool_calls": len(tools),
        "tokens_in": sum(int(e["tokens"]["in"]) for e in events),
        "tokens_out": sum(int(e["tokens"]["out"]) for e in events),
        "tokens_estimate": any(e["tokens"]["estimate"] and e["kind"] == "message.assistant" for e in events),
        "failed_steps": sum(1 for e in tools if e["outcome"] == "error"),
        "retry_rate": round(sum(1 for e in tools if e["retry_of"]) / len(tools), 3) if tools else 0.0,
        "orientation_calls": sum(1 for e in tools if is_orientation(e, config["orientation_patterns"])),
        "repeat_reads": sum(n - 1 for n in reads.values()),
        "abandoned_skills": sum(1 for s in spans if s["explicit"] and s["close_seq"] is None),
        "steps_to_first_success": first,
        "marker_compliance": marker_compliance(events),
        "tool_tokens": sum(cost(e) for e in tools),
    }
    if wasted_tokens is not None:
        result["wasted_tokens"] = wasted_tokens
    return result


def by_level(events: Sequence[dict[str, Any]], config: Mapping[str, Any],
             wasted_tokens: int | None = None) -> dict[str, Any]:
    turns = sorted({e["turn"] for e in events})
    skills = sorted({name for e in events for name in e["skill_stack"]})
    return {
        "session": compute(events, config, wasted_tokens),
        "turns": [{"turn": t, **compute([e for e in events if e["turn"] == t], config)} for t in turns],
        "skills": [{"skill": s, **compute([e for e in events if s in e["skill_stack"]], config)} for s in skills],
    }
