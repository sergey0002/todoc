---
id: doc:projects/todoc/code/application/storage.md
title: "Модуль todoc.application.storage"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-storage.json#/facts@sha256:ab71ab16910bd83c534bfc2e1a893c80b52b74dada4aebf67404d4ccfb43dae7"]
---

# Модуль `todoc.application.storage`

## Ответственность

Контракты хранилища (протоколы `IndexRead`, `IndexWrite`, `IndexStore`, `SnapshotQuery`) для оркестрации датасета.

Файл `src/todoc/application/storage.py` (строк кода: 74), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `IndexStatus` (класс)
- `SnapshotQuery` (класс) — Read logical collections from one verified generation.
- `IndexRead` (класс)
- `IndexWrite` (класс)
- `IndexStore` (класс) — Read and publication capabilities composed for a dataset session.
- `ParseCache` (класс)
- `HistoryStore` (класс)

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md).

## Инварианты

- Только протоколы и dataclass; реализации — в адаптерах и `testing/fakes.py`.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-storage`](../../records/code_modules/application-storage.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-storage-index`](../../records/capabilities/todoc-storage-index.json), спека — [storage-index](../../specs/storage-index/spec.md); [`capability:todoc-dataset-health`](../../records/capabilities/todoc-dataset-health.json), спека — [dataset-health](../../specs/dataset-health/spec.md).
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.context`](../../code/application/context.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.service`](../../code/root/service.md), [`todoc.testing.fakes`](../../code/testing/fakes.md).
- Тесты: `tests/unit/test_storage_contracts.py`, `tests/unit/test_storage_fakes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
