---
id: glossary:object-ref
title: "Ссылка на объект"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, object-ref]
---

# Ссылка на объект

Запись термина: [[term:todoc-object-ref]].

Устойчивая ссылка вида `{kind, id}` — например, `{"kind": "record", "id": "capability:todoc-formats"}`. Её пишут в поле `relations` записи вместо пути к файлу; индекс разворачивает её в связь `source_id → target_id`.

Где в коде: `Relation` в `src/todoc/domain/models.py` (`code:todoc-domain-models::Relation`).

Другие названия: `ObjectRef`, `target`.

## Связи

- [Конституция §15](../../todoc/constitution/constitution.md)
- [08. Записи и связи](../../todoc/state/08-records-and-relations.md)
