---
id: doc:todoc-ref-cli-history
title: "Справочник CLI todoc: history"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: history

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 3. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc history adopt`

**Назначение:** Взять текущее состояние файлов базовой линией журнала истории (миграция старого датасета).

Миграция: снимок текущего состояния как базовая линия журнала.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-history-adopt`.

## `todoc history export`

**Назначение:** Выгрузить резервную копию журнала и снимков истории в новую папку.

Preview a backup manifest and export it into a new directory.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--to` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-history-export`.

## `todoc history gc`

**Назначение:** Уплотнить историю: удалить события и снимки по плану очистки.

Удаляет события и снимки согласно плану очистки.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--keep-objects` | integer range 0– |  | — | — |
| `--purge-before` | text |  | — | — |
| `--dry-run`, `--preview` | boolean |  | — | Preview without modifying history. |
| `--apply` | boolean |  | — | Apply history cleanup. |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-history-gc`.
