# session-mining

Read AI agent sessions, find where the agent wasted calls and tokens, and turn successful work
into reusable child skills. Counting is done by code; judgement is left to an analysing agent
that receives a compact, redacted feed instead of the whole transcript.

## Principles

- **Self-contained.** A workspace folder plus this package; no knowledge base or other tool is
  required. Skill mechanics (format, index, placement) come from `skill-manager`.
- **Never guess.** Outcomes come from tool status and exit codes; a missing signal is `unknown`.
- **Read-only on harness stores.** A store is opened read-only in place (`file:...?mode=ro` + `PRAGMA query_only`); if that fails (a WAL store without a readable `-shm`), the store is copied to a temporary folder before it is opened.
- **Preview first.** Writing commands print a plan with `plan_hash` and write only with
  `--apply --if-hash <plan_hash>`.
- **Private by default.** `out/` is ignored by git; everything written there passes redaction.

## Install

```bash
pip install -e path/to/skill-manager -e path/to/session-mining
session-mining init session-mining            # preview
session-mining init session-mining --apply --if-hash <plan_hash>
```

## Typical run

```bash
session-mining drivers                                   # which stores are readable
session-mining find "bug-windows-path-separator-test-failure" --driver kilo              # sessions mentioning a text
session-mining parse --driver kilo --session ses_…       # → out/<key>/ (key printed)
session-mining stats <key>                               # metrics: session, turns, skills
session-mining findings <key>                            # dead ends → findings.json
session-mining feed <key>                                # ≤ 8000 tokens → feed.json
session-mining segments <key>                            # success | failure | unknown
session-mining skill draft <key> --segment 1 --name fix-failing-test \
  --description "Fixes a failing test. Use when pytest reports a failure." --section python
```

Saved transcripts: `parse --file PATH [--format kilo-export|jsonl|md] [--cwd DIR]` or `--stdin`.
The workspace is `--workspace DIR`, else `$SESSION_MINING_HOME`, else `./session-mining`. Every
command prints `{ok, command, result, diagnostics}`; `--text` prints a readable form.

## Command line

| Command | Purpose |
|---|---|
| `init [TARGET] [--apply --if-hash H]` | create a workspace |
| `index [--check]` | rebuild or check the derived `index.md` |
| `check` | skills (strict), index freshness, protocol present, `out/` ignored |
| `drivers` | drivers with availability, store version and session count |
| `find TEXT [--driver kilo] [--cwd DIR] [--limit N]` | sessions mentioning TEXT, newest first |
| `parse (--driver D --session ID [--with-children] \| --file P \| --stdin) [--format F] [--cwd DIR]` | normalize one session |
| `stats KEY` / `findings KEY` / `feed KEY [--budget N]` | metrics, dead ends, compact feed |
| `segments KEY` | candidate segments with verdicts |
| `skill draft KEY --segment N --name N --description D [--section S\|auto] [--apply --if-hash H]` | child skill draft |
| `marker new-session` / `marker validate (FILE \| --stdin)` | marking protocol helpers |

## Drivers

| Driver | Source | Notes |
|---|---|---|
| `kilo` | Kilo Code SQLite store `kilo.db` | `config.json` `drivers.kilo.db`, else `$KILO_DB`, else `$XDG_DATA_HOME/kilo/kilo.db` (default `~/.local/share/kilo/kilo.db`; Windows `%USERPROFILE%\.local\share\kilo\kilo.db`). Tables `session`, `message`, `part`; an unknown layout is `driver.store_unknown`. Checked with Kilo 7.8.40. |
| `file` | `kilo export <id>` JSON, JSON Lines, Markdown | format detected or `--format` |
| `stdin` | the same formats on standard input | |

JSON Lines: one object per line `{"role": "user"|"assistant"|"tool", "content"}`; tool lines add
`tool`, `input` (object or command string), `output`, `status` (`ok`/`error`), `exit_code`.
Markdown: sections `## user`, `## assistant`, `## tool: <name> (exit N)`; in a tool body a first
line `$ …` is the command of a shell tool or the path of a file tool.

## Outputs (`out/<key>/`)

