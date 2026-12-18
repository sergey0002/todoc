---
id: doc:projects/todoc/code/application/related-search.md
title: "Модуль todoc.application.related_search"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-17
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-related-search.json#/facts@sha256:a68d595550877c6e7d7a55d2378325524911350417e81d9ddf480354cc5d1c01"]
---

# Модуль `todoc.application.related_search`

## Ответственность

Единый граф всего связанного для `todoc relations search`: типизированные связи, упоминания, wikilinks, `covers` и `derived_from`; JSON-зеркала документов сливаются с md по `source_path`.

Файл `src/todoc/application/related_search.py` (строк кода: 233), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Graph` (класс)
- `resolve_wikilink` — ``[[target|label#anchor]]`` → ``(node id, [])`` or ``(None, candidates)`` (§4.2, step 3).
- `build_graph` — Nodes and deduplicated edges of a whole index snapshot (§4.2, steps 1–3).
- `Traversal` (класс)
- `traverse` — Breadth-first walk from ``seeds`` over edges in both directions (§4.2, step 4).
- `build_tree` — Spanning tree of one seed from the discovery order of ``traverse``.
- `project_node` — ``minimal`` → id + path; ``brief`` → + kind, type, title, status; ``full`` → + tags and file facts; `disabled_by` добавляет `disabled: true` только выключенной вершине.
- `tree_outline` — Indented text of ``--view tree`` for ``--output table|markdown``.

Импортирует модули todoc: [`todoc.application.project_scope`](../../code/application/project-scope.md).

## Инварианты

- Чистые функции над строками индекса.
- Все концы связей приводятся к одному каноническому id узла; рёбра дедуплицируются.
- Обход в ширину в обе стороны от затравок.
- Зеркало `records/documents/*.json` с `entity_type: document` и существующим `data.source_path` не образует отдельную вершину: его `record_id` и путь ведут на `doc:<путь>` md-документа.
- `derived_from` — ребро владелец → источник; якорь `path#section:…@sha256:…`/`path#/pointer@sha256:…` или объект `{path: …}` разрешается по алиасам графа, неразрешимый попадает в `unresolved`.

## Подводные камни

- Неоднозначный wikilink возвращает кандидатов вместо узла.
- `project_node` не фильтрует: выключенные вершины графа остаются, `disabled_nodes` в CLI — аддитивная пометка.

## Связи

- Запись: [`code_module:todoc-application-related-search`](../../records/code_modules/application-related-search.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_related_search.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
