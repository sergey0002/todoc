# Event model

`session-mining parse` turns any transcript into a flat list of events (`steps.jsonl`) and a tree
(`session.json`: session → turns → skills → steps; sub-agent sessions nested under `children`).

| Field | Meaning |
|---|---|
| `seq` | order number, unique across the session and its sub-agents |
| `ts` | harness timestamp (ms) or `null` |
| `kind` | see below |
| `level` | `session` (session marker), `turn` (user message), `action` (everything else) |
| `session_id`, `parent_session` | session and its parent (sub-agents) |
| `turn` | question–answer number; 0 before the first user message |
| `skill_stack` | open skills, outermost first (markers, or skill loads when no markers) |
| `rules_ctx` | last `#rules-…#` path |
| `tool`, `command`, `argv` | tool name; shell command and argv of its meaningful segment |
| `exit_code`, `duration_ms`, `outcome` | `outcome`: `ok`, `error` or `unknown` (no signal) |
| `tokens` | `{in, out, counter, estimate}`; `counter`: `harness` or `chars4` (estimate) |
| `step_tokens` | share of the model step (context in + reply out) that issued this tool call; harness counts only |
| `bytes`, `stdout_digest` | size and short hash of the tool output |
| `files` | `{read, written}`, relative to the session cwd |
| `retry_of` | seq of the failed identical call this one repeats |
| `script_of` | seq of the step that created the script this step runs |
| `state_change`, `verify` | successful change of files/state; successful verification command |
| `marker`, `text`, `text_digest`, `summary` | marker line; message text; short one-line summary |

Kinds: `marker.session`, `marker.skill.open`, `marker.skill.close`, `marker.rules`,
`message.user`, `message.assistant`, `tool.cli` (known CLI, list in `config.json` `cli_commands`),
`tool.shell`, `tool.script.temp` (heredoc or inline script), `tool.file.read`, `tool.file.write`,
`tool.file.edit`, `tool.network`, `tool.other`, `patch` (files changed in a step, from the harness),
`compaction`, `subtask`.

Rules: `outcome` comes from the tool status and the exit code (a Kilo `bash` call keeps status
`completed` on a non-zero exit; the exit code wins). `state_change` needs a write/edit tool, a
harness patch, or a command matching `mutating_patterns` as whole words (`git merge` does not match
`git merge-base`); `verify` needs a command matching `verify_patterns`. Nothing is guessed: no signal means `unknown`.
