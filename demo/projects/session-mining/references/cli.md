---
id: doc:session-mining-ref-cli
title: "Справочник CLI session-mining"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI session-mining

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 13.

## `session-mining check`

Workspace check: skills (strict), index freshness, protocol, ignored out/.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-check`.

## `session-mining drivers`

Drivers: availability, store version and number of sessions.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-drivers`.

## `session-mining feed`

Compact feed for an analysing model → out/<session>/feed.json.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--budget` | integer range 500–200000 |  | — | Token budget (config feed.budget_tokens). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-feed`.

## `session-mining find`

Sessions where NEEDLE occurs (title, text, tool input and output), newest first.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `needle` | text | да | — | — |
| `--driver` | text |  | kilo | — |
| `--cwd` | text |  | — | Only sessions started in this directory. |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-find`.

## `session-mining findings`

Dead-end findings → out/<session>/findings.json.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-findings`.

## `session-mining index`

Rebuild (or check) the derived index.md of the workspace skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--check` | boolean |  | — | Only compare index.md with the skills. |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-index`.

## `session-mining init`

Create the workspace (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `target` | text |  | — | — |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | plan_hash of the preview (required with --apply). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-init`.

## `session-mining marker new-session`

Print a fresh session marker line.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-marker-new-session`.

## `session-mining marker validate`

Check marker grammar, pairing and nesting of an assistant transcript.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `file` | file |  | — | — |
| `--stdin` | boolean |  | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-marker-validate`.

## `session-mining parse`

Normalize one session into out/<session>/: session.json, steps.jsonl, session.md.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--driver` | text |  | — | Harness driver, with --session. |
| `--file` | file |  | — | — |
| `--stdin` | boolean |  | — | — |
| `--format` | choice: auto\|kilo-export\|jsonl\|md |  | auto | — |
| `--cwd` | text |  | — | Working directory for transcripts that do not store it. |
| `--with-children` | boolean |  | — | Nest sub-agent sessions (driver kilo). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-parse`.

## `session-mining segments`

Candidate segments with verdict success | failure | unknown.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-segments`.

## `session-mining skill draft`

Draft skills/<section>/<name>/SKILL.md from a successful segment (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--segment` | integer | да | — | — |
| `--name` | text | да | — | — |
| `--description` | text | да | — | — |
| `--section` | text |  | auto | Folder under skills/ or auto. |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-skill-draft`.

## `session-mining stats`

Metrics by level: session, turns, skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-stats`.