| File | Schema | Content |
|---|---|---|
| `session.json` | `session-mining/session@1` | session meta and tree: turns → skills → steps; sub-agents in `children` |
| `steps.jsonl` | events | one event per line (fields in `skills/_system/context-mining/references/event-model.md` of a workspace) |
| `session.md` | — | readable outline |
| `findings.json` | `session-mining/findings@1` | findings and `wasted_tokens` |
| `feed.json` | `session-mining/feed@1` | prioritized steps under the budget, findings, metrics |

JSON Schemas ship in `session_mining/data/schema/`.

## Detectors

`blind_retry`, `flailing`, `orientation_loop`, `context_thrash`, `abandoned_skill`,
`token_overrun`, `dead_end`; thresholds in `config.json` → `detectors`. `flailing` compares
distinct option-flag sets, so reading different files with the same flags is not flailing;
`dead_end` works inside one user turn (empty user messages are continuations) and is cleared by a
successful state change or a final assistant reply. `mutating_patterns` and `verify_patterns`
match whole words. A wasted step costs its own tokens plus its share of the model step that
issued it (`step_tokens`, harness counts only); the session total counts every step once.

## Marking protocol

Agents print `#session-<id>#` once, `#skill-<name>#` … `#/skill-<name>#` around skills and
`#rules-<path>#` for rules files, each on its own line outside code blocks. Without markers the
parser falls back to skill loads (`skill` tool, `SKILL.md` reads) and question–answer turns.

## Codes

Exit codes: 0 ok, 1 operation, 2 usage, 3 validation (or diagnostics with errors), 4 access,
5 conflict.

| Code | Exit | Meaning |
|---|---|---|
| `config.invalid` | 3 | `config.json` is not a JSON object, or a redaction pattern is empty or invalid |
| `workspace.missing` | 2 | no workspace at the resolved path |
| `workspace.exists` | 5 | `init` target exists and is not empty |
| `workspace.protocol_missing` | diag | the marking protocol file is missing (`check`) |
| `workspace.out_not_ignored` | diag (warning) | `.gitignore` of the workspace does not ignore `out/` |
| `skills.index_stale` | diag | `index.md` differs from the skills (`index --check`); other `skills.*` codes come from skill-manager |
| `usage.if_hash_required` | 2 | `--apply` without `--if-hash` |
| `usage.source` | 2 | `parse` / `marker validate` need exactly one source |
| `plan.hash_mismatch` | 5 | the plan changed since the preview |
| `driver.unknown` | 2 | unknown driver name |
| `driver.unavailable` | 4 | the harness store does not exist |
| `driver.store_unknown` | 3 | the store lacks expected tables or columns |
| `driver.find_unsupported` | 2 | the driver has no store to search |
| `session.not_found` | 2 | no such session in the store |
| `session.not_parsed` | 2 | analysis of a session that was not parsed |
| `parse.format_unknown` | 3 | transcript format not recognised |
| `parse.invalid_line` | 3 | a JSON Lines line is not JSON |
| `parse.invalid_json` | 3 | a `kilo export` file is not JSON |
| `parse.unreadable` | 4 | the transcript file cannot be read |
| `segment.not_found` | 2 | no segment with that number |
| `segment.not_successful` | 3 | only `success` segments become skills |
| `skill.invalid_name` | 2 | name is not lowercase-with-hyphens |
| `skill.invalid_description` | 2 | empty or too long description |
| `skill.exists` | 5 | a skill with that name exists |
| `skill.section_ambiguous` | 3 | `--section auto` found no or tied candidates (`details.candidates`) |
| `skill.section_invalid` | 2 | empty, `..` or `_system` section |
| `marker.invalid` | diag | malformed marker line |
| `marker.no_session` | diag (warning) | no session marker |
| `marker.duplicate_session` | diag | a second session marker |
| `marker.unbalanced` | diag | a closing marker without an opening one |
| `marker.nesting` | diag | a closing marker over an open nested skill |
| `marker.unclosed` | diag | a skill never closed |

## Development

See [AGENTS.md](AGENTS.md): local gates (pytest, 100 % branch coverage, `mypy --strict`), golden
files and `tools/check_isolated.py`.

## License

MIT, see [LICENSE](LICENSE).
