---
name: context-mining
description: "Marking protocol, event model and dead-end heuristics of session-mining. Use when you must print session or skill markers, or need the meaning of an event field or a detector."
---
# Context mining: protocol and models

## When to Use

- At the start of every session in a project that points here from its rules: follow the marking
  protocol.
- When reading `steps.jsonl`, `findings.json` or `feed.json` and a field or detector is unclear.

## Procedure

1. Follow [references/marking-protocol.md](references/marking-protocol.md) for the whole session.
2. Field meanings: [references/event-model.md](references/event-model.md).
3. Detector rules and thresholds: [references/dead-end-heuristics.md](references/dead-end-heuristics.md).

## Verification

- `session-mining marker validate <reply file>` reports no errors.

## Pitfalls

- Markers inside code blocks or quotes do not count.
- Do not invent markers for individual actions: outcomes come from tool results.
