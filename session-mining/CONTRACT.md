# session-mining workspace — contract

This folder belongs to **session-mining**, a self-contained system that reads AI agent sessions,
finds dead ends (wasted calls and tokens) and turns successful work into reusable child skills.
It works without any other tool; skill mechanics come from the `skill-manager` package.

## Layout

| Path | What |
|---|---|
| `CONTRACT.md` | this file |
| `config.json` | driver paths, detector thresholds, feed budget, redaction patterns |
| `index.md` | derived table of contents of `skills/` — never edit by hand (`session-mining index`) |
| `skills/_system/` | system skills: `context-mining` (protocol), `analyze-session`, `flow-collector` |
| `skills/<section>/<name>/` | child skills drafted from sessions |
| `out/<session>/` | parse results — raw session data, ignored by git |

## Marking

Agents follow [the marking protocol](skills/_system/context-mining/references/marking-protocol.md):
`#session-<id>#` once, `#skill-<name>#` … `#/skill-<name>#` around skills, `#rules-<path>#` for
rules files.

## Commands

All commands print a JSON envelope `{ok, command, result, diagnostics}`; `--text` prints a
readable form. Writing commands preview first and write only with `--apply --if-hash <plan_hash>`.

| Command | Purpose |
|---|---|
| `session-mining drivers` | which session stores are readable |
| `session-mining find TEXT [--driver kilo] [--cwd DIR]` | sessions mentioning TEXT, newest first |
| `session-mining parse --driver kilo --session ID [--with-children]` | normalize a session into `out/<key>/` |
| `session-mining parse --file PATH [--format kilo-export\|jsonl\|md]` / `--stdin` | same for a saved transcript |
| `session-mining stats KEY` | metrics: session, turns, skills |
| `session-mining findings KEY` | dead-end findings → `findings.json` |
| `session-mining feed KEY [--budget N]` | compact, redacted feed → `feed.json` |
| `session-mining segments KEY` | segments with verdict success/failure/unknown |
| `session-mining skill draft KEY --segment N --name N --description D [--section S]` | child skill draft |
| `session-mining index [--check]` / `session-mining check` | rebuild index / verify the workspace |
| `session-mining marker new-session` / `marker validate FILE` | protocol helpers |

The workspace is found by `--workspace DIR`, `$SESSION_MINING_HOME` or `./session-mining`.

## Two ways to run an analysis

- **Manual / batch:** run the commands in a shell; nothing enters an agent context.
- **In a session:** follow the skill `analyze-session`: the CLI counts, a sub-agent with an
  isolated context judges from `feed.json`, the main session receives only a compact verdict.

## Child skills

An agent reads `index.md` (names and one-line descriptions only), picks a skill by its
description and loads just that `SKILL.md` (`skill-manager read --vault skills <name>` or the file
itself); `skill-manager router --vault skills --parent <section>` lists one branch at a time.
Drafts start as `mode: recommend`, `trust: provisional` in their `metadata`.

## Kilo Code store

Sessions live in SQLite `kilo.db`: `kilo db path` prints its location (Linux/macOS
`~/.local/share/kilo/kilo.db`, Windows `%USERPROFILE%\.local\share\kilo\kilo.db`, from WSL
`/mnt/c/Users/<name>/.local/share/kilo/kilo.db`). Put it into `config.json` → `drivers.kilo.db`
or `$KILO_DB` when it is not the default. The store is opened read-only in place
(`file:...?mode=ro` + `PRAGMA query_only`), falling back to a temporary copy only when read-only
opening is not possible; the original is never written. A saved `kilo export <id>` works with
`parse --file`.

## Without and with a knowledge base

| Capability | This workspace alone |
|---|---|
| Verification | `session-mining check`: skill format (strict), fresh index, protocol present |
| Evidence | `references/evidence.md` of each skill: session id and step numbers |
| Findings | `out/<session>/findings.json` |
| Coverage search | `index.md` and `skill-manager tree --vault skills --query …` |

A knowledge base may consume the same artefacts through its own command line; session-mining does
not call any other tool.

## Privacy

`out/` stays local. `feed.json`, `session.md` and evidence files pass secret redaction (keys,
tokens, passwords, e-mails, home directories, plus `config.json` → `redact.patterns`). Check a
feed before sharing it.
