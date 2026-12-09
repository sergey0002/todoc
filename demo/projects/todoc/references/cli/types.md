---
id: doc:todoc-ref-cli-types
title: "Справочник CLI todoc: types"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: types

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 6. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc types create`

**Назначение:** Создать дескриптор нового типа документа, записи, папки или связи.

Создать дескриптор нового типа (строго snake_case, preview по умолчанию).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--kind` | choice: dir_type\|doc_type\|entity_type\|relation_type | да | — | — |
| `--id` | text | да | — | 1–2 слова в snake_case (<= 40 символов). |
| `--description` | text |  | — | Краткое описание типа. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-plan-hash` | text |  | — | — |

Запись: `cli_command:todoc-types-create`.

## `todoc types guide`

**Назначение:** Сгенерировать справочник по типам датасета.

Generated type reference (stdout or --out).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--format` | choice: markdown\|json |  | markdown | — |
| `--out` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-types-guide`.

## `todoc types list`

**Назначение:** Перечислить зарегистрированные типы с видом и описанием.

List registered types with their kind and descriptor summary.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--kind` | choice: dir_type\|doc_type\|entity_type\|relation_type |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 1–1000 |  | 100 | — |
| `--cursor` | text |  | — | — |
| `--view` | text |  | flat | — |

Запись: `cli_command:todoc-types-list`.

## `todoc types metadata`

**Назначение:** Предпросмотреть подключение общей схемы метаданных документов.

Preview adoption of the common document metadata schema.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-types-metadata`.

## `todoc types prompt`

**Назначение:** Получить стартовую инструкцию типа для операции чтения, создания, правки или удаления.

Starter prompt of a type for one CRUD operation (read/create/edit/delete).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `type_id` | text | да | — | — |
| `--kind` | choice: doc_type\|entity_type |  | — | — |
| `--op` | choice: read\|create\|edit\|delete |  | create | — |

Запись: `cli_command:todoc-types-prompt`.

## `todoc types show`

**Назначение:** Прочитать дескриптор одного типа.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `type_id` | text | да | — | — |
| `--kind` | choice: dir_type\|doc_type\|entity_type\|relation_type |  | — | — |

Запись: `cli_command:todoc-types-show`.
