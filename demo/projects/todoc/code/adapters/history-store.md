---
id: doc:projects/todoc/code/adapters/history-store.md
title: "Модуль todoc.adapters.history.store"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-history-store.json#/facts@sha256:7074f393c375e2c508e03b5e5b683fe2c70cc907bce8dc71717f8f1b4b20915d"]
---

# Модуль `todoc.adapters.history.store`

## Ответственность

`FileHistoryStore`: журнал и объекты одного датасета, ссылки `refs.json`, экспорт резервной копии.

Файл `src/todoc/adapters/history/store.py` (строк кода: 202), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `FileHistoryStore` (класс)

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.history.__init__`](../../code/adapters/history-init.md), [`todoc.adapters.history.journal`](../../code/adapters/history-journal.md), [`todoc.adapters.history.objects`](../../code/adapters/history-objects.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Все пути истории — внутри DATA_ROOT (`access.outside_data_root` иначе).
- Чтение журнала и refs валидирует схему (`history.journal_invalid`, `history.refs_invalid`).

## Подводные камни

- Резервная копия пишется в новую папку; частичный экспорт — `history.backup_incomplete`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json), [`history.backup_incomplete`](../../records/diagnostics/history-backup-incomplete.json), [`history.backup_unreadable`](../../records/diagnostics/history-backup-unreadable.json), [`history.journal_invalid`](../../records/diagnostics/history-journal-invalid.json), [`history.journal_truncated_line`](../../records/diagnostics/history-journal-truncated-line.json), [`history.journal_unreadable`](../../records/diagnostics/history-journal-unreadable.json), [`history.object_corrupt`](../../records/diagnostics/history-object-corrupt.json), [`history.refs_invalid`](../../records/diagnostics/history-refs-invalid.json), [`history.refs_unreadable`](../../records/diagnostics/history-refs-unreadable.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json), [`write.target_exists`](../../records/diagnostics/write-target-exists.json).

## Связи

- Запись: [`code_module:todoc-adapters-history-store`](../../records/code_modules/adapters-history-store.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-history`](../../records/capabilities/todoc-history.json), спека — [history](../../specs/history/spec.md); [`capability:todoc-history-ops`](../../records/capabilities/todoc-history-ops.json), спека — [history-ops](../../specs/history-ops/spec.md).
- Используется в: [`todoc.composition`](../../code/root/composition.md).
- Тесты: `tests/unit/test_history.py`, `tests/unit/test_history_move.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_storage_fakes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
