"""Dead-end detectors (deterministic, thresholds in ``config.json`` → ``detectors``).

Every finding points at evidence steps; ``wasted_steps`` feed the session total without double
counting. ``token_overrun`` marks expensive steps, not wasted ones: its excess over the threshold
is added separately.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from session_mining.metrics import is_orientation, skill_spans, tool_events
from session_mining.tokens import cost, waste_cost

HINTS = {
    "blind_retry": "Read the error before repeating the call; fix the input or the environment first.",
    "flailing": "Variants of one command without progress: check the command reference once instead of guessing flags.",
    "orientation_loop": "Repeated help/tree calls: give the agent a short map of the commands in the rules or skill.",
    "context_thrash": "The same file read many times: read it once (or the needed range) and keep notes.",
    "abandoned_skill": "Skill started but never finished: shorten the skill or make its exit condition explicit.",
    "token_overrun": "One step far above the session norm: bound the output (limits, ranges, quiet flags).",
    "dead_end": "A long run without a successful change: stop earlier and re-plan or ask the user.",
}


def _severity(tokens: int) -> str:
    return "high" if tokens >= 2000 else "medium" if tokens >= 500 else "low"


def _finding(kind: str, refs: Sequence[int], wasted_steps: Sequence[int], wasted: int,
             evidence: str) -> dict[str, Any]:
    return {"finding_id": f"{kind}-{refs[0]}", "type": kind, "severity": _severity(wasted),
            "step_refs": list(refs), "wasted_steps": list(wasted_steps), "wasted_tokens": wasted,
            "evidence": evidence, "suggestion_hint": HINTS[kind]}


def _percentile(values: Sequence[int], percent: float) -> float:
    ordered = sorted(values)
    rank = percent / 100 * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def _jaccard(a: Sequence[str], b: Sequence[str]) -> float:
    left, right = set(a), set(b)
    return len(left & right) / len(left | right) if left | right else 1.0


def _blind_retry(tools: list[dict[str, Any]], cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    found = []
    for i, event in enumerate(tools):
        if event["outcome"] != "error":
            continue
        for later in tools[i + 1:i + 1 + int(cfg["window"])]:
            if later["retry_of"] == event["seq"]:
                found.append(_finding("blind_retry", [event["seq"], later["seq"]], [later["seq"]], waste_cost(later),
                                      f"`{event['summary']}` failed and was repeated unchanged"))
                break
            if later["state_change"]:
                break
    return found


def _flailing(tools: list[dict[str, Any]], cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    runs: dict[tuple[str, ...], list[dict[str, Any]]] = {}

    def flush(key: tuple[str, ...]) -> None:
        run = runs.pop(key)
        variants = {tuple(sorted(t for t in e["argv"] if t.startswith("-"))) for e in run}
        if len(variants) >= int(cfg["min_variants"]):
            wasted = run[:-1]
            found.append(_finding("flailing", [e["seq"] for e in run], [e["seq"] for e in wasted],
                                  sum(waste_cost(e) for e in wasted),
                                  f"{len(variants)} flag variants of `{' '.join(key)}`"))

    for event in tools:
        if event["state_change"]:
            for key in list(runs):
                flush(key)
            continue
        argv = event["argv"]
        if event["kind"] not in ("tool.cli", "tool.shell") or not argv:
            continue
        key = tuple(argv[:2])
        if key in runs and _jaccard(argv, runs[key][-1]["argv"]) < float(cfg["jaccard"]):
            flush(key)
        runs.setdefault(key, []).append(event)
    for key in list(runs):
        flush(key)
    return found


def _orientation(tools: list[dict[str, Any]], cfg: Mapping[str, Any], patterns: Sequence[str]) -> list[dict[str, Any]]:
    calls = [e for e in tools if is_orientation(e, patterns)]
    limit = int(cfg["max_calls"])
    if len(calls) <= limit:
        return []
    extra = calls[limit:]
    return [_finding("orientation_loop", [e["seq"] for e in calls], [e["seq"] for e in extra],
                     sum(waste_cost(e) for e in extra), f"{len(calls)} help/tree calls, limit {limit}")]


def _context_thrash(tools: list[dict[str, Any]], cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    reads: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in tools:
        for path in event["files"]["read"]:
            reads[path].append(event)
    found = []
    for path, events in sorted(reads.items()):
        if len(events) >= int(cfg["min_reads"]):
            extra = events[1:]
            found.append(_finding("context_thrash", [e["seq"] for e in events], [e["seq"] for e in extra],
                                  sum(waste_cost(e) for e in extra), f"`{path}` read {len(events)} times"))
    return found


def _abandoned(events: Sequence[dict[str, Any]], tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    found = []
    for span in skill_spans(events):
        if not span["explicit"]:
            continue
        inside = [e for e in tools if span["open_seq"] <= e["seq"] <= span["last_seq"]
                  and e["session_id"] == span["session_id"]]
        if span["close_seq"] is not None and any(e["outcome"] == "ok" for e in inside):
            continue
        why = "never closed" if span["close_seq"] is None else "closed without a successful step"
        found.append(_finding("abandoned_skill", [span["open_seq"]], [e["seq"] for e in inside],
                              sum(waste_cost(e) for e in inside), f"skill `{span['name']}` {why}"))
    return found


def _token_overrun(tools: list[dict[str, Any]], cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    if len(tools) < 2:
        return []
    threshold = max(_percentile([cost(e) for e in tools], float(cfg["percentile"])), float(cfg["min_tokens"]))
    return [_finding("token_overrun", [e["seq"]], [], int(cost(e) - threshold),
                     f"{cost(e)} tokens, threshold {int(threshold)}")
            for e in tools if cost(e) > threshold]


def _dead_end(events: Sequence[dict[str, Any]], tools: list[dict[str, Any]],
              cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    run: list[dict[str, Any]] = []
    min_steps = int(cfg["min_steps"])
    # Empty user messages (harness continuations) do not start a new turn.
    effective: dict[int, int] = {}
    turn = 0
    for event in events:
        if event["kind"] == "message.user" and str(event.get("text") or "").strip():
            turn += 1
        effective[event["seq"]] = turn

    def replied(last_seq: int, boundary: int | None) -> bool:
        for event in events:
            if event["seq"] <= last_seq or (boundary is not None and event["seq"] >= boundary):
                continue
            if event["kind"] == "message.user" and str(event.get("text") or "").strip():
                return False
            if event["kind"] == "message.assistant" and str(event.get("text") or "").strip():
                return True
        return False

    def close(boundary: int | None) -> None:
        # A dead end leads nowhere: the run ends without a change and the agent never answered.
        if len(run) >= min_steps and not replied(run[-1]["seq"], boundary):
            found.append(_finding("dead_end", [run[0]["seq"], run[-1]["seq"]], [e["seq"] for e in run],
                                  sum(waste_cost(e) for e in run), f"{len(run)} steps without a successful change"))
        run.clear()

    for event in tools:
        if run and effective[event["seq"]] != effective[run[-1]["seq"]]:
            close(event["seq"])
        if event["state_change"]:
            run.clear()
        else:
            run.append(event)
    close(None)
    return found


def detect(events: Sequence[dict[str, Any]], config: Mapping[str, Any]) -> list[dict[str, Any]]:
    cfg = config["detectors"]
    found: list[dict[str, Any]] = []
    for session in dict.fromkeys(e["session_id"] for e in events):
        own = [e for e in events if e["session_id"] == session]
        tools = tool_events(own)
        found += _blind_retry(tools, cfg["blind_retry"])
        found += _flailing(tools, cfg["flailing"])
        found += _orientation(tools, cfg["orientation_loop"], config["orientation_patterns"])
        found += _context_thrash(tools, cfg["context_thrash"])
        found += _abandoned(own, tools)
        found += _token_overrun(tools, cfg["token_overrun"])
        found += _dead_end(own, tools, cfg["dead_end"])
    return sorted(found, key=lambda f: (f["step_refs"][0], f["type"]))


def wasted_total(events: Sequence[dict[str, Any]], findings: Sequence[dict[str, Any]]) -> int:
    by_seq = {e["seq"]: e for e in events}
    steps = {seq for f in findings for seq in f["wasted_steps"]}
    excess = sum(f["wasted_tokens"] for f in findings if f["type"] == "token_overrun"
                 and f["step_refs"][0] not in steps)
    return int(sum(waste_cost(by_seq[s]) for s in steps) + excess)
