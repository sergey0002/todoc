---
id: doc:todoc-ref-cli-relations
title: "Справочник CLI todoc: relations"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: relations

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 3. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc relations graph`

**Назначение:** Просмотреть типизированные связи и упоминания вокруг сущности.

Browse directed typed relations and source mentions.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--from` | text | да | — | — |
| `--entity-type` | text |  | — | — |
| `--type` | text |  | — | Deprecated: use --entity-type. (DEPRECATED) |
| `--depth` | integer range 0–100 |  | 1 | — |
| `--limit` | integer range 1–1000 |  | 100 | — |
| `--cursor` | text |  | — | — |
| `--view` | text |  | graph | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |

Запись: `cli_command:todoc-relations-graph`.

## `todoc relations search`

**Назначение:** Найти всё, что связано с набором документов или записей: связи, упоминания, `related`, `covers`.

Набор документов или записей и всё, что с ними связано (связи, упоминания, related, covers).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--from` | text |  | — | Набор по doc_id, пути или record_id; несколько через \|. |
| `--doc-type` | text … |  | — | Набор: тип документа; через \|. |
| `--entity-type` | text … |  | — | Набор: тип записи; вместе с --doc-type — объединение. |
| `--status` | text … |  | — | Набор: статус документа или записи; через \|. |
| `--tag-in` | text … |  | — | Набор: хотя бы один тег; через \|. |
| `--within` | text |  | — | Набор: только из этих папок; через \|. |
| `--query` | text |  | — | Набор: все слова есть в заголовке, пути или тегах. |
| `--relation-type` | text … |  | — | Типы связей (mention, related, covers и типы датасета); через \|. Не указано — все. |
| `--related-type` | text … |  | — | Тип связанной сущности (тип документа или записи); через \|. Не указано — все. |
| `--detail` | choice: minimal\|brief\|full |  | brief | — |
| `--depth` | integer range 0–100 |  | 1 | — |
| `--view` | choice: graph\|tree |  | graph | — |
| `--limit` | integer range 1–200 |  | 20 | Вершин набора на страницу. |
| `--cursor` | text |  | — | — |
| `--scope` | choice: active\|archive\|all |  | — | Архив: active (по умолчанию), archive, all. |

Запись: `cli_command:todoc-relations-search`.

## `todoc relations tree`

**Назначение:** Обойти связи страницами с контекстом предков.

Return a page of relation traversal with ancestor context.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--from` | text | да | — | — |
| `--entity-type` | text |  | — | — |
| `--type` | text |  | — | Deprecated: use --entity-type. (DEPRECATED) |
| `--depth` | integer range 0–100 |  | 1 | — |
| `--limit` | integer range 1–1000 |  | 100 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-relations-tree`.
