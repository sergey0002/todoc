# Changelog

All notable changes of `session-mining` are recorded here. Versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased] — 0.1.0.dev0

### Changed

- Kilo driver opens the store read-only in place (`file:...?mode=ro` + `PRAGMA query_only`)
  instead of copying it to a temporary folder on every call; it falls back to the temporary
  copy only when read-only opening is not possible (a WAL store without a readable `-shm`).
  The harness store is still never written.

### Added

- Workspace: `init` (preview first, `--apply --if-hash`), `CONTRACT.md`, `config.json`,
  `.gitignore` with `out/`, system skills `context-mining` (marking protocol, event model,
  dead-end heuristics), `analyze-session`, `flow-collector`; derived `index.md` via
  skill-manager; `index [--check]`, `check`.
- Drivers: `kilo` (SQLite `kilo.db`, copied before reading; schema check
  `driver.store_unknown`; sub-agent sessions with `--with-children`), `file` (`kilo export`
  JSON, JSON Lines, Markdown) and `stdin`; `drivers`, `find`.
- `parse`: normalized events (`steps.jsonl`), session tree (`session.json`) and `session.md`,
  all redacted; exit codes of Kilo `bash` calls are read from the tool metadata.
- Analysis: `stats` (session, turns, skills), `findings` with seven detectors (`blind_retry`,
  `flailing`, `orientation_loop`, `context_thrash`, `abandoned_skill`, `token_overrun`,
  `dead_end`) and `wasted_tokens` without double counting, `feed` under a token budget.
- Skills: `segments` with verdicts and `skill draft` (preview first) — a child skill with
  Procedure, Verification, Pitfalls and an evidence file, placed with `suggest_sections`.
- Markers: `marker new-session`, `marker validate`.
