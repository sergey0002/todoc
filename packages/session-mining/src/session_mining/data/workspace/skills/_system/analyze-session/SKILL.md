---
name: analyze-session
description: "Analyze one agent session without loading it into your context: CLI counts, a sub-agent judges, you get a compact verdict. Use when asked to review a session, find where an agent got stuck or wasted tokens."
---
# Analyze a session

## When to Use

- The user asks to review a past session, a bug's history or why an agent was slow.
- After a long session, to record what to simplify in rules, skills or CLI help.

## Procedure

Stage 1 — counting, in the shell (no transcript in your context):

1. Find the session: `session-mining find "<bug id, path or phrase>" --driver kilo`.
2. `session-mining parse --driver kilo --session <id>` (add `--with-children` for sub-agents;
   for a saved transcript use `--file <path>`). Note the printed `session` key.
3. `session-mining stats <key>`, `session-mining findings <key>`, `session-mining feed <key>`.

Stage 2 — judgement in a sub-agent with an isolated context. Give it only this brief:

- input: `out/<key>/feed.json`; it may read single steps from `out/<key>/steps.jsonl` by
  `step_ref`, nothing else;
- task: for each finding say the root cause and the path that worked; name repeated patterns;
  group the session goal in one line;
- limits: about 4000 tokens of reading, claims only with step references, write `unknown`
  instead of guessing;
- output: JSON `{goal, verdict: success|failure|partial, root_causes: [{finding, cause, steps}],
  patterns: [], suggestions: [{target: rule|skill|cli-help|doc, change}], evidence: [step refs]}`.

Stage 3 — compact result in the main session:

1. Keep only the sub-agent's JSON; do not paste the feed or the transcript.
2. Report to the user: goal, verdict, top findings with `wasted_tokens`, suggested changes.
3. A successful segment worth reusing → skill `flow-collector`.

## Verification

- `out/<key>/findings.json` and `feed.json` exist; `feed.json` `used_tokens` ≤ `budget_tokens`.
- Every root cause in the verdict cites step numbers that exist in `steps.jsonl`.

## Pitfalls

- Reading `session.json` or the raw store in the main context defeats the purpose: use the feed.
- Detector findings are signals, not verdicts: the sub-agent may reject one with evidence.
- Session data may contain secrets: share only redacted files (`feed.json`, `session.md`).
