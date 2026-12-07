---
id: doc:projects/todoc/code/adapters/history-objects.md
title: "Модуль todoc.adapters.history.objects"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-history-objects.json#/facts@sha256:ec82d6333e45a41e2d5f9ba35eb9fd1ddb9ce47530f81067a12b6c0350db3aa5"]
---

# Модуль `todoc.adapters.history.objects`

## Ответственность

Хранилище снимков «до» `objects/<2hex>/<rest>`: zlib-сжатие, имя — sha256 несжатого содержимого.

Файл `src/todoc/adapters/history/objects.py` (строк кода: 79), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `objects_dir`
- `content_hash`
- `object_path`
- `write_snapshot` — Кладёт образ и возвращает его ``sha256:``.
- `read_snapshot`
- `count_objects`
- `objects_bytes`
- `remove_object`

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md).

## Инварианты

- Повторная запись того же содержимого — no-op (дедупликация).
- Хранится только образ «до» изменения.

## Подводные камни

- Удаление объекта (`history gc`) делает ревизию нечитаемой — `history.object_missing`.

## Связи

- Запись: [`code_module:todoc-adapters-history-objects`](../../records/code_modules/adapters-history-objects.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-history`](../../records/capabilities/todoc-history.json), спека — [history](../../specs/history/spec.md).
- Используется в: [`todoc.adapters.history.backends`](../../code/adapters/history-backends.md), [`todoc.adapters.history.store`](../../code/adapters/history-store.md).
- Тесты: `tests/cli/test_cli_history.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_history.py`, `tests/unit/test_history_move.py`, `tests/unit/test_storage_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
