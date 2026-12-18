<!-- derived: skill-manager render_index — не править руками -->
# Skills

## _system

- `analyze-session` — Analyze one agent session without loading it into your context: CLI counts, a sub-agent judges, you get a compact verdict. Use when asked to review a session, find where an agent got stuck or wasted tokens. (_system/analyze-session)
- `context-mining` — Marking protocol, event model and dead-end heuristics of session-mining. Use when you must print session or skill markers, or need the meaning of an event field or a detector. (_system/context-mining)
- `flow-collector` — Turn a verified successful segment of a session into a child skill draft and refresh the index. Use when a solved task should be reusable next time, after analyze-session or on the user's request. (_system/flow-collector)

## git

- `sync-branch-with-master` — Merges master into the local branch, resolves conflicts and updates local files from master. Use when the user asks to merge master and refresh the local branch. (git/sync-branch-with-master)
