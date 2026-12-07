---
id: doc:todoc-ref-cli-change
title: "Справочник CLI todoc: change"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-06
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: change

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 8. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc change apply`

Bundle-транзакция: без --apply показывает план, с --apply пишет всё или ничего.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text … |  | — | PATH=sha256:… — отказ, если файл ушёл. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-change-apply`.

## `todoc change archive`

Показывает план архивации и применяет его по --apply.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |
| `--tag` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-change-archive`.

## `todoc change list`

List active and archived changes, with filters applied before pagination.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--status` | text … |  | — | — |
| `--view` | text |  | flat | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-change-list`.

## `todoc change open`

Открывает изменение и снимает базовую линию.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--title` | text | да | — | — |
| `--blocked-by` | text … |  | — | — |
| `--artifact` | text … |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-change-open`.

## `todoc change revert`

Откат применения к базовой линии изменения. Без --apply — только план.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |

Запись: `cli_command:todoc-change-revert`.

## `todoc change show`

Запись изменения и её дельты.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-show`.

## `todoc change validate`

Применимость дельт к живому состоянию: цель, якорь, base_hash, структура после.

- эффект `preview`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-validate`.

## `todoc change verify`

Completeness / correctness / coherence — детерминированно, без модели.

- эффект `preview`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-verify`.
