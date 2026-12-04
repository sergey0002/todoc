---
name: flow-collector
description: "Turn a verified successful segment of a session into a child skill draft and refresh the index. Use when a solved task should be reusable next time, after analyze-session or on the user's request."
---
# Collect a flow into a child skill

## When to Use

- A session solved a task that will recur, and the user agrees to keep it as a skill.
- `session-mining segments <key>` shows a segment with verdict `success`.

## Procedure

1. `session-mining segments <key>` → pick one segment with `verdict: success`.
2. Decide (your judgement, not the CLI's): a `name` (lowercase, hyphens), a one-sentence
   `description` ending with «Use when …», and the section — or let the CLI try `--section auto`.
3. Preview: `session-mining skill draft <key> --segment <n> --name <name> --description "<…>"
   [--section <path>]`. On `skill.section_ambiguous` choose one of `details.candidates`.
4. Show the preview (`content`) to the user; edit wording only after the draft is written.
5. With the user's consent: repeat the command with `--apply --if-hash <plan_hash>`.
6. `session-mining check` — 0 diagnostics.

## Verification

- `skills/<section>/<name>/SKILL.md` exists with its evidence file; `index.md` lists the skill.
- `session-mining check` reports no diagnostics.

## Pitfalls

- Only successful segments are accepted (`segment.not_successful`); fix the verdict, not the rule.
- A taken name is refused (`skill.exists`): drafts never overwrite skills.
- New skills start as `mode: recommend`, `trust: provisional`; promote them only after reuse.
