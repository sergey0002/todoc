---
id: doc:todoc-ref-cli-queues
title: "Справочник CLI todoc: queues"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-06
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: queues

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 15. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc queues create`

Создать очередь из черновика (payload: record_id, title, goal, tree, …).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-create`.

## `todoc queues edit`

Изменить очередь структурированными операциями payload.ops (одна ревизия).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-edit`.

## `todoc queues history`

События очереди: переходы (semantic) и прочие записи её файла (sync, move).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--step` | text |  | — | Only events of this step (node id). |
| `--limit` | integer range |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-queues-history`.

## `todoc queues list`

Очереди датасета: статус, ревизия, прогресс (без попыток и квитанций).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--status` | text |  | — | Queue status: open\|in_progress\|paused\|done\|cancelled. |
| `--actor` | text |  | — | Actor id that created the queue or ran an attempt. |
| `--within` | text |  | — | Folder relative to DATA_ROOT. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-queues-list`.

## `todoc queues next`

Готовые к старту этапы в порядке дерева; пустой ответ объясняет причину.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--limit` | integer range |  | 20 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-queues-next`.

## `todoc queues read`

Сводка очереди: статус, прогресс, условия завершения, привязки (без попыток и квитанций).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--fields` | text |  | — | Extra: tree, on_error, based_on, conforms_to, incidents, receipts, steps. |
| `--exclude-fields` | text |  | — | — |
| `--budget` | integer range |  | — | Max newest items of incidents/receipts/steps. |

Запись: `cli_command:todoc-queues-read`.

## `todoc queues status`

Без --set — только чтение статуса; с --set — превью/применение смены статуса очереди.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--set` | choice |  | — | Change the queue status (needs --input-file). |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-status`.

## `todoc queues steps decide`

Решение по инциденту этапа: route | retry | stop (payload: incident_id, decision, reason).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--id` | text | да | — | — |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-steps-decide`.

## `todoc queues steps list`

Этапы очереди: статус, активация, готовность, actor последней попытки.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--status` | text |  | — | Effective step status. |
| `--actor` | text |  | — | Actor id of the last attempt. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-queues-steps-list`.

## `todoc queues steps read`

Этап: определение, вычисленный статус, блокеры, последняя попытка, инциденты.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--id` | text | да | — | — |
| `--fields` | text |  | — | Add 'attempts' for the full attempt history of this step. |
| `--exclude-fields` | text |  | — | — |
| `--budget` | integer range |  | — | Max newest attempts. |

Запись: `cli_command:todoc-queues-steps-read`.

## `todoc queues steps report`

Отчёт факта по попытке, начатой до паузы/отмены (payload: attempt_id, observed_at, result|error).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--id` | text | да | — | — |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-steps-report`.

## `todoc queues steps retry`

Повторить failed/cancelled этап (payload: expected_status, reason, effect_resolution).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--id` | text | да | — | — |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-steps-retry`.

## `todoc queues steps status`

Без --set — чтение этапа; с --set — старт, ожидание, завершение, ошибка или отмена этапа.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--queue` | text | да | — | — |
| `--id` | text | да | — | — |
| `--set` | choice |  | — | Change the step status (needs --input-file). |
| `--input-file` | text |  | — | JSON request: request_id, actor, expected_revision, payload. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-steps-status`.

## `todoc queues types install`

Установить пакет типа work_queue (только отсутствующий; изменённый — конфликт).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-queues-types-install`.

## `todoc queues validate`

Проверить одну очередь: структура, инварианты, привязки (exit 3 при ошибках).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |

Запись: `cli_command:todoc-queues-validate`.
