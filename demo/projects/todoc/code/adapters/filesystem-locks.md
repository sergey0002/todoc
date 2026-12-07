---
id: doc:projects/todoc/code/adapters/filesystem-locks.md
title: "Модуль todoc.adapters.filesystem.locks"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-filesystem-locks.json#/facts@sha256:bfec75bb13e414d8f1166aa0aa2f1cab6fbc0c6318eed453f7cdc5340fb39501"]
---

# Модуль `todoc.adapters.filesystem.locks`

## Ответственность

Эксклюзивная блокировка записи через атомарное создание каталога.

Файл `src/todoc/adapters/filesystem/locks.py` (строк кода: 20), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `directory_lock`

Импортирует модули todoc: [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Блокировку держит только одна запись; второй писатель получает `write.busy`.
- Каталог блокировки удаляется в `finally` после записи.

## Подводные камни

- Аварийно оставленный каталог блокировки блокирует запись до ручного удаления — удалять, только убедившись, что писателя нет.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`write.busy`](../../records/diagnostics/write-busy.json).

## Связи

- Запись: [`code_module:todoc-adapters-filesystem-locks`](../../records/code_modules/adapters-filesystem-locks.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-storage-index`](../../records/capabilities/todoc-storage-index.json), спека — [storage-index](../../specs/storage-index/spec.md).
- Используется в: [`todoc.adapters.history.store`](../../code/adapters/history-store.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.registry`](../../code/application/registry.md).
- Тесты: `tests/unit/test_storage_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
