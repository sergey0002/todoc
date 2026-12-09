---
id: doc:todoc-ref-cli-records
title: "Справочник CLI todoc: records"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: records

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 8. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc records aggregate`

**Назначение:** Посчитать сумму числового поля записей по группам с единицами и источниками.

Sum a numeric field with units and source records for each group.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--metric` | text | да | — | — |
| `--group-by` | text |  | — | — |
| `--entity-type` | text |  | — | Entity type to aggregate. |
| `--type` | text |  | — | Deprecated: use --entity-type. (DEPRECATED) |
| `--scope` | choice: active\|archive\|all |  | active | Archive visibility scope. |
| `--view` | text |  | flat | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-records-aggregate`.

## `todoc records create`

**Назначение:** Создать новую типизированную JSON-запись без риска перезаписи.

Create-only new JSON record (preview default).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--entity-type` | text |  | — | Entity type of the new record. |
| `--type` | text |  | — | Deprecated: use --entity-type. (DEPRECATED) |
| `--input-file` | text | да | — | — |
| `--path` | text |  | — | Explicit .json path relative to DATA_ROOT (e.g. a plan folder); default — the type's path_template. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-records-create`.

## `todoc records edit`

**Назначение:** Внести структурированную правку в запись по схеме предпросмотр → `--apply`.

Preview or apply a structured patch to a typed record.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--patch-file` | text | да | — | — |
| `--if-hash` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-records-edit`.

## `todoc records list`

**Назначение:** Перечислить записи по типу и фильтрам.

List records with optional filters.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--entity-type` | text |  | — | — |
| `--type` | text |  | — | Deprecated: use --entity-type. (DEPRECATED) |
| `--scope` | choice: active\|archive\|all |  | active | Archive visibility scope. |
| `--since` | text |  | — | — |
| `--until` | text |  | — | — |
| `--relation` | text |  | — | — |
| `--within` | text |  | — | Only records under these folders, separated by \|. |
| `--limit` | integer range 1–1000 |  | 200 | — |
| `--attribute` | <text text> … |  | — | — |
| `--filter-file` | file |  | — | — |
| `--tag-in` | text … |  | — | Match at least one tag, separated by \|. |
| `--tag-all` | text … |  | — | Match every tag, separated by \|. |
| `--view` | text |  | flat | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--cursor` | text |  | — | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-records-list`.

## `todoc records query`

**Назначение:** Выполнить сохранённый запрос по записям с дополнительными условиями.

Run a saved QuerySpec and optional metadata conditions.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--query-file` | text |  | — | — |
| `--scope` | choice: active\|archive\|all |  | — | Archive visibility scope (overrides QuerySpec scope; default: active). |
| `--as-of` | text |  | — | Только записи, бывшие правдой на этот момент. |
| `--within` | text |  | — | Only records under these folders, separated by \|. |
| `--attribute` | <text text> … |  | — | — |
| `--filter-file` | file |  | — | — |
| `--tag-in` | text … |  | — | Match at least one tag, separated by \|. |
| `--tag-all` | text … |  | — | Match every tag, separated by \|. |
| `--view` | text |  | flat | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--cursor` | text |  | — | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-records-query`.

## `todoc records read`

**Назначение:** Прочитать одну запись и ссылки на её источники.

Read one record and its source references.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--view` | text |  | — | — |
| `--record-view` | text |  | — | — |

Запись: `cli_command:todoc-records-read`.

## `todoc records status`

**Назначение:** Прочитать или сменить поле `status` записи.

Чтение/смена статуса JSON-записи: меняется ТОЛЬКО поле `status`.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--set` | text |  | — | Новое значение статуса (без --set — чтение). |
| `--basis` | text |  | — | Основание смены статуса: фраза пользователя или ссылка на решение (поле status_basis). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-records-status`.

## `todoc records undo-relation`

**Назначение:** Точечно откатить одно ребро связи по ревизиям журнала.

Точечный откат ребра из ревизий журнала (preview по умолчанию).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--pointer` | text | да | — | Путь ребра: /relations/N |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonic CAS precondition hash (plan). |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--expected-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-records-undo-relation`.
