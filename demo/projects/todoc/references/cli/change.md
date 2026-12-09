---
id: doc:todoc-ref-cli-change
title: "Справочник CLI todoc: change"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: change

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 8. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc change apply`

**Назначение:** Применить дельты изменения ко всем целям одной транзакцией «всё или ничего» после проверки плана.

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

**Назначение:** Убрать завершённое изменение в архив `changes/archive/`, сохранив его записи и дельты.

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

**Назначение:** Найти активные и архивные изменения по статусу и другим фильтрам.

List active and archived changes, with filters applied before pagination.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--status` | text … |  | — | — |
| `--view` | text |  | flat | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-change-list`.

## `todoc change open`

**Назначение:** Начать изменение: завести запись `change` и снять базовую линию затрагиваемых файлов.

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

**Назначение:** Вернуть цели изменения к его базовой линии, если применение оказалось ошибкой.

Откат применения к базовой линии изменения. Без --apply — только план.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |

Запись: `cli_command:todoc-change-revert`.

## `todoc change show`

**Назначение:** Прочитать запись изменения вместе с его дельтами.

Запись изменения и её дельты.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-show`.

## `todoc change validate`

**Назначение:** Проверить до применения, что дельты ложатся на живое состояние: цель, якорь, базовый хэш, структура результата.

Применимость дельт к живому состоянию: цель, якорь, base_hash, структура после.

- эффект `preview`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-validate`.

## `todoc change verify`

**Назначение:** Детерминированно сверить изменение на полноту, корректность и согласованность перед закрытием.

Completeness / correctness / coherence — детерминированно, без модели.

- эффект `preview`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `change_id` | text | да | — | — |

Запись: `cli_command:todoc-change-verify`.
