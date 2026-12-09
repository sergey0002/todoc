---
id: doc:todoc-ref-cli-trace
title: "Справочник CLI todoc: trace"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: trace

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 3. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc trace clear`

**Назначение:** Удалить операционный журнал вызовов и его ротации по схеме предпросмотр → применение.

Review-first removal of operational log and rotated backups.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--global` | boolean |  | — | Clear global.jsonl instead of dataset trace. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-plan-hash` | text |  | — | — |

Запись: `cli_command:todoc-trace-clear`.

## `todoc trace stats`

**Назначение:** Посчитать статистику вызовов CLI: ошибки, обрезки, длительность, сессии.

Aggregate operational trace statistics (errors, truncation, duration, sessions).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--global` | boolean |  | — | Aggregate global.jsonl instead of dataset trace. |
| `--level` | text |  | — | Minimum severity filter (error\|warning\|notice\|all). |
| `--command` | text … |  | — | Filter by command name (repeatable or '\|'). |
| `--session` | text … |  | — | Filter by session_id (repeatable or '\|'). |
| `--since` | text |  | — | Lower ISO-8601 date/time bound. |
| `--until` | text |  | — | Upper ISO-8601 date/time bound. |
| `--top` | integer range 1–100 |  | 10 | — |

Запись: `cli_command:todoc-trace-stats`.

## `todoc trace tail`

**Назначение:** Посмотреть последние записи операционного журнала вызовов CLI.

Bounded newest-first tail of operational CLI trace entries.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--global` | boolean |  | — | Read global.jsonl instead of dataset trace. |
| `--level` | text |  | — | Minimum severity filter (error\|warning\|notice\|all). |
| `--command` | text … |  | — | Filter by command name (repeatable or '\|'). |
| `--session` | text … |  | — | Filter by session_id (repeatable or '\|'). |
| `--since` | text |  | — | Lower ISO-8601 date/time bound. |
| `--until` | text |  | — | Upper ISO-8601 date/time bound. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--fields-help` | boolean |  | — | — |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |
| `--view` | text |  | flat | — |

Запись: `cli_command:todoc-trace-tail`.
