"""Compact feed for an analysing model: priority selection under a token budget."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from session_mining.metrics import skill_spans, tool_events
from session_mining.tokens import cost, estimate

SCHEMA = "session-mining/feed@1"
ITEM_OVERHEAD = 12  # keys and punctuation of one item, in tokens


def _reasons(events: Sequence[dict[str, Any]], findings: Sequence[dict[str, Any]]) -> dict[int, tuple[int, str]]:
    """``seq → (priority, why)``; lower priority is taken first."""
    reasons: dict[int, tuple[int, str]] = {}

    def offer(seq: int, priority: int, why: str) -> None:
        if seq not in reasons or priority < reasons[seq][0]:
            reasons[seq] = (priority, why)

    for event in events:
        if event["kind"].startswith("marker."):
            offer(event["seq"], 0, "marker")
        elif event["kind"] == "message.user":
            offer(event["seq"], 0, "user")
        elif event["kind"].startswith("tool.") and event["outcome"] == "error":
            offer(event["seq"], 1, "error")
        elif event["retry_of"]:
            offer(event["seq"], 1, "retry")
    for finding in findings:
        for seq in finding["step_refs"]:
            offer(seq, 2, f"finding:{finding['type']}")
    tools = tool_events(events)
    for span in skill_spans(events):
        inside = [e for e in tools if span["open_seq"] <= e["seq"] <= span["last_seq"]
                  and e["session_id"] == span["session_id"]]
        if inside:
            offer(inside[0]["seq"], 3, "skill-boundary")
            offer(inside[-1]["seq"], 3, "skill-boundary")
    for event in events:
        offer(event["seq"], 4 if event["kind"].startswith("tool.") else 5, "rest")
    return reasons


def build(meta: Mapping[str, Any], events: Sequence[dict[str, Any]], findings: Sequence[dict[str, Any]],
          metrics: Mapping[str, Any], *, budget: int, summary_chars: int,
          redact: Callable[[str], str]) -> dict[str, Any]:
    by_seq = {e["seq"]: e for e in events}
    brief = [{"type": f["type"], "step_refs": f["step_refs"], "wasted_tokens": f["wasted_tokens"],
              "severity": f["severity"]} for f in findings]
    used = estimate(str(brief)) + estimate(str(dict(metrics))) + 50
    chosen: list[dict[str, Any]] = []
    omitted = {"count": 0, "tokens": 0}
    reasons = _reasons(events, findings)
    for seq, (_, why) in sorted(reasons.items(), key=lambda kv: (kv[1][0], kv[0])):
        event = by_seq[seq]
        summary = redact(event["summary"])[:summary_chars]
        item_cost = estimate(summary) + ITEM_OVERHEAD
        if used + item_cost > budget:
            omitted["count"] += 1
            omitted["tokens"] += cost(event)
            continue
        used += item_cost
        chosen.append({"step_ref": seq, "kind": event["kind"], "outcome": event["outcome"], "summary": summary,
                       "why_included": why, "tokens": cost(event)})
    return {"schema": SCHEMA, "session": {"id": meta["id"], "driver": meta["driver"], "title": redact(meta["title"])},
            "budget_tokens": budget, "used_tokens": used, "items": sorted(chosen, key=lambda i: i["step_ref"]),
            "omitted": omitted, "findings": brief, "metrics": dict(metrics)}
