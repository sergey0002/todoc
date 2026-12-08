---
id: doc:projects/todoc/code/application/related-search.md
title: "Модуль todoc.application.related_search"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-related-search.json#/facts@sha256:9aa10fa622b4dbd5b636daf39b9410e2cb9db898a99eee90abc1c9211d8b2f67"]
---

# Модуль `todoc.application.related_search`

## Ответственность

Единый граф всего связанного для `todoc relations search`: типизированные связи, упоминания, wikilinks и `covers`.

Файл `src/todoc/application/related_search.py` (строк кода: 233), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Graph` (класс)
- `resolve_wikilink` — ``[[target|label#anchor]]`` → ``(node id, [])`` or ``(None, candidates)`` (§4.2, step 3).
- `build_graph` — Nodes and deduplicated edges of a whole index snapshot (§4.2, steps 1–3).
- `Traversal` (класс)
- `traverse` — Breadth-first walk from ``seeds`` over edges in both directions (§4.2, step 4).
- `build_tree` — Spanning tree of one seed from the discovery order of ``traverse``.
- `project_node` — ``minimal`` → id + path; ``brief`` → + kind, type, title, status; ``full`` → + tags and file facts.
- `tree_outline` — Indented text of ``--view tree`` for ``--output table|markdown``.

Импортирует модули todoc: [`todoc.application.project_scope`](../../code/application/project-scope.md).

## Инварианты

- Чистые функции над строками индекса.
- Все концы связей приводятся к одному каноническому id узла; рёбра дедуплицируются.
- Обход в ширину в обе стороны от затравок.

## Подводные камни

- Неоднозначный wikilink возвращает кандидатов вместо узла.

## Связи

- Запись: [`code_module:todoc-application-related-search`](../../records/code_modules/application-related-search.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_related_search.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
