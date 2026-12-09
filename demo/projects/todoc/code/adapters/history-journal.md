---
id: doc:projects/todoc/code/adapters/history-journal.md
title: "Модуль todoc.adapters.history.journal"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-history-journal.json#/facts@sha256:941828b4fcc2dc67a78153bafe90b1288900d405e4db05f1f22109ce72dc6461"]
---

# Модуль `todoc.adapters.history.journal`

## Ответственность

Append-only журнал `journal.jsonl`: дописывание событий, чтение, вычисление `rev`, атомарная перезапись при уплотнении.

Файл `src/todoc/adapters/history/journal.py` (строк кода: 115), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `history_dir`
- `journal_path`
- `event_rev`
- `append_event` — Дописывает событие и возвращает его ``rev``.
- `iter_events` — События в порядке записи.
- `read_events`
- `truncated_last_line` — True, если последняя строка не разбирается — признак оборванной записи.
- `events_bytes` — Return the size of the serialized journal after compaction.
- `rewrite` — Replace the journal atomically, preserving existing revision identifiers.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md).

## Инварианты

- Одна строка — одно событие; `rev` — 12 hex SHA-256 строки.
- Уплотнение сохраняет исходные `rev`.

## Подводные камни

- `iter_events`/`read_events` молча пропускают битые строки; оборванную последнюю запись выявляет только `truncated_last_line`.

## Связи

- Запись: [`code_module:todoc-adapters-history-journal`](../../records/code_modules/adapters-history-journal.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-history`](../../records/capabilities/todoc-history.json), спека — [history](../../specs/history/spec.md).
- Используется в: [`todoc.adapters.history.store`](../../code/adapters/history-store.md).
- Тесты: `tests/cli/test_cli_history.py`, `tests/unit/test_changes.py`, `tests/unit/test_context.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_history.py`, `tests/unit/test_records_undo.py`, `tests/unit/test_temporal.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
