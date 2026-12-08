---
id: doc:projects/todoc/code/application/write-guard.md
title: "Модуль todoc.application.write_guard"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-write-guard.json#/facts@sha256:b8fb1fbdecc4411b6155d2fd3757ffe3863d4681ddd0f45c156ba096b45055ca"]
---

# Модуль `todoc.application.write_guard`

## Ответственность

Единый страж общих записей: защита записей с владельцем (`work_queue`) и окна записи проектов.

Файл `src/todoc/application/write_guard.py` (строк кода: 92), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `semantic_entity_type` — Owned entity type of a JSON record in ``data``, else ``None`` (never raises).
- `guard_source_changes` — Refuse generic semantic changes of owned records (``queue.semantic_write_required``).
- `guard_text_write` — Single-path convenience wrapper for text writers.
- `refuse_owned_record` — Early refusal at preview time, so a generic route never hands out a usable plan hash.

Импортирует модули todoc: [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Все общие писатели вызывают страж с байтами «до/после» до первой записи.
- Перенос тех же байтов на другой путь не считается семантической правкой.

## Подводные камни

- Прямые правки в редакторе страж не перехватывает (их ловит `sync`).
- Правка записи очереди общим путём — `queue.semantic_write_required`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`queue.semantic_write_required`](../../records/diagnostics/queue-semantic-write-required.json).

## Связи

- Запись: [`code_module:todoc-application-write-guard`](../../records/code_modules/application-write-guard.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-write-sync`](../../records/capabilities/todoc-write-sync.json), спека — [write-sync](../../specs/write-sync/spec.md).
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_cli_queues.py`, `tests/unit/test_folderize.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
