---
id: doc:architecture-data-model
title: Модель данных todoc
doc_type: architecture_doc
lang: ru
created: 2026-11-26
updated: 2026-12-07
tags: [architecture, architecture-doc, данных, модель]
---

# Модель данных `todoc`

## Контекст и границы

Модель описывает логические сущности, которые движок строит из файлов DATA_ROOT при сканировании
и публикует в индекс: папки, документы, записи, отношения и диагностики. Хранение и поколения
индекса — в [09. Хранилище](../state/09-storage-and-index.md), типы — в
[04. Конфигурация и типы](../state/04-config-and-types.md).

## Сущности

| Сущность | Ключ | Источник | Комментарий |
|---|---|---|---|
| Folder | `folder:<rel_path>` | обход папок | `dir_type`, `rule_source`, родитель |
| Document | `document_id` из front matter `id` либо `doc:<rel_path>` | файлы .md/.csv/.json | `doc_type`, `format`, `hash`, `size`, `title`, `status` |
| Record | `record_id` | JSON с полем `record_id` | `entity_type`, `data`, `hash` |
| Relation | `type_id` + `source_id` + `target_id` | поле `relations` записи | тип обязан существовать, цель обязана быть найдена |
| Diagnostic | `diag_*` | валидация | `code`, `severity`, `location`, `evidence`, `suggested_fixes` |

## Идентичность

- `document_id` — адрес документа для `docs read --id`. Задаётся front matter `id:`.
- `record_id` — идентификатор сущности, например `document:constitution`.
- Это разные пространства имён: документ может описывать запись, не совпадая с ней по ID.

## Связи

- [Архитектура](system-architecture.md) — слои и поток данных.
- [Справка: сущности, отношения и запросы](../../core/harness/skill/references/entities-relations-and-queries.md).