---
id: doc:projects/todoc/code/application/tree-projection.md
title: "Модуль todoc.application.tree_projection"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-tree-projection.json#/facts@sha256:abbd65f25f895d56a23096a2b03d3b9b99442c1132236c8026ec5cf4a7e5fe01"]
---

# Модуль `todoc.application.tree_projection`

## Ответственность

Типизированная проекция дерева со сжатием для `todoc tree`: поддеревья, родословная, обрезка по глубине.

Файл `src/todoc/application/tree_projection.py` (строк кода: 215), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `project_subtree` — Contracted forest of matching folders under the ``within`` folders (§4.2, steps 1–4, 8).
- `lineage_paths` — ``.`` → … → ``target``: every folder on the way down to ``target``.
- `project_lineage` — Ordered chain of matching ancestors of ``target`` (inclusive) with their own items (§4.2, step 7).
- `cut_depth` — ``--max-depth`` on the contracted tree: children below ``max_depth`` become a count.
- `count` — ``(folders, items)`` of a forest.
- `apply_limit` — Keep at most ``limit`` entries (folders + items) in pre-order; return whether anything was cut.
- `render_outline` — Indented text tree for ``--output table|markdown``.

Модулей todoc не импортирует.

## Инварианты

- Чистые функции над выбранными строками индекса; файлы не читаются.
- Несовпадающие папки сжимаются, совпадающие потомки поднимаются к ближайшему совпавшему предку.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-tree-projection`](../../records/code_modules/application-tree-projection.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md); [`capability:todoc-paths-navigation`](../../records/capabilities/todoc-paths-navigation.json), спека — [paths-navigation](../../specs/paths-navigation/spec.md).
- Возможность: [`capability:todoc-move-folderize`](../../records/capabilities/todoc-move-folderize.json), спека — [move-folderize](../../specs/move-folderize/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_tree_projection.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
